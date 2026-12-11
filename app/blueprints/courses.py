"""Modules 3 & 5: My Classes, Study Materials; plus course catalogue, lessons and the teacher CMS."""
import io
import json
import os
import random
import re
import uuid
from textwrap import wrap

from flask import (Blueprint, abort, current_app, flash, jsonify, redirect, render_template, request, send_file,
                   send_from_directory, url_for)
from flask_login import current_user, login_required
from sqlalchemy import func
from werkzeug.utils import secure_filename

from ..models import (db, utcnow, Course, Lesson, Enrollment, LessonProgress, Quiz, Question, QuizAttempt, Feedback, User,
                      BankQuestion, Resource, Assignment, Submission)
from ..services import (award_points, check_badges, course_progress, log_activity, notify, roles_required, student_features,
                        course_quiz_avg)
from ..ml import predictor

bp = Blueprint("courses", __name__)


def youtube_embed(url):
    if not url:
        return None
    m = re.search(r"(?:youtu\.be/|v=|embed/)([\w-]{11})", url)
    return f"https://www.youtube.com/embed/{m.group(1)}" if m else None


# ------------------------------------------------------------------ catalogue
@bp.route("/courses")
def course_list():
    q = request.args.get("q", "").strip(); cat = request.args.get("category", ""); cl = request.args.get("class_level", "")
    qs = Course.query.filter_by(status="published")
    if q:
        qs = qs.filter(Course.title.ilike(f"%{q}%") | Course.tags.ilike(f"%{q}%") | Course.description.ilike(f"%{q}%"))
    if cat:
        qs = qs.filter_by(category=cat)
    if cl.isdigit():
        qs = qs.filter_by(class_level=int(cl))
    page = request.args.get("page", 1, type=int)
    pg = qs.order_by(Course.class_level, Course.title).paginate(page=page, per_page=12, error_out=False)
    enrolled = {e.course_id for e in Enrollment.query.filter_by(user_id=current_user.id)} if current_user.is_authenticated else set()
    categories = [row[0] for row in db.session.query(Course.category).filter(Course.category.isnot(None)).distinct().order_by(Course.category) if row[0]]
    return render_template("courses/list.html", pg=pg, q=q, cat=cat, cl=cl, enrolled=enrolled, categories=categories)


@bp.route("/courses/<int:cid>")
def course_detail(cid):
    c = db.get_or_404(Course, cid)
    enrolled = current_user.is_authenticated and Enrollment.query.filter_by(user_id=current_user.id, course_id=cid).first()
    done = set()
    if enrolled:
        done = {p.lesson_id for p in LessonProgress.query.filter_by(user_id=current_user.id, completed=True)}
    return render_template("courses/detail.html", c=c, enrolled=enrolled, done=done,
                           prog=course_progress(current_user.id, c) if enrolled else 0,
                           quizzes=Quiz.query.filter_by(course_id=cid).all())


@bp.route("/courses/<int:cid>/enroll", methods=["POST"])
@login_required
def enroll(cid):
    c = db.get_or_404(Course, cid)
    if not Enrollment.query.filter_by(user_id=current_user.id, course_id=cid).first():
        db.session.add(Enrollment(user_id=current_user.id, course_id=cid))
        log_activity(current_user.id, "enroll", cid); award_points(current_user, 10, f"Enrolled in {c.title}")
        db.session.commit(); check_badges(current_user); db.session.commit()
        flash(f"Enrolled in {c.title}!", "success")
    return redirect(request.referrer or url_for("courses.course_detail", cid=cid))


@bp.route("/courses/<int:cid>/rate", methods=["POST"])
@login_required
def rate(cid):
    e = Enrollment.query.filter_by(user_id=current_user.id, course_id=cid).first_or_404()
    e.rating = max(1, min(5, int(request.form.get("rating", 4)))); db.session.commit()
    flash("Thanks for rating - this improves your recommendations.", "success")
    return redirect(url_for("courses.course_detail", cid=cid))


# ------------------------------------------------------------------ lessons
@bp.route("/lesson/<int:lid>")
@login_required
def lesson(lid):
    l = db.get_or_404(Lesson, lid)
    if not Enrollment.query.filter_by(user_id=current_user.id, course_id=l.course_id).first() and not current_user.is_teacher:
        flash("Enroll in the course to open its lessons.", "warning"); return redirect(url_for("courses.course_detail", cid=l.course_id))
    prog = LessonProgress.query.filter_by(user_id=current_user.id, lesson_id=lid).first()
    if not prog:
        prog = LessonProgress(user_id=current_user.id, lesson_id=lid); db.session.add(prog)
    log_activity(current_user.id, "video" if l.video_url else "lesson", lid); db.session.commit()
    lessons = l.course.lessons; i = lessons.index(l)
    return render_template("courses/lesson.html", l=l, prog=prog, prev=lessons[i - 1] if i else None,
                           nxt=lessons[i + 1] if i + 1 < len(lessons) else None, embed=youtube_embed(l.video_url),
                           kw=predictor.keywords(l.content or "", 8), quizzes=l.quizzes,
                           yt=f"https://www.youtube.com/results?search_query={l.title.replace(' ', '+')}+{l.course.subject or ''}",
                           fb=Feedback.query.filter_by(user_id=current_user.id, lesson_id=lid).first())


@bp.route("/lesson/<int:lid>/complete", methods=["POST"])
@login_required
def complete(lid):
    l = db.get_or_404(Lesson, lid)
    p = LessonProgress.query.filter_by(user_id=current_user.id, lesson_id=lid).first() or LessonProgress(user_id=current_user.id, lesson_id=lid)
    first = not p.completed
    p.completed = True; db.session.add(p)
    if first:
        award_points(current_user, 15, f"Completed lesson: {l.title}")
    log_activity(current_user.id, "lesson", lid, seconds=0)
    db.session.commit(); check_badges(current_user); db.session.commit()
    flash("Lesson marked complete! +15 points" if first else "Already completed.", "success")
    nxt = Lesson.query.filter(Lesson.course_id == l.course_id, Lesson.order > l.order).order_by(Lesson.order).first()
    return redirect(url_for("courses.lesson", lid=nxt.id) if nxt else url_for("courses.course_detail", cid=l.course_id))


@bp.route("/api/lesson/<int:lid>/ping", methods=["POST"])
@login_required
def ping(lid):
    secs = min(int((request.get_json(silent=True) or {}).get("seconds", 0)), 300)
    p = LessonProgress.query.filter_by(user_id=current_user.id, lesson_id=lid).first()
    if p:
        p.seconds_spent += secs
    log_activity(current_user.id, "study", lid, secs); db.session.commit()
    return jsonify(ok=True)


@bp.route("/lesson/<int:lid>/feedback", methods=["POST"])
@login_required
def feedback(lid):
    f = request.form; comment = f.get("comment", "")
    label, score = predictor.sentiment(comment) if comment.strip() else ("neutral", 0)
    row = Feedback.query.filter_by(user_id=current_user.id, lesson_id=lid).first() or Feedback(user_id=current_user.id, lesson_id=lid)
    row.rating, row.clarity, row.difficulty = int(f.get("rating", 3)), int(f.get("clarity", 3)), f.get("difficulty", "just_right")
    row.comment, row.sentiment, row.sentiment_score = comment, label, score
    db.session.add(row); db.session.commit()
    flash(f"Thanks for the feedback! (detected tone: {label})", "success")
    return redirect(url_for("courses.lesson", lid=lid))


@bp.route("/lesson/<int:lid>/download")
@login_required
def download_lesson(lid):
    """Offline download: lesson notes rendered as a PDF."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    l = db.get_or_404(Lesson, lid)
    buf = io.BytesIO(); c = canvas.Canvas(buf, pagesize=A4); w, h = A4; y = h - 60
    c.setFont("Helvetica-Bold", 16); c.drawString(50, y, l.title[:70]); y -= 20
    c.setFont("Helvetica", 10); c.setFillGray(.4); c.drawString(50, y, f"{l.course.title}  |  SmartLearn offline notes"); c.setFillGray(0); y -= 30
    for para in (l.content or "").split("\n"):
        for line in (wrap(para, 95) or [""]):
            if y < 60:
                c.showPage(); y = h - 60
            c.setFont("Helvetica", 11); c.drawString(50, y, line.encode("latin-1", "replace").decode("latin-1")); y -= 15
    c.save(); buf.seek(0)
    return send_file(buf, as_attachment=True, download_name=f"{secure_filename(l.title) or 'lesson'}.pdf", mimetype="application/pdf")


@bp.route("/lesson/<int:lid>/pdf")
@login_required
def lesson_pdf(lid):
    l = db.get_or_404(Lesson, lid)
    if not l.pdf_file:
        abort(404)
    return send_from_directory(os.path.join(current_app.config["UPLOAD_FOLDER"], "lessons"), l.pdf_file, as_attachment=True)


# ------------------------------------------------------------------ Module 3: My Classes
@bp.route("/classes")
@login_required
def classes():
    sel = request.args.get("class_level", current_user.class_level, type=int)
    courses = Course.query.filter_by(class_level=sel, status="published").order_by(Course.subject).all()
    rows = []
    for c in courses:
        enr = Enrollment.query.filter_by(user_id=current_user.id, course_id=c.id).first()
        chapters = []
        for l in c.lessons:
            p = LessonProgress.query.filter_by(user_id=current_user.id, lesson_id=l.id).first()
            chapters.append(dict(lesson=l, done=bool(p and p.completed)))
        rows.append(dict(course=c, enrolled=bool(enr), progress=course_progress(current_user.id, c) if enr else 0,
                         chapters=chapters, quiz=course_quiz_avg(current_user.id, c.id)))
    return render_template("classes.html", sel=sel, rows=rows, levels=list(range(1, 14)))


# ------------------------------------------------------------------ Module 5: Study Materials
@bp.route("/materials")
@login_required
def materials():
    sel = request.args.get("class_level", current_user.class_level, type=int)
    lessons = Lesson.query.join(Course).filter(Course.class_level.in_([sel, 0])).order_by(Course.subject, Lesson.order).all()
    res = Resource.query.filter(Resource.teacher_only.is_(False), Resource.class_level.in_([0, sel])).all()
    return render_template("materials.html", sel=sel, lessons=lessons, res=res, levels=list(range(1, 14)), yt=youtube_embed)


# ------------------------------------------------------------------ teacher CMS
@bp.route("/teach")
@roles_required("teacher", "admin")
def teach():
    qs = Course.query if current_user.is_admin else Course.query.filter_by(teacher_id=current_user.id)
    courses = qs.order_by(Course.id.desc()).all()
    stats = {c.id: dict(students=Enrollment.query.filter_by(course_id=c.id).count(), lessons=len(c.lessons)) for c in courses}
    return render_template("teach/index.html", courses=courses, stats=stats)


def _own_course(cid):
    c = db.get_or_404(Course, cid)
    if not current_user.is_admin and c.teacher_id != current_user.id:
        abort(403)
    return c


@bp.route("/teach/course/new", methods=["GET", "POST"])
@roles_required("teacher", "admin")
def course_new():
    if request.method == "POST":
        f = request.form
        c = Course(title=f["title"], subject=f.get("subject", ""), class_level=int(f.get("class_level", 10)), category=f.get("category", "Academics"),
                   level=f.get("level", "Beginner"), tags=f.get("tags", ""), description=f.get("description", ""), teacher_id=current_user.id)
        db.session.add(c); db.session.commit(); flash("Course created. Now add lessons.", "success")
        return redirect(url_for("courses.course_edit", cid=c.id))
    return render_template("teach/course_form.html", c=None)


@bp.route("/teach/course/<int:cid>", methods=["GET", "POST"])
@roles_required("teacher", "admin")
def course_edit(cid):
    c = _own_course(cid)
    if request.method == "POST":
        f = request.form
        c.title, c.subject, c.class_level = f["title"], f.get("subject", ""), int(f.get("class_level", 10))
        c.category, c.level, c.tags, c.description = f.get("category", "Academics"), f.get("level", "Beginner"), f.get("tags", ""), f.get("description", "")
        db.session.commit(); flash("Course updated.", "success")
    return render_template("teach/course_form.html", c=c, quizzes=Quiz.query.filter_by(course_id=cid).all())


@bp.route("/teach/course/<int:cid>/delete", methods=["POST"])
@roles_required("teacher", "admin")
def course_delete(cid):
    c = _own_course(cid); db.session.delete(c); db.session.commit(); flash("Course deleted.", "info")
    return redirect(url_for("courses.teach"))


@bp.route("/teach/course/<int:cid>/lesson", methods=["GET", "POST"])
@bp.route("/teach/lesson/<int:lid>", methods=["GET", "POST"])
@roles_required("teacher", "admin")
def lesson_form(cid=None, lid=None):
    l = db.get_or_404(Lesson, lid) if lid else None
    c = _own_course(l.course_id if l else cid)
    if request.method == "POST":
        f = request.form
        if not l:
            l = Lesson(course_id=c.id, order=len(c.lessons) + 1); db.session.add(l)
        l.title, l.content, l.video_url = f["title"], f.get("content", ""), f.get("video_url") or None
        l.duration_min, l.difficulty = int(f.get("duration_min", 15) or 15), int(f.get("difficulty", 1))
        file = request.files.get("pdf")
        if file and file.filename:
            name = f"{uuid.uuid4().hex[:8]}_{secure_filename(file.filename)}"
            file.save(os.path.join(current_app.config["UPLOAD_FOLDER"], "lessons", name)); l.pdf_file = name
        db.session.commit()
        for e in Enrollment.query.filter_by(course_id=c.id):
            notify(e.user_id, f"New lesson in {c.title}: {l.title}", url_for("courses.lesson", lid=l.id))
        db.session.commit(); flash("Lesson saved.", "success")
        return redirect(url_for("courses.course_edit", cid=c.id))
    return render_template("teach/lesson_form.html", c=c, l=l)


@bp.route("/teach/lesson/<int:lid>/delete", methods=["POST"])
@roles_required("teacher", "admin")
def lesson_delete(lid):
    l = db.get_or_404(Lesson, lid); cid = _own_course(l.course_id).id
    db.session.delete(l); db.session.commit(); return redirect(url_for("courses.course_edit", cid=cid))


@bp.route("/teach/quiz/new", methods=["POST"])
@roles_required("teacher", "admin")
def quiz_new():
    """Create a quiz for a lesson/course, optionally auto-filled from the question bank."""
    f = request.form; cid = int(f["course_id"]); c = _own_course(cid)
    lid = int(f["lesson_id"]) if f.get("lesson_id") else None
    qz = Quiz(course_id=cid, lesson_id=lid, title=f.get("title") or f"{c.title} quiz", kind=f.get("kind", "practice"),
              time_limit_min=int(f.get("time_limit_min", 10)))
    db.session.add(qz); db.session.flush()
    n = int(f.get("auto_count", 0) or 0)
    if n:
        qs = BankQuestion.query.filter(BankQuestion.subject == c.subject)
        if c.class_level:
            qs = qs.filter(BankQuestion.class_min <= c.class_level, BankQuestion.class_max >= c.class_level)
        if f.get("difficulty"):
            qs = qs.filter(BankQuestion.difficulty == int(f["difficulty"]))
        pool = qs.order_by(func.random()).limit(n).all()
        for b in pool:
            db.session.add(Question(quiz_id=qz.id, text=b.text, options_json=b.options_json, answer_index=b.answer_index,
                                    explanation=b.explanation, difficulty=b.difficulty, topic=b.topic))
        if not pool:
            flash("No bank questions match this subject/class - add questions manually.", "warning")
    db.session.commit(); flash("Quiz created.", "success")
    return redirect(url_for("courses.quiz_edit", qid=qz.id))


@bp.route("/teach/quiz/<int:qid>", methods=["GET", "POST"])
@roles_required("teacher", "admin")
def quiz_edit(qid):
    qz = db.get_or_404(Quiz, qid)
    if request.method == "POST":
        f = request.form
        opts = [f.get(f"opt{i}", "").strip() for i in range(4)]
        if f.get("text") and all(opts):
            db.session.add(Question(quiz_id=qid, text=f["text"], options_json=json.dumps(opts), answer_index=int(f.get("answer", 0)),
                                    explanation=f.get("explanation", ""), difficulty=int(f.get("difficulty", 1)), topic=f.get("topic", "")))
            db.session.commit(); flash("Question added.", "success")
        else:
            flash("Fill the question and all four options.", "danger")
    return render_template("teach/quiz_edit.html", qz=qz)


@bp.route("/teach/question/<int:qid>/delete", methods=["POST"])
@roles_required("teacher", "admin")
def question_delete(qid):
    q = db.get_or_404(Question, qid); quiz_id = q.quiz_id; db.session.delete(q); db.session.commit()
    return redirect(url_for("courses.quiz_edit", qid=quiz_id))


@bp.route("/teach/analytics")
@roles_required("teacher", "admin")
def analytics():
    """Teacher analytics: class performance, engagement, ML dropout-risk list and feedback sentiment."""
    ids = [c.id for c in (Course.query if current_user.is_admin else Course.query.filter_by(teacher_id=current_user.id))]
    sids = [e.user_id for e in Enrollment.query.filter(Enrollment.course_id.in_(ids))] if ids else []
    students = User.query.filter(User.id.in_(set(sids))).all() if sids else []
    rows = []
    for s in students:
        p = predictor.predict_student(student_features(s))
        avg = db.session.query(func.avg(QuizAttempt.score)).filter_by(user_id=s.id).scalar()
        rows.append(dict(user=s, avg=avg, pred=p, progress=sum(course_progress(s.id, c) for c in
                                                            [e.course for e in Enrollment.query.filter_by(user_id=s.id) if e.course_id in ids]) / max(1, len([1 for e in Enrollment.query.filter_by(user_id=s.id) if e.course_id in ids]))))
    rows.sort(key=lambda r: -r["pred"]["dropout_risk"])
    fb = db.session.query(Feedback.sentiment, func.count()).join(Lesson, Lesson.id == Feedback.lesson_id).filter(Lesson.course_id.in_(ids)).group_by(Feedback.sentiment).all() if ids else []
    comments = Feedback.query.join(Lesson).filter(Lesson.course_id.in_(ids)).order_by(Feedback.created_at.desc()).limit(10).all() if ids else []
    return render_template("teach/analytics.html", rows=rows, fb=dict(fb), comments=comments,
                           clusters={k: sum(1 for r in rows if r["pred"].get("cluster") == k) for k in {r["pred"].get("cluster") for r in rows}})

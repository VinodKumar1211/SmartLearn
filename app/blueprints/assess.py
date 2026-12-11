"""Module 7: Assignments (plagiarism check + grading) and Module 8: Tests & Quizzes (practice, proctored, adaptive)."""
import json
import os
import random
import re
import uuid
from datetime import datetime

import numpy as np
from flask import Blueprint, abort, current_app, flash, jsonify, redirect, render_template, request, send_from_directory, url_for
from flask_login import current_user, login_required
from sqlalchemy import func
from werkzeug.utils import secure_filename

from ..models import (db, utcnow, Course, Lesson, Enrollment, Quiz, Question, QuizAttempt, ProctorEvent, Assignment, Submission,
                      BankQuestion, User, LessonProgress)
from ..services import (award_points, check_badges, log_activity, notify, path_features, roles_required)
from ..ml import predictor

bp = Blueprint("assess", __name__)


# ====================================================================== Assignments
def _my_course_ids():
    return [e.course_id for e in Enrollment.query.filter_by(user_id=current_user.id)]


@bp.route("/assignments")
@login_required
def assignments():
    if current_user.is_teacher:
        qs = Assignment.query if current_user.is_admin else Assignment.query.filter_by(created_by=current_user.id)
        items = qs.order_by(Assignment.due_date.desc()).all()
        courses = Course.query.all() if current_user.is_admin else Course.query.filter_by(teacher_id=current_user.id).all()
        return render_template("assignments/teacher.html", items=items, courses=courses)
    ids = _my_course_ids()
    all_a = Assignment.query.filter(Assignment.course_id.in_(ids)).order_by(Assignment.due_date).all() if ids else []
    subs = {s.assignment_id: s for s in Submission.query.filter_by(user_id=current_user.id)}
    pending = [a for a in all_a if a.id not in subs]; completed = [(a, subs[a.id]) for a in all_a if a.id in subs]
    return render_template("assignments/student.html", pending=pending, completed=completed, now=utcnow())


@bp.route("/assignments/new", methods=["POST"])
@roles_required("teacher", "admin")
def assignment_new():
    f = request.form
    try:
        due = datetime.fromisoformat(f["due_date"])
    except Exception:
        due = None
    a = Assignment(course_id=int(f["course_id"]), title=f["title"], description=f.get("description", ""), model_answer=f.get("model_answer", ""),
                   max_marks=int(f.get("max_marks", 100) or 100), due_date=due, created_by=current_user.id)
    db.session.add(a); db.session.flush()
    for e in Enrollment.query.filter_by(course_id=a.course_id):
        notify(e.user_id, f"New assignment: {a.title}", url_for("assess.assignment", aid=a.id))
    db.session.commit(); flash("Assignment created and students notified.", "success")
    return redirect(url_for("assess.assignments"))


def plagiarism_check(a, text, user_id):
    """TF-IDF (1-3 gram) cosine similarity against peers' submissions + the course's own lesson text."""
    others = Submission.query.filter(Submission.assignment_id == a.id, Submission.user_id != user_id).all()
    corpus, labels = [], []
    for s in others:
        if s.text:
            corpus.append(s.text); labels.append(f"submission by {s.user.name}")
    for l in Lesson.query.filter_by(course_id=a.course_id):
        if l.content:
            corpus.append(l.content); labels.append(f"lesson '{l.title}'")
    sims = predictor.similarity_matrix(text, corpus)
    if not sims:
        return 0.0, ""
    i = int(np.argmax(sims))
    return round(sims[i] * 100, 1), labels[i]


def ai_marks(a, text):
    """Suggested marks from similarity to the model answer (if the teacher gave one) + length/coverage heuristic."""
    words = len(text.split())
    if a.model_answer:
        sim = predictor.similarity_matrix(text, [a.model_answer])
        base = min(1.0, (sim[0] if sim else 0) * 1.6)
        kw = predictor.keywords(a.model_answer, 10)
        cover = sum(1 for k in kw if k.split()[0] in text.lower()) / max(len(kw), 1)
        score = .6 * base + .4 * cover
    else:
        score = min(1.0, words / 150) * .8
    return round(score * a.max_marks, 1)


@bp.route("/assignments/<int:aid>", methods=["GET", "POST"])
@login_required
def assignment(aid):
    a = db.get_or_404(Assignment, aid)
    sub = Submission.query.filter_by(assignment_id=aid, user_id=current_user.id).first()
    if request.method == "POST" and not current_user.is_teacher:
        text = request.form.get("text", "").strip(); file = request.files.get("file")
        if sub:
            flash("You've already submitted this assignment.", "warning"); return redirect(request.url)
        if not text and not (file and file.filename):
            flash("Write your answer or attach a file.", "danger"); return redirect(request.url)
        fname = None
        if file and file.filename:
            fname = f"{uuid.uuid4().hex[:8]}_{secure_filename(file.filename)}"
            file.save(os.path.join(current_app.config["UPLOAD_FOLDER"], "submissions", fname))
        pct, src = plagiarism_check(a, text, current_user.id) if text else (0, "")
        sub = Submission(assignment_id=aid, user_id=current_user.id, text=text, file_name=fname, plagiarism_pct=pct, plagiarism_source=src,
                         ai_suggested_marks=ai_marks(a, text) if text else None)
        db.session.add(sub); log_activity(current_user.id, "assignment", aid)
        if a.created_by:
            notify(a.created_by, f"{current_user.name} submitted {a.title}", url_for("assess.submissions", aid=aid))
        db.session.commit()
        flash(f"Submitted. Plagiarism check: {pct:.0f}% similarity" + (f" (closest: {src})" if src and pct > 20 else "."), "warning" if pct > 40 else "success")
        return redirect(request.url)
    return render_template("assignments/detail.html", a=a, sub=sub, now=utcnow())


@bp.route("/assignments/<int:aid>/submissions")
@roles_required("teacher", "admin")
def submissions(aid):
    a = db.get_or_404(Assignment, aid)
    return render_template("assignments/submissions.html", a=a, subs=Submission.query.filter_by(assignment_id=aid).order_by(Submission.submitted_at).all())


@bp.route("/submissions/<int:sid>/grade", methods=["POST"])
@roles_required("teacher", "admin")
def grade(sid):
    s = db.get_or_404(Submission, sid)
    s.marks = max(0, min(float(request.form.get("marks", 0)), s.assignment.max_marks)); s.feedback = request.form.get("feedback", "")
    s.graded_at = utcnow()
    notify(s.user_id, f"Your assignment '{s.assignment.title}' was graded: {s.marks:g}/{s.assignment.max_marks}", url_for("assess.assignment", aid=s.assignment_id))
    if s.marks / s.assignment.max_marks >= .8:
        award_points(s.user, 20, f"High score on {s.assignment.title}")
    db.session.commit(); flash("Grade saved.", "success")
    return redirect(url_for("assess.submissions", aid=s.assignment_id))


@bp.route("/submissions/<int:sid>/file")
@login_required
def submission_file(sid):
    s = db.get_or_404(Submission, sid)
    if not (current_user.is_teacher or s.user_id == current_user.id) or not s.file_name:
        abort(403)
    return send_from_directory(os.path.join(current_app.config["UPLOAD_FOLDER"], "submissions"), s.file_name, as_attachment=True)


# ====================================================================== Quizzes
@bp.route("/quizzes")
@login_required
def quizzes():
    ids = _my_course_ids()
    qs = []
    if ids:
        lesson_ids = [l.id for l in Lesson.query.filter(Lesson.course_id.in_(ids))]
        qs = Quiz.query.filter((Quiz.course_id.in_(ids)) | (Quiz.lesson_id.in_(lesson_ids))).order_by(Quiz.kind.desc(), Quiz.id.desc()).all()
    attempts = QuizAttempt.query.filter_by(user_id=current_user.id).order_by(QuizAttempt.created_at.desc()).limit(15).all()
    courses = [e.course for e in Enrollment.query.filter_by(user_id=current_user.id)]
    chart = [(a.created_at.strftime("%d %b"), round(a.score)) for a in reversed(attempts)]
    return render_template("quizzes/list.html", quizzes=[q for q in qs if q.questions], attempts=attempts, courses=courses, chart=chart)


@bp.route("/quiz/<int:qid>/start")
@login_required
def quiz_start(qid):
    qz = db.get_or_404(Quiz, qid)
    if not qz.questions:
        flash("This quiz has no questions yet.", "warning"); return redirect(url_for("assess.quizzes"))
    session_key = uuid.uuid4().hex[:16]
    return render_template("quizzes/take.html", qz=qz, session_key=session_key)


@bp.route("/quiz/<int:qid>/submit", methods=["POST"])
@login_required
def quiz_submit(qid):
    qz = db.get_or_404(Quiz, qid); f = request.form
    answers, correct = {}, 0
    for q in qz.questions:
        a = f.get(f"q{q.id}")
        answers[str(q.id)] = int(a) if a is not None and a.isdigit() else None
        correct += answers[str(q.id)] == q.answer_index
    total = len(qz.questions); score = correct / total * 100 if total else 0
    att = QuizAttempt(user_id=current_user.id, quiz_id=qid, score=score, correct=correct, total=total,
                      seconds_taken=int(f.get("seconds", 0) or 0), answers_json=json.dumps(answers))
    if qz.kind == "proctored":
        feats = proctor_features(f.get("session_key", ""), f.get("proctor_summary", "{}"), total)
        res = predictor.assess_integrity(feats)
        att.integrity_label, att.integrity_score = res["label"], res["risk"]
    db.session.add(att); db.session.flush()
    if qz.kind == "proctored" and att.integrity_label != "normal" and qz.course and qz.course.teacher_id:
        notify(qz.course.teacher_id, f"Integrity alert ({att.integrity_label}) for {current_user.name} on {qz.title}", url_for("assess.quiz_result", aid=att.id))
    log_activity(current_user.id, "quiz", qid, seconds=att.seconds_taken)
    award_points(current_user, int(score // 10) + 5, f"Quiz: {qz.title}")
    db.session.commit(); check_badges(current_user); db.session.commit()
    return redirect(url_for("assess.quiz_result", aid=att.id))


@bp.route("/quiz/attempt/<int:aid>")
@login_required
def quiz_result(aid):
    att = db.get_or_404(QuizAttempt, aid) if aid else abort(404)
    if att.user_id != current_user.id and not current_user.is_teacher and not (current_user.role == "parent" and current_user.parent_of_id == att.user_id):
        abort(403)
    answers = json.loads(att.answers_json or "{}")
    ev = ProctorEvent.query.filter_by(user_id=att.user_id, quiz_id=att.quiz_id).order_by(ProctorEvent.created_at.desc()).limit(30).all() if att.quiz.kind == "proctored" else []
    return render_template("quizzes/result.html", att=att, answers=answers, ev=ev)


@bp.route("/quizzes/adaptive/<int:cid>", methods=["POST", "GET"])
@login_required
def adaptive(cid):
    """Build a 10-question quiz whose difficulty comes from the trained learning-path model."""
    c = db.get_or_404(Course, cid)
    step = predictor.next_learning_step(path_features(current_user))["step"]
    target = {"revise_basics": [1, 1, 1, 2], "practice_same_level": [1, 2, 2, 2], "advance_next_level": [2, 2, 3, 3], "challenge_advanced": [3, 3, 3, 2]}[step]
    qs = BankQuestion.query.filter(BankQuestion.subject == c.subject)
    if c.class_level:
        qs = qs.filter(BankQuestion.class_min <= c.class_level, BankQuestion.class_max >= c.class_level)
    pool = qs.all(); picked = []
    for d in target * 3:
        cands = [b for b in pool if b.difficulty == d and b not in picked]
        if cands and len(picked) < 10:
            picked.append(random.choice(cands))
    if len(picked) < 5:
        flash("Not enough bank questions for this subject yet - using the course quizzes instead.", "warning")
        q = Quiz.query.filter_by(course_id=cid).first() or Quiz.query.join(Lesson).filter(Lesson.course_id == cid).first()
        return redirect(url_for("assess.quiz_start", qid=q.id)) if q else redirect(url_for("assess.quizzes"))
    qz = Quiz(course_id=cid, title=f"Adaptive practice - {c.subject} ({step.replace('_', ' ')})", kind="practice", time_limit_min=15)
    db.session.add(qz); db.session.flush()
    for b in picked:
        db.session.add(Question(quiz_id=qz.id, text=b.text, options_json=b.options_json, answer_index=b.answer_index,
                                explanation=b.explanation, difficulty=b.difficulty, topic=b.topic))
    db.session.commit()
    return redirect(url_for("assess.quiz_start", qid=qz.id))


# ---------------------------------------------------------------------- proctoring API
@bp.route("/api/proctor/event", methods=["POST"])
@login_required
def proctor_event():
    d = request.get_json(silent=True) or {}
    db.session.add(ProctorEvent(user_id=current_user.id, session_key=str(d.get("session", ""))[:40], quiz_id=d.get("quiz_id"),
                                kind=str(d.get("kind", ""))[:40], detail=str(d.get("detail", ""))[:200]))
    db.session.commit()
    return jsonify(ok=True)


def proctor_features(session_key, summary_json, n_questions):
    try:
        s = json.loads(summary_json or "{}")
    except Exception:
        s = {}
    ev = ProctorEvent.query.filter_by(session_key=session_key).all() if session_key else []
    count = lambda k: sum(1 for e in ev if e.kind == k)
    blur = sum(float(re.sub(r"[^\d.]", "", e.detail) or 0) for e in ev if e.kind == "tab_return")
    g = lambda k, d=0: float(s.get(k, d) or 0)
    secs = g("seconds", 1); n = max(n_questions, 1)
    return dict(avg_face_count=g("avg_face_count", 1), no_face_ratio=g("no_face_ratio"), multiple_faces_ratio=g("multiple_faces_ratio"),
                gaze_away_ratio=g("gaze_away_ratio"), head_turn_count=g("head_turn_count"),
                tab_switches=count("tab_hidden") + count("window_blur"), window_blur_seconds=blur + g("blur_seconds"),
                copy_paste_events=count("copy") + count("paste") + count("cut"), phone_detected=int(g("phone_detected") > 0),
                audio_noise_level=g("audio_noise_level"), answer_change_rate=min(1, g("answer_changes") / n),
                time_variance=min(1.5, g("time_variance")), avg_time_per_question=secs / n)

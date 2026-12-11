"""Module 4: Learning Path (AI path, recommendations, curriculum planner) and Module 9: Progress Tracking."""
from datetime import date, timedelta

import numpy as np
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func

from ..models import (db, utcnow, Course, Lesson, Enrollment, LessonProgress, Quiz, QuizAttempt, StudyPlanItem, ActivityLog)
from ..services import (path_features, student_features, recommendations, weakest_subjects, subject_mastery, course_progress)
from ..ml import predictor

bp = Blueprint("learning", __name__)

STEP_TEXT = {
    "revise_basics": ("Revise the basics", "Your recent results suggest strengthening fundamentals. Start with easy lessons and short practice quizzes.", "warning", 1),
    "practice_same_level": ("Practice at this level", "You're building steadily. Keep practising similar-difficulty material to lock in understanding.", "info", 2),
    "advance_next_level": ("Advance to the next level", "Great progress! You're ready for slightly harder lessons.", "success", 2),
    "challenge_advanced": ("Take on a challenge", "You're excelling. Try advanced lessons and proctored tests.", "primary", 3),
}


def ai_path(user, step_difficulty, limit=8):
    """Ordered list of incomplete lessons from enrolled courses, prioritising weak subjects and the model's target difficulty."""
    weak = {s: i for i, (s, _) in enumerate(weakest_subjects(user.id, 5))}
    done = {p.lesson_id for p in LessonProgress.query.filter_by(user_id=user.id, completed=True)}
    cand = []
    for e in Enrollment.query.filter_by(user_id=user.id):
        for l in e.course.lessons:
            if l.id in done:
                continue
            pri = weak.get(e.course.subject, 9) * 2 + abs((l.difficulty or 1) - step_difficulty) * 1.5 + l.order * .3
            cand.append((pri, l))
    return [l for _, l in sorted(cand, key=lambda t: t[0])[:limit]]


@bp.route("/learning-path")
@login_required
def path():
    u = current_user
    nxt = predictor.next_learning_step(path_features(u))
    title, text, color, diff = STEP_TEXT[nxt["step"]]
    steps = ai_path(u, diff)
    recs = recommendations(u, 6)
    plan = StudyPlanItem.query.filter_by(user_id=u.id).order_by(StudyPlanItem.day, StudyPlanItem.id).all()
    pred = predictor.predict_student(student_features(u))
    return render_template("learning_path.html", nxt=nxt, title=title, text=text, color=color, steps=steps, recs=recs, plan=plan,
                           pred=pred, weak=weakest_subjects(u.id), today=date.today())


@bp.route("/planner/add", methods=["POST"])
@login_required
def planner_add():
    try:
        day = date.fromisoformat(request.form.get("day") or date.today().isoformat())
    except ValueError:
        day = date.today()
    if request.form.get("title", "").strip():
        db.session.add(StudyPlanItem(user_id=current_user.id, title=request.form["title"].strip()[:200], day=day,
                                     minutes=int(request.form.get("minutes", 30) or 30)))
        db.session.commit()
    return redirect(url_for("learning.path") + "#planner")


@bp.route("/planner/<int:iid>/toggle", methods=["POST"])
@login_required
def planner_toggle(iid):
    it = db.get_or_404(StudyPlanItem, iid)
    if it.user_id == current_user.id:
        it.done = not it.done; db.session.commit()
    return redirect(url_for("learning.path") + "#planner")


@bp.route("/planner/<int:iid>/delete", methods=["POST"])
@login_required
def planner_delete(iid):
    it = db.get_or_404(StudyPlanItem, iid)
    if it.user_id == current_user.id:
        db.session.delete(it); db.session.commit()
    return redirect(url_for("learning.path") + "#planner")


@bp.route("/planner/generate", methods=["POST"])
@login_required
def planner_generate():
    """AI-generated 7-day plan from the learning-path model + weak subjects."""
    nxt = predictor.next_learning_step(path_features(current_user)); diff = STEP_TEXT[nxt["step"]][3]
    lessons = ai_path(current_user, diff, 7)
    StudyPlanItem.query.filter_by(user_id=current_user.id, source="ai", done=False).delete()
    d0 = date.today()
    for i, l in enumerate(lessons):
        db.session.add(StudyPlanItem(user_id=current_user.id, title=f"Study: {l.title} ({l.course.subject})", day=d0 + timedelta(days=i),
                                     minutes=max(20, l.duration_min or 20), source="ai"))
    if nxt["step"] in ("revise_basics", "practice_same_level"):
        db.session.add(StudyPlanItem(user_id=current_user.id, title="Take an adaptive practice quiz", day=d0 + timedelta(days=2), minutes=15, source="ai"))
    db.session.commit()
    flash(f"AI generated a plan using your learning-path prediction: {STEP_TEXT[nxt['step']][0]}.", "success")
    return redirect(url_for("learning.path") + "#planner")


# ------------------------------------------------------------------ Module 9
@bp.route("/progress")
@login_required
def progress():
    u = current_user
    secs = db.session.query(Course.subject, func.sum(ActivityLog.seconds)).join(Lesson, Lesson.id == ActivityLog.ref_id) \
        .join(Course, Course.id == Lesson.course_id).filter(ActivityLog.user_id == u.id, ActivityLog.kind.in_(["study", "lesson", "video"])).group_by(Course.subject).all()
    time_by_subject = {s or "Other": round((t or 0) / 3600, 2) for s, t in secs}
    total_hours = round((db.session.query(func.sum(ActivityLog.seconds)).filter_by(user_id=u.id).scalar() or 0) / 3600, 2)
    weekly = []
    for i in range(7, -1, -1):
        a = utcnow() - timedelta(days=7 * (i + 1)); b = utcnow() - timedelta(days=7 * i)
        weekly.append(round((db.session.query(func.sum(ActivityLog.seconds)).filter(ActivityLog.user_id == u.id, ActivityLog.created_at >= a, ActivityLog.created_at < b).scalar() or 0) / 3600, 2))
    mastery = subject_mastery(u.id)
    # retention: share of quizzes re-attempted where the latest score >= first score
    kept, repeats = 0, 0
    for qid, in db.session.query(QuizAttempt.quiz_id).filter_by(user_id=u.id).group_by(QuizAttempt.quiz_id).having(func.count() > 1):
        att = QuizAttempt.query.filter_by(user_id=u.id, quiz_id=qid).order_by(QuizAttempt.created_at).all()
        repeats += 1; kept += att[-1].score >= att[0].score
    retention = kept / repeats if repeats else None
    f = student_features(u); pred = predictor.predict_student(f)
    tips = []
    for s, (avg, n) in weakest_subjects(u.id, 2):
        if avg < 60:
            tips.append(f"Your {s} average is {avg:.0f}%. Revisit its lessons and take an adaptive practice quiz.")
    if pred["dropout_risk"] > .4:
        tips.append("Your engagement pattern shows some risk of disengaging - try shorter, daily study sessions and join a study group.")
    if f["study_consistency"] < .5:
        tips.append("Study consistency is low. Aim for at least 20 minutes on 5 days a week; the planner can schedule it.")
    if pred["predicted_score"] < 60:
        tips.append("The model predicts a final score below 60 at your current pace. Focus on completing pending lessons and assignments.")
    if not tips:
        tips.append("You're on track! Keep your streak and try challenge-level quizzes.")
    return render_template("progress.html", time_by_subject=time_by_subject, total_hours=total_hours, weekly=weekly, mastery=mastery,
                           retention=retention, pred=pred, f=f, tips=tips,
                           attempts=QuizAttempt.query.filter_by(user_id=u.id).order_by(QuizAttempt.created_at.desc()).limit(10).all())

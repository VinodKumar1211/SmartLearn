"""Shared business logic: gamification, notifications, activity tracking and feature extraction for the ML models."""
from datetime import date, timedelta
from functools import wraps

import numpy as np
from flask import abort
from flask_login import current_user, login_required
from sqlalchemy import func

from .models import (db, utcnow, User, Course, Lesson, Enrollment, LessonProgress, Quiz, QuizAttempt, Submission,
                     Assignment, ActivityLog, ForumPost, PointsLedger, Badge, UserBadge, Notification, Attendance,
                     Feedback, Certificate)
from .ml import predictor


def roles_required(*roles):
    def deco(fn):
        @wraps(fn)
        @login_required
        def wrapper(*a, **k):
            if current_user.role not in roles:
                abort(403)
            return fn(*a, **k)
        return wrapper
    return deco


# ------------------------------------------------------------------ notifications / activity
def notify(user_id, text, link=None):
    u = db.session.get(User, user_id)
    if u and u.notify_inapp:
        db.session.add(Notification(user_id=user_id, text=text[:300], link=link))


def log_activity(user_id, kind, ref_id=None, seconds=0):
    db.session.add(ActivityLog(user_id=user_id, kind=kind, ref_id=ref_id, seconds=seconds))
    touch_streak(user_id)


def touch_streak(user_id):
    u = db.session.get(User, user_id)
    today = date.today()
    if u.last_active_day == today:
        return
    u.streak = (u.streak or 0) + 1 if u.last_active_day == today - timedelta(days=1) else 1
    u.last_active_day = today
    if u.role == "student" and not Attendance.query.filter_by(user_id=u.id, day=today).first():
        db.session.add(Attendance(user_id=u.id, day=today, present=True))
    if u.streak == 7:
        grant_badge(u, "streak_7")
        award_points(u, 50, "7-day streak bonus")


# ------------------------------------------------------------------ gamification
def award_points(user, pts, reason):
    user.points = (user.points or 0) + pts
    db.session.add(PointsLedger(user_id=user.id, points=pts, reason=reason))


def grant_badge(user, key):
    b = Badge.query.filter_by(key=key).first()
    if not b or UserBadge.query.filter_by(user_id=user.id, badge_id=b.id).first():
        return False
    db.session.add(UserBadge(user_id=user.id, badge_id=b.id))
    notify(user.id, f"New badge unlocked: {b.name}", "/rewards")
    return True


def check_badges(user):
    done = LessonProgress.query.filter_by(user_id=user.id, completed=True).count()
    if done >= 1:
        grant_badge(user, "first_lesson")
    if done >= 10:
        grant_badge(user, "scholar")
    if Enrollment.query.filter_by(user_id=user.id).count() >= 3:
        grant_badge(user, "explorer")
    if ForumPost.query.filter_by(user_id=user.id).filter(ForumPost.parent_id.isnot(None)).count() >= 5:
        grant_badge(user, "helper")
    best = db.session.query(func.max(QuizAttempt.score)).filter_by(user_id=user.id).scalar() or 0
    if best >= 90:
        grant_badge(user, "quiz_ace")
    if best >= 100:
        grant_badge(user, "perfectionist")
    if Certificate.query.filter_by(user_id=user.id).count():
        grant_badge(user, "certified")


# ------------------------------------------------------------------ course progress
def course_progress(user_id, course):
    total = len(course.lessons)
    if not total:
        return 0.0
    ids = [l.id for l in course.lessons]
    done = LessonProgress.query.filter(LessonProgress.user_id == user_id, LessonProgress.lesson_id.in_(ids),
                                       LessonProgress.completed.is_(True)).count()
    return done / total


def course_quiz_avg(user_id, course_id):
    qids = [q.id for q in Quiz.query.filter(Quiz.course_id == course_id)] + \
           [q.id for q in Quiz.query.join(Lesson, Quiz.lesson_id == Lesson.id).filter(Lesson.course_id == course_id)]
    if not qids:
        return None
    return db.session.query(func.avg(QuizAttempt.score)).filter(QuizAttempt.user_id == user_id, QuizAttempt.quiz_id.in_(qids)).scalar()


# ------------------------------------------------------------------ ML feature extraction from live DB data
def _blend(value, n, prior, k=3):
    """Shrink towards a prior when there are few observations (cold-start friendly)."""
    return (value * n + prior * k) / (n + k) if n is not None else prior


def student_features(user):
    now = utcnow(); wk = now - timedelta(days=7); d30 = now - timedelta(days=30)
    att_q = QuizAttempt.query.filter_by(user_id=user.id)
    n_att = att_q.count()
    avg_quiz = db.session.query(func.avg(QuizAttempt.score)).filter_by(user_id=user.id).scalar()
    subs = Submission.query.filter(Submission.user_id == user.id, Submission.marks.isnot(None)).all()
    avg_assign = np.mean([s.marks / max(s.assignment.max_marks, 1) * 100 for s in subs]) if subs else None
    logins = ActivityLog.query.filter(ActivityLog.user_id == user.id, ActivityLog.kind == "login", ActivityLog.created_at >= wk).count()
    secs = db.session.query(func.sum(ActivityLog.seconds)).filter(ActivityLog.user_id == user.id, ActivityLog.created_at >= wk).scalar() or 0
    active_days = {d[0] for d in db.session.query(func.date(ActivityLog.created_at)).filter(ActivityLog.user_id == user.id, ActivityLog.created_at >= now - timedelta(days=14)).distinct()}
    lessons_total = sum(len(e.course.lessons) for e in Enrollment.query.filter_by(user_id=user.id))
    lessons_done = LessonProgress.query.filter_by(user_id=user.id, completed=True).count()
    att_days = Attendance.query.filter(Attendance.user_id == user.id, Attendance.day >= (now - timedelta(days=30)).date()).count()
    late = 0
    for s in Submission.query.filter_by(user_id=user.id):
        if s.assignment.due_date and s.submitted_at > s.assignment.due_date:
            late += 1
    forum = ForumPost.query.filter_by(user_id=user.id).count()
    vids = LessonProgress.query.join(Lesson).filter(LessonProgress.user_id == user.id, LessonProgress.completed.is_(True), Lesson.video_url.isnot(None)).count()
    sessions = ActivityLog.query.filter(ActivityLog.user_id == user.id, ActivityLog.seconds > 0)
    avg_session = (db.session.query(func.avg(ActivityLog.seconds)).filter(ActivityLog.user_id == user.id, ActivityLog.seconds > 0).scalar() or 1500) / 60
    f = dict(
        class_level=user.class_level, age=(user.class_level + 5) if user.class_level < 13 else 20,
        attendance_pct=_blend(min(100, att_days / 30 * 100 * 3), min(att_days, 30), 80),
        avg_quiz_score=_blend(avg_quiz or 0, n_att, 60), assignment_score=_blend(avg_assign or 0, len(subs), 62),
        weekly_study_hours=_blend(secs / 3600, 3 if secs else 0, 8, 2), logins_per_week=max(logins, 1),
        videos_completed=vids, forum_posts=forum,
        lessons_completed_pct=_blend(lessons_done / lessons_total * 100 if lessons_total else 0, lessons_total, 50),
        prior_gpa=_blend((avg_quiz or 60) / 10, n_att, 6.2), study_consistency=_blend(len(active_days) / 14, len(active_days), .5),
        late_submissions=late, quiz_attempts=max(n_att, 1), internet_quality=4, parent_involvement=3,
        avg_session_minutes=min(avg_session, 120),
        video_pref=.3, audio_pref=.2, text_pref=.25, practice_pref=.25)
    tot = ActivityLog.query.filter(ActivityLog.user_id == user.id).count() or 1
    kinds = dict(db.session.query(ActivityLog.kind, func.count()).filter(ActivityLog.user_id == user.id).group_by(ActivityLog.kind).all())
    if tot > 5:
        v, t_, q_ = kinds.get("video", 0), kinds.get("lesson", 0), kinds.get("quiz", 0)
        s = v + t_ + q_ + kinds.get("tutor", 0) + 4
        f.update(video_pref=(v + 1) / s, text_pref=(t_ + 1) / s, practice_pref=(q_ + 1) / s, audio_pref=(kinds.get("tutor", 0) + 1) / s)
    return f


SUBJECT_KEYS = {"Mathematics": "math_mastery", "Engineering Mathematics": "math_mastery", "Science": "science_mastery", "Physics": "science_mastery",
                "Chemistry": "science_mastery", "Biology": "science_mastery", "EVS": "science_mastery", "English": "english_mastery",
                "Computer Science": "cs_mastery", "Python Programming": "cs_mastery", "Data Structures": "cs_mastery",
                "Machine Learning": "cs_mastery", "Database Systems": "cs_mastery", "Social Science": "social_mastery"}


def subject_mastery(user_id):
    """Average quiz score per subject (via quiz->lesson/course->course.subject)."""
    rows = db.session.query(Course.subject, func.avg(QuizAttempt.score), func.count(QuizAttempt.id)) \
        .join(Quiz, Quiz.id == QuizAttempt.quiz_id).outerjoin(Lesson, Lesson.id == Quiz.lesson_id) \
        .join(Course, (Course.id == Quiz.course_id) | (Course.id == Lesson.course_id)) \
        .filter(QuizAttempt.user_id == user_id).group_by(Course.subject).all()
    return {s: (round(a, 1), n) for s, a, n in rows if s}


def path_features(user):
    sm = subject_mastery(user.id)
    f = dict(class_level=user.class_level, math_mastery=60, science_mastery=60, english_mastery=60, cs_mastery=60, social_mastery=60)
    for sub, (avg, n) in sm.items():
        k = SUBJECT_KEYS.get(sub)
        if k:
            f[k] = avg
    recent = QuizAttempt.query.filter_by(user_id=user.id).order_by(QuizAttempt.created_at.desc()).limit(5).all()
    f["last_quiz_score"] = recent[0].score if recent else 60
    f["accuracy_last5"] = float(np.mean([a.score for a in recent]) / 100) if recent else .6
    f["avg_time_per_question"] = float(np.mean([a.seconds_taken / max(a.total, 1) for a in recent])) if recent else 40
    f["hints_used"] = 2
    f["streak_days"] = user.streak or 0
    f["topics_completed"] = LessonProgress.query.filter_by(user_id=user.id, completed=True).count()
    f["current_difficulty"] = 2
    return f


def weakest_subjects(user_id, k=3):
    sm = subject_mastery(user_id)
    return sorted(sm.items(), key=lambda kv: kv[1][0])[:k]


def catalog_dicts():
    return [dict(id=c.id, title=c.title, class_level=c.class_level, category=c.category, level=c.level,
                 tags=c.tags or "", description=c.description or "", subject=c.subject)
            for c in Course.query.filter_by(status="published")]


def recommendations(user, n=6):
    enr = Enrollment.query.filter_by(user_id=user.id).all()
    rated = {e.course_id: (e.rating or 4) for e in enr}
    return predictor.recommend(user.class_level, rated, catalog_dicts(), set(rated), n=n)

"""Public pages + Module 2: Dashboard (student / teacher / admin / parent aware)."""
from datetime import timedelta, date

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func

from ..models import (db, utcnow, Course, Enrollment, LessonProgress, Assignment, Submission, QuizAttempt, Notification,
                      ActivityLog, UserBadge, LiveClass, User)
from ..services import student_features, recommendations, course_progress, weakest_subjects
from ..ml import predictor

bp = Blueprint("main", __name__)


@bp.route("/")
def home():
    featured = Course.query.filter_by(status="published", category="Skills").limit(3).all() + \
        Course.query.filter_by(status="published", category="Academics").order_by(Course.id.desc()).limit(3).all()
    stats = dict(courses=Course.query.count(), learners=User.query.filter_by(role="student").count(),
                 teachers=User.query.filter_by(role="teacher").count())
    return render_template("home.html", featured=featured, stats=stats)


@bp.route("/about")
def about():
    return render_template("about.html")


@bp.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        from ..models import Message
        admin = User.query.filter_by(role="admin").first()
        if admin:
            db.session.add(Message(sender_id=current_user.id if current_user.is_authenticated else admin.id, recipient_id=admin.id,
                                   subject=f"[Contact] {request.form.get('subject', '')} from {request.form.get('name', '')} <{request.form.get('email', '')}>",
                                   body=request.form.get("message", "")))
            db.session.commit()
        flash("Thanks! Your message has been sent to the SmartLearn team.", "success")
        return redirect(url_for("main.contact"))
    return render_template("contact.html")


@bp.route("/dashboard")
@login_required
def dashboard():
    u = current_user
    if u.role == "admin":
        return redirect(url_for("admin.index"))
    if u.role == "teacher":
        return redirect(url_for("courses.teach"))
    if u.role == "parent":
        return redirect(url_for("portal.parent_home"))
    enrolls = Enrollment.query.filter_by(user_id=u.id).all()
    progress = [(e.course, course_progress(u.id, e.course)) for e in enrolls]
    done = LessonProgress.query.filter_by(user_id=u.id, completed=True).count()
    now = utcnow()
    my_courses = [e.course_id for e in enrolls]
    pending = []
    for a in Assignment.query.filter(Assignment.course_id.in_(my_courses)).order_by(Assignment.due_date):
        if not Submission.query.filter_by(assignment_id=a.id, user_id=u.id).first():
            pending.append(a)
    upcoming = [a for a in pending if a.due_date and a.due_date >= now][:5]
    live = LiveClass.query.filter(LiveClass.course_id.in_(my_courses), LiveClass.status != "ended").order_by(LiveClass.scheduled_at).limit(3).all()
    recs = recommendations(u, 4)
    pred = predictor.predict_student(student_features(u))
    # last 14 days activity chart + quiz score trend
    since = now - timedelta(days=13)
    act = dict(db.session.query(func.date(ActivityLog.created_at), func.sum(ActivityLog.seconds)).filter(
        ActivityLog.user_id == u.id, ActivityLog.created_at >= since).group_by(func.date(ActivityLog.created_at)).all())
    days = [(since + timedelta(days=i)).date() for i in range(14)]
    minutes = [round((act.get(d.isoformat(), 0) or 0) / 60, 1) for d in days]
    scores = [(a.created_at.strftime("%d %b"), round(a.score)) for a in QuizAttempt.query.filter_by(user_id=u.id).order_by(QuizAttempt.created_at).limit(12)]
    badges = UserBadge.query.filter_by(user_id=u.id).order_by(UserBadge.earned_at.desc()).limit(4).all()
    return render_template("dashboard.html", progress=progress, done=done, pending=pending, upcoming=upcoming, live=live, recs=recs,
                           pred=pred, days=[d.strftime("%d %b") for d in days], minutes=minutes, scores=scores, badges=badges,
                           weak=weakest_subjects(u.id))


@bp.route("/notifications")
@login_required
def notifications():
    items = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).limit(100).all()
    for n in items:
        n.read = True
    db.session.commit()
    return render_template("notifications.html", items=items)


@bp.route("/api/notifications/count")
@login_required
def notif_count():
    return jsonify(count=Notification.query.filter_by(user_id=current_user.id, read=False).count())

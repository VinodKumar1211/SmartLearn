"""Admin: platform monitoring, user management, ML insights (metrics, charts, retraining), AI logs, audit log."""
import csv
import io
import os
import subprocess
import sys
import threading
from datetime import timedelta

import pandas as pd
from flask import Blueprint, Response, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import func

from ..models import (db, utcnow, User, Course, Enrollment, QuizAttempt, ActivityLog, AILog, AuditLog, Feedback, Submission, Certificate,
                      ProctorEvent, Message)
from ..services import roles_required
from ..ml import predictor

bp = Blueprint("admin", __name__, url_prefix="/admin")
_train = dict(running=False, log="")


@bp.route("/")
@roles_required("admin")
def index():
    now = utcnow(); wk = now - timedelta(days=7)
    roles = dict(db.session.query(User.role, func.count()).group_by(User.role).all())
    active = db.session.query(func.count(func.distinct(ActivityLog.user_id))).filter(ActivityLog.created_at >= wk).scalar()
    days = [(now - timedelta(days=i)).date() for i in range(13, -1, -1)]
    logins = dict(db.session.query(func.date(ActivityLog.created_at), func.count()).filter(ActivityLog.kind == "login", ActivityLog.created_at >= now - timedelta(days=14))
                  .group_by(func.date(ActivityLog.created_at)).all())
    sent = dict(db.session.query(Feedback.sentiment, func.count()).group_by(Feedback.sentiment).all())
    intents = db.session.query(AILog.intent, func.count()).group_by(AILog.intent).order_by(func.count().desc()).limit(8).all()
    stats = dict(users=User.query.count(), courses=Course.query.count(), enrollments=Enrollment.query.count(), attempts=QuizAttempt.query.count(),
                 certs=Certificate.query.count(), ai_chats=AILog.query.count(), active=active, submissions=Submission.query.count(),
                 flagged=QuizAttempt.query.filter(QuizAttempt.integrity_label != "clean", QuizAttempt.integrity_label != "normal").count())
    return render_template("admin/index.html", roles=roles, stats=stats, days=[d.strftime("%d %b") for d in days],
                           logins=[logins.get(d.isoformat(), 0) for d in days], sent=sent, intents=intents,
                           flagged=QuizAttempt.query.filter(QuizAttempt.integrity_label.in_(["suspicious", "cheating"])).order_by(QuizAttempt.created_at.desc()).limit(8).all())


@bp.route("/users")
@roles_required("admin")
def users():
    q = request.args.get("q", "").strip(); role = request.args.get("role", "")
    qs = User.query
    if q:
        qs = qs.filter(User.name.ilike(f"%{q}%") | User.email.ilike(f"%{q}%") | User.username.ilike(f"%{q}%"))
    if role:
        qs = qs.filter_by(role=role)
    return render_template("admin/users.html", users=qs.order_by(User.id.desc()).limit(200).all(), q=q, role=role)


@bp.route("/users/<int:uid>/role", methods=["POST"])
@roles_required("admin")
def set_role(uid):
    u = db.get_or_404(User, uid)
    if u.id == current_user.id:
        flash("You can't change your own role.", "warning")
    elif request.form.get("role") in ("student", "teacher", "parent", "admin"):
        u.role = request.form["role"]; db.session.add(AuditLog(user_id=current_user.id, action=f"Set {u.username} role to {u.role}")); db.session.commit()
        flash("Role updated.", "success")
    return redirect(url_for("admin.users"))


@bp.route("/users/<int:uid>/delete", methods=["POST"])
@roles_required("admin")
def delete_user(uid):
    u = db.get_or_404(User, uid)
    if u.id == current_user.id:
        flash("You can't delete yourself.", "warning")
    else:
        db.session.add(AuditLog(user_id=current_user.id, action=f"Deleted user {u.username}"))
        for m in (Enrollment, QuizAttempt, ActivityLog, AILog):
            m.query.filter_by(user_id=uid).delete()
        db.session.delete(u); db.session.commit(); flash("User deleted.", "info")
    return redirect(url_for("admin.users"))


@bp.route("/users.csv")
@roles_required("admin")
def users_csv():
    out = io.StringIO(); w = csv.writer(out); w.writerow(["id", "name", "username", "email", "role", "class", "points", "created"])
    for u in User.query.all():
        w.writerow([u.id, u.name, u.username, u.email, u.role, u.class_level, u.points, u.created_at])
    return Response(out.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=users.csv"})


@bp.route("/ai-logs")
@roles_required("admin")
def ai_logs():
    pg = AILog.query.order_by(AILog.created_at.desc()).paginate(page=request.args.get("page", 1, type=int), per_page=30, error_out=False)
    return render_template("admin/ai_logs.html", pg=pg, audit=AuditLog.query.order_by(AuditLog.created_at.desc()).limit(15).all())


@bp.route("/ml")
@roles_required("admin")
def ml():
    ddir = current_app.config["DATASET_DIR"]; ds = []
    if os.path.isdir(ddir):
        for fn in sorted(os.listdir(ddir)):
            if fn.endswith(".csv"):
                p = os.path.join(ddir, fn)
                with open(p, "rb") as f:
                    rows = sum(1 for _ in f) - 1
                ds.append(dict(name=fn, rows=rows, size=round(os.path.getsize(p) / 1e6, 2)))
    charts = sorted(os.listdir(os.path.join(current_app.root_path, "static", "ml"))) if os.path.isdir(os.path.join(current_app.root_path, "static", "ml")) else []
    return render_template("admin/ml.html", m=predictor.metrics(), ds=ds, charts=charts, train=_train, ready=predictor.models_ready())


@bp.route("/ml/retrain", methods=["POST"])
@roles_required("admin")
def retrain():
    if _train["running"]:
        flash("Training already running.", "warning"); return redirect(url_for("admin.ml"))
    quick = bool(request.form.get("quick")); root = os.path.abspath(os.path.join(current_app.root_path, ".."))

    def work():
        _train.update(running=True, log="")
        try:
            r = subprocess.run([sys.executable, "-m", "app.ml.train_models"] + (["--quick"] if quick else []), cwd=root, capture_output=True, text=True, timeout=3600)
            _train["log"] = (r.stdout + r.stderr)[-3000:]
            predictor.reload_models()
        except Exception as e:      # noqa
            _train["log"] = str(e)
        _train["running"] = False
    threading.Thread(target=work, daemon=True).start()
    flash("Training started in the background. Refresh this page in a minute.", "info")
    return redirect(url_for("admin.ml"))


@bp.route("/ml/try", methods=["POST"])
@roles_required("admin")
def ml_try():
    """Playground: run sentiment / intent / tutor on arbitrary text."""
    t = request.form.get("text", "")
    res = dict(text=t, sentiment=predictor.sentiment(t), intent=predictor.classify_intent(t), keywords=predictor.keywords(t))
    flash(f"Sentiment: {res['sentiment'][0]} ({res['sentiment'][1]}) | Intent: {res['intent'][0]} ({res['intent'][1]:.2f}) | Keywords: {', '.join(res['keywords'])}", "info")
    return redirect(url_for("admin.ml"))

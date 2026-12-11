"""Modules 14-17: Parent Portal, Resources, File Manager, Settings (+ messaging and teacher announcements)."""
import os
import uuid
from datetime import date, timedelta

from flask import (Blueprint, abort, current_app, flash, jsonify, redirect, render_template, request, send_from_directory, url_for)
from flask_login import current_user, login_required
from sqlalchemy import func
from werkzeug.utils import secure_filename

from ..i18n import LANGS
from ..models import (db, utcnow, User, Course, Enrollment, Attendance, QuizAttempt, Submission, Message, Resource, UserFile,
                      Redemption, Reward, Assignment)
from ..services import (course_progress, notify, roles_required, student_features, weakest_subjects)
from ..ml import predictor

bp = Blueprint("portal", __name__)


# ====================================================================== Module 14: Parent portal
def _children():
    if current_user.role == "parent" and current_user.parent_of_id:
        return [db.session.get(User, current_user.parent_of_id)]
    return []


@bp.route("/parent")
@roles_required("parent")
def parent_home():
    kids = _children(); data = []
    for k in kids:
        since = date.today() - timedelta(days=29)
        present = Attendance.query.filter(Attendance.user_id == k.id, Attendance.day >= since, Attendance.present.is_(True)).count()
        att_rows = Attendance.query.filter(Attendance.user_id == k.id, Attendance.day >= since).order_by(Attendance.day.desc()).all()
        enr = Enrollment.query.filter_by(user_id=k.id).all()
        subs = Submission.query.filter_by(user_id=k.id).order_by(Submission.submitted_at.desc()).limit(6).all()
        pred = predictor.predict_student(student_features(k))
        teachers = {e.course.teacher for e in enr if e.course.teacher}
        data.append(dict(kid=k, present=present, att_pct=round(present / 30 * 100), att_rows=att_rows[:14],
                         courses=[(e.course, course_progress(k.id, e.course)) for e in enr],
                         attempts=QuizAttempt.query.filter_by(user_id=k.id).order_by(QuizAttempt.created_at.desc()).limit(6).all(),
                         subs=subs, pred=pred, weak=weakest_subjects(k.id, 2), teachers=teachers))
    return render_template("portal/parent.html", data=data)


@bp.route("/parent/link", methods=["POST"])
@roles_required("parent")
def parent_link():
    kid = User.query.filter_by(student_code=request.form.get("code", "").strip().upper(), role="student").first()
    if not kid:
        flash("No student found with that code.", "danger")
    else:
        current_user.parent_of_id = kid.id; db.session.commit(); flash(f"Linked to {kid.name}.", "success")
    return redirect(url_for("portal.parent_home"))


# ---------------------------------------------------------------------- messaging (parent <-> teacher, all roles)
@bp.route("/messages", methods=["GET", "POST"])
@login_required
def messages():
    if request.method == "POST":
        rid = request.form.get("recipient_id", type=int); r = db.session.get(User, rid) if rid else None
        if not r or not request.form.get("body", "").strip():
            flash("Choose a recipient and write a message.", "danger")
        else:
            db.session.add(Message(sender_id=current_user.id, recipient_id=rid, subject=request.form.get("subject", "(no subject)")[:200], body=request.form["body"].strip()))
            notify(rid, f"New message from {current_user.name}", url_for("portal.messages")); db.session.commit(); flash("Message sent.", "success")
        return redirect(url_for("portal.messages"))
    inbox = Message.query.filter_by(recipient_id=current_user.id).order_by(Message.created_at.desc()).limit(50).all()
    sent = Message.query.filter_by(sender_id=current_user.id).order_by(Message.created_at.desc()).limit(30).all()
    for m in inbox:
        m.read = True
    db.session.commit()
    # who can I write to?
    if current_user.role == "parent":
        kid = db.session.get(User, current_user.parent_of_id) if current_user.parent_of_id else None
        ppl = {e.course.teacher for e in Enrollment.query.filter_by(user_id=kid.id)} if kid else set()
    elif current_user.role == "student":
        ppl = {e.course.teacher for e in Enrollment.query.filter_by(user_id=current_user.id)}
    else:
        ids = [c.id for c in Course.query.filter_by(teacher_id=current_user.id)]
        sids = {e.user_id for e in Enrollment.query.filter(Enrollment.course_id.in_(ids))} if ids else set()
        ppl = set(User.query.filter(User.id.in_(sids)).all()) | set(User.query.filter(User.parent_of_id.in_(sids)).all()) if sids else set()
        if current_user.is_admin:
            ppl |= set(User.query.all())
    ppl = sorted([p for p in ppl if p and p.id != current_user.id], key=lambda p: p.name)
    return render_template("portal/messages.html", inbox=inbox, sent=sent, people=ppl)


@bp.route("/announce", methods=["POST"])
@roles_required("teacher", "admin")
def announce():
    cid = request.form.get("course_id", type=int); c = db.get_or_404(Course, cid); text = request.form.get("text", "").strip()
    if text:
        sids = [e.user_id for e in Enrollment.query.filter_by(course_id=cid)]
        for s in sids:
            notify(s, f"[{c.title}] {text}", url_for("courses.course_detail", cid=cid))
        for p in User.query.filter(User.parent_of_id.in_(sids)) if sids else []:
            notify(p.id, f"[{c.title}] Announcement: {text}", url_for("portal.parent_home"))
        db.session.commit(); flash(f"Announcement sent to {len(sids)} students and their parents.", "success")
    return redirect(request.referrer or url_for("courses.teach"))


# ====================================================================== Module 15: Resources
@bp.route("/resources")
@login_required
def resources():
    kind = request.args.get("kind", ""); q = request.args.get("q", "").strip()
    qs = Resource.query
    if not current_user.is_teacher:
        qs = qs.filter_by(teacher_only=False)
    if kind:
        qs = qs.filter_by(kind=kind)
    if q:
        qs = qs.filter(Resource.title.ilike(f"%{q}%") | Resource.description.ilike(f"%{q}%") | Resource.subject.ilike(f"%{q}%"))
    return render_template("portal/resources.html", items=qs.order_by(Resource.kind, Resource.title).all(), kind=kind, q=q)


@bp.route("/resources/new", methods=["POST"])
@roles_required("teacher", "admin")
def resource_new():
    f = request.form
    db.session.add(Resource(title=f["title"], kind=f.get("kind", "link"), subject=f.get("subject", "All"), class_level=int(f.get("class_level", 0) or 0),
                            url=f["url"], description=f.get("description", ""), teacher_only=bool(f.get("teacher_only"))))
    db.session.commit(); flash("Resource added.", "success")
    return redirect(url_for("portal.resources"))


@bp.route("/resources/<int:rid>/delete", methods=["POST"])
@roles_required("admin")
def resource_delete(rid):
    db.session.delete(db.get_or_404(Resource, rid)); db.session.commit()
    return redirect(url_for("portal.resources"))


# ====================================================================== Module 16: File manager
def quota_for(user):
    extra = Redemption.query.join(Reward).filter(Redemption.user_id == user.id, Reward.name.like("Extra Storage%")).count()
    return current_app.config["USER_STORAGE_QUOTA"] + extra * 50 * 1024 * 1024


@bp.route("/files", methods=["GET", "POST"])
@login_required
def files():
    folder = request.args.get("folder", "")
    used = db.session.query(func.coalesce(func.sum(UserFile.size), 0)).filter_by(user_id=current_user.id).scalar()
    quota = quota_for(current_user)
    if request.method == "POST":
        f = request.files.get("file"); fld = request.form.get("folder", "General").strip()[:60] or "General"
        if not f or not f.filename:
            flash("Choose a file.", "danger")
        else:
            data = f.read(); size = len(data)
            if used + size > quota:
                flash("Storage quota exceeded. Delete files or redeem extra storage in Rewards.", "danger")
            else:
                stored = f"{current_user.id}_{uuid.uuid4().hex[:8]}_{secure_filename(f.filename)}"
                with open(os.path.join(current_app.config["UPLOAD_FOLDER"], "files", stored), "wb") as out:
                    out.write(data)
                db.session.add(UserFile(user_id=current_user.id, name=f.filename, stored_name=stored, folder=fld, size=size)); db.session.commit()
                flash("File uploaded.", "success")
        return redirect(url_for("portal.files", folder=folder))
    qs = UserFile.query.filter_by(user_id=current_user.id)
    if folder:
        qs = qs.filter_by(folder=folder)
    folders = [r[0] for r in db.session.query(UserFile.folder).filter_by(user_id=current_user.id).distinct()]
    return render_template("portal/files.html", items=qs.order_by(UserFile.created_at.desc()).all(), folders=folders, folder=folder, used=used, quota=quota)


@bp.route("/files/cloud", methods=["POST"])
@login_required
def file_cloud():
    prov = request.form.get("provider", ""); url = request.form.get("url", "").strip()
    hosts = {"gdrive": ("drive.google.com", "docs.google.com"), "dropbox": ("dropbox.com",), "onedrive": ("onedrive.live.com", "1drv.ms", "sharepoint.com")}
    if prov not in hosts or not url.startswith("https://") or not any(h in url for h in hosts[prov]):
        flash("Paste a valid https share link from the chosen provider.", "danger")
    else:
        db.session.add(UserFile(user_id=current_user.id, name=request.form.get("name") or url.split("/")[-1][:60] or "Cloud file", stored_name="", folder=request.form.get("folder", "Cloud") or "Cloud",
                                size=0, cloud_provider=prov, cloud_url=url)); db.session.commit(); flash("Cloud file linked.", "success")
    return redirect(url_for("portal.files"))


@bp.route("/files/<int:fid>/download")
@login_required
def file_download(fid):
    f = db.get_or_404(UserFile, fid)
    if f.user_id != current_user.id or not f.stored_name:
        abort(403)
    return send_from_directory(os.path.join(current_app.config["UPLOAD_FOLDER"], "files"), f.stored_name, as_attachment=True, download_name=f.name)


@bp.route("/files/<int:fid>/delete", methods=["POST"])
@login_required
def file_delete(fid):
    f = db.get_or_404(UserFile, fid)
    if f.user_id != current_user.id:
        abort(403)
    if f.stored_name:
        try:
            os.remove(os.path.join(current_app.config["UPLOAD_FOLDER"], "files", f.stored_name))
        except OSError:
            pass
    db.session.delete(f); db.session.commit(); flash("Deleted.", "info")
    return redirect(url_for("portal.files"))


# ====================================================================== Module 17: Settings
@bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    u = current_user
    if request.method == "POST":
        f = request.form; sec = f.get("section")
        if sec == "profile":
            u.name = f.get("name", u.name).strip() or u.name; u.bio = f.get("bio", "")[:300]; u.avatar_color = f.get("avatar_color", u.avatar_color)
            if u.role == "student" and f.get("class_level", "").isdigit():
                u.class_level = max(1, min(13, int(f["class_level"])))
            email = f.get("email", u.email).strip().lower()
            if email != u.email and User.query.filter_by(email=email).first():
                flash("That email is already used.", "danger")
            else:
                u.email = email
        elif sec == "accessibility":
            u.dark_mode = bool(f.get("dark_mode")); u.dyslexia_font = bool(f.get("dyslexia_font"))
            u.font_scale = max(80, min(160, int(f.get("font_scale", 100)))); u.language = f.get("language", "en") if f.get("language") in LANGS else "en"
        elif sec == "notifications":
            u.notify_email = bool(f.get("notify_email")); u.notify_inapp = bool(f.get("notify_inapp"))
        elif sec == "password":
            if not u.check_password(f.get("old", "")) and u.password_hash:
                flash("Current password is incorrect.", "danger"); return redirect(url_for("portal.settings"))
            if len(f.get("new", "")) < 6 or f.get("new") != f.get("new2"):
                flash("New passwords must match and be at least 6 characters.", "danger"); return redirect(url_for("portal.settings"))
            u.set_password(f["new"])
        db.session.commit(); flash("Settings saved.", "success")
        return redirect(url_for("portal.settings"))
    return render_template("portal/settings.html", langs=LANGS, colors=["#4e73df", "#1cc88a", "#e74a3b", "#f6c23e", "#36b9cc", "#6f42c1", "#fd7e14"])

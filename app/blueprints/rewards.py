"""Module 12: Certificates (PDF + QR verification) and Module 13: Gamification (points, badges, leaderboard, rewards shop)."""
import io
import uuid

import qrcode
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from sqlalchemy import func

from ..models import (db, Course, Enrollment, Certificate, Badge, UserBadge, PointsLedger, Reward, Redemption, User)
from ..services import award_points, check_badges, course_progress, course_quiz_avg, notify

bp = Blueprint("rewards", __name__)


# ====================================================================== certificates
def eligibility(user_id, course):
    prog = course_progress(user_id, course); avg = course_quiz_avg(user_id, course.id)
    ok = len(course.lessons) > 0 and prog >= 1.0 and (avg is None or avg >= 50)
    why = "" if ok else ("Complete all lessons" if prog < 1 else "Score at least 50% on the course quizzes")
    return ok, prog, avg, why


@bp.route("/certificates")
@login_required
def certificates():
    mine = Certificate.query.filter_by(user_id=current_user.id).order_by(Certificate.issued_at.desc()).all()
    have = {c.course_id for c in mine}
    elig = []
    for e in Enrollment.query.filter_by(user_id=current_user.id):
        ok, prog, avg, why = eligibility(current_user.id, e.course)
        if e.course_id not in have:
            elig.append(dict(course=e.course, ok=ok, prog=prog, avg=avg, why=why))
    return render_template("certificates.html", mine=mine, elig=elig)


@bp.route("/certificates/claim/<int:cid>", methods=["POST"])
@login_required
def claim(cid):
    c = db.get_or_404(Course, cid)
    ok, prog, avg, why = eligibility(current_user.id, c)
    if not Enrollment.query.filter_by(user_id=current_user.id, course_id=cid).first() or not ok:
        flash(f"Not eligible yet: {why or 'enroll first'}.", "warning"); return redirect(url_for("rewards.certificates"))
    if not Certificate.query.filter_by(user_id=current_user.id, course_id=cid).first():
        cert = Certificate(code=uuid.uuid4().hex[:12].upper(), user_id=current_user.id, course_id=cid, score=avg if avg is not None else prog * 100)
        db.session.add(cert); award_points(current_user, 100, f"Certificate: {c.title}")
        db.session.commit(); check_badges(current_user); db.session.commit()
        flash("Congratulations! Certificate issued (+100 points).", "success")
    return redirect(url_for("rewards.certificates"))


@bp.route("/certificates/<code>.pdf")
def certificate_pdf(code):
    cert = Certificate.query.filter_by(code=code.upper()).first_or_404()
    buf = io.BytesIO(); w, h = landscape(A4); c = canvas.Canvas(buf, pagesize=(w, h))
    c.setFillColor(colors.HexColor("#f8f9fc")); c.rect(0, 0, w, h, fill=1, stroke=0)
    c.setStrokeColor(colors.HexColor("#4e73df")); c.setLineWidth(8); c.rect(25, 25, w - 50, h - 50)
    c.setLineWidth(1.5); c.setStrokeColor(colors.HexColor("#f6c23e")); c.rect(40, 40, w - 80, h - 80)
    c.setFillColor(colors.HexColor("#4e73df")); c.setFont("Helvetica-Bold", 34); c.drawCentredString(w / 2, h - 110, "CERTIFICATE OF COMPLETION")
    c.setFillColor(colors.HexColor("#5a5c69")); c.setFont("Helvetica", 15); c.drawCentredString(w / 2, h - 155, "This is to certify that")
    c.setFillColor(colors.black); c.setFont("Helvetica-Bold", 30); c.drawCentredString(w / 2, h - 205, cert.user.name)
    c.setFillColor(colors.HexColor("#5a5c69")); c.setFont("Helvetica", 15); c.drawCentredString(w / 2, h - 245, "has successfully completed the course")
    c.setFillColor(colors.HexColor("#224abe")); c.setFont("Helvetica-Bold", 22); c.drawCentredString(w / 2, h - 285, cert.course.title)
    c.setFillColor(colors.HexColor("#5a5c69")); c.setFont("Helvetica", 13)
    c.drawCentredString(w / 2, h - 320, f"with a performance score of {cert.score:.0f}%  |  Issued on {cert.issued_at:%d %B %Y}")
    url = f"{current_app.config['BASE_URL']}{url_for('rewards.verify', code=cert.code)}"
    img = qrcode.make(url); qb = io.BytesIO(); img.save(qb, format="PNG"); qb.seek(0)
    c.drawImage(ImageReader(qb), 70, 70, 100, 100)
    c.setFont("Helvetica", 9); c.drawString(70, 58, f"Verify: {cert.code}")
    c.setFillColor(colors.HexColor("#4e73df")); c.setFont("Helvetica-Bold", 16); c.drawRightString(w - 80, 110, "SmartLearn")
    c.setFillColor(colors.HexColor("#5a5c69")); c.setFont("Helvetica", 10); c.drawRightString(w - 80, 94, "AI Powered E-Learning Platform")
    c.save(); buf.seek(0)
    return send_file(buf, mimetype="application/pdf", download_name=f"certificate_{cert.code}.pdf")


@bp.route("/verify", methods=["GET", "POST"])
@bp.route("/verify/<code>")
def verify(code=None):
    code = (code or request.form.get("code", "")).strip().upper()
    cert = Certificate.query.filter_by(code=code).first() if code else None
    return render_template("verify.html", cert=cert, code=code)


# ====================================================================== gamification
@bp.route("/rewards")
@login_required
def index():
    u = current_user
    scope = request.args.get("scope", "class")
    q = User.query.filter_by(role="student")
    if scope == "class":
        q = q.filter_by(class_level=u.class_level)
    board = q.order_by(User.points.desc()).limit(15).all()
    all_badges = Badge.query.all(); earned = {b.badge_id: b for b in UserBadge.query.filter_by(user_id=u.id)}
    ledger = PointsLedger.query.filter_by(user_id=u.id).order_by(PointsLedger.created_at.desc()).limit(12).all()
    rank = User.query.filter_by(role="student").filter(User.points > (u.points or 0)).count() + 1
    return render_template("rewards.html", board=board, scope=scope, badges=all_badges, earned=earned, ledger=ledger,
                           rewards=Reward.query.all(), level=(u.points or 0) // 200 + 1, next_pts=200 - (u.points or 0) % 200, rank=rank,
                           bought=Redemption.query.filter_by(user_id=u.id).order_by(Redemption.created_at.desc()).all())


@bp.route("/rewards/redeem/<int:rid>", methods=["POST"])
@login_required
def redeem(rid):
    r = db.get_or_404(Reward, rid)
    if (current_user.points or 0) < r.cost:
        flash("Not enough points yet - keep learning!", "warning")
    else:
        current_user.points -= r.cost
        db.session.add(PointsLedger(user_id=current_user.id, points=-r.cost, reason=f"Redeemed: {r.name}"))
        db.session.add(Redemption(user_id=current_user.id, reward_id=rid)); db.session.commit()
        flash(f"Redeemed {r.name}!", "success")
    return redirect(url_for("rewards.index"))

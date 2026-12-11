"""Module 11: Live Classes - video (Jitsi), shared whiteboard, raise-hand, live polls, recordings.
Real-time sync uses lightweight polling so no extra server (WebSocket) is required."""
import json
import re
import uuid
from datetime import datetime

from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..models import db, utcnow, LiveClass, LiveEvent, LivePoll, PollVote, Course, Enrollment
from ..services import award_points, log_activity, notify, roles_required

bp = Blueprint("live", __name__)


@bp.route("/live")
@login_required
def index():
    if current_user.is_teacher:
        qs = LiveClass.query if current_user.is_admin else LiveClass.query.filter_by(teacher_id=current_user.id)
        courses = Course.query.all() if current_user.is_admin else Course.query.filter_by(teacher_id=current_user.id).all()
    else:
        ids = [e.course_id for e in Enrollment.query.filter_by(user_id=current_user.id)]
        qs = LiveClass.query.filter(LiveClass.course_id.in_(ids)) if ids else LiveClass.query.filter(LiveClass.id < 0)
        courses = []
    items = qs.order_by(LiveClass.scheduled_at.desc()).all()
    return render_template("live/index.html", upcoming=[l for l in items if l.status != "ended"], past=[l for l in items if l.status == "ended"], courses=courses)


@bp.route("/live/new", methods=["POST"])
@roles_required("teacher", "admin")
def new():
    f = request.form
    try:
        when = datetime.fromisoformat(f["scheduled_at"])
    except Exception:
        when = utcnow()
    lc = LiveClass(course_id=int(f["course_id"]), title=f["title"], teacher_id=current_user.id, scheduled_at=when, room=f"smartlearn-{uuid.uuid4().hex[:10]}")
    db.session.add(lc); db.session.flush()
    for e in Enrollment.query.filter_by(course_id=lc.course_id):
        notify(e.user_id, f"Live class scheduled: {lc.title} on {when:%d %b %H:%M}", url_for("live.room", lid=lc.id))
    db.session.commit(); flash("Live class scheduled.", "success")
    return redirect(url_for("live.index"))


def _can_manage(lc):
    return current_user.is_admin or lc.teacher_id == current_user.id


@bp.route("/live/<int:lid>")
@login_required
def room(lid):
    lc = db.get_or_404(LiveClass, lid)
    if current_user.role == "student" and not Enrollment.query.filter_by(user_id=current_user.id, course_id=lc.course_id).first():
        abort(403)
    if current_user.role == "student" and lc.status == "live":
        log_activity(current_user.id, "live", lid, 60)
        db.session.commit()
    return render_template("live/room.html", lc=lc, manage=_can_manage(lc))


@bp.route("/live/<int:lid>/status", methods=["POST"])
@login_required
def status(lid):
    lc = db.get_or_404(LiveClass, lid)
    if not _can_manage(lc):
        abort(403)
    new = request.form.get("status")
    if new in ("live", "ended", "scheduled"):
        lc.status = new
        if new == "live":
            for e in Enrollment.query.filter_by(course_id=lc.course_id):
                notify(e.user_id, f"'{lc.title}' is LIVE now", url_for("live.room", lid=lid))
    if request.form.get("recording_url"):
        lc.recording_url = request.form["recording_url"].strip()
    db.session.commit()
    return redirect(url_for("live.room", lid=lid))


# ---------------------------------------------------------------------- polling API
@bp.route("/api/live/<int:lid>/events")
@login_required
def events(lid):
    after = request.args.get("after", 0, type=int)
    last_clear = LiveEvent.query.filter_by(live_id=lid, kind="clear").order_by(LiveEvent.id.desc()).first()
    floor = max(after, last_clear.id if last_clear and after == 0 else 0)
    evs = LiveEvent.query.filter(LiveEvent.live_id == lid, LiveEvent.id > floor).order_by(LiveEvent.id).limit(400).all()
    polls = []
    for p in LivePoll.query.filter_by(live_id=lid).order_by(LivePoll.id.desc()).limit(3):
        opts = json.loads(p.options_json); counts = [0] * len(opts)
        for v in p.votes:
            counts[v.option_index] += 1
        mine = PollVote.query.filter_by(poll_id=p.id, user_id=current_user.id).first()
        polls.append(dict(id=p.id, question=p.question, options=opts, counts=counts, active=p.active, voted=mine.option_index if mine else None))
    lc = db.session.get(LiveClass, lid)
    return jsonify(events=[dict(id=e.id, kind=e.kind, data=e.data, user=e.user.name if e.user else "", uid=e.user_id) for e in evs],
                   polls=polls, status=lc.status, last_clear=last_clear.id if last_clear else 0)


@bp.route("/api/live/<int:lid>/event", methods=["POST"])
@login_required
def post_event(lid):
    lc = db.get_or_404(LiveClass, lid); d = request.get_json(silent=True) or {}
    kind = d.get("kind")
    if kind in ("stroke", "clear") and not _can_manage(lc):
        return jsonify(error="Only the teacher can draw"), 403
    if kind not in ("stroke", "clear", "chat", "hand"):
        return jsonify(error="bad kind"), 400
    data = json.dumps(d.get("data")) if kind == "stroke" else str(d.get("data", ""))[:300]
    db.session.add(LiveEvent(live_id=lid, user_id=current_user.id, kind=kind, data=data)); db.session.commit()
    return jsonify(ok=True)


@bp.route("/api/live/<int:lid>/poll", methods=["POST"])
@login_required
def poll_new(lid):
    lc = db.get_or_404(LiveClass, lid)
    if not _can_manage(lc):
        abort(403)
    d = request.get_json(silent=True) or {}
    opts = [o.strip() for o in d.get("options", []) if o.strip()][:6]
    if len(opts) < 2 or not d.get("question"):
        return jsonify(error="Need a question and at least 2 options"), 400
    LivePoll.query.filter_by(live_id=lid).update(dict(active=False))
    db.session.add(LivePoll(live_id=lid, question=d["question"][:300], options_json=json.dumps(opts))); db.session.commit()
    return jsonify(ok=True)


@bp.route("/api/live/poll/<int:pid>/vote", methods=["POST"])
@login_required
def poll_vote(pid):
    p = db.get_or_404(LivePoll, pid); idx = (request.get_json(silent=True) or {}).get("option")
    if not p.active or not isinstance(idx, int) or not (0 <= idx < len(json.loads(p.options_json))):
        return jsonify(error="closed"), 400
    if not PollVote.query.filter_by(poll_id=pid, user_id=current_user.id).first():
        db.session.add(PollVote(poll_id=pid, user_id=current_user.id, option_index=idx)); db.session.commit()
    return jsonify(ok=True)


@bp.route("/api/live/poll/<int:pid>/close", methods=["POST"])
@login_required
def poll_close(pid):
    p = db.get_or_404(LivePoll, pid)
    if not _can_manage(db.session.get(LiveClass, p.live_id)):
        abort(403)
    p.active = False; db.session.commit()
    return jsonify(ok=True)

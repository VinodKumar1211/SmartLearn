"""Module 10: Discussion Forum - Q&A, study groups, popular topics & trends."""
from datetime import timedelta

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func

from ..models import db, utcnow, ForumPost, StudyGroup, GroupMember, User
from ..services import award_points, check_badges, log_activity, notify, roles_required
from ..ml import predictor

bp = Blueprint("forum", __name__, url_prefix="/forum")
TOPICS = ["General", "Mathematics", "Science", "English", "Social Science", "Computer Science", "Exams", "Study Tips", "Platform Help"]


@bp.route("/")
@login_required
def index():
    q = request.args.get("q", "").strip(); topic = request.args.get("topic", ""); sort = request.args.get("sort", "recent")
    qs = ForumPost.query.filter(ForumPost.parent_id.is_(None), ForumPost.group_id.is_(None))
    if q:
        qs = qs.filter(ForumPost.title.ilike(f"%{q}%") | ForumPost.body.ilike(f"%{q}%"))
    if topic:
        qs = qs.filter_by(topic=topic)
    if sort == "popular":
        qs = qs.order_by(ForumPost.upvotes.desc(), ForumPost.created_at.desc())
    elif sort == "unanswered":
        qs = qs.filter(~ForumPost.replies.any()).order_by(ForumPost.created_at.desc())
    else:
        qs = qs.order_by(ForumPost.created_at.desc())
    pg = qs.paginate(page=request.args.get("page", 1, type=int), per_page=15, error_out=False)
    since = utcnow() - timedelta(days=30)
    trending = db.session.query(ForumPost.topic, func.count()).filter(ForumPost.created_at >= since, ForumPost.parent_id.is_(None)) \
        .group_by(ForumPost.topic).order_by(func.count().desc()).limit(6).all()
    titles = " ".join(t for (t,) in db.session.query(ForumPost.title).filter(ForumPost.created_at >= since, ForumPost.parent_id.is_(None)))
    return render_template("forum/index.html", pg=pg, q=q, topic=topic, sort=sort, topics=TOPICS, trending=trending,
                           trend_words=predictor.keywords(titles, 10) if titles else [],
                           my_groups=[m.group for m in GroupMember.query.filter_by(user_id=current_user.id)])


@bp.route("/new", methods=["POST"])
@login_required
def new():
    f = request.form
    if not f.get("title", "").strip() or not f.get("body", "").strip():
        flash("Title and details are required.", "danger"); return redirect(url_for("forum.index"))
    gid = f.get("group_id", type=int)
    p = ForumPost(user_id=current_user.id, title=f["title"].strip()[:200], body=f["body"].strip(), topic=f.get("topic", "General"), group_id=gid)
    db.session.add(p); log_activity(current_user.id, "forum"); award_points(current_user, 3, "Posted in forum")
    db.session.commit()
    return redirect(url_for("forum.group", gid=gid) if gid else url_for("forum.post", pid=p.id))


@bp.route("/<int:pid>", methods=["GET", "POST"])
@login_required
def post(pid):
    p = db.get_or_404(ForumPost, pid)
    if p.parent_id:
        return redirect(url_for("forum.post", pid=p.parent_id))
    if request.method == "POST" and request.form.get("body", "").strip():
        r = ForumPost(user_id=current_user.id, parent_id=pid, body=request.form["body"].strip(), group_id=p.group_id, topic=p.topic)
        db.session.add(r)
        if p.user_id != current_user.id:
            notify(p.user_id, f"{current_user.name} replied to: {p.title[:60]}", url_for("forum.post", pid=pid))
        award_points(current_user, 5, "Answered in forum"); log_activity(current_user.id, "forum")
        db.session.commit(); check_badges(current_user); db.session.commit()
        return redirect(url_for("forum.post", pid=pid) + "#bottom")
    return render_template("forum/post.html", p=p)


@bp.route("/<int:pid>/upvote", methods=["POST"])
@login_required
def upvote(pid):
    p = db.get_or_404(ForumPost, pid)
    if p.user_id != current_user.id:
        p.upvotes += 1; db.session.commit()
    return redirect(request.referrer or url_for("forum.post", pid=p.parent_id or p.id))


@bp.route("/<int:pid>/accept", methods=["POST"])
@login_required
def accept(pid):
    r = db.get_or_404(ForumPost, pid); q = r.parent
    if not q or not (q.user_id == current_user.id or current_user.is_teacher):
        abort(403)
    r.is_answer = not r.is_answer
    if r.is_answer:
        award_points(r.user, 15, "Answer accepted"); notify(r.user_id, "Your forum answer was marked as the solution!", url_for("forum.post", pid=q.id))
    db.session.commit()
    return redirect(url_for("forum.post", pid=q.id))


# ------------------------------------------------------------------ study groups
@bp.route("/groups")
@login_required
def groups():
    mine = {m.group_id for m in GroupMember.query.filter_by(user_id=current_user.id)}
    return render_template("forum/groups.html", groups=StudyGroup.query.all(), mine=mine)


@bp.route("/groups/new", methods=["POST"])
@roles_required("teacher", "admin")
def group_new():
    g = StudyGroup(name=request.form["name"][:120], description=request.form.get("description", "")[:300], created_by=current_user.id)
    db.session.add(g); db.session.flush(); db.session.add(GroupMember(group_id=g.id, user_id=current_user.id)); db.session.commit()
    flash("Study group created.", "success"); return redirect(url_for("forum.group", gid=g.id))


@bp.route("/groups/<int:gid>/join", methods=["POST"])
@login_required
def group_join(gid):
    if not GroupMember.query.filter_by(group_id=gid, user_id=current_user.id).first():
        db.session.add(GroupMember(group_id=gid, user_id=current_user.id)); db.session.commit()
    return redirect(url_for("forum.group", gid=gid))


@bp.route("/groups/<int:gid>/leave", methods=["POST"])
@login_required
def group_leave(gid):
    GroupMember.query.filter_by(group_id=gid, user_id=current_user.id).delete(); db.session.commit()
    return redirect(url_for("forum.groups"))


@bp.route("/groups/<int:gid>")
@login_required
def group(gid):
    g = db.get_or_404(StudyGroup, gid)
    member = GroupMember.query.filter_by(group_id=gid, user_id=current_user.id).first()
    posts = ForumPost.query.filter_by(group_id=gid, parent_id=None).order_by(ForumPost.created_at.desc()).all() if member else []
    return render_template("forum/group.html", g=g, member=member, posts=posts, topics=TOPICS)

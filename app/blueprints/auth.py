"""Module 1: Login & Authentication (multi-role login, signup with class selection, social login, forgot/reset password)."""
import smtplib
from email.message import EmailMessage

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from ..models import db, User, utcnow
from ..services import log_activity

bp = Blueprint("auth", __name__)


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="pw-reset")


def send_mail(to, subject, body):
    c = current_app.config
    if not c["MAIL_SERVER"]:
        current_app.logger.warning("MAIL not configured; email to %s:\n%s", to, body)
        return False
    msg = EmailMessage(); msg["Subject"], msg["From"], msg["To"] = subject, c["MAIL_FROM"], to
    msg.set_content(body)
    with smtplib.SMTP(c["MAIL_SERVER"], c["MAIL_PORT"]) as s:
        s.starttls(); s.login(c["MAIL_USERNAME"], c["MAIL_PASSWORD"]); s.send_message(msg)
    return True


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        ident = request.form.get("identifier", "").strip().lower()
        u = User.query.filter((User.username == ident) | (User.email == ident)).first()
        if u and u.check_password(request.form.get("password", "")):
            login_user(u, remember=bool(request.form.get("remember")))
            u.last_login = utcnow(); log_activity(u.id, "login"); db.session.commit()
            return redirect(request.args.get("next") or url_for("main.dashboard"))
        flash("Invalid username/email or password.", "danger")
    return render_template("auth/login.html", google=bool(current_app.config["GOOGLE_CLIENT_ID"]),
                           facebook=bool(current_app.config["FACEBOOK_CLIENT_ID"]))


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        f = request.form
        name, username, email = f.get("name", "").strip(), f.get("username", "").strip().lower(), f.get("email", "").strip().lower()
        role = f.get("role", "student")
        if role not in ("student", "teacher", "parent"):
            role = "student"
        errs = []
        if not (name and username and email and len(f.get("password", "")) >= 6):
            errs.append("All fields are required and the password needs at least 6 characters.")
        if f.get("password") != f.get("password2"):
            errs.append("Passwords do not match.")
        if User.query.filter_by(username=username).first():
            errs.append("Username already taken.")
        if User.query.filter_by(email=email).first():
            errs.append("Email already registered.")
        child = None
        if role == "parent":
            child = User.query.filter_by(student_code=f.get("student_code", "").strip().upper(), role="student").first()
            if not child:
                errs.append("Enter a valid student code to link your child.")
        if errs:
            for e in errs:
                flash(e, "danger")
            return render_template("auth/register.html", form=f)
        u = User(name=name, username=username, email=email, role=role,
                 class_level=int(f.get("class_level", 10) or 10))
        u.set_password(f["password"])
        if role == "student":
            u.student_code = User.new_code()
        if child:
            u.parent_of_id = child.id; u.class_level = child.class_level
        db.session.add(u); db.session.commit()
        login_user(u); log_activity(u.id, "login"); db.session.commit()
        flash("Welcome to SmartLearn! " + (f"Your student code is {u.student_code} (share it with a parent)." if role == "student" else ""), "success")
        return redirect(url_for("main.dashboard"))
    return render_template("auth/register.html", form={})


@bp.route("/logout")
@login_required
def logout():
    logout_user(); flash("You have been logged out.", "info")
    return redirect(url_for("main.home"))


@bp.route("/forgot", methods=["GET", "POST"])
def forgot():
    link = None
    if request.method == "POST":
        u = User.query.filter_by(email=request.form.get("email", "").strip().lower()).first()
        if u:
            token = _serializer().dumps(u.id)
            link = url_for("auth.reset", token=token, _external=True)
            sent = send_mail(u.email, "SmartLearn password reset", f"Reset your password (valid 1 hour):\n{link}\n")
            if sent:
                link = None
        flash("If that email is registered, a reset link has been sent.", "info")
        if link and current_app.debug:     # dev convenience when SMTP is not configured
            flash(f"Dev mode - SMTP not configured. Reset link: {link}", "warning")
    return render_template("auth/forgot.html")


@bp.route("/reset/<token>", methods=["GET", "POST"])
def reset(token):
    try:
        uid = _serializer().loads(token, max_age=3600)
    except (BadSignature, SignatureExpired):
        flash("This reset link is invalid or expired.", "danger"); return redirect(url_for("auth.forgot"))
    u = db.session.get(User, uid)
    if request.method == "POST":
        if len(request.form.get("password", "")) < 6 or request.form.get("password") != request.form.get("password2"):
            flash("Passwords must match and be at least 6 characters.", "danger")
        else:
            u.set_password(request.form["password"]); db.session.commit()
            flash("Password updated. You can log in now.", "success"); return redirect(url_for("auth.login"))
    return render_template("auth/reset.html")


# ------------------------------------------------------------------ social login (Google / Facebook via Authlib)
_oauth = None


def _get_oauth():
    global _oauth
    if _oauth is None:
        from authlib.integrations.flask_client import OAuth
        _oauth = OAuth(current_app)
        c = current_app.config
        if c["GOOGLE_CLIENT_ID"]:
            _oauth.register("google", client_id=c["GOOGLE_CLIENT_ID"], client_secret=c["GOOGLE_CLIENT_SECRET"],
                            server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
                            client_kwargs={"scope": "openid email profile"})
        if c["FACEBOOK_CLIENT_ID"]:
            _oauth.register("facebook", client_id=c["FACEBOOK_CLIENT_ID"], client_secret=c["FACEBOOK_CLIENT_SECRET"],
                            access_token_url="https://graph.facebook.com/oauth/access_token",
                            authorize_url="https://www.facebook.com/dialog/oauth", api_base_url="https://graph.facebook.com/",
                            client_kwargs={"scope": "email"})
    return _oauth


@bp.route("/oauth/<provider>")
def oauth_start(provider):
    if provider not in ("google", "facebook") or not current_app.config[f"{provider.upper()}_CLIENT_ID"]:
        flash(f"{provider.title()} login is not configured. Set {provider.upper()}_CLIENT_ID / _SECRET (see README).", "warning")
        return redirect(url_for("auth.login"))
    return getattr(_get_oauth(), provider).authorize_redirect(url_for("auth.oauth_callback", provider=provider, _external=True))


@bp.route("/oauth/<provider>/callback")
def oauth_callback(provider):
    try:
        client = getattr(_get_oauth(), provider)
        token = client.authorize_access_token()
        if provider == "google":
            info = token.get("userinfo") or client.userinfo()
            email, name = info["email"], info.get("name", info["email"])
        else:
            info = client.get("me?fields=id,name,email", token=token).json()
            email, name = info.get("email") or f"fb{info['id']}@facebook.local", info["name"]
    except Exception as e:                                     # noqa
        flash(f"Social login failed: {e}", "danger"); return redirect(url_for("auth.login"))
    u = User.query.filter_by(email=email.lower()).first()
    if not u:
        base = email.split("@")[0].lower()[:40]; uname = base; i = 1
        while User.query.filter_by(username=uname).first():
            uname = f"{base}{i}"; i += 1
        u = User(name=name, username=uname, email=email.lower(), role="student", class_level=10, oauth_provider=provider,
                 student_code=User.new_code())
        db.session.add(u); db.session.commit()
    login_user(u); u.last_login = utcnow(); log_activity(u.id, "login"); db.session.commit()
    return redirect(url_for("main.dashboard"))

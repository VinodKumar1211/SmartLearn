import os
from datetime import date, timedelta

import click
from flask import Flask, render_template, request
from flask_login import LoginManager, current_user

from config import Config
from .models import db, User, Notification

login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message_category = "warning"


@login_manager.user_loader
def load_user(uid):
    return db.session.get(User, int(uid))


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if config:
        app.config.update(config)
    os.makedirs(os.path.join(app.config["UPLOAD_FOLDER"], "files"), exist_ok=True)
    os.makedirs(os.path.join(app.config["UPLOAD_FOLDER"], "lessons"), exist_ok=True)
    os.makedirs(os.path.join(app.config["UPLOAD_FOLDER"], "submissions"), exist_ok=True)
    os.makedirs(os.path.join(app.root_path, "..", "instance"), exist_ok=True)
    db.init_app(app)
    login_manager.init_app(app)

    from .blueprints import auth, main, courses, learning, tutor, assess, forum, live, rewards, portal, admin
    for bp in (auth.bp, main.bp, courses.bp, learning.bp, tutor.bp, assess.bp, forum.bp, live.bp, rewards.bp, portal.bp, admin.bp):
        app.register_blueprint(bp)

    @app.context_processor
    def inject():
        unread = 0
        if current_user.is_authenticated:
            unread = Notification.query.filter_by(user_id=current_user.id, read=False).count()
        from .i18n import translate, SPEECH
        lang = current_user.language if current_user.is_authenticated else "en"
        return dict(unread_count=unread, today=date.today(), t=lambda x: translate(lang, x), speech_lang=SPEECH.get(lang, "en-IN"))

    @app.template_filter("dt")
    def fmt_dt(v, f="%d %b %Y, %H:%M"):
        return v.strftime(f) if v else ""

    @app.template_filter("md")
    def md(text):
        import markdown
        from markupsafe import Markup, escape
        return Markup(markdown.markdown(str(escape(text or "")), extensions=["extra", "sane_lists"]))

    @app.template_filter("pct")
    def fmt_pct(v):
        return f"{(v or 0) * 100:.0f}%"

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("error.html", code=403, msg="You don't have permission to view this page."), 403

    @app.errorhandler(404)
    def notfound(e):
        return render_template("error.html", code=404, msg="Page not found."), 404

    @app.errorhandler(413)
    def toolarge(e):
        return render_template("error.html", code=413, msg="File too large (max 25 MB)."), 413

    # ------------------------------------------------------------------ CLI
    @app.cli.command("init-db")
    def init_db():
        """Create tables."""
        db.create_all(); click.echo("Database ready.")

    @app.cli.command("seed")
    @click.option("--reset", is_flag=True, help="Drop all tables first")
    def seed(reset):
        """Create tables and load demo users, courses, question bank, badges, rewards."""
        from .seed import seed_all
        seed_all(reset=reset); click.echo("Seed complete. See README for demo logins.")

    @app.cli.command("gen-data")
    def gen_data():
        """Generate the training datasets."""
        from .ml.generate_datasets import main as g
        import sys; sys.argv = ["gen"]; g()

    @app.cli.command("train")
    @click.option("--quick", is_flag=True)
    def train(quick):
        """Train all ML models."""
        from .ml.train_models import main as t
        import sys; sys.argv = ["train"] + (["--quick"] if quick else []); t()

    with app.app_context():
        db.create_all()
        if os.environ.get("AUTO_SEED", "true").lower() in ("1", "true", "yes"):
            from .models import User
            if User.query.count() == 0:
                from .seed import seed_all
                seed_all(reset=False)
    return app

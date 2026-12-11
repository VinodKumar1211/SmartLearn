"""Module 6: AI Tutor - NLP chatbot, step-by-step maths solver, personalised replies, image questions (OCR optional)."""
import os
import uuid

from flask import Blueprint, current_app, jsonify, render_template, request
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename

from ..models import db, AILog, Submission, Assignment, Enrollment, utcnow
from ..services import log_activity, recommendations, student_features, weakest_subjects
from ..ml import predictor

bp = Blueprint("tutor", __name__)


def personalise(res):
    """Attach live platform data to certain intents (recommendations, progress, deadlines)."""
    it, u = res["intent"], current_user
    if it == "find_courses":
        recs = recommendations(u, 3)
        if recs:
            res["reply"] += "\n\nTop picks for you: " + "; ".join(f"{r['course']['title']} ({r['reason']})" for r in recs)
    elif it == "progress":
        p = predictor.predict_student(student_features(u))
        res["reply"] += f"\n\nRight now: predicted final score {p['predicted_score']:.0f}%, pass probability {p['pass_probability'] * 100:.0f}%, learner profile: {p['cluster']}."
        w = weakest_subjects(u.id, 1)
        if w:
            res["reply"] += f" Weakest subject so far: {w[0][0]} ({w[0][1][0]:.0f}%)."
    elif it == "deadline":
        ids = [e.course_id for e in Enrollment.query.filter_by(user_id=u.id)]
        due = [a for a in Assignment.query.filter(Assignment.course_id.in_(ids), Assignment.due_date >= utcnow()).order_by(Assignment.due_date).limit(3)
               if not Submission.query.filter_by(assignment_id=a.id, user_id=u.id).first()]
        res["reply"] += "\n\nDue soon: " + ("; ".join(f"{a.title} ({a.due_date:%d %b})" for a in due) if due else "nothing pending - nice!")
    elif it == "study_tips" or it == "motivation":
        w = weakest_subjects(u.id, 1)
        if w:
            res["reply"] += f"\n\nTip: start with {w[0][0]} - it has your lowest average."
    return res


@bp.route("/tutor")
@login_required
def page():
    hist = AILog.query.filter_by(user_id=current_user.id).order_by(AILog.created_at.desc()).limit(20).all()[::-1]
    changed = False
    for item in hist:
        fact = predictor.verified_answer(item.interaction_text or "")
        if fact and item.response_text != fact:
            item.response_text = fact
            item.intent = "verified_fact"
            item.confidence = 1.0
            changed = True
    if changed:
        db.session.commit()
    return render_template("tutor.html", hist=hist, ready=predictor.models_ready())


@bp.route("/api/tutor", methods=["POST"])
@login_required
def ask():
    payload = request.get_json(silent=True) or {}
    msg = (payload.get("message") or request.form.get("message") or "")[:4000].strip()
    history = payload.get("history")
    if not isinstance(history, list):
        history = []
    res = personalise(predictor.tutor_reply(msg, current_user.name, history, current_user.class_level))
    db.session.add(AILog(user_id=current_user.id, interaction_text=msg, response_text=res["reply"], intent=res["intent"], confidence=res["confidence"]))
    log_activity(current_user.id, "tutor", seconds=30); db.session.commit()
    return jsonify(res)


@bp.route("/api/tutor/reset", methods=["POST"])
@login_required
def reset_chat():
    AILog.query.filter_by(user_id=current_user.id).delete()
    db.session.commit()
    return jsonify(ok=True)


@bp.route("/api/tutor/image", methods=["POST"])
@login_required
def ask_image():
    f = request.files.get("image")
    if not f or not f.filename:
        return jsonify(reply="Please choose an image.", intent="error", confidence=0), 400
    name = f"{uuid.uuid4().hex[:8]}_{secure_filename(f.filename)}"
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], "files", name); f.save(path)
    try:
        import pytesseract
        from PIL import Image
        text = pytesseract.image_to_string(Image.open(path)).strip()
    except Exception:
        return jsonify(reply="I received your image, but OCR isn't installed on this server (pip install pytesseract + the Tesseract program). "
                             "Please type the question for now.", intent="ocr_unavailable", confidence=1)
    finally:
        pass
    if not text:
        return jsonify(reply="I couldn't read any text in that image. Try a clearer photo.", intent="ocr_empty", confidence=1)
    res = personalise(predictor.tutor_reply(text.replace("\n", " "), current_user.name, [], current_user.class_level))
    res["reply"] = f"I read: \"{text[:150]}\"\n\n" + res["reply"]
    db.session.add(AILog(user_id=current_user.id, interaction_text="[image] " + text[:300], response_text=res["reply"], intent=res["intent"], confidence=res["confidence"]))
    db.session.commit()
    return jsonify(res)

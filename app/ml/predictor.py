"""Runtime inference layer: loads trained models once and exposes simple functions to the Flask app.
Every function degrades gracefully (rule-based fallback) if models/ has not been trained yet."""
import json
import os
import re
import threading
from collections import Counter

import numpy as np

try:
    import joblib
except Exception:  # pragma: no cover
    joblib = None

from .knowledge import INTENTS
from . import mathsolver

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MODEL_DIR = os.path.join(ROOT, "models")
_lock = threading.Lock()
_cache = {}

STOP = set("the a an and or but if then of to in on for with is are was were be been it this that as at by from you your i we they he she "
           "my our their me what which who how why when do does did can could should would will not no yes so than too very just also".split())


def model(name):
    with _lock:
        if name not in _cache:
            path = os.path.join(MODEL_DIR, f"{name}.joblib")
            try:
                _cache[name] = joblib.load(path) if joblib and os.path.exists(path) else None
            except Exception as e:   # e.g. scikit-learn version mismatch -> retrain with python -m app.ml.train_models
                print(f"[SmartLearn] Could not load model '{name}': {e}. Using fallback rules; please retrain.")
                _cache[name] = None
        return _cache[name]


def models_ready():
    return all(os.path.exists(os.path.join(MODEL_DIR, f"{n}.joblib")) for n in
               ("score_model", "pass_model", "dropout_model", "cluster_model", "intent_model", "sentiment_model", "proctor_model"))


def reload_models():
    with _lock:
        _cache.clear()


def metrics():
    p = os.path.join(MODEL_DIR, "metrics.json")
    return json.load(open(p)) if os.path.exists(p) else {}


# ------------------------------------------------------------------ student analytics
def predict_student(f: dict) -> dict:
    """f = dict of STUDENT_FEATURES (+ style prefs). Returns predictions from the trained models."""
    import pandas as pd
    from .train_models import STUDENT_FEATURES, STYLE_FEATURES
    X = pd.DataFrame([{k: f.get(k, np.nan) for k in STUDENT_FEATURES}])
    out = {}
    m = model("score_model")
    if m is not None:
        out["predicted_score"] = float(np.clip(m.predict(X)[0], 0, 100))
        out["pass_probability"] = float(model("pass_model").predict_proba(X)[0][1])
        out["dropout_risk"] = float(model("dropout_model").predict_proba(X)[0][1])
        gm = model("grade_model"); out["predicted_grade"] = str(gm.predict(X)[0])
        cm = model("cluster_model")
        row = np.array([[f.get(c, cm["imputer_median"][c]) if f.get(c) is not None else cm["imputer_median"][c] for c in cm["cols"]]], dtype=float)
        cid = int(cm["kmeans"].predict(cm["scaler"].transform(row))[0]); out["cluster"] = cm["names"][cid]
        sm = model("style_model")
        if sm is not None:
            Xs = pd.DataFrame([{k: f.get(k, np.nan) for k in STYLE_FEATURES + ["avg_session_minutes", "videos_completed", "forum_posts"]}])
            out["learning_style"] = str(sm.predict(Xs)[0])
    else:   # heuristic fallback
        s = 0.35 * f.get("avg_quiz_score", 60) + 0.25 * f.get("assignment_score", 60) + 0.2 * f.get("attendance_pct", 80) + 0.2 * f.get("lessons_completed_pct", 50)
        out.update(predicted_score=s, pass_probability=float(s > 40), dropout_risk=max(0, min(1, (60 - s) / 60 + .1)),
                   predicted_grade="B" if s > 70 else "C" if s > 55 else "D", cluster="Steady Learners", learning_style="visual")
    r = out["dropout_risk"]
    out["risk_level"] = "High" if r > .5 else "Medium" if r > .3 else "Low"
    return out


def next_learning_step(f: dict) -> dict:
    import pandas as pd
    from .train_models import PATH_FEATURES
    m = model("path_model")
    X = pd.DataFrame([{k: f.get(k, 0) for k in PATH_FEATURES}])
    if m is None:
        s = f.get("last_quiz_score", 50)
        lab = "revise_basics" if s < 40 else "practice_same_level" if s < 60 else "advance_next_level" if s < 80 else "challenge_advanced"
        return dict(step=lab, probabilities={lab: 1.0})
    probs = m.predict_proba(X)[0]
    classes = list(m.classes_)
    return dict(step=classes[int(np.argmax(probs))], probabilities={c: round(float(p), 3) for c, p in zip(classes, probs)})


# ------------------------------------------------------------------ recommender
def recommend(user_class, rated: dict, courses: list, enrolled_ids: set, n=6, user_idx=None):
    """courses: list of dicts(id,title,class_level,category,level,tags,description).
    Hybrid score = SVD collaborative (if id known) + RF like-probability + content similarity to liked courses."""
    import pandas as pd
    from sklearn.metrics.pairwise import cosine_similarity
    cand = [c for c in courses if c["id"] not in enrolled_ids]
    if not cand:
        return []
    like = model("like_model"); tf = model("content_tfidf"); svd = model("svd_model")
    # collaborative: fold the user's ratings into SVD space
    collab = {}
    if svd is not None and rated:
        v = np.zeros((1, svd["n_courses"]))
        for cid, r in rated.items():
            if cid <= svd["n_courses"]:
                v[0, cid - 1] = r - svd["global_mean"]
        from scipy.sparse import csr_matrix
        uf = svd["svd"].transform(csr_matrix(v))
        scores = uf @ svd["svd"].components_ + svd["global_mean"]
        collab = {c["id"]: float(scores[0, c["id"] - 1]) for c in cand if c["id"] <= svd["n_courses"]}
    # RF like probability
    rf = {}
    if like is not None:
        rows = []
        for c in cand:
            rows.append({"user_class": user_class, "course_class": c["class_level"], "cat": like["cats"].get(c["category"], 0),
                         "lvl": like["levels"].get(c["level"], 0), "course_avg": like["pop"].get(c["id"], 3.5),
                         "course_pop": like["cnt"].get(c["id"], 50), "user_avg": float(np.mean(list(rated.values()))) if rated else 3.5,
                         "class_gap": abs(user_class - c["class_level"]) if c["class_level"] else 2})
        p = like["model"].predict_proba(pd.DataFrame(rows)[like["cols"]])[:, 1]
        rf = {c["id"]: float(pp) for c, pp in zip(cand, p)}
    # content similarity to liked / enrolled courses
    content = {}
    if tf is not None:
        txt = lambda c: f"{c['title']} {c.get('tags', '')} {c.get('description', '')}"
        liked = [c for c in courses if c["id"] in enrolled_ids and rated.get(c["id"], 4) >= 4]
        if liked:
            prof = tf.transform([" ".join(txt(c) for c in liked)])
            sims = cosine_similarity(prof, tf.transform([txt(c) for c in cand]))[0]
            content = {c["id"]: float(s) for c, s in zip(cand, sims)}
    out = []
    for c in cand:
        sc = .35 * (collab.get(c["id"], 3.5) - 1) / 4 + .45 * rf.get(c["id"], .5) + .20 * content.get(c["id"], 0)
        if c["class_level"] and abs(c["class_level"] - user_class) <= 1:
            sc += .08
        reason = ("matches your class level" if c["class_level"] and abs(c["class_level"] - user_class) <= 1
                  else "popular with similar learners" if collab.get(c["id"], 0) > 3.8 else "builds on your interests" if content.get(c["id"], 0) > .15 else "recommended skill")
        out.append(dict(course=c, score=round(sc, 3), reason=reason))
    return sorted(out, key=lambda d: -d["score"])[:n]


# ------------------------------------------------------------------ NLP
def sentiment(text: str):
    m = model("sentiment_model")
    if m is None or not text or not text.strip():
        return "neutral", 0.0
    probs = m.predict_proba([text])[0]; cls = list(m.classes_)
    lab = cls[int(np.argmax(probs))]
    score = float(probs[cls.index("positive")] - probs[cls.index("negative")])
    return lab, round(score, 3)


def classify_intent(text: str):
    m = model("intent_model")
    if m is None:
        return "help", 0.0
    probs = m.predict_proba([text.lower()])[0]; i = int(np.argmax(probs))
    return str(m.classes_[i]), float(probs[i])


def keywords(text: str, n=8):
    words = [w for w in re.findall(r"[a-zA-Z][a-zA-Z\-]{2,}", text.lower()) if w not in STOP]
    bi = [f"{a} {b}" for a, b in zip(words, words[1:])]
    c = Counter(words); cb = Counter(bi)
    ranked = [w for w, k in cb.most_common(n) if k > 1] + [w for w, _ in c.most_common(n)]
    seen, out = set(), []
    for w in ranked:
        if w not in seen:
            seen.add(w); out.append(w)
    return out[:n]


def verified_answer(text: str):
    """Deterministic answers for commonly misretrieved factual questions."""
    from .textutil import norm_text
    query = norm_text(text)
    if re.search(r"\b(capital of|capital city of|what is the capital)\b.{0,20}\blondon\b", query):
        return "London is the capital city of England and the United Kingdom."

    capitals = {
        "india": "New Delhi",
        "karnataka": "Bengaluru",
        "maharashtra": "Mumbai",
        "tamil nadu": "Chennai",
        "kerala": "Thiruvananthapuram",
        "telangana": "Hyderabad",
        "west bengal": "Kolkata",
        "gujarat": "Gandhinagar",
        "rajasthan": "Jaipur",
        "uttar pradesh": "Lucknow",
        "bihar": "Patna",
        "england": "London",
        "united kingdom": "London",
        "uk": "London",
        "united states": "Washington, D.C.",
        "usa": "Washington, D.C.",
        "france": "Paris",
        "germany": "Berlin",
        "japan": "Tokyo",
        "china": "Beijing",
        "australia": "Canberra",
    }
    asks_for_capital = bool(re.search(r"\bcapital(?:\s+city)?\b", query))
    if asks_for_capital:
        for place, capital in capitals.items():
            if re.search(rf"\b{re.escape(place)}\b", query):
                return f"The capital of {place.title()} is {capital}."
    return None


def kb_answer(text: str, threshold=.18):
    kb = model("kb_index")
    if kb is None:
        return None

    # Exact facts are authoritative and must not depend on approximate TF-IDF scoring.
    from .textutil import norm_text
    query = norm_text(text)
    for row in kb["df"].itertuples():
        if norm_text(str(row.question)) == query:
            return dict(answer=row.answer, question=row.question, subject=row.subject, similarity=1.0)

    from sklearn.metrics.pairwise import cosine_similarity
    sims = cosine_similarity(kb["tfidf"].transform([text]), kb["matrix"])[0]
    i = int(np.argmax(sims))
    if sims[i] < threshold:
        return None
    row = kb["df"].iloc[i]
    return dict(answer=row["answer"], question=row["question"], subject=row["subject"], similarity=float(sims[i]))


def ai_chat_reply(text: str, history=None, user_name="", user_class=10):
    """Optional OpenAI-compatible chat backend for general conversational answers."""
    import os
    import requests

    api_key = os.environ.get("AI_API_KEY", "")
    if not api_key:
        return None
    base = os.environ.get("AI_API_BASE", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("AI_MODEL", "gpt-4o-mini")
    system = (
        f"You are SmartLearn AI Tutor, helping a student named {user_name or 'Learner'} "
        f"at class/education level {user_class}. Explain concepts clearly step by step, "
        "ask one useful clarifying question only when needed, and never invent facts. "
        "When a fact is uncertain, state the uncertainty and recommend a reliable source. "
        "Use plain headings and concise examples for learners."
    )
    messages = [{"role": "system", "content": system}]
    for item in (history or [])[-12:]:
        role = "assistant" if item.get("role") == "assistant" else "user"
        content = str(item.get("content", "")).strip()
        if content:
            messages.append({"role": role, "content": content[:1200]})
    messages.append({"role": "user", "content": text[:4000]})
    try:
        response = requests.post(
            f"{base}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": model, "messages": messages, "temperature": 0.4, "max_tokens": 800},
            timeout=45,
        )
        response.raise_for_status()
        answer = response.json()["choices"][0]["message"]["content"].strip()
        return dict(reply=answer, intent="ai_chat", confidence=1.0)
    except Exception:
        return None


def tutor_reply(text: str, user_name="", history=None, user_class=10):
    """Full chatbot pipeline: cloud chat -> maths -> intent -> knowledge base."""
    text = (text or "").strip()
    if not text:
        return dict(reply="Please type a question.", intent="empty", confidence=1.0)
    if not mathsolver.solve(text) and not text.lower().startswith(("solve", "calculate", "derivative", "integral", "simplify", "factor")):
        ai_reply = ai_chat_reply(text, history, user_name, user_class)
        if ai_reply:
            return ai_reply
    fact = verified_answer(text)
    if fact:
        return dict(reply=fact, intent="verified_fact", confidence=1.0)
    solved = mathsolver.solve(text)
    if solved:
        steps = "\n".join(f"{i}. {s}" for i, s in enumerate(solved["steps"], 1))
        return dict(reply=f"Here's how to solve it:\n{steps}\n\nAnswer: {solved['answer']}", intent="tutor_math", confidence=1.0, steps=solved["steps"])
    intent, conf = classify_intent(text)
    if intent == "academic_question" or conf < .45:
        hit = kb_answer(text, .38)
        if hit:
            return dict(reply=f"{hit['answer']}\n\n(Topic: {hit['subject']})", intent="academic_question", confidence=round(max(conf, hit["similarity"]), 3))
    if intent in INTENTS:
        reply = INTENTS[intent][1][0]
        if intent == "greeting" and user_name:
            reply = reply.replace("Hello!", f"Hello {user_name.split()[0]}!")
        return dict(reply=reply, intent=intent, confidence=round(conf, 3))
    hit = kb_answer(text, .38)
    if hit:
        return dict(reply=hit["answer"], intent="academic_question", confidence=round(hit["similarity"], 3))
    return dict(reply="I'm not sure about that yet. Try rephrasing, ask a concept question (e.g. 'what is photosynthesis'), "
                      "or a maths problem like 'solve 2x + 3 = 11'. You can also post it in the Discussion Forum.", intent="fallback", confidence=round(conf, 3))


# ------------------------------------------------------------------ text similarity (plagiarism + essay scoring)
def similarity_matrix(target: str, corpus: list):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    if not corpus or not target.strip():
        return []
    v = TfidfVectorizer(ngram_range=(1, 3), stop_words="english", sublinear_tf=True)
    try:
        M = v.fit_transform([target] + corpus)
    except ValueError:
        return []
    return cosine_similarity(M[0], M[1:])[0].tolist()


# ------------------------------------------------------------------ proctoring
def assess_integrity(f: dict) -> dict:
    import pandas as pd
    from .train_models import PROCTOR_FEATURES
    m = model("proctor_model")
    X = pd.DataFrame([{k: f.get(k, 0) for k in PROCTOR_FEATURES}])
    if m is None:
        s = min(1, f.get("tab_switches", 0) / 8 + f.get("gaze_away_ratio", 0) * .5 + f.get("phone_detected", 0) * .3)
        return dict(label="cheating" if s > .7 else "suspicious" if s > .35 else "normal", risk=round(s, 3), probabilities={})
    probs = m.predict_proba(X)[0]; names = ["normal", "suspicious", "cheating"]
    cls = [int(c) for c in m.classes_]
    pr = {names[c]: float(p) for c, p in zip(cls, probs)}
    label = max(pr, key=pr.get)
    risk = pr.get("suspicious", 0) * .5 + pr.get("cheating", 0)
    anomaly = False
    iso = model("proctor_anomaly")
    if iso is not None:
        anomaly = bool(iso.predict(X)[0] == -1)
    return dict(label=label, risk=round(float(risk), 3), probabilities={k: round(v, 3) for k, v in pr.items()}, anomaly=anomaly)

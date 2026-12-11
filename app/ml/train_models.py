"""Train, compare and save every SmartLearn ML model.

    python -m app.ml.train_models            # train everything
    python -m app.ml.train_models --quick    # subsample for a fast smoke run

Outputs: models/*.joblib, models/metrics.json and charts in app/static/ml/*.png
"""
import argparse
import json
import os
import time
import warnings

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN, AgglomerativeClustering, KMeans
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA, TruncatedSVD
from sklearn.ensemble import (GradientBoostingClassifier, GradientBoostingRegressor, IsolationForest,
                              RandomForestClassifier, RandomForestRegressor)
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, LogisticRegression, Ridge
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score, mean_absolute_error, r2_score,
                             roc_auc_score, silhouette_score)
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier, MLPRegressor
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC, SVC
from sklearn.tree import DecisionTreeClassifier

from .textutil import norm_text

warnings.filterwarnings("ignore")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DATA, MODELS = os.path.join(ROOT, "datasets"), os.path.join(ROOT, "models")
CHARTS = os.path.join(ROOT, "app", "static", "ml")
os.makedirs(MODELS, exist_ok=True); os.makedirs(CHARTS, exist_ok=True)

STUDENT_FEATURES = ["class_level", "age", "attendance_pct", "avg_quiz_score", "assignment_score", "weekly_study_hours",
                    "logins_per_week", "videos_completed", "forum_posts", "lessons_completed_pct", "prior_gpa",
                    "study_consistency", "late_submissions", "quiz_attempts", "internet_quality", "parent_involvement",
                    "avg_session_minutes"]
STYLE_FEATURES = ["video_pref", "audio_pref", "text_pref", "practice_pref"]
PATH_FEATURES = ["class_level", "math_mastery", "science_mastery", "english_mastery", "cs_mastery", "social_mastery",
                 "last_quiz_score", "accuracy_last5", "avg_time_per_question", "hints_used", "streak_days",
                 "topics_completed", "current_difficulty"]
PROCTOR_FEATURES = ["avg_face_count", "no_face_ratio", "multiple_faces_ratio", "gaze_away_ratio", "head_turn_count",
                    "tab_switches", "window_blur_seconds", "copy_paste_events", "phone_detected", "audio_noise_level",
                    "answer_change_rate", "time_variance", "avg_time_per_question"]
METRICS = json.load(open(os.path.join(MODELS, "metrics.json"))) if os.path.exists(os.path.join(MODELS, "metrics.json")) else {}


def log(msg):
    print(msg, flush=True)


def save_fig(name):
    plt.tight_layout(); plt.savefig(os.path.join(CHARTS, name), dpi=110); plt.close()


def bar_compare(results, title, fname, metric):
    names = list(results); vals = [results[n][metric] for n in names]
    plt.figure(figsize=(7, 3.6)); bars = plt.barh(names, vals, color="#4e73df")
    for b, v in zip(bars, vals):
        plt.text(v, b.get_y() + b.get_height() / 2, f" {v:.3f}", va="center", fontsize=8)
    plt.title(title); plt.xlabel(metric); plt.xlim(0, max(vals) * 1.15); save_fig(fname)


def num_pipe(model, scale=True):
    steps = [("imp", SimpleImputer(strategy="median"))]
    if scale:
        steps.append(("sc", StandardScaler()))
    steps.append(("m", model))
    return Pipeline(steps)


def compare_classifiers(models, X, y, task, fname, sample_for_slow=None, binary=True):
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=.2, random_state=7, stratify=y)
    res, fitted = {}, {}
    for name, (model, slow) in models.items():
        t = time.time()
        Xa, ya = (Xtr.iloc[:sample_for_slow], ytr.iloc[:sample_for_slow]) if (slow and sample_for_slow) else (Xtr, ytr)
        model.fit(Xa, ya)
        p = model.predict(Xte)
        r = dict(accuracy=accuracy_score(yte, p), f1=f1_score(yte, p, average="binary" if binary else "weighted"),
                 seconds=round(time.time() - t, 1))
        if binary and hasattr(model, "predict_proba"):
            r["roc_auc"] = roc_auc_score(yte, model.predict_proba(Xte)[:, 1])
        res[name] = {k: round(float(v), 4) for k, v in r.items()}; fitted[name] = model
        log(f"  [{task}] {name:22s} acc={r['accuracy']:.3f} f1={r['f1']:.3f} ({r['seconds']}s)")
    best = max(res, key=lambda k: res[k].get("roc_auc", res[k]["f1"]))
    METRICS[task] = dict(results=res, best=best, train_rows=len(Xtr), test_rows=len(Xte))
    bar_compare(res, f"{task}: model comparison (F1)", fname, "f1")
    # confusion matrix for best
    cm = confusion_matrix(yte, fitted[best].predict(Xte))
    plt.figure(figsize=(3.8, 3.4)); plt.imshow(cm, cmap="Blues")
    for (i, j), v in np.ndenumerate(cm):
        plt.text(j, i, v, ha="center", va="center", fontsize=8)
    plt.title(f"{best} confusion"); save_fig(fname.replace(".png", "_cm.png"))
    return fitted[best], best


# --------------------------------------------------------------------------- students
def train_students(df):
    log("== Student outcome models")
    X = df[STUDENT_FEATURES]
    # 1) Pass / fail + 2) Dropout detection (classification: DT, RF, GB, LR, KNN, NB, SVM, ANN)
    def clf_set():
        return {
            "Logistic Regression": (num_pipe(LogisticRegression(max_iter=500, class_weight="balanced")), False),
            "Decision Tree": (num_pipe(DecisionTreeClassifier(max_depth=7, min_samples_leaf=30, class_weight="balanced"), False), False),
            "Random Forest": (num_pipe(RandomForestClassifier(200, max_depth=12, min_samples_leaf=5, n_jobs=-1, class_weight="balanced", random_state=1), False), False),
            "Gradient Boosting": (num_pipe(GradientBoostingClassifier(n_estimators=120, max_depth=3, random_state=1), False), False),
            "K-Nearest Neighbours": (num_pipe(KNeighborsClassifier(25)), True),
            "Naive Bayes (Gaussian)": (num_pipe(__import__("sklearn.naive_bayes", fromlist=["GaussianNB"]).GaussianNB()), False),
            "SVM (RBF)": (num_pipe(SVC(C=2, probability=True, class_weight="balanced", random_state=1)), True),
            "ANN (MLP)": (num_pipe(MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=150, early_stopping=True, random_state=1)), False),
        }
    dropout_model, b = compare_classifiers(clf_set(), X, df["dropout"], "dropout_detection", "dropout_models.png", 8000)
    joblib.dump(dropout_model, f"{MODELS}/dropout_model.joblib")
    pass_model, b2 = compare_classifiers(clf_set(), X, df["passed"], "pass_fail_prediction", "pass_models.png", 8000)
    joblib.dump(pass_model, f"{MODELS}/pass_model.joblib")

    # Grade (multi-class)
    grade_models = {
        "Decision Tree": (num_pipe(DecisionTreeClassifier(max_depth=8, min_samples_leaf=30), False), False),
        "Random Forest": (num_pipe(RandomForestClassifier(200, max_depth=14, n_jobs=-1, random_state=1), False), False),
        "ANN (MLP)": (num_pipe(MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=150, early_stopping=True, random_state=1)), False),
        "Logistic Regression": (num_pipe(LogisticRegression(max_iter=600)), False)}
    grade_model, _ = compare_classifiers(grade_models, X, df["grade"], "grade_prediction", "grade_models.png", binary=False)
    joblib.dump(grade_model, f"{MODELS}/grade_model.joblib")

    # 3) Regression: final score
    Xtr, Xte, ytr, yte = train_test_split(X, df["final_score"], test_size=.2, random_state=7)
    regs = {"Linear Regression": num_pipe(LinearRegression()), "Ridge": num_pipe(Ridge(1.0)),
            "Random Forest": num_pipe(RandomForestRegressor(150, max_depth=14, min_samples_leaf=3, n_jobs=-1, random_state=1), False),
            "Gradient Boosting": num_pipe(GradientBoostingRegressor(n_estimators=200, max_depth=3, random_state=1), False),
            "ANN (MLP)": num_pipe(MLPRegressor(hidden_layer_sizes=(64, 32), max_iter=200, early_stopping=True, random_state=1))}
    res, fit = {}, {}
    for n, m in regs.items():
        m.fit(Xtr, ytr); p = m.predict(Xte)
        res[n] = dict(r2=round(r2_score(yte, p), 4), mae=round(mean_absolute_error(yte, p), 3)); fit[n] = m
        log(f"  [score_regression] {n:22s} R2={res[n]['r2']:.3f} MAE={res[n]['mae']:.2f}")
    best = max(res, key=lambda k: res[k]["r2"])
    METRICS["score_regression"] = dict(results=res, best=best, train_rows=len(Xtr), test_rows=len(Xte))
    bar_compare(res, "Final-score regression (R2)", "score_models.png", "r2")
    joblib.dump(fit[best], f"{MODELS}/score_model.joblib")
    # feature importance from a RF
    rf = fit["Random Forest"].named_steps["m"]
    imp = pd.Series(rf.feature_importances_, index=STUDENT_FEATURES).sort_values()
    plt.figure(figsize=(6, 4.2)); imp.plot.barh(color="#1cc88a"); plt.title("Random Forest feature importance (final score)"); save_fig("feature_importance.png")
    METRICS["score_regression"]["feature_importance"] = {k: round(float(v), 4) for k, v in imp[::-1].items()}

    # 4) K-Means learner profiling (+ PCA, DBSCAN, Agglomerative comparison)
    log("== Learner clustering")
    cols = ["avg_quiz_score", "assignment_score", "weekly_study_hours", "logins_per_week", "study_consistency",
            "lessons_completed_pct", "avg_session_minutes", "forum_posts"] + STYLE_FEATURES
    Z = SimpleImputer(strategy="median").fit_transform(df[cols]); sc = StandardScaler().fit(Z); Zs = sc.transform(Z)
    sub = np.random.RandomState(1).choice(len(Zs), 6000, replace=False)
    inertia, sil = {}, {}
    for k in range(2, 9):
        km = KMeans(k, n_init=4, random_state=1).fit(Zs); inertia[k] = km.inertia_
        sil[k] = silhouette_score(Zs[sub], km.labels_[sub])
    fig, ax = plt.subplots(1, 2, figsize=(8, 3.2)); ax[0].plot(list(inertia), list(inertia.values()), "o-"); ax[0].set_title("Elbow (inertia)")
    ax[1].plot(list(sil), list(sil.values()), "o-", color="#e74a3b"); ax[1].set_title("Silhouette"); save_fig("kmeans_elbow.png")
    K = 4
    km = KMeans(K, n_init=10, random_state=1).fit(Zs)
    # name clusters by behaviour: rank on engagement + performance
    cent = pd.DataFrame(sc.inverse_transform(km.cluster_centers_), columns=cols)
    score = (cent["avg_quiz_score"] / 100 + cent["study_consistency"] + cent["lessons_completed_pct"] / 100)
    order = score.rank(ascending=False).astype(int)
    names = {1: "High Achievers", 2: "Steady Learners", 3: "Casual Explorers", 4: "At-Risk Learners"}
    cluster_names = {int(i): names[int(order[i])] for i in range(K)}
    pca = PCA(2).fit(Zs); P = pca.transform(Zs[sub])
    plt.figure(figsize=(5.2, 4)); plt.scatter(P[:, 0], P[:, 1], c=km.labels_[sub], s=4, cmap="tab10"); plt.title("Learner clusters (PCA view)"); save_fig("kmeans_clusters.png")
    joblib.dump(dict(scaler=sc, kmeans=km, cols=cols, names=cluster_names, imputer_median=df[cols].median().to_dict(),
                     centroids=cent.round(2).to_dict("records")), f"{MODELS}/cluster_model.joblib")
    agg = AgglomerativeClustering(K).fit(Zs[sub[:3000]]); db = DBSCAN(eps=1.6, min_samples=20).fit(Zs[sub[:3000]])
    METRICS["clustering"] = dict(kmeans_silhouette=round(float(sil[K]), 4), k_chosen=K, cluster_names=cluster_names,
                                 sizes={cluster_names[i]: int((km.labels_ == i).sum()) for i in range(K)},
                                 agglomerative_silhouette=round(float(silhouette_score(Zs[sub[:3000]], agg.labels_)), 4),
                                 dbscan_clusters=int(len(set(db.labels_)) - (1 if -1 in db.labels_ else 0)),
                                 pca_variance=[round(float(v), 3) for v in pca.explained_variance_ratio_])
    log(f"  kmeans silhouette K=4: {sil[K]:.3f}; clusters: {cluster_names}")

    # 5) Learning style classifier (supervised, from preference features)
    Xs = df[STYLE_FEATURES + ["avg_session_minutes", "videos_completed", "forum_posts"]]
    style_model, _ = compare_classifiers({
        "Decision Tree": (num_pipe(DecisionTreeClassifier(max_depth=6), False), False),
        "Random Forest": (num_pipe(RandomForestClassifier(100, max_depth=10, n_jobs=-1, random_state=1), False), False),
        "Naive Bayes (Gaussian)": (num_pipe(__import__("sklearn.naive_bayes", fromlist=["GaussianNB"]).GaussianNB()), False)},
        Xs, df["true_learning_style"], "learning_style", "style_models.png", binary=False)
    joblib.dump(style_model, f"{MODELS}/style_model.joblib")


# --------------------------------------------------------------------------- learning path (ANN)
def train_path(df):
    log("== Adaptive learning path")
    X, y = df[PATH_FEATURES], df["next_step"]
    m, b = compare_classifiers({
        "Decision Tree": (num_pipe(DecisionTreeClassifier(max_depth=8, min_samples_leaf=20), False), False),
        "Random Forest": (num_pipe(RandomForestClassifier(150, max_depth=12, n_jobs=-1, random_state=1), False), False),
        "ANN (MLP 64-32)": (num_pipe(MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=200, early_stopping=True, random_state=1)), False),
        "Logistic Regression": (num_pipe(LogisticRegression(max_iter=600)), False)},
        X, y, "learning_path", "path_models.png", binary=False)
    joblib.dump(m, f"{MODELS}/path_model.joblib")


# --------------------------------------------------------------------------- recommender
def train_recommender(inter, cat):
    log("== Recommender (SVD collaborative filtering + Random Forest 'will like')")
    from scipy.sparse import csr_matrix
    nu, nc = inter.user_id.max(), int(cat.id.max())
    train, test = train_test_split(inter, test_size=.15, random_state=3)
    gm = train.rating.mean()
    def mat(d):
        return csr_matrix((d.rating - gm, (d.user_id - 1, d.course_id - 1)), shape=(nu, nc))
    best = None
    for k in (4, 6, 8, 12):
        svd = TruncatedSVD(k, random_state=1).fit(mat(train))
        Uf = svd.transform(mat(train))
        # vectorised row-wise dot
        pred = np.einsum("ij,ji->i", Uf[test.user_id.values - 1], svd.components_[:, test.course_id.values - 1]) + gm
        rmse = float(np.sqrt(np.mean((np.clip(pred, 1, 5) - test.rating) ** 2)))
        if best is None or rmse < best[0]:
            best = (rmse, k, svd)
        log(f"  [svd] k={k:2d} RMSE={rmse:.3f}")
    rmse, k, svd = best
    base_rmse = float(np.sqrt(np.mean((gm - test.rating) ** 2)))
    full = TruncatedSVD(k, random_state=1).fit(mat(inter)); Uf = full.transform(mat(inter))
    joblib.dump(dict(svd=full, user_factors=Uf, global_mean=gm, n_users=int(nu), n_courses=nc), f"{MODELS}/svd_model.joblib")
    # RF 'like' model on engineered pair features (decision-tree style recommendation logic)
    cats = {c: i for i, c in enumerate(sorted(cat.category.unique()))}; lv = {"Beginner": 0, "Intermediate": 1, "Advanced": 2}
    c_feat = cat.set_index("id")[["class_level"]].assign(cat=cat.set_index("id").category.map(cats), lvl=cat.set_index("id").level.map(lv))
    pop = inter.groupby("course_id").rating.mean(); cnt = inter.groupby("course_id").size()
    uavg = inter.groupby("user_id").rating.mean()
    def feats(d):
        f = pd.DataFrame({"user_class": d.user_class.values, "course_class": c_feat.loc[d.course_id, "class_level"].values,
                          "cat": c_feat.loc[d.course_id, "cat"].values, "lvl": c_feat.loc[d.course_id, "lvl"].values,
                          "course_avg": pop.reindex(d.course_id).values, "course_pop": cnt.reindex(d.course_id).values,
                          "user_avg": uavg.reindex(d.user_id).values})
        f["class_gap"] = (f.user_class - f.course_class).abs(); return f
    Xtr, Xte = feats(train), feats(test); ytr, yte = (train.rating >= 4).astype(int), (test.rating >= 4).astype(int)
    rf = RandomForestClassifier(150, max_depth=10, min_samples_leaf=10, n_jobs=-1, random_state=1).fit(Xtr, ytr)
    dt = DecisionTreeClassifier(max_depth=6, min_samples_leaf=30).fit(Xtr, ytr)
    res = {n: dict(accuracy=round(float(accuracy_score(yte, m.predict(Xte))), 4), roc_auc=round(float(roc_auc_score(yte, m.predict_proba(Xte)[:, 1])), 4))
           for n, m in {"Decision Tree": dt, "Random Forest": rf}.items()}
    log(f"  [like-prediction] {res}")
    joblib.dump(dict(model=rf, cats=cats, levels=lv, pop=pop.to_dict(), cnt=cnt.to_dict(), cols=list(Xtr.columns)), f"{MODELS}/like_model.joblib")
    # content-based vectoriser fitted on catalogue text
    text = (cat.title + " " + cat.tags.fillna("") + " " + cat.description.fillna(""))
    tf = TfidfVectorizer(stop_words="english", ngram_range=(1, 2)).fit(text)
    joblib.dump(tf, f"{MODELS}/content_tfidf.joblib")
    METRICS["recommender"] = dict(svd_k=k, svd_rmse=round(rmse, 4), baseline_rmse=round(base_rmse, 4), like_prediction=res,
                                  interactions=len(inter), users=int(nu), courses=nc)


# --------------------------------------------------------------------------- NLP
def train_nlp(intents, sent, kb):
    log("== NLP: intent classification")
    Xtr, Xte, ytr, yte = train_test_split(intents.text, intents.intent, test_size=.2, random_state=5, stratify=intents.intent)
    cands = {
        "TF-IDF + Linear SVM": make_pipeline(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True), LinearSVC(C=1.0)),
        "TF-IDF + Logistic Regression": make_pipeline(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True), LogisticRegression(max_iter=800, C=8)),
        "TF-IDF + Naive Bayes": make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), MultinomialNB(alpha=.1)),
        "Char n-gram TF-IDF + Logistic": make_pipeline(TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True), LogisticRegression(max_iter=800, C=8))}
    res = {}
    for n, p in cands.items():
        p.fit(Xtr, ytr); pr = p.predict(Xte)
        res[n] = dict(accuracy=round(float(accuracy_score(yte, pr)), 4), f1=round(float(f1_score(yte, pr, average="weighted")), 4))
        log(f"  [intent] {n:32s} acc={res[n]['accuracy']:.3f}")
    # final model: char n-grams (robust to typos) calibrated for probabilities
    final = make_pipeline(TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True), LogisticRegression(max_iter=1000, C=8))
    final.fit(intents.text, intents.intent)
    joblib.dump(final, f"{MODELS}/intent_model.joblib")
    METRICS["intent_classification"] = dict(results=res, best="Char n-gram TF-IDF + Logistic (deployed)", n_intents=int(intents.intent.nunique()), rows=len(intents))
    bar_compare(res, "Intent classification (accuracy)", "intent_models.png", "accuracy")
    # retrieval over knowledge base
    tf = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", sublinear_tf=True, preprocessor=norm_text).fit(kb.question + " " + kb.answer)
    joblib.dump(dict(tfidf=tf, matrix=tf.transform(kb.question + " " + kb.answer), df=kb), f"{MODELS}/kb_index.joblib")

    log("== NLP: sentiment analysis")
    Xtr, Xte, ytr, yte = train_test_split(sent.text, sent.label, test_size=.2, random_state=5, stratify=sent.label)
    cands = {"TF-IDF + Naive Bayes": make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), MultinomialNB(alpha=.3)),
             "TF-IDF + Logistic Regression": make_pipeline(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True), LogisticRegression(max_iter=800, C=4)),
             "TF-IDF + Linear SVM": make_pipeline(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True), LinearSVC()),
             "TF-IDF + Random Forest": make_pipeline(TfidfVectorizer(max_features=3000), RandomForestClassifier(120, n_jobs=-1, random_state=1))}
    res = {}
    for n, p in cands.items():
        p.fit(Xtr, ytr); pr = p.predict(Xte)
        res[n] = dict(accuracy=round(float(accuracy_score(yte, pr)), 4), f1=round(float(f1_score(yte, pr, average="weighted")), 4))
        log(f"  [sentiment] {n:32s} acc={res[n]['accuracy']:.3f}")
    final = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True), LogisticRegression(max_iter=800, C=4)).fit(sent.text, sent.label)
    joblib.dump(final, f"{MODELS}/sentiment_model.joblib")
    METRICS["sentiment"] = dict(results=res, best="TF-IDF + Logistic Regression (deployed)", rows=len(sent))
    bar_compare(res, "Sentiment analysis (accuracy)", "sentiment_models.png", "accuracy")


# --------------------------------------------------------------------------- proctoring
def train_proctor(df):
    log("== Proctoring / cheating detection")
    X, y = df[PROCTOR_FEATURES], df["label"]
    m, b = compare_classifiers({
        "Decision Tree": (num_pipe(DecisionTreeClassifier(max_depth=7, min_samples_leaf=20), False), False),
        "Random Forest": (num_pipe(RandomForestClassifier(200, max_depth=12, n_jobs=-1, random_state=1), False), False),
        "Gradient Boosting": (num_pipe(GradientBoostingClassifier(n_estimators=100, random_state=1), False), False),
        "SVM (RBF)": (num_pipe(SVC(C=2, probability=True, random_state=1)), True),
        "ANN (MLP)": (num_pipe(MLPClassifier(hidden_layer_sizes=(48, 24), max_iter=150, early_stopping=True, random_state=1)), False)},
        X, y, "proctoring", "proctor_models.png", 8000, binary=False)
    joblib.dump(m, f"{MODELS}/proctor_model.joblib")
    iso = make_pipeline(StandardScaler(), IsolationForest(n_estimators=150, contamination=.12, random_state=1)).fit(X[y == 0])
    flagged = (iso.predict(X) == -1)
    METRICS["proctoring_anomaly"] = dict(method="IsolationForest (trained on normal sessions only)",
                                         flagged_normal=round(float(flagged[y == 0].mean()), 4),
                                         flagged_suspicious=round(float(flagged[y == 1].mean()), 4),
                                         flagged_cheating=round(float(flagged[y == 2].mean()), 4))
    joblib.dump(iso, f"{MODELS}/proctor_anomaly.joblib")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--quick", action="store_true")
    ap.add_argument("--only", default="all", help="comma list: students,path,recommender,nlp,proctor"); a = ap.parse_args()
    only = set(a.only.split(",")) if a.only != "all" else {"students", "path", "recommender", "nlp", "proctor"}
    t0 = time.time()
    rd = lambda n: pd.read_csv(os.path.join(DATA, n))
    st, lp, it, cat, ch, kb, se, pr = (rd("students_performance.csv"), rd("learning_path.csv"), rd("course_interactions.csv"),
                                       rd("courses_catalog.csv"), rd("chatbot_intents.csv"), rd("knowledge_base.csv"),
                                       rd("feedback_sentiment.csv"), rd("proctoring_logs.csv"))
    if a.quick:
        st, lp, se, pr, ch = st.sample(8000, random_state=1), lp.sample(6000, random_state=1), se.sample(5000, random_state=1), pr.sample(6000, random_state=1), ch.sample(5000, random_state=1)
    if "students" in only: train_students(st)
    if "path" in only: train_path(lp)
    if "recommender" in only: train_recommender(it, cat)
    if "nlp" in only: train_nlp(ch, se, kb)
    if "proctor" in only: train_proctor(pr)
    METRICS["meta"] = dict(trained_at=time.strftime("%Y-%m-%d %H:%M:%S"), seconds=round(time.time() - t0, 1), quick=a.quick,
                           dataset_rows=dict(students=len(st), learning_path=len(lp), interactions=len(it), intents=len(ch), sentiment=len(se), proctoring=len(pr)))
    json.dump(METRICS, open(os.path.join(MODELS, "metrics.json"), "w"), indent=2)
    log(f"Done in {time.time() - t0:.0f}s. Models in {MODELS}")


if __name__ == "__main__":
    main()

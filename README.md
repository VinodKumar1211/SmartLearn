# SmartLearn – AI Powered E-Learning Platform (Python + Flask)

**User manual:** [SmartLearn-User-Manual.pdf](docs/SmartLearn-User-Manual.pdf)  
**Online instructions:** [USER_MANUAL.md](USER_MANUAL.md)

A complete, runnable implementation of the **SmartLearn** project report: all **17 modules**, four roles
(student, teacher, parent, admin) and **ML/NLP models trained on large datasets** that are included
(≈ 350,000 rows) and can be regenerated at any size.

---------------------------------------------------------------------------------------------------

## 1. Quick start (5 minutes)

Requires **Python 3.10+** (tested on 3.12).

```bash
# 1. unzip and enter the project
cd smartlearn_flask

# 2. create a virtual environment
python -m venv venv
source venv/bin/activate            # Windows:  venv\Scripts\activate

# 3. install dependencies
pip install -r requirements.txt

# 4. create the database + demo data (users, 60 courses, ~9,000 question bank, badges, rewards…)
flask --app run.py seed             # Windows PowerShell: same command

# 5. start the app
python run.py                       # open http://127.0.0.1:5000
```

The trained models are already in `models/`, so the AI features work immediately.
If you see a “could not load model” message (different scikit-learn version), run step 6 below once.

### Demo logins

| Role    | Username   | Password     |
|---------|------------|--------------|
| Admin   | `admin`    | `admin123`   |
| Teacher | `teacher`  | `teacher123` |
| Student | `student`  | `student123` (also `student2` … `student6`) |
| Parent  | `parent`   | `parent123`  (linked to `student`) |

Rebuild the database any time with `flask --app run.py seed --reset`.

### 6. (Optional) regenerate datasets and retrain every model

```bash
python -m app.ml.generate_datasets            # writes datasets/*.csv   (~3 s)
python -m app.ml.generate_datasets --students 150000 --interactions 400000   # even bigger
python -m app.ml.train_models                 # trains all models        (~4-5 min)
python -m app.ml.train_models --quick         # fast smoke run           (~40 s)
python -m app.ml.train_models --only nlp,proctor        # retrain selected stages
```
Admins can also press **Retrain** in *Admin → ML Insights*.

### 7. Run the automated check

```bash
python tests/smoke_test.py       # seeds a temp DB and exercises ~110 requests across all roles/modules
```

---------------------------------------------------------------------------------------------------

## 2. The 17 modules (from Chapter 4 of the report)

| # | Module | Where | What is implemented |
|---|--------|-------|---------------------|
| 1 | Login & Authentication | `/login` `/register` `/forgot` | Student / Teacher / Parent / Admin roles, signup with class selection (1-12 & Higher Ed), forgot & reset password (signed 1-hour link), Google & Facebook login (needs keys – see §6) |
| 2 | Dashboard | `/dashboard` | Personal welcome, quick stats, Chart.js study-time and quiz-trend charts, deadlines, achievements, AI recommendations, ML predictions |
| 3 | My Classes | `/classes` | Pick class 1-12 / Higher Ed → subject-wise progress, chapter-wise completion |
| 4 | Learning Path | `/learning-path` | ANN/ML “next step”, personalised lesson sequence, hybrid course recommender, curriculum planner + AI-generated 7-day plan |
| 5 | Study Materials | `/materials` | Lessons, videos, uploaded PDFs, NCERT links, **offline download** (lesson → PDF) |
| 6 | AI Tutor | `/tutor` | NLP intent chatbot, knowledge-base Q&A, **step-by-step maths solver** (SymPy), voice input/output, image questions (OCR optional) |
| 7 | Assignments | `/assignments` | Create/submit/grade, **plagiarism check** (TF-IDF cosine), AI-suggested marks, feedback, notifications |
| 8 | Tests & Quizzes | `/quizzes` | Practice quizzes, **proctored tests** (webcam face detection, phone detection, tab/copy-paste/mic monitoring → ML integrity score), **adaptive quizzes**, analytics |
| 9 | Progress Tracking | `/progress` | Time spent, subject mastery, retention rate, weakness analysis, ML improvement suggestions |
| 10 | Discussion Forum | `/forum` | Q&A, upvotes, accepted answers, study groups (teachers create), popular topics & trending keywords |
| 11 | Live Classes | `/live` | Jitsi video room, **shared whiteboard**, raise hand, live polls, class chat, recorded sessions |
| 12 | Certificates | `/certificates` | Issued on completion (all lessons + ≥ 50 % quizzes), **PDF with QR code**, public verification `/verify/<code>` |
| 13 | Gamification | `/rewards` | Points, levels, badges, class/school leaderboard, rewards shop (redeem points) |
| 14 | Parent Portal | `/parent` | Child’s progress, attendance, quiz/assignment results, ML risk indicator, messaging with teachers |
| 15 | Resources | `/resources` | Digital library, external links, teacher-only lesson plans & teaching aids |
| 16 | File Manager | `/files` | Upload/organise by folder, storage-usage tracker + quota, Google Drive / Dropbox / OneDrive links |
| 17 | Settings | `/settings` | Profile, notification preferences, dark mode, dyslexia-friendly font, text size, language (English/Hindi/Kannada menus + voice) |

Teacher tools: course/lesson/quiz CMS (`/teach`), analytics with dropout-risk ranking (`/teach/analytics`), announcements.
Admin tools: platform dashboard, user management, AI logs, audit log, **ML Insights** (`/admin/ml`).

---------------------------------------------------------------------------------------------------

## 3. Datasets (in `datasets/`)

All are generated by `app/ml/generate_datasets.py` (seeded, reproducible, scalable with CLI flags).

| File | Rows | Used for |
|------|-----:|----------|
| `students_performance.csv` | 60,000 | pass/fail, grade, final-score, dropout, clustering, learning style (27 columns incl. attendance, quiz/assignment scores, study hours, logins, consistency, late submissions, content preferences…) |
| `learning_path.csv` | 40,000 | adaptive “next learning step” (mastery per subject, accuracy, hints, streak…) |
| `course_interactions.csv` | 156,274 | recommender (8,000 users × 60 courses: rating, time, completion) |
| `courses_catalog.csv` | 60 | content-based recommender (class, level, tags, description) |
| `chatbot_intents.csv` | 15,540 | NLP intent classification (27 intents + maths + academic questions, with typos) |
| `knowledge_base.csv` | 83 | AI-tutor Q&A retrieval (maths, physics, chemistry, biology, CS, English, social science, EVS) |
| `feedback_sentiment.csv` | 30,000 | sentiment analysis of learner feedback |
| `proctoring_logs.csv` | 40,000 | cheating detection (13 behavioural features, 3 classes) |
| `question_bank.csv` | 9,052 | auto-generated, verified maths MCQs for classes 1-13 + 52 curated MCQs in science, English, CS, social science, ML… |

> **Important:** these datasets are *synthetic* (generated from statistical models with noise and 1 % missing values) because the
> report does not include real student data. The scores below therefore show that the pipelines work, **not** real-world accuracy.
> To use real data, keep the same column names, replace the CSV files, and run `python -m app.ml.train_models`.

## 4. Machine-learning techniques and results

Every task compares several algorithms, keeps the best, saves it to `models/*.joblib`, and writes `models/metrics.json`
plus charts (`app/static/ml/*.png`) shown in *Admin → ML Insights*.

| Task | Techniques compared | Best (hold-out 20 %) |
|------|--------------------|----------------------|
| Pass/Fail prediction | Logistic Regression, Decision Tree, **Random Forest**, Gradient Boosting, KNN, Naive Bayes, SVM (RBF), **ANN (MLP)** | Gradient Boosting, F1 ≈ 0.98 |
| Dropout detection | same 8 models | ROC-AUC based selection, F1 ≈ 0.55-0.60 (intentionally noisy signal) |
| Grade prediction (5 classes) | Decision Tree, Random Forest, ANN, Logistic | ≈ 79 % accuracy |
| Final-score regression | Linear, Ridge, Random Forest, Gradient Boosting, ANN | R² ≈ 0.92, MAE ≈ 3.2 marks |
| Learner profiling | **K-Means** (elbow + silhouette, k = 4), PCA view, Agglomerative, DBSCAN | 4 named groups: High Achievers, Steady, Casual, At-Risk |
| Learning-style detection | Decision Tree, Random Forest, Naive Bayes | ≈ 91 % |
| Adaptive learning path | Decision Tree, Random Forest, **ANN (MLP)**, Logistic | ≈ 86 % |
| Course recommender | **SVD collaborative filtering** + Random Forest “will like” + TF-IDF content similarity (hybrid) | RMSE 1.15 vs 1.36 baseline |
| Chatbot intent | TF-IDF + Linear SVM / Logistic / Naive Bayes, char-n-gram Logistic (deployed; handles typos) | ≈ 99 % |
| Sentiment analysis | Naive Bayes, Logistic, Linear SVM, Random Forest | ≈ 97 % |
| Cheating detection | Decision Tree, Random Forest, Gradient Boosting, SVM, ANN + **Isolation Forest** anomaly detector | ≈ 98-99 % |
| Plagiarism & essay scoring | TF-IDF (1-3-grams) cosine similarity | rule-based on ML features |
| Keyword extraction | frequency / bigram TF ranking | – |

The report mentions TensorFlow/PyTorch; this build uses scikit-learn’s `MLPClassifier/MLPRegressor` for the neural networks so the
project installs everywhere with one `pip install`. The saved-model interface (`app/ml/predictor.py`) can be swapped to Keras/PyTorch later.

### How the models are used live
`app/services.py` converts each learner’s *real activity* (attendance, quiz scores, study time, logins, late submissions…) into the
same features the models were trained on (with shrinkage toward priors for new users), so predictions update as students use the platform.

---------------------------------------------------------------------------------------------------

## 5. Project structure

```
smartlearn_flask/
├── run.py                  # start the dev server
├── config.py               # settings (env-var driven)
├── requirements.txt  .env.example  README.md
├── datasets/               # 9 CSV training datasets
├── models/                 # trained *.joblib + metrics.json
├── tests/smoke_test.py     # end-to-end test of every module
└── app/
    ├── __init__.py         # Flask app factory + CLI (seed, train, gen-data)
    ├── models.py           # SQLAlchemy schema (35 tables)
    ├── services.py         # gamification, activity logging, ML feature extraction
    ├── seed.py             # demo data loader
    ├── i18n.py             # menu translations
    ├── blueprints/         # auth, main, courses, learning, tutor, assess, forum, live, rewards, portal, admin
    ├── ml/                 # knowledge.py, generate_datasets.py, train_models.py, predictor.py, mathsolver.py
    ├── templates/          # Jinja2 + Bootstrap 5 pages
    └── static/             # css, js (proctor.js, app.js), ml charts
```

---------------------------------------------------------------------------------------------------

## 6. Optional configuration (environment variables – see `.env.example`)

| Feature | Variables | Notes |
|---------|-----------|-------|
| Google / Facebook login | `GOOGLE_CLIENT_ID/SECRET`, `FACEBOOK_CLIENT_ID/SECRET` | Create OAuth apps; redirect URI = `http://127.0.0.1:5000/oauth/google/callback` (or `/facebook/`). Without keys the buttons explain what to set. |
| Password-reset e-mail | `MAIL_SERVER`, `MAIL_USERNAME`, `MAIL_PASSWORD`… | Without SMTP, the reset link is printed in the server log (and flashed in debug mode). |
| Image questions (OCR) | `pip install pytesseract` + install the Tesseract program | Otherwise the tutor asks you to type the question. |
| PostgreSQL | `DATABASE_URL=postgresql://…` + `pip install psycopg2-binary` | Default is SQLite in `instance/`. |
| Production | `pip install gunicorn` → `gunicorn -w 3 "app:create_app()"` | Set a real `SECRET_KEY`, serve over HTTPS. |

## 7. Notes & honest limitations

* **Stack change:** the report lists Node/React/Firebase/MongoDB/Django; as requested, this build is **Python + Flask + SQLite/SQLAlchemy** with Bootstrap and Chart.js.
* **Proctoring** runs in the browser (TensorFlow.js BlazeFace + COCO-SSD from a CDN) – it needs **internet** for those scripts and camera permission; it works on `localhost` or HTTPS. Only counters leave the browser; no video is stored. Treat results as an *aid* for teachers, not proof of cheating.
* **Live classes** use free Jitsi Meet for video (internet required); the whiteboard, chat, hand-raise and polls sync through the Flask server by 1.5-second polling (no WebSocket server needed).
* **Cloud storage:** Google Drive/Dropbox/OneDrive are integrated by **share links** – full OAuth sync would need provider API keys.
* **Content:** lessons are concise generated outlines (chapter titles + key ideas) with links to NCERT/video search – replace or extend them through the teacher CMS. Question bank: maths questions are computer-generated and verified; other subjects have a small curated set.
* **Datasets are synthetic**, so metrics are optimistic (see §3). The chatbot’s 99 % reflects templated utterances; real students will phrase things more variously – add real chat logs (Admin → AI Logs) to retrain.
* Multi-language support covers menus and voice; lesson content is English.
* The `Forgot password`, social login and email paths cannot be exercised without your own keys/SMTP.

Enjoy building on SmartLearn! 🎓

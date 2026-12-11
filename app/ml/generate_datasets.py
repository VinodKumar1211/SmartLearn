"""Generate the large synthetic datasets used to train SmartLearn's ML models.

    python -m app.ml.generate_datasets            # default (large) sizes
    python -m app.ml.generate_datasets --students 100000 --interactions 300000

Datasets written to ./datasets :
  students_performance.csv  - learner profile + engagement + outcomes   (regression, classification, clustering)
  learning_path.csv         - mastery vectors -> next learning step      (ANN / decision tree)
  course_interactions.csv   - user-course ratings                        (collaborative filtering, RF recommender)
  courses_catalog.csv       - course metadata                            (content-based recommender)
  chatbot_intents.csv       - labelled utterances                        (NLP intent classifier)
  knowledge_base.csv        - academic question/answer pairs             (retrieval tutor)
  feedback_sentiment.csv    - learner feedback text + label              (sentiment analysis)
  proctoring_logs.csv       - exam-session behaviour features            (cheating detection)
  question_bank.csv         - auto-generated + curated MCQs              (quizzes, adaptive testing)
"""
import argparse
import os
import random
import numpy as np
import pandas as pd

from .knowledge import INTENTS, KB, MCQ, build_catalog

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "datasets")
sig = lambda z: 1 / (1 + np.exp(-z))


# ------------------------------------------------------------------ students
def students(n, rng):
    a = rng.normal(0, 1, n)          # latent ability
    m = rng.normal(0, 1, n)          # latent motivation
    cls = rng.integers(1, 14, n)
    style = rng.choice(4, n, p=[.34, .22, .18, .26])  # visual, auditory, reading, kinesthetic
    alpha = np.full((n, 4), 1.5)
    alpha[np.arange(n), style] = 6.0
    pref = np.array([rng.dirichlet(x) for x in alpha])
    clip = np.clip
    attendance = clip(80 + 8 * m + 3 * a + rng.normal(0, 7, n), 30, 100)
    quiz = clip(60 + 12 * a + 5 * m + rng.normal(0, 8, n), 5, 100)
    assign = clip(62 + 10 * a + 7 * m + rng.normal(0, 9, n), 0, 100)
    hours = clip(8 + 3 * m + 1.2 * a + rng.normal(0, 3, n), 0.5, 40)
    login = clip(rng.poisson(np.exp(1.45 + 0.25 * m)), 0, 21)
    videos = clip(rng.poisson(np.exp(2.6 + 0.3 * m + 0.4 * (pref[:, 0] - .25))), 0, 80)
    forum = rng.poisson(np.exp(0.6 + 0.35 * m + 0.2 * a))
    lessons_pct = clip(55 + 14 * m + 6 * a + rng.normal(0, 10, n), 2, 100)
    gpa = clip(6.2 + 1.2 * a + 0.4 * m + rng.normal(0, .6, n), 2, 10)
    consistency = clip(0.55 + 0.18 * m + rng.normal(0, .12, n), 0, 1)
    late = rng.poisson(np.exp(0.6 - 0.45 * m - 0.1 * a))
    attempts = 1 + rng.poisson(np.exp(1.0 + 0.2 * m))
    internet = clip(np.round(3.4 + 0.6 * rng.normal(0, 1, n) + 0.2 * a), 1, 5)
    parent = clip(np.round(3 + 0.9 * rng.normal(0, 1, n) + 0.3 * m), 1, 5)
    session = clip(28 + 7 * m + rng.normal(0, 9, n), 5, 120)
    age = np.where(cls == 13, rng.integers(18, 24, n), cls + 5 + rng.integers(0, 2, n))
    final = (5 + .30 * quiz + .22 * assign + .12 * attendance + 1.0 * gpa + .6 * hours + 8 * consistency
             - 1.2 * late + .02 * (quiz - 60) * (consistency * 10) + rng.normal(0, 4, n))
    final = clip(final, 0, 100)
    z = (-2.35 - .045 * (attendance - 75) - .30 * (login - 4) - .035 * (lessons_pct - 55)
         + .25 * late - 1.8 * (consistency - .55) - .25 * (parent - 3) - .2 * (internet - 3)
         + rng.normal(0, .6, n))
    dropout = (rng.random(n) < sig(z)).astype(int)
    grade = np.select([final >= 85, final >= 70, final >= 55, final >= 40], ["A", "B", "C", "D"], "F")
    df = pd.DataFrame(dict(
        student_id=np.arange(1, n + 1), class_level=cls, age=age,
        attendance_pct=attendance.round(1), avg_quiz_score=quiz.round(1), assignment_score=assign.round(1),
        weekly_study_hours=hours.round(1), logins_per_week=login, videos_completed=videos, forum_posts=forum,
        lessons_completed_pct=lessons_pct.round(1), prior_gpa=gpa.round(2), study_consistency=consistency.round(3),
        late_submissions=late, quiz_attempts=attempts, internet_quality=internet.astype(int),
        parent_involvement=parent.astype(int), avg_session_minutes=session.round(1),
        video_pref=pref[:, 0].round(3), audio_pref=pref[:, 1].round(3), text_pref=pref[:, 2].round(3),
        practice_pref=pref[:, 3].round(3),
        final_score=final.round(1), passed=(final >= 40).astype(int), grade=grade, dropout=dropout,
        true_learning_style=np.array(["visual", "auditory", "reading", "kinesthetic"])[style]))
    for col in ("attendance_pct", "prior_gpa", "avg_session_minutes", "assignment_score"):   # 1% missing values
        df.loc[rng.random(n) < .01, col] = np.nan
    return df


# ------------------------------------------------------------------ learning path
def learning_path(n, rng):
    cls = rng.integers(1, 14, n)
    base = rng.normal(60, 18, n)
    subj = {k: np.clip(base + rng.normal(0, 12, n), 0, 100).round(1) for k in
            ("math", "science", "english", "cs", "social")}
    last = np.clip(base + rng.normal(0, 14, n), 0, 100).round(1)
    acc5 = np.clip(base / 100 + rng.normal(0, .15, n), 0, 1).round(2)
    tpq = np.clip(70 - base * .5 + rng.normal(0, 15, n), 8, 200).round(1)
    hints = np.clip(rng.poisson(np.clip(6 - base / 20, .2, 8)), 0, 20)
    streak = rng.integers(0, 40, n)
    topics = rng.integers(0, 60, n)
    curr = rng.integers(1, 4, n)
    mean_m = np.mean(list(subj.values()), axis=0)
    s = .45 * last + .30 * acc5 * 100 + .25 * mean_m - 1.2 * hints - .1 * (tpq - 40) + .15 * streak - 4 * (curr - 2)
    s += rng.normal(0, 4, n)
    step = np.select([s < 38, s < 58, s < 76], [0, 1, 2], 3)
    names = np.array(["revise_basics", "practice_same_level", "advance_next_level", "challenge_advanced"])
    return pd.DataFrame(dict(class_level=cls, **{f"{k}_mastery": v for k, v in subj.items()},
                             last_quiz_score=last, accuracy_last5=acc5, avg_time_per_question=tpq,
                             hints_used=hints, streak_days=streak, topics_completed=topics,
                             current_difficulty=curr, next_step=names[step]))


# ------------------------------------------------------------------ recommender
def interactions(n_rows, rng, catalog, n_users=8000, k=6):
    nc = len(catalog)
    U = rng.normal(0, .55, (n_users, k)); V = rng.normal(0, .55, (nc, k))
    ucls = rng.integers(1, 14, n_users)
    ccls = np.array([c["class_level"] for c in catalog])
    popularity = rng.normal(0, .35, nc)
    is_skill = ccls == 0
    per_user = max(5, n_rows // n_users)
    rows = []
    for u in range(n_users):
        affinity = np.where(is_skill, .25, np.exp(-np.abs(ccls - ucls[u]) * 1.1)) + .08
        p = affinity / affinity.sum()
        cnt = min(nc, max(4, int(rng.normal(per_user, 4))))
        chosen = rng.choice(nc, cnt, replace=False, p=p)
        for c in chosen:
            r = 3.1 + U[u] @ V[c] * 2.2 + popularity[c] + (.9 if (not is_skill[c] and abs(ccls[c] - ucls[u]) <= 1) else 0) \
                + rng.normal(0, .55)
            r = int(np.clip(round(r), 1, 5))
            rows.append((u + 1, c + 1, r, int(max(5, rng.normal(30 + 25 * (r - 3), 20))), int(r >= 3 and rng.random() < .35 + .12 * r), int(ucls[u])))
    return pd.DataFrame(rows, columns=["user_id", "course_id", "rating", "time_spent_min", "completed", "user_class"])


# ------------------------------------------------------------------ chatbot
PRE = ["", "", "", "please ", "hey ", "hi, ", "can you tell me ", "i want to know ", "tell me ", "i need help: ", "smartlearn, ", "quick question: "]
SUF = ["", "", "", " please", "?", " now", " asap", " thanks", " today", " ?!"]


def typo(s, rng):
    if len(s) > 4 and rng.random() < .18:
        i = rng.integers(1, len(s) - 2)
        s = s[:i] + s[i + 1] + s[i] + s[i + 2:] if rng.random() < .5 else s[:i] + s[i + 1:]
    return s


def chatbot(rng, per_intent=450):
    rows = []
    for intent, (seeds, _) in INTENTS.items():
        for _ in range(per_intent):
            s = random.choice(seeds)
            if intent in ("greeting", "goodbye", "thanks") and random.random() < .7:
                t = s + random.choice(["", "!", " there", " team"])
            else:
                t = random.choice(PRE) + s + random.choice(SUF)
            t = typo(t.strip(), rng)
            rows.append((t.lower() if random.random() < .8 else t, intent))
    # math-style utterances
    for _ in range(per_intent * 2):
        a, b, c = random.randint(2, 30), random.randint(1, 40), random.randint(2, 99)
        t = random.choice([f"solve {a}x + {b} = {c}", f"what is {random.choice([5,10,12,15,20,25,40])}% of {c * 10}",
                           f"calculate {a} * {b}", f"find x if {a}x - {b} = {c}", f"{a} + {b} * {c}",
                           f"solve x^2 - {a + b}x + {a * b} = 0", f"simplify {a}/{b} + {c}/{b}",
                           f"what is {a} squared", f"derivative of x^{random.randint(2,5)}", f"square root of {random.choice([16,25,49,64,81,144])}"])
        rows.append((t, "tutor_math"))
    # academic questions (paraphrased KB)
    frames = ["{}", "{}?", "explain {}", "tell me {}", "can you explain {}", "i don't understand {}", "define {}", "short note on {}", "help me understand {}"]
    for _, q, _a in KB:
        core = q.replace("what is ", "").replace("what are ", "").replace("who was ", "")
        for _ in range(30):
            f = random.choice(frames)
            t = f.format(q) if f == "{}" or f == "{}?" else f.format(core if random.random() < .7 else q)
            rows.append((typo(t, rng), "academic_question"))
    df = pd.DataFrame(rows, columns=["text", "intent"]).sample(frac=1, random_state=1).reset_index(drop=True)
    return df


# ------------------------------------------------------------------ sentiment
ASPECT = ["the lessons", "the video lectures", "the quizzes", "the AI tutor", "the teacher", "the platform", "the assignments",
          "the study materials", "the live classes", "the dashboard", "the explanations", "the chatbot", "this course", "the forum"]
POS = ["are excellent", "were really helpful", "are easy to understand", "are great", "were very clear", "are amazing", "made learning fun",
       "are well organised", "helped me improve a lot", "are engaging and interactive", "are fantastic", "are very useful", "exceeded my expectations", "are simple and effective"]
NEG = ["are confusing", "were too difficult", "are boring", "are terrible", "keep crashing", "are too slow", "are not helpful",
       "were poorly explained", "are full of errors", "waste my time", "are frustrating", "need serious improvement", "are outdated", "are disappointing"]
NEU = ["are okay", "are average", "are fine", "are as expected", "are neither good nor bad", "were acceptable", "are decent", "are just normal", "are fine for now"]
LEAD = ["", "", "i think ", "honestly, ", "overall, ", "to be fair, ", "in my opinion, ", "i feel "]
END = ["", "", ".", "!", " :)", " really", " so far", " for me"]
POS_S = ["i love this platform", "great job team", "best way to learn online", "i learned so much", "highly recommend it", "thank you for the great content", "loved it"]
NEG_S = ["i want a refund", "this is a waste of time", "very disappointed", "worst experience", "i hate the interface", "nothing works properly", "would not recommend"]
NEU_S = ["it is fine", "nothing special", "i have used it twice", "it works", "no strong opinion", "will see how it goes"]


def sentiment(n, rng):
    rows = []
    for _ in range(n):
        lab = random.choices(["positive", "negative", "neutral"], [.42, .33, .25])[0]
        pool, sent, sents = {"positive": (POS, NEG, POS_S), "negative": (NEG, POS, NEG_S), "neutral": (NEU, NEU, NEU_S)}[lab]
        if random.random() < .25:
            t = random.choice(sents)
        else:
            asp, vp = random.choice(ASPECT), random.choice(pool)
            if not asp.split()[-1].endswith("s"):          # singular subject -> fix verb agreement
                w, _, rest = vp.partition(" ")
                vp = {"are": "is", "were": "was", "keep": "keeps", "waste": "wastes", "need": "needs"}.get(w, w) + " " + rest
            t = f"{random.choice(LEAD)}{asp} {vp}"
            if random.random() < .18 and lab != "neutral":      # mixed sentiment, dominant label stays
                t += f" but {random.choice(ASPECT)} {random.choice(sent)}" if random.random() < .5 else ""
        t = typo(t + random.choice(END), rng)
        if rng.random() < .03:                                   # 3% label noise
            lab = random.choice(["positive", "negative", "neutral"])
        rows.append((t, lab))
    return pd.DataFrame(rows, columns=["text", "label"])


# ------------------------------------------------------------------ proctoring
def proctoring(n, rng):
    y = rng.choice(3, n, p=[.72, .18, .10])      # 0 normal 1 suspicious 2 cheating
    g = lambda m0, m1, m2, s: np.array([m0, m1, m2])[y] + rng.normal(0, s, n)
    df = pd.DataFrame(dict(
        avg_face_count=np.clip(np.round(g(1, .93, .8, .15), 2), 0, 3),
        no_face_ratio=np.clip(g(.03, .12, .25, .06), 0, 1).round(3),
        multiple_faces_ratio=np.clip(g(.0, .02, .12, .04), 0, 1).round(3),
        gaze_away_ratio=np.clip(g(.10, .28, .45, .09), 0, 1).round(3),
        head_turn_count=np.clip(np.round(g(3, 9, 16, 3.5)), 0, None).astype(int),
        tab_switches=np.clip(np.round(g(.3, 2.5, 7, 1.6)), 0, None).astype(int),
        window_blur_seconds=np.clip(g(3, 25, 80, 15), 0, None).round(1),
        copy_paste_events=np.clip(np.round(g(.1, .8, 3.2, 1)), 0, None).astype(int),
        phone_detected=(rng.random(n) < np.array([.01, .08, .35])[y]).astype(int),
        audio_noise_level=np.clip(g(.15, .3, .45, .13), 0, 1).round(3),
        answer_change_rate=np.clip(g(.12, .2, .28, .08), 0, 1).round(3),
        time_variance=np.clip(g(.3, .5, .75, .17), 0, 1.5).round(3),
        avg_time_per_question=np.clip(g(48, 36, 20, 14), 3, None).round(1),
        label=y))
    df["label_name"] = df["label"].map({0: "normal", 1: "suspicious", 2: "cheating"})
    return df


# ------------------------------------------------------------------ question bank
def _opts(correct, fn, rng, n=4):
    s = {correct}
    tries = 0
    while len(s) < n and tries < 60:
        s.add(fn()); tries += 1
    while len(s) < n:
        s.add(correct + len(s) + 1)
    opts = list(s)
    random.shuffle(opts)
    return [str(o) for o in opts], opts.index(correct)


def maths_questions(total, rng):
    from math import comb, gcd
    R = random.randint
    out = []

    def add(lo, hi, topic, d, q, correct, distractor, expl):
        o, i = _opts(correct, distractor, rng)
        out.append(("Mathematics", lo, hi, topic, d, q, o, i, expl))

    while len(out) < total:
        k = R(0, 27)
        if k == 0:
            a, b = R(1, 50), R(1, 50); add(1, 5, "Addition", 1, f"What is {a} + {b}?", a + b, lambda: a + b + R(-5, 5), f"{a} + {b} = {a + b}")
        elif k == 1:
            a, b = R(20, 99), R(1, 19); add(1, 5, "Subtraction", 1, f"What is {a} - {b}?", a - b, lambda: a - b + R(-6, 6), f"{a} - {b} = {a - b}")
        elif k == 2:
            a, b = R(2, 12), R(2, 12); add(1, 5, "Multiplication", 1, f"What is {a} x {b}?", a * b, lambda: a * b + R(-9, 9), f"{a} x {b} = {a * b}")
        elif k == 3:
            b, c = R(2, 12), R(2, 12); add(2, 6, "Division", 1, f"What is {b * c} / {b}?", c, lambda: c + R(-4, 4), f"{b * c} / {b} = {c}")
        elif k == 4:
            a = R(10, 99); add(1, 5, "Even and odd", 1, f"Which of these is an even number? (pick the number)", a * 2, lambda: a * 2 + R(1, 3) * 2 - 1, "Even numbers are divisible by 2.")
        elif k == 5:
            p, q = R(2, 9), R(1, 5); add(6, 8, "Fractions", 2, f"What is {p}/{p + q + 1} + {q}/{p + q + 1} as a fraction numerator (denominator {p + q + 1})?", p + q, lambda: p + q + R(-3, 3), "Add numerators when denominators are equal.")
        elif k == 6:
            pc, v = R(1, 9) * 5, R(2, 20) * 20; add(6, 8, "Percentage", 2, f"What is {pc}% of {v}?", pc * v // 100 if pc * v % 100 == 0 else None, lambda: R(1, 90), "") if (pc * v) % 100 == 0 else None
        elif k == 7:
            x, a, b = R(1, 15), R(2, 9), R(1, 20); add(6, 10, "Linear equations", 2, f"Solve for x: {a}x + {b} = {a * x + b}", x, lambda: x + R(-5, 5), f"x = ({a * x + b} - {b}) / {a} = {x}")
        elif k == 8:
            l, b = R(3, 20), R(2, 15); add(6, 8, "Perimeter", 1, f"Perimeter of a rectangle with length {l} cm and breadth {b} cm (in cm)?", 2 * (l + b), lambda: 2 * (l + b) + R(-6, 6), "P = 2(l + b)")
        elif k == 9:
            l, b = R(3, 20), R(2, 15); add(6, 8, "Area", 1, f"Area of a rectangle with length {l} cm and breadth {b} cm (in cm^2)?", l * b, lambda: l * b + R(-8, 8), "A = l x b")
        elif k == 10:
            a, b = R(2, 15), R(2, 15); g = gcd(a, b); add(6, 8, "HCF", 2, f"What is the HCF of {a * 3} and {b * 3}?", gcd(a * 3, b * 3), lambda: R(1, 30), "Largest common factor.")
        elif k == 11:
            r1, r2 = R(1, 9), R(1, 9); add(9, 10, "Quadratic equations", 3, f"The sum of the roots of x^2 - {r1 + r2}x + {r1 * r2} = 0 is:", r1 + r2, lambda: R(1, 20), "Sum of roots = -b/a.")
        elif k == 12:
            r1, r2 = R(1, 9), R(1, 9); add(9, 10, "Quadratic equations", 3, f"The product of the roots of x^2 - {r1 + r2}x + {r1 * r2} = 0 is:", r1 * r2, lambda: R(1, 80), "Product of roots = c/a.")
        elif k == 13:
            P, r, t = R(1, 10) * 1000, R(2, 12), R(1, 5); add(9, 10, "Simple interest", 2, f"Simple interest on Rs {P} at {r}% per year for {t} years (Rs)?", P * r * t // 100, lambda: P * r * t // 100 + R(-10, 10) * 10, "SI = PRT/100")
        elif k == 14:
            a, d, n = R(1, 10), R(1, 6), R(5, 15); add(9, 10, "Arithmetic progression", 3, f"nth term of AP with a = {a}, d = {d}: find the {n}th term.", a + (n - 1) * d, lambda: a + (n - 1) * d + R(-6, 6), "a_n = a + (n-1)d")
        elif k == 15:
            xs = [R(1, 20) for _ in range(5)]
            if sum(xs) % 5 == 0: add(9, 10, "Statistics", 2, f"Mean of {xs}?", sum(xs) // 5, lambda: R(1, 20), "Mean = sum / count.")
        elif k == 16:
            a, n, x = R(1, 6), R(2, 4), R(1, 4); add(11, 12, "Derivatives", 3, f"If f(x) = {a}x^{n}, find f'({x}).", a * n * x ** (n - 1), lambda: a * n * x ** (n - 1) + R(-9, 9), f"f'(x) = {a * n}x^{n - 1}")
        elif k == 17:
            a, b, c, d = R(1, 9), R(1, 9), R(1, 9), R(1, 9); add(11, 13, "Determinants", 3, f"Determinant of [[{a}, {b}], [{c}, {d}]]?", a * d - b * c, lambda: a * d + b * c + R(-3, 3), "det = ad - bc")
        elif k == 18:
            n, r = R(4, 9), R(2, 3); add(11, 12, "Combinations", 3, f"What is C({n}, {r})?", comb(n, r), lambda: R(2, 90), "nCr = n!/(r!(n-r)!)")
        elif k == 19:
            a, b = R(1, 9), R(1, 9); add(13, 13, "Linear algebra", 3, f"Trace of the matrix [[{a}, 2], [3, {b}]]?", a + b, lambda: R(1, 20), "Trace = sum of diagonal elements.")
        elif k == 20:
            n = R(3, 63); add(13, 13, "Number systems", 2, f"Convert binary {bin(n)[2:]} to decimal.", n, lambda: n + R(-6, 6), "Sum of powers of 2.")
        elif k == 21:
            n = R(2, 12); add(6, 8, "Squares", 1, f"What is {n} squared?", n * n, lambda: n * n + R(-9, 9), f"{n} x {n} = {n * n}")
        elif k == 22:
            n = R(2, 9); add(6, 10, "Cubes", 2, f"What is {n} cubed?", n ** 3, lambda: n ** 3 + R(-20, 20), f"{n}^3 = {n ** 3}")
        elif k == 23:
            a, b = R(2, 9), R(2, 9); add(11, 13, "Dot product", 2, f"Dot product of (1, {a}) and ({b}, 2)?", b + 2 * a, lambda: R(2, 30), "Multiply matching components and add.")
        elif k == 24:
            h, bs = R(2, 12), R(2, 12) * 2; add(6, 10, "Triangle area", 2, f"Area of a triangle with base {bs} and height {h}?", bs * h // 2, lambda: bs * h // 2 + R(-8, 8), "A = 1/2 x b x h")
        elif k == 25:
            c = R(1, 12); add(9, 10, "Pythagoras", 3, f"A right triangle has legs {3 * c} and {4 * c}. Its hypotenuse is:", 5 * c, lambda: R(2, 70), "3-4-5 triple scaled.")
        elif k == 26:
            a = R(2, 9); add(1, 5, "Skip counting", 1, f"What comes next: {a}, {2 * a}, {3 * a}, ?", 4 * a, lambda: 4 * a + R(-3, 3), f"Add {a} each time.")
        else:
            a, b = R(2, 9), R(2, 9); add(6, 8, "Algebra", 2, f"Evaluate {a}x + {b} when x = {b}.", a * b + b, lambda: a * b + b + R(-6, 6), "Substitute x then compute.")
    return out


def question_bank(total, rng):
    rows, seen = [], set()
    maths = []
    for sub, lo, hi, topic, d, q, o, i, e in maths_questions(total * 8, rng):
        if q in seen:
            continue
        seen.add(q); maths.append((sub, lo, hi, topic, d, q, *o, i, e or "Work it out step by step."))
    random.shuffle(maths)
    rows.extend(maths[:total])
    for sub, lo, hi, topic, d, q, o, i, e in MCQ:
        rows.append((sub, lo, hi, topic, d, q, *o, i, e))
    return pd.DataFrame(rows, columns=["subject", "class_min", "class_max", "topic", "difficulty", "question",
                                       "option_a", "option_b", "option_c", "option_d", "answer_index", "explanation"])


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--students", type=int, default=60000)
    ap.add_argument("--path", type=int, default=40000)
    ap.add_argument("--interactions", type=int, default=160000)
    ap.add_argument("--sentiment", type=int, default=30000)
    ap.add_argument("--proctor", type=int, default=40000)
    ap.add_argument("--questions", type=int, default=9000)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed); random.seed(a.seed)
    os.makedirs(OUT, exist_ok=True)
    cat = build_catalog()
    out = {
        "students_performance.csv": students(a.students, rng),
        "learning_path.csv": learning_path(a.path, rng),
        "course_interactions.csv": interactions(a.interactions, rng, cat),
        "courses_catalog.csv": pd.DataFrame([{k: v for k, v in c.items() if k != "chapters"} for c in cat]),
        "chatbot_intents.csv": chatbot(rng),
        "knowledge_base.csv": pd.DataFrame(KB, columns=["subject", "question", "answer"]),
        "feedback_sentiment.csv": sentiment(a.sentiment, rng),
        "proctoring_logs.csv": proctoring(a.proctor, rng),
        "question_bank.csv": question_bank(a.questions, rng),
    }
    for name, df in out.items():
        df.to_csv(os.path.join(OUT, name), index=False)
        print(f"{name:28s} {len(df):>8,} rows x {df.shape[1]} cols")


if __name__ == "__main__":
    main()

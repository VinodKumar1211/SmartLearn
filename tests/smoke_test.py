"""End-to-end smoke test: seeds a temp DB, logs in as every role and exercises every module.
Run:  python tests/smoke_test.py
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
tmp = tempfile.mkdtemp()
from app import create_app          # noqa
from app.models import *            # noqa
from app.seed import seed_all       # noqa

app = create_app({"SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp}/t.db", "TESTING": True, "UPLOAD_FOLDER": tmp, "WTF_CSRF_ENABLED": False})
for d in ("files", "lessons", "submissions"):
    os.makedirs(os.path.join(tmp, d), exist_ok=True)
fails = []


def check(name, r, ok=(200,)):
    good = r.status_code in ok
    print(("PASS" if good else "FAIL"), r.status_code, name)
    if not good:
        fails.append(name); print("   ", r.get_data(as_text=True)[:300].replace("\n", " "))
    return r


def login(c, u, p):
    c.get("/logout"); return c.post("/login", data=dict(identifier=u, password=p), follow_redirects=True)


with app.app_context():
    seed_all(reset=True)
    c = app.test_client()
    for url in ["/", "/about", "/contact", "/courses", "/courses/1", "/login", "/register", "/forgot", "/verify"]:
        check("public " + url, c.get(url))
    check("register student", c.post("/register", data=dict(name="New Kid", username="newkid", email="nk@x.com", password="secret1", password2="secret1", role="student", class_level=9), follow_redirects=True))

    # ---------------- student
    login(c, "student", "student123")
    for url in ["/dashboard", "/classes", "/classes?class_level=9", "/materials", "/learning-path", "/progress", "/tutor", "/assignments", "/quizzes", "/forum/", "/forum/groups",
                "/live", "/certificates", "/rewards", "/rewards?scope=all", "/resources", "/files", "/messages", "/settings", "/notifications"]:
        check("student " + url, c.get(url))
    lesson = Lesson.query.join(Course).filter(Course.class_level == 10).first()
    check("lesson", c.get(f"/lesson/{lesson.id}")); check("lesson offline pdf", c.get(f"/lesson/{lesson.id}/download"))
    check("lesson complete", c.post(f"/lesson/{lesson.id}/complete", follow_redirects=True))
    check("lesson feedback", c.post(f"/lesson/{lesson.id}/feedback", data=dict(rating=5, clarity=4, difficulty="just_right", comment="Great and very clear explanations"), follow_redirects=True))
    print("   feedback sentiment:", Feedback.query.first().sentiment)
    check("lesson ping", c.post(f"/api/lesson/{lesson.id}/ping", json=dict(seconds=30)))
    for q, exp in [("solve 3x + 5 = 20", "x = 5"), ("what is photosynthesis", "glucose"), ("how do I reset my password", "Forgot"), ("what is 20% of 150", "30"), ("what is the capital of India", "New Delhi"), ("what is the capital of Karnataka", "Bengaluru"), ("what is the capital of London", "capital city of England")]:
        r = c.post("/api/tutor", json=dict(message=q)); ok = exp.lower() in r.get_json()["reply"].lower(); print("PASS" if ok else "FAIL", "tutor:", q, "->", r.get_json()["reply"][:60].replace("\n", " "))
        if not ok: fails.append("tutor " + q)
    r = c.post("/api/tutor/image", data={"image": (open(os.path.join(os.path.dirname(__file__), "..", "app", "static", "css", "style.css"), "rb"), "x.png")}, content_type="multipart/form-data"); check("tutor image (OCR optional)", r)
    check("planner generate", c.post("/planner/generate", follow_redirects=True)); check("planner add", c.post("/planner/add", data=dict(title="Read ch 1", minutes=20), follow_redirects=True))
    course = Course.query.filter_by(class_level=10, subject="Mathematics").first()
    check("enroll", c.post(f"/courses/{course.id}/enroll", follow_redirects=True)); check("rate", c.post(f"/courses/{course.id}/rate", data=dict(rating=5), follow_redirects=True))
    check("adaptive quiz", c.post(f"/quizzes/adaptive/{course.id}", follow_redirects=True))
    qz = Quiz.query.filter_by(kind="practice").filter(Quiz.course_id == course.id).first(); check("quiz start", c.get(f"/quiz/{qz.id}/start"))
    r = check("quiz submit", c.post(f"/quiz/{qz.id}/submit", data={f"q{q.id}": q.answer_index for q in qz.questions} | {"seconds": 40}), (302,))
    att = QuizAttempt.query.order_by(QuizAttempt.id.desc()).first(); print("   score:", att.score); check("quiz result", c.get(f"/quiz/attempt/{att.id}"))
    pq = Quiz.query.filter_by(kind="proctored", course_id=course.id).first(); check("proctored start", c.get(f"/quiz/{pq.id}/start"))
    key = "abc123"
    for k in ["tab_hidden", "tab_return", "paste"]:
        c.post("/api/proctor/event", json=dict(session=key, quiz_id=pq.id, kind=k, detail="8s away" if k == "tab_return" else ""))
    summ = json.dumps(dict(seconds=60, avg_face_count=.7, no_face_ratio=.3, gaze_away_ratio=.5, head_turn_count=15, phone_detected=1, audio_noise_level=.5, answer_changes=3, time_variance=.8))
    check("proctored submit", c.post(f"/quiz/{pq.id}/submit", data={"seconds": 60, "session_key": key, "proctor_summary": summ}), (302,))
    pa = QuizAttempt.query.order_by(QuizAttempt.id.desc()).first(); print("   integrity:", pa.integrity_label, pa.integrity_score); check("proctored result", c.get(f"/quiz/attempt/{pa.id}"))
    a = Assignment.query.first(); check("assignment page", c.get(f"/assignments/{a.id}"))
    check("assignment submit", c.post(f"/assignments/{a.id}", data=dict(text="The discriminant D = b^2 - 4ac decides the nature of roots. If D > 0 there are two distinct real roots; D = 0 equal roots; D < 0 no real roots."), follow_redirects=True))
    print("   plagiarism/ai marks:", Submission.query.first().plagiarism_pct, Submission.query.first().ai_suggested_marks)
    check("forum post", c.post("/forum/new", data=dict(title="Help with sine rule", body="Please explain", topic="Mathematics"), follow_redirects=True))
    p = ForumPost.query.order_by(ForumPost.id.desc()).first(); check("forum reply", c.post(f"/forum/{p.id}", data=dict(body="Try drawing the triangle"), follow_redirects=True)); check("forum view", c.get(f"/forum/{p.id}"))
    check("group join", c.post("/forum/groups/1/join", follow_redirects=True)); check("group view", c.get("/forum/groups/1"))
    lc = LiveClass.query.first(); check("live room", c.get(f"/live/{lc.id}")); check("live chat", c.post(f"/api/live/{lc.id}/event", json=dict(kind="chat", data="hi"))); check("live hand", c.post(f"/api/live/{lc.id}/event", json=dict(kind="hand", data="1")))
    check("live student draw blocked", c.post(f"/api/live/{lc.id}/event", json=dict(kind="stroke", data={})), (403,)); check("live events", c.get(f"/api/live/{lc.id}/events"))
    check("settings dark mode", c.post("/settings", data=dict(section="accessibility", dark_mode="on", dyslexia_font="on", font_scale=120, language="hi"), follow_redirects=True)); check("dashboard hindi/dark", c.get("/dashboard"))
    check("file upload", c.post("/files", data={"file": (open(__file__, "rb"), "notes.txt"), "folder": "Maths"}, content_type="multipart/form-data", follow_redirects=True))
    f = UserFile.query.first(); check("file download", c.get(f"/files/{f.id}/download")); check("cloud link", c.post("/files/cloud", data=dict(provider="gdrive", url="https://drive.google.com/file/d/abc", name="Notes"), follow_redirects=True))
    # certificate flow
    u = User.query.filter_by(username="student").first(); c3 = Course.query.filter_by(category="Skills").first()
    for l in c3.lessons:
        c.post(f"/lesson/{l.id}/complete")
    check("certificate claim", c.post(f"/certificates/claim/{c3.id}", follow_redirects=True)); cert = Certificate.query.first()
    if cert:
        check("certificate pdf", c.get(f"/certificates/{cert.code}.pdf")); check("verify cert", c.get(f"/verify/{cert.code}"))
    else:
        fails.append("certificate not issued")
    check("redeem reward", c.post("/rewards/redeem/1", follow_redirects=True)); check("forbidden admin", c.get("/admin/"), (403,))

    # ---------------- teacher
    login(c, "teacher", "teacher123")
    for url in ["/teach", "/teach/course/new", "/teach/analytics", "/assignments", "/live", "/forum/", "/resources", "/messages", "/dashboard"]:
        check("teacher " + url, c.get(url, follow_redirects=True))
    tc = Course.query.filter_by(teacher_id=User.query.filter_by(username="teacher").first().id).first()
    check("teacher course edit", c.get(f"/teach/course/{tc.id}")); check("lesson form", c.get(f"/teach/course/{tc.id}/lesson"))
    check("lesson create", c.post(f"/teach/course/{tc.id}/lesson", data=dict(title="Extra lesson", content="# Hi\nSome text", difficulty=2), follow_redirects=True))
    check("quiz create auto", c.post("/teach/quiz/new", data=dict(course_id=tc.id, title="Auto quiz", kind="practice", auto_count=5), follow_redirects=True))
    nq = Quiz.query.order_by(Quiz.id.desc()).first(); check("quiz edit", c.get(f"/teach/quiz/{nq.id}"))
    check("add question", c.post(f"/teach/quiz/{nq.id}", data=dict(text="2+2?", opt0="3", opt1="4", opt2="5", opt3="6", answer=1), follow_redirects=True))
    check("assignment create", c.post("/assignments/new", data=dict(course_id=tc.id, title="New HW", description="Do it", max_marks=10, due_date="2030-01-01T10:00"), follow_redirects=True))
    asg = Assignment.query.first(); check("submissions", c.get(f"/assignments/{asg.id}/submissions"))
    sub = Submission.query.first(); check("grade", c.post(f"/submissions/{sub.id}/grade", data=dict(marks=15, feedback="Good"), follow_redirects=True))
    check("live schedule", c.post("/live/new", data=dict(course_id=tc.id, title="Revision", scheduled_at="2030-01-01T10:00"), follow_redirects=True))
    lc = LiveClass.query.filter_by(teacher_id=User.query.filter_by(username="teacher").first().id).first()
    check("go live", c.post(f"/live/{lc.id}/status", data=dict(status="live"), follow_redirects=True)); check("teacher room", c.get(f"/live/{lc.id}"))
    check("teacher stroke", c.post(f"/api/live/{lc.id}/event", json=dict(kind="stroke", data=dict(pts=[[1, 2], [3, 4]], color="#000", size=3))))
    check("poll create", c.post(f"/api/live/{lc.id}/poll", json=dict(question="Clear?", options=["Yes", "No"])))
    check("announce", c.post("/announce", data=dict(course_id=tc.id, text="Test on Friday"), follow_redirects=True))
    check("resource add", c.post("/resources/new", data=dict(title="X", url="https://x.org", kind="link"), follow_redirects=True))
    check("group create", c.post("/forum/groups/new", data=dict(name="Physics club", description="d"), follow_redirects=True))

    # ---------------- parent
    login(c, "parent", "parent123")
    for url in ["/parent", "/messages", "/resources", "/settings"]:
        check("parent " + url, c.get(url))
    check("parent msg", c.post("/messages", data=dict(recipient_id=User.query.filter_by(username="teacher").first().id, subject="Hi", body="How is he doing?"), follow_redirects=True))

    # ---------------- admin
    login(c, "admin", "admin123")
    for url in ["/admin/", "/admin/users", "/admin/users?role=student&q=a", "/admin/users.csv", "/admin/ai-logs", "/admin/ml", "/teach"]:
        check("admin " + url, c.get(url))
    check("ml try", c.post("/admin/ml/try", data=dict(text="the lessons are boring"), follow_redirects=True)); check("set role", c.post("/admin/users/3/role", data=dict(role="student"), follow_redirects=True))

print("\nFAILURES:", fails if fails else "none")
sys.exit(1 if fails else 0)

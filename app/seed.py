"""Seed demo data: users, curriculum courses/lessons/quizzes, question bank, badges, rewards, resources, sample activity."""
import json
import os
import random
from datetime import date, timedelta

import pandas as pd

from config import Config
from sqlalchemy import func
from .models import *   # noqa
from .ml.knowledge import BADGES, REWARDS, RESOURCES, build_catalog, KB

random.seed(7)


def lesson_text(course, ch_title, ideas):
    pts = [i.strip() for i in ideas.split(";")]
    body = [f"# {ch_title}", "", f"This lesson is part of {course['title']}.", "", "## What you will learn"]
    body += [f"- {p.capitalize()}" for p in pts]
    body += ["", "## Key ideas"]
    for p in pts:
        body.append(f"**{p.capitalize()}** - read the explanation in your textbook, watch the suggested video, then try the practice quiz to check understanding.")
    body += ["", "## Quick tips", "1. Make short notes in your own words.", "2. Solve at least five practice questions.",
             "3. Ask the AI Tutor if you get stuck.", "", "## Summary", f"You have now covered {', '.join(pts)}. Mark this lesson complete to earn points."]
    return "\n".join(body)


def seed_all(reset=False):
    if reset:
        db.drop_all()
    db.create_all()
    if User.query.first():
        print("Database already seeded (use --reset to rebuild)."); return

    # ---- users
    def mk(name, username, role, cls=10, pw="password123", **kw):
        u = User(name=name, username=username, email=f"{username}@smartlearn.local", role=role, class_level=cls, **kw)
        u.set_password(pw)
        if role == "student":
            u.student_code = User.new_code()
        db.session.add(u); return u
    admin = mk("Admin User", "admin", "admin", 13, "admin123")
    t1 = mk("Priya Sharma", "teacher", "teacher", 13, "teacher123"); t2 = mk("Rahul Verma", "teacher2", "teacher", 13, "teacher123")
    students = [mk(n, u, "student", c) for n, u, c in [("Aarav Kumar", "student", 10), ("Ananya Rao", "student2", 10), ("Vikram Singh", "student3", 9),
                                                         ("Meera Nair", "student4", 12), ("Kabir Das", "student5", 8), ("Sara Khan", "student6", 13)]]
    db.session.flush()
    for s in students:
        s.password_hash = s.password_hash
    students[0].password_hash = students[0].password_hash
    for s in students:
        s.set_password("student123")
    parent = mk("Sunita Kumar", "parent", "parent", 10, "parent123", parent_of_id=students[0].id)

    # ---- catalogue -> courses/lessons
    cat = build_catalog(); teachers = [t1, t2]
    for c in cat:
        course = Course(id=c["id"], title=c["title"], subject=c["subject"], class_level=c["class_level"], category=c["category"], level=c["level"],
                        tags=c["tags"], description=c["description"], teacher_id=teachers[c["id"] % 2].id)
        db.session.add(course)
        for i, ch in enumerate(c["chapters"], 1):
            title, ideas = ch.split("|")
            db.session.add(Lesson(course_id=c["id"], title=title, content=lesson_text(c, title, ideas), order=i, duration_min=random.choice([15, 20, 25, 30]),
                                  difficulty=1 if i == 1 else 2 if i < len(c["chapters"]) else 3))
    db.session.flush()

    # ---- question bank
    qb = os.path.join(Config.DATASET_DIR, "question_bank.csv")
    if os.path.exists(qb):
        df = pd.read_csv(qb)
        db.session.bulk_insert_mappings(BankQuestion, [dict(subject=r.subject, class_min=int(r.class_min), class_max=int(r.class_max), topic=r.topic, difficulty=int(r.difficulty), text=r.question,
                                                           options_json=json.dumps([str(r.option_a), str(r.option_b), str(r.option_c), str(r.option_d)]), answer_index=int(r.answer_index),
                                                           explanation=r.explanation) for r in df.itertuples()])
        db.session.flush()
    # lesson quizzes: 5 bank questions per lesson (where the subject has questions) + one proctored course test
    for course in Course.query.all():
        qs = BankQuestion.query.filter(BankQuestion.subject == course.subject)
        if course.class_level:
            qs = qs.filter(BankQuestion.class_min <= course.class_level, BankQuestion.class_max >= course.class_level)
        pool = qs.all()
        if len(pool) < 3:
            pool = BankQuestion.query.filter(BankQuestion.subject == "Skills").all() if course.category == "Skills" else []
        if not pool:
            continue
        for l in course.lessons:
            qz = Quiz(lesson_id=l.id, course_id=course.id, title=f"{l.title} - Practice Quiz", kind="practice", time_limit_min=10); db.session.add(qz); db.session.flush()
            easy = [b for b in pool if b.difficulty <= (l.difficulty or 1) + 1] or pool
            for b in random.sample(easy, min(5, len(easy))):
                db.session.add(Question(quiz_id=qz.id, text=b.text, options_json=b.options_json, answer_index=b.answer_index, explanation=b.explanation, difficulty=b.difficulty, topic=b.topic))
        qz = Quiz(course_id=course.id, title=f"{course.title} - Proctored Test", kind="proctored", time_limit_min=15); db.session.add(qz); db.session.flush()
        for b in random.sample(pool, min(8, len(pool))):
            db.session.add(Question(quiz_id=qz.id, text=b.text, options_json=b.options_json, answer_index=b.answer_index, explanation=b.explanation, difficulty=b.difficulty, topic=b.topic))

    # ---- gamification, resources
    for k, n, d, i in BADGES:
        db.session.add(Badge(key=k, name=n, description=d, icon=i))
    for n, d, c, i in REWARDS:
        db.session.add(Reward(name=n, description=d, cost=c, icon=i))
    for t, k, s, cl, url, d, to in RESOURCES:
        db.session.add(Resource(title=t, kind=k, subject=s, class_level=cl, url=url, description=d, teacher_only=to))
    g = StudyGroup(name="Maths Olympiad Prep", description="Weekly problem-solving sessions", created_by=t1.id); db.session.add(g); db.session.flush()
    db.session.add(GroupMember(group_id=g.id, user_id=t1.id))
    db.session.commit()

    # ---- demo activity so dashboards/ML have something to show
    now = utcnow()
    for s in students[:5]:
        mine = Course.query.filter_by(class_level=s.class_level).all()[:3] + [Course.query.filter_by(category="Skills").first()]
        for c in mine:
            if not c:
                continue
            db.session.add(Enrollment(user_id=s.id, course_id=c.id, rating=random.choice([3, 4, 4, 5])))
            for l in c.lessons[: random.randint(1, len(c.lessons))]:
                db.session.add(LessonProgress(user_id=s.id, lesson_id=l.id, completed=True, seconds_spent=random.randint(300, 1500)))
        for d in range(14):
            when = now - timedelta(days=d, hours=random.randint(0, 6))
            if random.random() < .75:
                db.session.add(ActivityLog(user_id=s.id, kind="login", created_at=when))
                db.session.add(ActivityLog(user_id=s.id, kind="study", seconds=random.randint(600, 3000), created_at=when))
                db.session.add(Attendance(user_id=s.id, day=when.date())) if not Attendance.query.filter_by(user_id=s.id, day=when.date()).first() else None
        s.points = random.randint(40, 380); s.streak = random.randint(1, 9); s.last_active_day = date.today()
    db.session.flush()
    for s in students[:5]:
        for qz in Quiz.query.filter(Quiz.kind == "practice").order_by(func.random()).limit(6):
            tot = len(qz.questions)
            if not tot:
                continue
            ok = sum(random.random() < random.uniform(.45, .95) for _ in range(tot))
            db.session.add(QuizAttempt(user_id=s.id, quiz_id=qz.id, score=ok / tot * 100, correct=ok, total=tot, seconds_taken=random.randint(60, 400),
                                       created_at=now - timedelta(days=random.randint(0, 12))))
    c10 = Course.query.filter_by(class_level=10, subject="Mathematics").first()
    if c10:
        a = Assignment(course_id=c10.id, title="Quadratic Equations Worksheet", description="Explain how the discriminant determines the nature of the roots and solve two examples.",
                       model_answer="The discriminant D = b^2 - 4ac decides the nature of roots. If D > 0 there are two distinct real roots, if D = 0 the roots are real and equal, and if D < 0 there are no real roots.",
                       max_marks=20, due_date=now + timedelta(days=5), created_by=c10.teacher_id)
        db.session.add(a)
        db.session.add(LiveClass(course_id=c10.id, title="Doubt Clearing: Quadratics", teacher_id=c10.teacher_id, scheduled_at=now + timedelta(days=1), room="smartlearn-demo-quadratics"))
    db.session.add(ForumPost(user_id=students[0].id, title="How do I factorise x^2 + 5x + 6?", body="I always get stuck finding the two numbers. Any trick?", topic="Mathematics"))
    db.session.flush()
    db.session.add(ForumPost(user_id=t1.id, parent_id=ForumPost.query.first().id, body="Find two numbers that multiply to 6 and add to 5 -> 2 and 3, so (x+2)(x+3).", topic="Mathematics"))
    db.session.add(Message(sender_id=t1.id, recipient_id=parent.id, subject="Welcome", body="Welcome to SmartLearn! Aarav is doing well in Mathematics."))
    db.session.commit()

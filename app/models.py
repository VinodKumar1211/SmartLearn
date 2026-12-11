"""Database schema for SmartLearn (SQLAlchemy)."""
import json
import secrets
from datetime import datetime, timezone
from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    username = db.Column(db.String(60), unique=True, nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False)
    password_hash = db.Column(db.String(255))
    role = db.Column(db.String(20), default="student")  # student | teacher | admin | parent
    class_level = db.Column(db.Integer, default=10)      # 1-12, 13 = Higher Education
    student_code = db.Column(db.String(12), unique=True)  # used by parents to link
    parent_of_id = db.Column(db.Integer, db.ForeignKey("user.id"))  # for role=parent
    created_at = db.Column(db.DateTime, default=utcnow)
    last_login = db.Column(db.DateTime)
    points = db.Column(db.Integer, default=0)
    streak = db.Column(db.Integer, default=0)
    last_active_day = db.Column(db.Date)
    # settings
    dark_mode = db.Column(db.Boolean, default=False)
    dyslexia_font = db.Column(db.Boolean, default=False)
    font_scale = db.Column(db.Integer, default=100)
    language = db.Column(db.String(8), default="en")
    notify_email = db.Column(db.Boolean, default=True)
    notify_inapp = db.Column(db.Boolean, default=True)
    bio = db.Column(db.String(300), default="")
    avatar_color = db.Column(db.String(10), default="#4e73df")
    oauth_provider = db.Column(db.String(20))

    def set_password(self, pw):
        self.password_hash = generate_password_hash(pw)

    def check_password(self, pw):
        return bool(self.password_hash) and check_password_hash(self.password_hash, pw)

    @property
    def is_admin(self):
        return self.role == "admin"

    @property
    def is_teacher(self):
        return self.role in ("teacher", "admin")

    @staticmethod
    def new_code():
        return "SL" + secrets.token_hex(3).upper()

    @property
    def class_label(self):
        return "Higher Education" if self.class_level == 13 else f"Class {self.class_level}"


class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    subject = db.Column(db.String(60))
    class_level = db.Column(db.Integer, default=10)
    category = db.Column(db.String(60), default="Academics")
    level = db.Column(db.String(20), default="Beginner")
    tags = db.Column(db.String(300), default="")
    description = db.Column(db.Text, default="")
    teacher_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    teacher = db.relationship("User", foreign_keys=[teacher_id])
    status = db.Column(db.String(20), default="published")
    created_at = db.Column(db.DateTime, default=utcnow)
    lessons = db.relationship("Lesson", backref="course", order_by="Lesson.order", cascade="all,delete")


class Lesson(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, default="")
    video_url = db.Column(db.String(300))
    pdf_file = db.Column(db.String(300))
    order = db.Column(db.Integer, default=0)
    duration_min = db.Column(db.Integer, default=15)
    difficulty = db.Column(db.Integer, default=1)  # 1 easy .. 3 hard
    quizzes = db.relationship("Quiz", backref="lesson", cascade="all,delete")


class Enrollment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"))
    rating = db.Column(db.Integer)
    enrolled_at = db.Column(db.DateTime, default=utcnow)
    course = db.relationship("Course")
    __table_args__ = (db.UniqueConstraint("user_id", "course_id"),)


class LessonProgress(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    lesson_id = db.Column(db.Integer, db.ForeignKey("lesson.id"))
    completed = db.Column(db.Boolean, default=False)
    seconds_spent = db.Column(db.Integer, default=0)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    lesson = db.relationship("Lesson")
    __table_args__ = (db.UniqueConstraint("user_id", "lesson_id"),)


class Quiz(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    lesson_id = db.Column(db.Integer, db.ForeignKey("lesson.id"))
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"))
    title = db.Column(db.String(200))
    kind = db.Column(db.String(20), default="practice")  # practice | proctored
    time_limit_min = db.Column(db.Integer, default=10)
    created_at = db.Column(db.DateTime, default=utcnow)
    questions = db.relationship("Question", backref="quiz", cascade="all,delete")
    course = db.relationship("Course")


class Question(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey("quiz.id"))
    text = db.Column(db.Text, nullable=False)
    options_json = db.Column(db.Text, nullable=False)  # ["a","b","c","d"]
    answer_index = db.Column(db.Integer, nullable=False)
    explanation = db.Column(db.Text, default="")
    difficulty = db.Column(db.Integer, default=1)
    topic = db.Column(db.String(80))

    @property
    def options(self):
        return json.loads(self.options_json)


class QuizAttempt(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    quiz_id = db.Column(db.Integer, db.ForeignKey("quiz.id"))
    score = db.Column(db.Float, default=0)  # percent
    correct = db.Column(db.Integer, default=0)
    total = db.Column(db.Integer, default=0)
    seconds_taken = db.Column(db.Integer, default=0)
    answers_json = db.Column(db.Text, default="{}")
    integrity_label = db.Column(db.String(20), default="clean")
    integrity_score = db.Column(db.Float, default=0)
    created_at = db.Column(db.DateTime, default=utcnow)
    quiz = db.relationship("Quiz")
    user = db.relationship("User")


class ProctorEvent(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    session_key = db.Column(db.String(40), index=True)
    quiz_id = db.Column(db.Integer)
    kind = db.Column(db.String(40))
    detail = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=utcnow)


class Assignment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"))
    title = db.Column(db.String(200))
    description = db.Column(db.Text)
    model_answer = db.Column(db.Text, default="")
    max_marks = db.Column(db.Integer, default=100)
    due_date = db.Column(db.DateTime)
    created_by = db.Column(db.Integer, db.ForeignKey("user.id"))
    created_at = db.Column(db.DateTime, default=utcnow)
    course = db.relationship("Course")
    submissions = db.relationship("Submission", backref="assignment", cascade="all,delete")


class Submission(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    assignment_id = db.Column(db.Integer, db.ForeignKey("assignment.id"))
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    text = db.Column(db.Text)
    file_name = db.Column(db.String(300))
    plagiarism_pct = db.Column(db.Float, default=0)
    plagiarism_source = db.Column(db.String(200))
    ai_suggested_marks = db.Column(db.Float)
    marks = db.Column(db.Float)
    feedback = db.Column(db.Text)
    submitted_at = db.Column(db.DateTime, default=utcnow)
    graded_at = db.Column(db.DateTime)
    user = db.relationship("User")


class ActivityLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), index=True)
    kind = db.Column(db.String(30))  # login, lesson, quiz, forum, video, tutor
    ref_id = db.Column(db.Integer)
    seconds = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=utcnow, index=True)


class ForumPost(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    parent_id = db.Column(db.Integer, db.ForeignKey("forum_post.id"))
    group_id = db.Column(db.Integer, db.ForeignKey("study_group.id"))
    title = db.Column(db.String(200))
    body = db.Column(db.Text)
    topic = db.Column(db.String(60), default="General")
    upvotes = db.Column(db.Integer, default=0)
    is_answer = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=utcnow)
    user = db.relationship("User")
    replies = db.relationship("ForumPost", backref=db.backref("parent", remote_side=[id]),
                              order_by="ForumPost.created_at")


class StudyGroup(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120))
    description = db.Column(db.String(300))
    created_by = db.Column(db.Integer, db.ForeignKey("user.id"))
    members = db.relationship("GroupMember", backref="group", cascade="all,delete")


class GroupMember(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey("study_group.id"))
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    user = db.relationship("User")


class LiveClass(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"))
    title = db.Column(db.String(200))
    teacher_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    scheduled_at = db.Column(db.DateTime)
    room = db.Column(db.String(80))
    status = db.Column(db.String(20), default="scheduled")  # scheduled | live | ended
    recording_url = db.Column(db.String(300))
    course = db.relationship("Course")
    teacher = db.relationship("User")


class LiveEvent(db.Model):
    """Whiteboard strokes, chat lines, raised hands, in one append-only table (polled by clients)."""
    id = db.Column(db.Integer, primary_key=True)
    live_id = db.Column(db.Integer, db.ForeignKey("live_class.id"), index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    kind = db.Column(db.String(20))  # stroke | clear | chat | hand
    data = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=utcnow)
    user = db.relationship("User")


class LivePoll(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    live_id = db.Column(db.Integer, db.ForeignKey("live_class.id"))
    question = db.Column(db.String(300))
    options_json = db.Column(db.Text)
    active = db.Column(db.Boolean, default=True)
    votes = db.relationship("PollVote", backref="poll", cascade="all,delete")


class PollVote(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    poll_id = db.Column(db.Integer, db.ForeignKey("live_poll.id"))
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    option_index = db.Column(db.Integer)


class Certificate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(24), unique=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"))
    score = db.Column(db.Float)
    issued_at = db.Column(db.DateTime, default=utcnow)
    user = db.relationship("User")
    course = db.relationship("Course")


class Badge(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(40), unique=True)
    name = db.Column(db.String(80))
    description = db.Column(db.String(200))
    icon = db.Column(db.String(40), default="bi-award")


class UserBadge(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    badge_id = db.Column(db.Integer, db.ForeignKey("badge.id"))
    earned_at = db.Column(db.DateTime, default=utcnow)
    badge = db.relationship("Badge")


class PointsLedger(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    points = db.Column(db.Integer)
    reason = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, default=utcnow)


class Reward(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    description = db.Column(db.String(200))
    cost = db.Column(db.Integer)
    icon = db.Column(db.String(40), default="bi-gift")


class Redemption(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    reward_id = db.Column(db.Integer, db.ForeignKey("reward.id"))
    created_at = db.Column(db.DateTime, default=utcnow)
    reward = db.relationship("Reward")


class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    day = db.Column(db.Date)
    present = db.Column(db.Boolean, default=True)
    __table_args__ = (db.UniqueConstraint("user_id", "day"),)


class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    recipient_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    subject = db.Column(db.String(200))
    body = db.Column(db.Text)
    read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=utcnow)
    sender = db.relationship("User", foreign_keys=[sender_id])
    recipient = db.relationship("User", foreign_keys=[recipient_id])


class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), index=True)
    text = db.Column(db.String(300))
    link = db.Column(db.String(200))
    read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=utcnow)


class Resource(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200))
    kind = db.Column(db.String(30))  # book | link | video | lesson_plan | teaching_aid
    subject = db.Column(db.String(60))
    class_level = db.Column(db.Integer)
    url = db.Column(db.String(300))
    description = db.Column(db.String(300))
    teacher_only = db.Column(db.Boolean, default=False)


class UserFile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    name = db.Column(db.String(255))
    stored_name = db.Column(db.String(255))
    folder = db.Column(db.String(60), default="General")
    size = db.Column(db.Integer, default=0)
    cloud_provider = db.Column(db.String(20))  # None for local, else gdrive/dropbox/onedrive
    cloud_url = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=utcnow)


class StudyPlanItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    title = db.Column(db.String(200))
    day = db.Column(db.Date)
    minutes = db.Column(db.Integer, default=30)
    done = db.Column(db.Boolean, default=False)
    source = db.Column(db.String(20), default="manual")  # manual | ai


class AILog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    interaction_text = db.Column(db.Text)
    response_text = db.Column(db.Text)
    intent = db.Column(db.String(60))
    confidence = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=utcnow)


class Feedback(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    lesson_id = db.Column(db.Integer, db.ForeignKey("lesson.id"))
    rating = db.Column(db.Integer)
    clarity = db.Column(db.Integer)
    difficulty = db.Column(db.String(20))
    comment = db.Column(db.Text)
    sentiment = db.Column(db.String(12))
    sentiment_score = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=utcnow)
    user = db.relationship("User")
    lesson = db.relationship("Lesson")


class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    action = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, default=utcnow)


class BankQuestion(db.Model):
    """Question bank used for adaptive / auto-generated quizzes (loaded from datasets/question_bank.csv)."""
    id = db.Column(db.Integer, primary_key=True)
    subject = db.Column(db.String(60), index=True)
    class_min = db.Column(db.Integer)
    class_max = db.Column(db.Integer)
    topic = db.Column(db.String(80))
    difficulty = db.Column(db.Integer, index=True)
    text = db.Column(db.Text)
    options_json = db.Column(db.Text)
    answer_index = db.Column(db.Integer)
    explanation = db.Column(db.Text)

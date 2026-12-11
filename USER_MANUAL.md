# SmartLearn User Manual

**PDF version:** [SmartLearn-User-Manual.pdf](docs/SmartLearn-User-Manual.pdf)

## 1. Accessing SmartLearn

Public website:

- https://smartlearn-3ee0.onrender.com

GitHub repository:

- https://github.com/VinodKumar1211/SmartLearn

Local development website:

- http://127.0.0.1:5000

Use the public website for the deployed application. Free hosting may take 30-50 seconds to wake after inactivity.

## 2. Demo Accounts

| Role | Name | Username | Password | Class / Access |
|---|---|---|---|---|
| Admin | Admin User | `admin` | `admin123` | Higher Education; all platform controls |
| Teacher | Priya Sharma | `teacher` | `teacher123` | Higher Education; course and class tools |
| Teacher | Rahul Verma | `teacher2` | `teacher123` | Higher Education; course and class tools |
| Student | Aarav Kumar | `student` | `student123` | Class 10 |
| Student | Ananya Rao | `student2` | `student123` | Class 10 |
| Student | Vikram Singh | `student3` | `student123` | Class 9 |
| Student | Meera Nair | `student4` | `student123` | Class 12 |
| Student | Kabir Das | `student5` | `student123` | Class 8 |
| Student | Sara Khan | `student6` | `student123` | Higher Education |
| Parent | Sunita Kumar | `parent` | `parent123` | Linked to Aarav (`student`) |

## 3. Login

1. Open the website.
2. Select **Login**.
3. Enter a username and password from the table.
4. Select **Login**.

**Recommended demo check:** log in as `student` / `student123`.

![Login page](docs/screenshots/03-login.png)

## 4. Website Overview

![SmartLearn home page](docs/screenshots/01-home.png)

The home page provides:

- Platform statistics
- Course search
- Sign-up and login links
- Featured academic and skill courses
- AI Tutor, proctoring, learning path and analytics features

## 5. Student Guide

### Dashboard

After login, the Dashboard shows points, streak, study statistics, recommendations and progress charts.

![Student dashboard](docs/screenshots/04-dashboard.png)

### Courses

Open **Courses** to browse:

- Academics
- Bachelor courses
- Postgraduate courses
- Professional courses
- Skills

Filter by category or class level, open a course, and select **Enroll**.

![Course catalogue](docs/screenshots/02-courses.png)

### Classes and Learning

Open **My Classes** to view subjects for your class. Open lessons, complete them and take practice quizzes to earn points and improve progress.

### AI Tutor

Open **AI Tutor** to:

- Ask academic questions
- Solve step-by-step maths problems
- Explain concepts
- Create a study plan
- Upload an image question
- Use voice input and text-to-speech

Use `New chat` to clear visible conversation history.

![AI Tutor](docs/screenshots/05-ai-tutor.png)

### Progress

Open **Progress** to view learning time, quiz performance, subject mastery, retention and improvement suggestions.

![Progress tracking](docs/screenshots/06-progress.png)

### Assignments and Quizzes

- Open **Assignments** to view and submit work.
- Open **Tests & Quizzes** to take practice or proctored quizzes.
- Complete lessons and quizzes to earn points and certificates.

### Forum and Live Classes

- Use **Forum** to post questions and replies.
- Join study groups.
- Open **Live Classes** for scheduled sessions, polls and chat.

### Rewards and Certificates

- Open **Rewards** to view points, badges and the leaderboard.
- Open **Certificates** after satisfying course completion requirements.

## 6. Teacher Guide

Log in as `teacher` / `teacher123`.

Available tools:

- `/teach` - course and lesson management
- Create and edit courses and quizzes
- Add quiz questions
- Create assignments and grade submissions
- Schedule and conduct live classes
- View student analytics and risk rankings
- Publish announcements and resources

## 7. Parent Guide

Log in as `parent` / `parent123`.

The parent account is linked to Aarav Kumar (`student`). It can view:

- Child progress
- Attendance
- Quiz results
- Assignment results
- AI risk indicators
- Messages with teachers

## 8. Admin Guide

Log in as `admin` / `admin123`.

The admin account can manage:

- Users and roles
- AI activity logs
- ML Insights and model metrics
- Platform analytics
- Platform reports

## 9. Available Course Levels

### School Education

- Class 1-5: Mathematics, English, Hindi, EVS, General Knowledge, Computer Science
- Class 6-8: Mathematics, Science, English, Hindi, Social Science, Computer Science
- Class 9-10: Mathematics, Science, English, Hindi, Social Science, Computer Science, Information Technology
- Class 11-12: Science, Commerce and Humanities subjects

### Higher Education

- Bachelor programmes
- Postgraduate and master’s programmes
- Professional programmes
- UPSC and CA/CS preparation
- Engineering, Science, Commerce, Arts, Law, Healthcare and Design

## 10. AI Tutor Configuration

The tutor works with its built-in knowledge and maths engine without an external key. For general conversational AI, configure these Render environment variables:

```text
AI_API_KEY=<provider-api-key>
AI_API_BASE=https://api.openai.com/v1
AI_MODEL=gpt-4o-mini
```

Do not publish API keys in GitHub or screenshots. Add secrets only inside Render Environment Variables.

## 11. Troubleshooting

### The page takes time to open

Render free instances sleep after inactivity. Wait 30-50 seconds for the first request.

### Demo login says invalid credentials

Confirm the spelling and password. The student accounts `student2` through `student6` also use `student123`.

### Courses or users show zero

Redeploy with the updated app or restart the service. The app automatically seeds an empty database.

### Google/Facebook login does not work

OAuth credentials have not been configured. Use a demo username and password instead.

### Password reset email is not received

SMTP credentials are required. Reset links may appear in server logs in debug/local mode.

## 12. Security Notes

- Change demo passwords before real public use.
- Set a strong `SECRET_KEY` on Render.
- Use PostgreSQL instead of ephemeral SQLite for durable production data.
- Do not expose API keys or payment credentials.
- Treat proctoring and AI predictions as decision-support tools, not proof of misconduct.

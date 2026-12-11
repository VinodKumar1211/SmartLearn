"""Static knowledge shared by dataset generation, DB seeding and the chatbot.

Everything here is plain data so the same course catalogue (and course ids) is used by
the recommender dataset, the trained models and the seeded database.
"""

# --------------------------------------------------------------------------- catalogue
BAND_OF = lambda c: ("primary" if c <= 5 else "middle" if c <= 8 else "secondary" if c <= 10
                     else "senior" if c <= 12 else "higher")

SUBJECTS_BY_CLASS = {}
for c in range(1, 6):
    SUBJECTS_BY_CLASS[c] = ["Mathematics", "English", "Hindi", "EVS", "General Knowledge", "Computer Science"]
for c in (6, 7, 8):
    SUBJECTS_BY_CLASS[c] = ["Mathematics", "Science", "English", "Hindi", "Social Science", "Computer Science"]
for c in (9, 10):
    SUBJECTS_BY_CLASS[c] = ["Mathematics", "Science", "English", "Hindi", "Social Science", "Computer Science", "Information Technology"]
SUBJECTS_BY_CLASS[11] = [
    "Physics", "Chemistry", "Mathematics", "Biology", "Computer Science", "English",
    "Economics", "Accountancy", "Business Studies", "History", "Political Science", "Geography"
]
SUBJECTS_BY_CLASS[12] = [
    "Physics", "Chemistry", "Mathematics", "Biology", "Computer Science", "English",
    "Economics", "Accountancy", "Business Studies", "History", "Political Science", "Geography"
]
SUBJECTS_BY_CLASS[13] = ["Python Programming", "Data Structures", "Machine Learning",
                         "Database Systems", "Engineering Mathematics"]

SKILL_COURSES = [
    ("Python for Beginners", "Programming", "Beginner", "python,coding,programming,basics"),
    ("Web Development Basics", "Programming", "Beginner", "html,css,javascript,web"),
    ("Data Science Basics", "Data", "Intermediate", "data,statistics,python,analysis"),
    ("Public Speaking", "Soft Skills", "Beginner", "speech,confidence,presentation"),
    ("Time Management", "Soft Skills", "Beginner", "planning,productivity,habits"),
    ("Communication Skills", "Soft Skills", "Beginner", "english,speaking,writing"),
    ("Digital Literacy", "Technology", "Beginner", "computer,internet,safety"),
    ("Excel Mastery", "Technology", "Intermediate", "spreadsheet,formulas,data"),
    ("Critical Thinking", "Soft Skills", "Intermediate", "logic,reasoning,problem solving"),
    ("Entrepreneurship 101", "Career", "Beginner", "business,startup,finance"),
]

INDIAN_BACHELOR_COURSES = [
    ("B.Tech - Computer Science & Engineering", "Engineering", "B.Tech CSE, data structures, algorithms, operating systems, software engineering"),
    ("B.Tech - Artificial Intelligence & Data Science", "Engineering", "AI fundamentals, Python, machine learning, data engineering, AI ethics"),
    ("B.E. - Mechanical Engineering", "Engineering", "engineering drawing, thermodynamics, manufacturing, machine design, CAD"),
    ("B.E. - Civil Engineering", "Engineering", "surveying, structural engineering, geotechnics, concrete technology, construction management"),
    ("B.Sc. - Computer Science", "Science", "programming, databases, computer networks, operating systems, web technologies"),
    ("B.Sc. - Data Science", "Science", "statistics, Python, SQL, data visualisation, predictive analytics"),
    ("BCA - Bachelor of Computer Applications", "Computer Applications", "C, Java, Python, DBMS, web development, mobile applications"),
    ("B.Com. - Accounting and Finance", "Commerce", "financial accounting, corporate accounting, taxation, auditing, banking"),
    ("BBA - Bachelor of Business Administration", "Management", "management principles, marketing, human resources, operations, business law"),
    ("B.A. - Economics", "Arts", "microeconomics, macroeconomics, econometrics, public economics, Indian economy"),
    ("B.A. - Psychology", "Arts", "developmental psychology, cognition, research methods, counselling, clinical psychology"),
    ("LL.B. - Bachelor of Laws", "Law", "constitutional law, criminal law, civil law, contract law, legal drafting"),
    ("B.Sc. - Nursing", "Healthcare", "anatomy, physiology, nursing foundations, community health, clinical practice"),
    ("Bachelor of Design (B.Des)", "Design", "design fundamentals, visual communication, typography, UX, portfolio development"),
]

INDIAN_PROFESSIONAL_COURSES = [
    ("Chartered Accountancy (CA) Foundation", "Finance", "accounting, business law, quantitative aptitude, economics"),
    ("Company Secretary (CS) Executive", "Corporate Law", "company law, securities law, governance, compliance, taxation"),
    ("Full Stack Web Development", "Technology", "HTML, CSS, JavaScript, React, APIs, databases, deployment"),
    ("Data Analyst with Python", "Technology", "Excel, SQL, Python, pandas, statistics, Power BI"),
    ("Digital Marketing Professional", "Marketing", "SEO, social media, content marketing, paid ads, analytics"),
    ("Cloud and DevOps Engineer", "Technology", "Linux, networking, cloud platforms, Docker, Kubernetes, CI/CD"),
    ("Cyber Security Analyst", "Technology", "network security, ethical hacking, cryptography, incident response, SOC operations"),
    ("UPSC Civil Services Preparation", "Civil Services", "Indian polity, economy, history, geography, ethics, answer writing"),
]

INDIAN_POSTGRADUATE_COURSES = [
    ("M.Tech - Computer Science & Engineering", "Engineering", "advanced algorithms, distributed systems, research methods, thesis"),
    ("M.Tech - Artificial Intelligence", "Engineering", "deep learning, NLP, computer vision, reinforcement learning, AI research"),
    ("M.Tech - Data Science", "Engineering", "big data, machine learning, statistical modelling, data platforms"),
    ("M.E. - Civil Engineering", "Engineering", "advanced structures, transportation systems, environmental engineering, project research"),
    ("M.E. - Mechanical Engineering", "Engineering", "advanced manufacturing, thermal systems, robotics, CAD/CAE, dissertation"),
    ("M.Sc. - Computer Science", "Science", "advanced programming, algorithms, AI, cloud computing, research project"),
    ("M.Sc. - Data Science", "Science", "multivariate statistics, ML, big data analytics, data visualisation, dissertation"),
    ("MCA - Master of Computer Applications", "Computer Applications", "advanced Java, .NET, software architecture, web systems, project development"),
    ("MBA - Master of Business Administration", "Management", "strategy, finance, marketing, human resources, operations, entrepreneurship"),
    ("M.Com. - Accounting and Finance", "Commerce", "advanced accounting, financial management, taxation, corporate finance, auditing"),
    ("M.A. - English", "Arts", "literary theory, Indian literature, linguistics, criticism, research writing"),
    ("M.A. - Economics", "Arts", "advanced econometrics, international economics, development economics, policy analysis"),
    ("M.A. - Psychology", "Arts", "clinical psychology, organisational behaviour, neuropsychology, counselling, research"),
    ("LL.M. - Master of Laws", "Law", "constitutional law, international law, corporate law, legal research, dissertation"),
    ("M.Sc. - Nursing", "Healthcare", "advanced clinical nursing, nursing education, research, healthcare leadership"),
    ("M.Des. - Master of Design", "Design", "design research, UX strategy, interaction design, design systems, final project"),
    ("Ph.D. - Research Studies", "Research", "research methodology, literature review, academic writing, proposal design, thesis"),
]

# chapter -> key ideas (title|idea1;idea2;idea3)
CHAPTERS = {
    ("Mathematics", "primary"): [
        "Numbers and Counting|place value;comparing numbers;skip counting",
        "Addition and Subtraction|carrying and borrowing;word problems;mental maths",
        "Multiplication Tables|repeated addition;tables up to 12;patterns",
        "Shapes and Measurement|2D and 3D shapes;length and weight;telling time"],
    ("Mathematics", "middle"): [
        "Fractions and Decimals|equivalent fractions;operations;decimal place value",
        "Ratio and Percentage|ratio and proportion;percent of a quantity;profit and loss",
        "Algebra Basics|variables;simple equations;expressions",
        "Geometry and Mensuration|angles and triangles;perimeter and area;volume"],
    ("Mathematics", "secondary"): [
        "Real Numbers and Polynomials|Euclid's lemma;zeros of a polynomial;factorisation",
        "Linear and Quadratic Equations|substitution and elimination;quadratic formula;nature of roots",
        "Trigonometry|sin cos tan;standard angles;identities",
        "Statistics and Probability|mean median mode;probability of events;data interpretation"],
    ("Mathematics", "senior"): [
        "Relations and Functions|domain and range;types of functions;inverse functions",
        "Calculus: Limits and Derivatives|limits;rules of differentiation;applications",
        "Matrices and Determinants|matrix operations;determinants;inverse of a matrix",
        "Probability and Statistics|conditional probability;Bayes theorem;distributions"],
    ("English", "primary"): [
        "Alphabets and Phonics|letter sounds;blending;simple words",
        "Nouns and Verbs|naming words;action words;simple sentences",
        "Reading Short Stories|comprehension;new vocabulary;moral of the story"],
    ("English", "middle"): [
        "Parts of Speech|nouns pronouns adjectives;verbs and adverbs;prepositions",
        "Tenses|present past future;continuous forms;perfect forms",
        "Comprehension and Writing|reading passages;paragraph writing;letters"],
    ("English", "secondary"): [
        "Grammar: Voice and Narration|active and passive voice;direct and indirect speech;modals",
        "Prose and Poetry Analysis|theme and tone;figures of speech;character study",
        "Formal Writing|letters and emails;articles;reports"],
    ("English", "senior"): [
        "Reading Comprehension|critical reading;inference and context;passage analysis",
        "Advanced Grammar and Usage|clauses;reported speech;formal vocabulary",
        "Literature Analysis|themes and characters;poetry techniques;comparative study",
        "Writing for Examinations|notices and reports;editorials;formal letters"],
    ("EVS", "primary"): [
        "Plants and Animals|parts of a plant;habitats;food chains",
        "Water and Air|sources of water;saving water;clean air",
        "Our Community|family and neighbours;helpers around us;safety rules"],
    ("Science", "middle"): [
        "Matter and Materials|states of matter;changes;mixtures and separation",
        "Light, Heat and Sound|reflection;transfer of heat;sound waves",
        "Living World|cells;nutrition in plants;respiration"],
    ("Science", "secondary"): [
        "Chemical Reactions|balancing equations;types of reactions;acids bases salts",
        "Motion and Force|Newton's laws;speed and velocity;gravitation",
        "Life Processes|digestion;respiration;transportation",
        "Electricity and Magnetism|Ohm's law;circuits;magnetic effect of current"],
    ("Social Science", "middle"): [
        "Early Civilisations|river valley civilisations;trade;culture",
        "Our Earth and Climate|latitudes and longitudes;climate zones;natural resources",
        "Government and Citizenship|democracy;rights and duties;local government"],
    ("Social Science", "secondary"): [
        "Nationalism in India|freedom movement;Gandhian movements;key leaders",
        "Resources and Development|types of resources;sustainable development;land use",
        "Democratic Politics|power sharing;federalism;political parties"],
    ("Physics", "senior"): [
        "Kinematics and Laws of Motion|equations of motion;projectile motion;Newton's laws",
        "Work, Energy and Power|work-energy theorem;conservation of energy;collisions",
        "Electrostatics and Current|Coulomb's law;electric field;Kirchhoff's laws",
        "Optics and Modern Physics|ray optics;wave optics;photoelectric effect"],
    ("Chemistry", "senior"): [
        "Atomic Structure and Periodicity|quantum numbers;electronic configuration;periodic trends",
        "Chemical Bonding|ionic and covalent bonds;VSEPR theory;hybridisation",
        "Thermodynamics and Equilibrium|enthalpy;entropy;Le Chatelier's principle",
        "Organic Chemistry Basics|IUPAC naming;isomerism;reaction mechanisms"],
    ("Biology", "senior"): [
        "Cell Structure and Function|cell organelles;cell cycle;biomolecules",
        "Genetics and Evolution|Mendel's laws;DNA replication;natural selection",
        "Human Physiology|digestive system;circulatory system;neural control",
        "Ecology|ecosystems;biodiversity;environmental issues"],
    ("Computer Science", "senior"): [
        "Python Fundamentals|variables and types;control flow;functions",
        "Data Structures|lists and dictionaries;stacks and queues;searching and sorting",
        "Databases and SQL|tables and keys;SELECT queries;joins",
        "Computer Networks|IP addressing;protocols;network security"],
    ("Python Programming", "higher"): [
        "Syntax and Data Types|variables;strings;collections",
        "Functions and OOP|functions;classes;inheritance",
        "Files and Modules|file I/O;modules;exceptions"],
    ("Data Structures", "higher"): [
        "Arrays and Linked Lists|array operations;singly linked lists;complexity",
        "Trees and Graphs|binary trees;traversals;BFS and DFS",
        "Sorting and Hashing|quick sort;merge sort;hash tables"],
    ("Machine Learning", "higher"): [
        "Supervised Learning|regression;classification;evaluation metrics",
        "Unsupervised Learning|k-means;PCA;anomaly detection",
        "Neural Networks|perceptron;backpropagation;overfitting"],
    ("Database Systems", "higher"): [
        "Relational Model|keys;ER diagrams;normalisation",
        "SQL in Depth|joins;aggregation;subqueries",
        "Transactions|ACID properties;concurrency;indexing"],
    ("Engineering Mathematics", "higher"): [
        "Linear Algebra|vector spaces;eigenvalues;matrix decomposition",
        "Differential Equations|first order ODEs;second order ODEs;Laplace transform",
        "Probability and Statistics|random variables;hypothesis testing;regression"],
}

# Grade-band syllabus additions for subjects used in the Indian school catalogue.
GRADE_SYLLABUS = {
    ("Hindi", "primary"): [
        "Hindi Varna and Sabd|swar and vyanjan;matras;simple words",
        "Hindi Padhna and Likha|word reading;short sentences;handwriting",
        "Kahani and Kavita|story comprehension;rhymes;new vocabulary",
        "Simple Writing|picture description;greetings;short passages"],
    ("Hindi", "middle"): [
        "Vyakaran|parts of speech;sandhi and samas;tenses",
        "Padya and Gadya|poetry comprehension;prose summary;literary devices",
        "Hindi Lekhan|letter writing;paragraphs;essay and report writing",
        "Bharatiya Sahitya|authors and poets;themes;folk literature"],
    ("Hindi", "secondary"): [
        "Hindi Vyakaran|word formation;sentence structure;error correction",
        "Sahitya Text|prose and poetry analysis;character and theme;context",
        "Rachnatmak Lekhan|formal letter;article;notice;story writing",
        "Mulyankan|comprehension;grammar practice;sample question solving"],
    ("Hindi", "senior"): [
        "Aadhunik Hindi Sahitya|prose and poetry movements;major writers;critical study",
        "Hindi Bhasha|language registers;semantics;translation;usage",
        "Media and Functional Hindi|patrakarita;advertising;official correspondence",
        "Lekhan and Anuvad|essay;review;report;translation and editing"],
    ("General Knowledge", "primary"): [
        "My World|family;school;neighbourhood;community helpers",
        "Plants and Animals|common species;habitats;care and safety",
        "India and the World|national symbols;continents;famous landmarks",
        "Current Awareness|seasons;festivals;good habits;simple news"],
    ("General Knowledge", "middle"): [
        "India and Government|states and capitals;constitution;democratic institutions",
        "Science and Technology|inventions;space;health and environment",
        "Sports and Culture|games;awards;arts;heritage;famous personalities",
        "Current Affairs|national news;international organisations;facts and analysis"],
    ("Computer Science", "primary"): [
        "Computer Basics|parts of a computer;keyboard;mouse;safety",
        "Using Applications|paint;word processor;simple presentations",
        "Internet Awareness|safe browsing;searching;online etiquette",
        "Computational Thinking|patterns;sequencing;simple algorithms"],
    ("Computer Science", "middle"): [
        "Digital Literacy|files and folders;office tools;cyber safety",
        "Visual Programming|blocks;events;loops;conditionals",
        "Introduction to Python|variables;input and output;basic loops",
        "Data and Networks|data tables;internet;network safety"],
    ("Computer Science", "secondary"): [
        "Python Programming|data types;functions;strings;lists;file handling",
        "Data Structures|stack;queue;dictionary;sorting and searching",
        "Database Concepts|tables and keys;SQL queries;data handling",
        "Computer Networks|Internet;protocols;cyber security;digital footprint"],
    ("Information Technology", "middle"): [
        "ICT Fundamentals|computer components;operating systems;digital tools",
        "Digital Documentation|formatting;styles;tables;print setup",
        "Electronic Spreadsheets|cells;formulas;charts;sorting",
        "Safe and Ethical Computing|passwords;privacy;copyright;cybercrime"],
    ("Information Technology", "secondary"): [
        "Digital Documentation|advanced formatting;templates;references",
        "Spreadsheets for Data|functions;what-if analysis;charts;filters",
        "Database Management|forms;queries;reports;database relationships",
        "Web and Employability Skills|HTML;communication;self-management;entrepreneurship"],
    ("Information Technology", "senior"): [
        "Python and Programming|classes;libraries;file processing;exceptions",
        "Database Management|relational model;SQL;transactions;normalisation",
        "Computer Networks|network models;IP addressing;web and security",
        "Society and Emerging Tech|AI;data privacy;e-waste;open source"],
    ("Economics", "senior"): [
        "Introductory Microeconomics|consumer behaviour;production;cost and revenue",
        "Market and Competition|perfect competition;market supply;market equilibrium",
        "Introductory Macroeconomics|national income;money and banking;government budget",
        "Indian Economy|development;poverty;employment;infrastructure;globalisation"],
    ("Accountancy", "senior"): [
        "Accounting Principles|accounting concepts;journal and ledger;trial balance",
        "Financial Statements|trading account;profit and loss;balance sheet",
        "Partnership Accounts|admission;retirement;dissolution;goodwill",
        "Company Accounts|share capital;debentures;cash flow analysis"],
    ("Business Studies", "senior"): [
        "Nature and Purpose of Business|forms of organisation;trade;industry;services",
        "Management Principles|planning;organising;staffing;directing;controlling",
        "Business Finance and Marketing|financial decisions;marketing mix;consumer protection",
        "Entrepreneurship and Startups|business planning;funding;innovation;small enterprise"],
    ("History", "senior"): [
        "Ancient and Medieval India|civilisations;empires;culture;religious movements",
        "Modern India|colonialism;revolt of 1857;national movement;partition",
        "World History|industrialisation;revolutions;world wars;cold war",
        "Archaeology and Historical Sources|sources;dating;historiography;heritage"],
    ("Political Science", "senior"): [
        "Indian Constitution|rights;federalism;parliament;judiciary",
        "Political Institutions|elections;executive;legislature;political parties",
        "Indian Political Thought|nationalism;secularism;development;international relations",
        "Global Politics|cold war;UN;security;human rights;globalisation"],
    ("Geography", "senior"): [
        "Physical Geography|geomorphology;climatology;oceanography;biosphere",
        "Human Geography|population;settlements;migration;economic activities",
        "Indian Geography|physiography;resources;agriculture;industries;transport",
        "Geographical Skills|maps;remote sensing;field survey;data representation"],
}
CHAPTERS.update(GRADE_SYLLABUS)

SKILL_CHAPTERS = [
    "Introduction|why this skill matters;setting goals;overview",
    "Core Techniques|key methods;worked examples;common mistakes",
    "Practice and Application|exercises;real-life case;self-assessment"]


def build_catalog():
    """Return list of dict courses (id = position + 1)."""
    out = []
    for c in range(1, 14):
        for s in SUBJECTS_BY_CLASS[c]:
            band = BAND_OF(c)
            chs = CHAPTERS.get((s, band)) or CHAPTERS.get((s, "secondary" if band in ("middle",) else band)) \
                or next((v for (sub, b), v in CHAPTERS.items() if sub == s), [])
            if not chs:
                chs = [
                    f"Introduction to {s}|core concepts;basic terminology;course overview",
                    f"Core Areas of {s}|major topics;key principles;worked examples",
                    f"Applications of {s}|real-world use;case studies;problem solving",
                    f"Revision and Assessment|important ideas;practice questions;exam preparation"]
            label = "Higher Education" if c == 13 else f"Class {c}"
            out.append(dict(
                title=f"{s} - {label}", subject=s, class_level=c, category="Academics",
                level={"primary": "Beginner", "middle": "Beginner", "secondary": "Intermediate",
                       "senior": "Advanced", "higher": "Advanced"}[band],
                tags=",".join([s.lower(), band, label.lower()] + [x.split("|")[0].lower() for x in chs]),
                description=f"{s} for {label}: " + ", ".join(x.split("|")[0] for x in chs) + ".",
                chapters=chs))
    for t, cat, lvl, tags in SKILL_COURSES:
        out.append(dict(title=t, subject=cat, class_level=0, category="Skills", level=lvl, tags=tags,
                        description=f"{t}: a practical skill course covering {tags.replace(',', ', ')}.",
                        chapters=SKILL_CHAPTERS))

    professional_chapters = [
        "Foundations|core concepts;fundamental terminology;curriculum overview",
        "Core Subjects|major topics;industry standards;practical applications",
        "Applied Learning|case studies;hands-on projects;professional tools",
        "Exam and Career Preparation|assessment strategy;interview preparation;career pathways"]
    for title, subject, topics in INDIAN_BACHELOR_COURSES:
        out.append(dict(title=title, subject=subject, class_level=13, category="Bachelor",
                        level="Advanced", tags=f"india,bachelor,{subject.lower()},{topics.lower()}",
                        description=f"{title}: an Indian undergraduate course covering {topics}.",
                        chapters=professional_chapters))
    for title, subject, topics in INDIAN_PROFESSIONAL_COURSES:
        out.append(dict(title=title, subject=subject, class_level=13, category="Professional",
                        level="Advanced", tags=f"india,professional,{subject.lower()},{topics.lower()}",
                        description=f"{title}: a career-focused professional programme covering {topics}.",
                        chapters=professional_chapters))
    for title, subject, topics in INDIAN_POSTGRADUATE_COURSES:
        out.append(dict(title=title, subject=subject, class_level=13, category="Postgraduate",
                        level="Advanced", tags=f"india,postgraduate,masters,{subject.lower()},{topics.lower()}",
                        description=f"{title}: an Indian postgraduate programme covering {topics}.",
                        chapters=professional_chapters))
    for i, c in enumerate(out, 1):
        c["id"] = i
    return out


# --------------------------------------------------------------------------- chatbot intents
INTENTS = {
    "greeting": (["hello", "hi", "hey", "good morning", "good evening", "hi there", "hello smartlearn", "namaste"],
                 ["Hello! I'm your SmartLearn AI Tutor. Ask me a doubt, a maths problem, or how to use the platform."]),
    "goodbye": (["bye", "goodbye", "see you later", "talk to you soon", "i am leaving", "good night", "catch you later"],
                ["Goodbye! Keep learning - see you soon."]),
    "thanks": (["thanks", "thank you", "thanks a lot", "that was helpful", "great help", "appreciate it", "awesome thanks"],
               ["You're welcome! Anything else I can help with?"]),
    "help": (["help", "what can you do", "how can you help me", "what are your features", "i need assistance", "show me what you can do"],
             ["I can answer academic doubts, solve equations step by step, recommend courses, explain how to use quizzes, assignments, certificates and more. Try: 'solve 2x + 3 = 11'."]),
    "enroll": (["how do i enroll in a course", "join a course", "how to register for a class", "enrol me in a course", "where can i find courses to join", "how to start a new course"],
               ["Open Courses from the menu, pick a course and press Enroll. Your class-wise subjects are under My Classes."]),
    "password": (["i forgot my password", "reset my password", "how to change password", "cannot login password wrong", "password recovery", "lost my password"],
                 ["Use 'Forgot password' on the login page - you'll receive a reset link. You can also change it in Settings."]),
    "find_courses": (["recommend a course", "which course should i take", "suggest something to learn", "what should i study next", "best course for me", "give me course recommendations"],
                     ["Check Learning Path - the AI recommender suggests courses based on your performance and interests."]),
    "progress": (["how is my progress", "show my performance", "how am i doing", "my study stats", "what is my score", "track my learning", "show my analytics"],
                 ["See Progress Tracking for time spent, subject mastery, weak areas and retention. The Dashboard has quick charts."]),
    "quiz_help": (["how do quizzes work", "i want to take a test", "practice quiz help", "what is a proctored test", "how is the quiz graded", "timed test rules"],
                  ["Open Tests & Quizzes. Practice quizzes are untimed hints-friendly; proctored tests are timed and use webcam and tab monitoring for integrity."]),
    "assignment_help": (["how to submit assignment", "where are my assignments", "upload homework", "assignment deadline help", "how are assignments graded", "plagiarism check"],
                        ["Go to Assignments, open one and submit text or a file. A plagiarism check runs automatically and your teacher adds marks and feedback."]),
    "certificate": (["how do i get a certificate", "download my certificate", "verify certificate", "certificate for course completion", "qr code certificate"],
                    ["Complete all lessons of a course and score at least 50% in its quizzes, then claim it under Certificates. Each has a QR code for verification."]),
    "points": (["how do i earn points", "what are badges", "show leaderboard", "redeem my points", "xp and rewards", "gamification info"],
               ["You earn points for lessons, quizzes, streaks and forum help. Check Rewards to redeem and see the leaderboard."]),
    "deadline": (["what are my deadlines", "upcoming assignments due", "when is my next test", "pending work", "what is due this week"],
                 ["Your Dashboard lists upcoming deadlines and pending assignments."]),
    "live_class": (["how to join live class", "when is the next live session", "where are recorded classes", "raise hand in class", "live poll help", "whiteboard help"],
                   ["Open Live Classes. Join a live session to use video, whiteboard, hand-raise and polls; past sessions have recordings."]),
    "forum": (["how do i ask a question in forum", "discussion board", "join a study group", "post a doubt to peers", "popular topics in forum"],
              ["The Discussion Forum lets you post questions, answer peers and join study groups."]),
    "settings": (["enable dark mode", "change font size", "dyslexia friendly font", "accessibility options", "change my language", "notification settings", "update my profile"],
                 ["Open Settings for dark mode, dyslexia-friendly font, font size, language and notifications."]),
    "parent": (["how can parents track progress", "parent portal login", "link my child account", "attendance for parents", "contact teacher as a parent"],
               ["Parents register with the Parent role and enter the child's student code. They can then see progress, attendance and message teachers."]),
    "files": (["upload my notes", "how much storage do i have", "file manager help", "connect google drive", "save study material"],
              ["File Manager lets you upload, organise and track storage. You can also attach Google Drive, Dropbox or OneDrive links."]),
    "materials": (["where are the study materials", "download pdf notes", "ncert books", "offline study material", "video lessons"],
                  ["Study Materials has NCERT links, PDFs and videos for your class, with a download option."]),
    "tech_issue": (["the site is not loading", "video not playing", "i found a bug", "page error", "webcam not working in test", "app is slow"],
                   ["Sorry about that. Try refreshing, check camera permission for proctored tests, and use Contact to report the issue."]),
    "study_tips": (["give me study tips", "how to study effectively", "how to remember what i learn", "best way to revise", "how to concentrate while studying", "tips for exams"],
                   ["Try active recall, spaced repetition and 25-minute focus sessions with 5-minute breaks. Practice quizzes are great for recall."]),
    "motivation": (["i feel like giving up", "i am not motivated", "studying is boring", "i am losing interest", "i keep procrastinating", "i feel demotivated"],
                   ["Small steps count. Pick one 20-minute task today - progress, streaks and badges will build momentum. You've got this!"]),
    "exam_stress": (["i am scared of exams", "exam anxiety", "i am very stressed", "too much pressure", "i cannot sleep before test", "nervous about results"],
                    ["Exam nerves are common. Plan short revision blocks, sleep well, and take mock quizzes. If stress feels overwhelming, talk to a teacher or someone you trust."]),
    "time_management": (["how to plan my day", "make me a timetable", "manage my study time", "schedule for exams", "curriculum planner help"],
                        ["Use the Curriculum Planner under Learning Path to add daily study tasks, or let the AI generate a plan from your weak topics."]),
    "tutor_math": (["solve equation", "help me with algebra", "calculate this", "step by step solution", "solve for x", "math problem help"],
                   ["Type the problem, e.g. 'solve 3x - 5 = 10' or 'what is 15% of 240', and I'll show the steps."]),
    "feedback": (["i want to give feedback", "suggest a feature", "rate this platform", "report a problem with a lesson", "contact the team"],
                 ["Use the feedback form on any lesson or the Contact page - we read every message."]),
    "about": (["what is smartlearn", "who made this platform", "tell me about this app", "is this platform free", "what is this website"],
              ["SmartLearn is an AI powered e-learning platform with adaptive learning, AI tutoring, analytics, quizzes and more."]),
}

# --------------------------------------------------------------------------- knowledge base Q&A
KB = [
    ("Mathematics", "what is a prime number", "A prime number is a natural number greater than 1 whose only divisors are 1 and itself, e.g. 2, 3, 5, 7, 11."),
    ("Mathematics", "what is the pythagorean theorem", "In a right-angled triangle, the square of the hypotenuse equals the sum of the squares of the other two sides: a^2 + b^2 = c^2."),
    ("Mathematics", "what is the area of a circle", "Area = pi x r^2, where r is the radius."),
    ("Mathematics", "what is the circumference of a circle", "Circumference = 2 x pi x r."),
    ("Mathematics", "what is the quadratic formula", "For ax^2 + bx + c = 0, x = (-b +/- sqrt(b^2 - 4ac)) / (2a)."),
    ("Mathematics", "what is the discriminant", "D = b^2 - 4ac. D>0: two real roots, D=0: one repeated root, D<0: no real roots."),
    ("Mathematics", "what is a derivative", "A derivative measures the instantaneous rate of change of a function: f'(x) = lim h->0 (f(x+h) - f(x))/h."),
    ("Mathematics", "what is an integral", "An integral accumulates quantities such as area under a curve; it is the reverse process of differentiation."),
    ("Mathematics", "what is mean median and mode", "Mean is the average, median is the middle value when sorted, and mode is the most frequent value."),
    ("Mathematics", "what is probability", "Probability = favourable outcomes / total outcomes, a number between 0 and 1."),
    ("Mathematics", "what is the sum of angles in a triangle", "The angles of a triangle add up to 180 degrees."),
    ("Mathematics", "what is lcm and hcf", "LCM is the smallest common multiple of numbers; HCF (GCD) is the largest number dividing all of them. LCM x HCF = product of two numbers."),
    ("Mathematics", "what is sin cos and tan", "In a right triangle: sin = opposite/hypotenuse, cos = adjacent/hypotenuse, tan = opposite/adjacent."),
    ("Mathematics", "what is a fraction", "A fraction a/b represents a parts out of b equal parts of a whole."),
    ("Mathematics", "what is simple interest", "Simple interest SI = (P x R x T) / 100, where P is principal, R rate per year and T time in years."),
    ("Mathematics", "what is compound interest", "Amount A = P(1 + R/100)^T; compound interest = A - P."),
    ("Mathematics", "what is a matrix", "A matrix is a rectangular arrangement of numbers in rows and columns, used for linear transformations and solving systems of equations."),
    ("Physics", "what is newton's first law", "An object stays at rest or in uniform motion unless acted on by a net external force (law of inertia)."),
    ("Physics", "what is newton's second law", "Force equals mass times acceleration: F = m x a."),
    ("Physics", "what is newton's third law", "For every action there is an equal and opposite reaction."),
    ("Physics", "what is velocity", "Velocity is the rate of change of displacement with time; it has magnitude and direction."),
    ("Physics", "what is acceleration", "Acceleration is the rate of change of velocity with time, measured in m/s^2."),
    ("Physics", "what is ohm's law", "V = I x R: voltage across a conductor is proportional to the current through it at constant temperature."),
    ("Physics", "what is kinetic energy", "Kinetic energy = 1/2 m v^2, the energy of a body due to its motion."),
    ("Physics", "what is potential energy", "Gravitational potential energy = m g h, the energy stored due to position."),
    ("Physics", "what is the speed of light", "About 3 x 10^8 metres per second in vacuum."),
    ("Physics", "what is gravity", "Gravity is the force of attraction between masses. On Earth it gives free-fall acceleration g of about 9.8 m/s^2."),
    ("Physics", "what is work", "Work = force x displacement x cos(theta); measured in joules."),
    ("Physics", "what is power", "Power is the rate of doing work: P = W / t, measured in watts."),
    ("Physics", "what is refraction", "Refraction is the bending of light when it passes from one medium to another because its speed changes."),
    ("Chemistry", "what is an atom", "An atom is the smallest unit of an element, made of protons and neutrons in the nucleus and electrons around it."),
    ("Chemistry", "what is the periodic table", "A table arranging elements by increasing atomic number so that elements with similar properties fall in the same group."),
    ("Chemistry", "what is an acid", "An acid releases H+ ions in water, tastes sour and turns blue litmus red; pH below 7."),
    ("Chemistry", "what is a base", "A base releases OH- ions in water, feels soapy and turns red litmus blue; pH above 7."),
    ("Chemistry", "what is ph", "pH measures acidity: 7 is neutral, below 7 acidic, above 7 basic."),
    ("Chemistry", "what is a chemical reaction", "A process in which substances (reactants) change into new substances (products) with different properties."),
    ("Chemistry", "what is an ionic bond", "A bond formed by transfer of electrons from a metal to a non-metal, giving oppositely charged ions that attract."),
    ("Chemistry", "what is a covalent bond", "A bond formed by sharing of electron pairs between atoms."),
    ("Chemistry", "what is the chemical formula of water", "H2O - two hydrogen atoms bonded to one oxygen atom."),
    ("Chemistry", "what is an isotope", "Atoms of the same element with the same number of protons but different numbers of neutrons."),
    ("Biology", "what is photosynthesis", "Plants make glucose from carbon dioxide and water using sunlight: 6CO2 + 6H2O -> C6H12O6 + 6O2."),
    ("Biology", "what is a cell", "The cell is the basic structural and functional unit of life."),
    ("Biology", "what is dna", "DNA is the molecule that carries genetic information, shaped as a double helix of nucleotides."),
    ("Biology", "what is the function of mitochondria", "Mitochondria release energy (ATP) from food through cellular respiration - the powerhouse of the cell."),
    ("Biology", "what is respiration", "Respiration releases energy from glucose; aerobic respiration uses oxygen and produces CO2, water and ATP."),
    ("Biology", "what is a food chain", "A sequence showing how energy passes from producers to herbivores to carnivores."),
    ("Biology", "what is evolution", "Gradual change in the inherited traits of populations over generations, driven largely by natural selection."),
    ("Biology", "what is the function of the heart", "The heart pumps blood through the body, delivering oxygen and nutrients and removing wastes."),
    ("Biology", "what is a gene", "A gene is a segment of DNA that codes for a protein or a trait."),
    ("Computer Science", "what is an algorithm", "An algorithm is a finite, step-by-step set of instructions for solving a problem."),
    ("Computer Science", "what is python", "Python is a high-level, readable programming language widely used for web, data science and AI."),
    ("Computer Science", "what is a variable", "A variable is a named location in memory that stores a value which can change."),
    ("Computer Science", "what is a function in programming", "A reusable block of code that performs a task, optionally taking inputs and returning a result."),
    ("Computer Science", "what is a loop", "A loop repeats a block of code while a condition holds (for and while loops)."),
    ("Computer Science", "what is a database", "An organised collection of data that can be stored, queried and updated, e.g. with SQL."),
    ("Computer Science", "what is machine learning", "Machine learning lets computers learn patterns from data to make predictions without being explicitly programmed."),
    ("Computer Science", "what is supervised learning", "Learning from labelled examples to predict outputs, e.g. classification and regression."),
    ("Computer Science", "what is unsupervised learning", "Finding structure in unlabelled data, e.g. clustering with k-means."),
    ("Computer Science", "what is overfitting", "When a model memorises training data and performs poorly on new data. Use more data, regularisation or simpler models."),
    ("Computer Science", "what is a neural network", "A model of connected layers of artificial neurons that learns weights through backpropagation."),
    ("Computer Science", "what is an ip address", "A numerical label that identifies a device on a network."),
    ("Computer Science", "what is html", "HyperText Markup Language - the standard language for structuring web pages."),
    ("Computer Science", "what is recursion", "A function calling itself on a smaller sub-problem until a base case is reached."),
    ("Computer Science", "what is a stack", "A last-in-first-out (LIFO) data structure with push and pop operations."),
    ("Computer Science", "what is a queue", "A first-in-first-out (FIFO) data structure with enqueue and dequeue operations."),
    ("English", "what is a noun", "A noun names a person, place, thing or idea."),
    ("English", "what is a verb", "A verb expresses an action, occurrence or state of being."),
    ("English", "what is an adjective", "An adjective describes or modifies a noun."),
    ("English", "what is a metaphor", "A figure of speech that says one thing is another to suggest a likeness, e.g. 'Time is a thief'."),
    ("English", "what is a simile", "A comparison using 'like' or 'as', e.g. 'as brave as a lion'."),
    ("English", "what is the difference between active and passive voice", "In active voice the subject does the action ('Ravi wrote the letter'); in passive the subject receives it ('The letter was written by Ravi')."),
    ("English", "what is a preposition", "A word showing the relation of a noun to another word, such as in, on, at, under."),
    ("English", "what is a synonym", "A word with the same or nearly the same meaning as another word."),
    ("Social Science", "what is democracy", "A system of government in which people choose their rulers through free and fair elections."),
    ("Social Science", "who was mahatma gandhi", "Mahatma Gandhi led India's non-violent freedom struggle using satyagraha and is called the Father of the Nation."),
    ("Social Science", "what is the capital of india", "New Delhi."),
    ("Social Science", "what is the constitution", "The fundamental law of a country that sets out how it is governed and the rights and duties of citizens."),
    ("Social Science", "what are latitudes and longitudes", "Imaginary lines used to locate places: latitudes run east-west (equator = 0 degrees) and longitudes north-south (prime meridian = 0 degrees)."),
    ("Social Science", "what is climate", "The average weather pattern of a place observed over a long period, usually 30 years or more."),
    ("Social Science", "what is gdp", "Gross Domestic Product - the total value of goods and services produced in a country in a year."),
    ("EVS", "why is water important", "All living things need water for survival; it is used for drinking, farming, cleaning and keeping our bodies working."),
    ("EVS", "what is pollution", "Pollution is the addition of harmful substances to air, water or soil that harm living things."),
    ("EVS", "what is recycling", "Turning used materials like paper, glass and plastic into new products to reduce waste."),
]

# --------------------------------------------------------------------------- curated MCQs
# (subject, min_class, max_class, topic, difficulty, question, options, correct_index, explanation)
MCQ = [
    ("Science", 6, 10, "Life Processes", 1, "Which gas do plants absorb for photosynthesis?", ["Oxygen", "Carbon dioxide", "Nitrogen", "Hydrogen"], 1, "Plants take in CO2 and release oxygen."),
    ("Science", 6, 10, "Matter", 1, "What is the chemical formula of water?", ["H2O", "CO2", "O2", "NaCl"], 0, "Two hydrogen atoms and one oxygen atom."),
    ("Science", 6, 10, "Matter", 1, "Which state of matter has a fixed shape and volume?", ["Solid", "Liquid", "Gas", "Plasma"], 0, "Particles in solids are tightly packed."),
    ("Science", 6, 10, "Physics", 2, "The SI unit of force is:", ["Joule", "Newton", "Watt", "Pascal"], 1, "Force is measured in newtons (N)."),
    ("Science", 6, 10, "Physics", 2, "Speed of light in vacuum is approximately:", ["3 x 10^6 m/s", "3 x 10^8 m/s", "3 x 10^10 m/s", "3 x 10^5 m/s"], 1, "c = 3 x 10^8 m/s."),
    ("Science", 6, 10, "Chemistry", 2, "pH of a neutral solution is:", ["0", "7", "14", "1"], 1, "Neutral pH is 7."),
    ("Science", 6, 10, "Biology", 1, "Which organ pumps blood in the human body?", ["Liver", "Lungs", "Heart", "Kidney"], 2, "The heart is the pump of the circulatory system."),
    ("Science", 6, 10, "Biology", 2, "The powerhouse of the cell is the:", ["Nucleus", "Ribosome", "Mitochondria", "Golgi body"], 2, "Mitochondria produce ATP."),
    ("Science", 6, 10, "Physics", 3, "A body of mass 5 kg accelerates at 2 m/s^2. The net force is:", ["2.5 N", "7 N", "10 N", "3 N"], 2, "F = ma = 5 x 2 = 10 N."),
    ("Science", 6, 10, "Physics", 3, "Ohm's law relates:", ["V, I and R", "F, m and a", "P, V and T", "E, m and c"], 0, "V = IR."),
    ("Physics", 11, 13, "Kinematics", 2, "Which quantity is a vector?", ["Speed", "Distance", "Displacement", "Time"], 2, "Displacement has magnitude and direction."),
    ("Physics", 11, 13, "Energy", 2, "Kinetic energy of 2 kg mass moving at 3 m/s is:", ["6 J", "9 J", "18 J", "3 J"], 1, "KE = 1/2 x 2 x 9 = 9 J."),
    ("Physics", 11, 13, "Optics", 3, "Total internal reflection occurs when light travels from:", ["Rarer to denser medium", "Denser to rarer medium", "Air to vacuum", "Any medium to any medium"], 1, "It needs denser-to-rarer travel and angle above the critical angle."),
    ("Physics", 11, 13, "Electricity", 3, "Two 4 ohm resistors in parallel give:", ["8 ohm", "4 ohm", "2 ohm", "1 ohm"], 2, "1/R = 1/4 + 1/4 = 1/2, so R = 2."),
    ("Chemistry", 11, 13, "Atomic structure", 2, "The number of protons in an atom is its:", ["Mass number", "Atomic number", "Valency", "Isotope number"], 1, "Atomic number Z = protons."),
    ("Chemistry", 11, 13, "Bonding", 2, "NaCl is an example of:", ["Covalent bond", "Ionic bond", "Metallic bond", "Hydrogen bond"], 1, "Na transfers an electron to Cl."),
    ("Chemistry", 11, 13, "Equilibrium", 3, "According to Le Chatelier's principle, increasing reactant concentration shifts equilibrium:", ["Backward", "Forward", "No shift", "Stops reaction"], 1, "The system opposes the change by forming more product."),
    ("Chemistry", 11, 13, "Organic", 3, "The functional group of alcohols is:", ["-COOH", "-OH", "-CHO", "-NH2"], 1, "Alcohols contain the hydroxyl group."),
    ("Biology", 11, 13, "Cell", 1, "Which organelle contains genetic material?", ["Nucleus", "Vacuole", "Lysosome", "Ribosome"], 0, "DNA is in the nucleus."),
    ("Biology", 11, 13, "Genetics", 2, "Mendel is known as the father of:", ["Evolution", "Genetics", "Ecology", "Microbiology"], 1, "He studied pea plant inheritance."),
    ("Biology", 11, 13, "Genetics", 3, "In a monohybrid cross Tt x Tt, the phenotypic ratio is:", ["1:1", "3:1", "1:2:1", "9:3:3:1"], 1, "Three dominant to one recessive."),
    ("Computer Science", 6, 13, "Programming", 1, "Which of these is a Python data type for ordered, changeable collections?", ["tuple", "list", "set", "int"], 1, "Lists are ordered and mutable."),
    ("Computer Science", 6, 13, "Programming", 1, "What does print(2 ** 3) output in Python?", ["6", "8", "9", "5"], 1, "** is exponentiation: 2^3 = 8."),
    ("Computer Science", 9, 13, "Data structures", 2, "Which data structure uses LIFO order?", ["Queue", "Stack", "Array", "Graph"], 1, "Last in, first out is a stack."),
    ("Computer Science", 9, 13, "Databases", 2, "Which SQL command retrieves data?", ["INSERT", "SELECT", "UPDATE", "DELETE"], 1, "SELECT reads rows."),
    ("Computer Science", 11, 13, "Algorithms", 3, "Time complexity of binary search is:", ["O(n)", "O(log n)", "O(n^2)", "O(1)"], 1, "It halves the search space each step."),
    ("Computer Science", 11, 13, "ML", 3, "Which technique groups unlabelled data?", ["Linear regression", "K-means clustering", "Logistic regression", "Decision tree"], 1, "K-means is unsupervised."),
    ("Computer Science", 11, 13, "Networks", 2, "HTTP default port is:", ["21", "25", "80", "443"], 2, "HTTPS uses 443."),
    ("English", 1, 5, "Grammar", 1, "Which word is a noun?", ["Run", "Happy", "Dog", "Quickly"], 2, "A dog is a thing/animal - a noun."),
    ("English", 1, 5, "Grammar", 1, "Choose the correct plural of 'child':", ["Childs", "Children", "Childes", "Childrens"], 1, "Irregular plural."),
    ("English", 6, 10, "Grammar", 2, "Select the correct sentence:", ["She go to school.", "She goes to school.", "She going to school.", "She gone to school."], 1, "Third person singular takes 'goes'."),
    ("English", 6, 10, "Vocabulary", 2, "Synonym of 'rapid':", ["Slow", "Quick", "Late", "Weak"], 1, "Rapid means quick."),
    ("English", 6, 10, "Figures of speech", 2, "'As brave as a lion' is a:", ["Metaphor", "Simile", "Personification", "Hyperbole"], 1, "It uses 'as'."),
    ("English", 6, 10, "Grammar", 3, "Passive voice of 'She writes a letter':", ["A letter is written by her", "A letter was written by her", "A letter has written her", "She is written a letter"], 0, "Present simple passive: is/are + past participle."),
    ("Social Science", 6, 10, "Civics", 1, "India is a:", ["Monarchy", "Democratic republic", "Dictatorship", "Theocracy"], 1, "India is a sovereign democratic republic."),
    ("Social Science", 6, 10, "History", 2, "Who led the Dandi March in 1930?", ["Nehru", "Gandhi", "Bose", "Patel"], 1, "Gandhi led the Salt March."),
    ("Social Science", 6, 10, "Geography", 1, "The longest river in India is:", ["Yamuna", "Ganga", "Godavari", "Narmada"], 1, "The Ganga is the longest river within India."),
    ("Social Science", 6, 10, "Civics", 2, "The Indian Constitution came into effect on:", ["15 Aug 1947", "26 Jan 1950", "2 Oct 1950", "26 Nov 1949"], 1, "Republic Day."),
    ("Social Science", 6, 10, "Geography", 2, "The imaginary line at 0 degrees latitude is the:", ["Tropic of Cancer", "Equator", "Prime Meridian", "Arctic Circle"], 1, "The Equator."),
    ("EVS", 1, 5, "Environment", 1, "Which of these is a source of water?", ["River", "Stone", "Chair", "Book"], 0, "Rivers are natural sources."),
    ("EVS", 1, 5, "Environment", 1, "Plants make food using:", ["Sunlight", "Moonlight", "Wind", "Sand"], 0, "Sunlight drives photosynthesis."),
    ("EVS", 1, 5, "Environment", 2, "Which is a good way to save water?", ["Leaving taps open", "Fixing leaks", "Washing cars daily", "Wasting water"], 1, "Fix leaks."),
    ("Biology", 6, 10, "Life", 1, "Humans breathe in:", ["Oxygen", "Carbon dioxide", "Helium", "Methane"], 0, "We need oxygen for respiration."),
    ("Machine Learning", 13, 13, "ML basics", 2, "Which is a classification algorithm?", ["K-means", "Logistic regression", "PCA", "Apriori"], 1, "Logistic regression predicts classes."),
    ("Machine Learning", 13, 13, "ML basics", 3, "Overfitting is best detected by:", ["High training error", "Large gap between train and validation error", "Low variance", "More features"], 1, "Good train but poor validation score."),
    ("Data Structures", 13, 13, "Trees", 2, "In-order traversal of a BST gives elements in:", ["Random order", "Sorted order", "Reverse level order", "Insertion order"], 1, "Left, root, right visits keys ascending."),
    ("Data Structures", 13, 13, "Complexity", 3, "Average time complexity of quicksort:", ["O(n)", "O(n log n)", "O(n^2)", "O(log n)"], 1, "Divide and conquer."),
    ("Database Systems", 13, 13, "Normalisation", 3, "A relation in 3NF has no:", ["Primary key", "Transitive dependency", "Foreign key", "Index"], 1, "3NF removes transitive dependency."),
    ("Python Programming", 13, 13, "Basics", 1, "Which keyword defines a function in Python?", ["func", "def", "function", "lambda only"], 1, "def name():"),
    ("Engineering Mathematics", 13, 13, "Linear algebra", 3, "Eigenvalues of a matrix A satisfy:", ["det(A - lambda I) = 0", "A = lambda", "trace(A) = 0", "A^T = A"], 0, "The characteristic equation."),
    ("Skills", 0, 13, "Soft skills", 1, "Which technique helps recall information better?", ["Re-reading only", "Active recall", "Highlighting everything", "Cramming overnight"], 1, "Testing yourself strengthens memory."),
    ("Skills", 0, 13, "Soft skills", 1, "Pomodoro technique uses focus blocks of:", ["25 minutes", "2 hours", "5 minutes", "1 hour"], 0, "25 on, 5 off."),
]

BADGES = [
    ("first_lesson", "First Steps", "Completed your first lesson", "bi-flag"),
    ("quiz_ace", "Quiz Ace", "Scored 90% or more in a quiz", "bi-trophy"),
    ("streak_7", "7-Day Streak", "Learned 7 days in a row", "bi-fire"),
    ("scholar", "Scholar", "Completed 10 lessons", "bi-mortarboard"),
    ("helper", "Helpful Peer", "Posted 5 forum answers", "bi-chat-heart"),
    ("certified", "Certified", "Earned a course certificate", "bi-patch-check"),
    ("perfectionist", "Perfectionist", "Scored 100% in a quiz", "bi-stars"),
    ("explorer", "Explorer", "Enrolled in 3 courses", "bi-compass"),
]

REWARDS = [
    ("Profile Avatar Colour Pack", "Unlock extra avatar colours", 100, "bi-palette"),
    ("Dark Theme Pro", "Premium dark theme tweak", 150, "bi-moon-stars"),
    ("Extra Storage +50 MB", "Increase File Manager quota", 300, "bi-hdd"),
    ("Priority Doubt Solving", "Teachers look at your forum posts first", 400, "bi-lightning"),
    ("Study Planner Template Pack", "Printable planners", 250, "bi-journal-check"),
    ("Certificate Frame", "Fancy PDF certificate border", 500, "bi-award"),
]

RESOURCES = [
    ("NCERT Textbooks (all classes)", "book", "All", 0, "https://ncert.nic.in/textbook.php", "Free official textbooks", False),
    ("NCERT Exemplar Problems", "book", "All", 0, "https://ncert.nic.in/exemplar-problems.php", "Higher-order practice problems", False),
    ("DIKSHA - National Learning Platform", "link", "All", 0, "https://diksha.gov.in", "Government e-content", False),
    ("SWAYAM Online Courses", "link", "All", 13, "https://swayam.gov.in", "Free university-level courses", False),
    ("NPTEL Lectures", "video", "Engineering", 13, "https://nptel.ac.in", "IIT/IISc video lectures", False),
    ("Khan Academy", "link", "All", 0, "https://www.khanacademy.org", "Free lessons and practice", False),
    ("Project Gutenberg", "book", "English", 0, "https://www.gutenberg.org", "Free classic e-books", False),
    ("Python Official Tutorial", "link", "Computer Science", 11, "https://docs.python.org/3/tutorial/", "Learn Python from the source", False),
    ("PhET Interactive Simulations", "link", "Science", 6, "https://phet.colorado.edu", "Science and maths simulations", False),
    ("Lesson Plan Template (Weekly)", "lesson_plan", "All", 0, "https://www.teachervision.com/lesson-planning", "Weekly lesson plan format", True),
    ("Rubric Builder", "teaching_aid", "All", 0, "https://rubric-maker.com", "Create grading rubrics", True),
    ("Classroom Management Guide", "teaching_aid", "All", 0, "https://www.edutopia.org/classroom-management", "Practical tips", True),
]

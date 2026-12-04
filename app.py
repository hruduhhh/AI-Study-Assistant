import os
import sqlite3
from functools import wraps

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    g
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)


# =========================================================
# AI MODULES
# =========================================================

from ai.summarizer import summarize, extract_keywords
from ai.quiz_generator import generate_quiz, calculate_score
from ai.flashcard_generator import generate_flashcards

from ai.analytics import (
    calculate_percentage,
    analyze_all_subjects,
    get_weak_subjects,
    get_strong_subjects,
    get_recommendations
)


# =========================================================
# FLASK APP
# =========================================================

app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(32)


# =========================================================
# PATHS
# =========================================================

BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

DATABASE_DIR = os.path.join(
    BASE_DIR,
    "database"
)

DATABASE_PATH = os.path.join(
    DATABASE_DIR,
    "study.db"
)

os.makedirs(
    DATABASE_DIR,
    exist_ok=True
)


# =========================================================
# DATABASE CONNECTION
# =========================================================

def get_db():

    if "db" not in g:

        g.db = sqlite3.connect(
            DATABASE_PATH
        )

        g.db.row_factory = sqlite3.Row

    return g.db


@app.teardown_appcontext
def close_db(exception=None):

    db = g.pop(
        "db",
        None
    )

    if db is not None:
        db.close()


# =========================================================
# DATABASE INITIALIZATION + MIGRATION
# =========================================================

def init_db():

    db = get_db()

    # =====================================================
    # USERS
    # =====================================================

    db.execute("""
        CREATE TABLE IF NOT EXISTS users (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            name TEXT NOT NULL,

            email TEXT UNIQUE NOT NULL,

            password TEXT NOT NULL,

            created_at
                TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)


    # =====================================================
    # SUBJECTS
    # =====================================================

    db.execute("""
        CREATE TABLE IF NOT EXISTS subjects (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER NOT NULL,

            name TEXT NOT NULL,

            created_at
                TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(user_id)
                REFERENCES users(id)
        )
    """)


    # =====================================================
    # NOTES
    # =====================================================

    db.execute("""
        CREATE TABLE IF NOT EXISTS notes (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER NOT NULL,

            subject_id INTEGER,

            title TEXT NOT NULL,

            content TEXT NOT NULL,

            created_at
                TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(user_id)
                REFERENCES users(id),

            FOREIGN KEY(subject_id)
                REFERENCES subjects(id)
        )
    """)


    # =====================================================
    # QUIZ RESULTS
    # =====================================================

    db.execute("""
        CREATE TABLE IF NOT EXISTS quiz_results (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER NOT NULL,

            subject_id INTEGER,

            score INTEGER NOT NULL DEFAULT 0,

            total INTEGER NOT NULL DEFAULT 0,

            created_at
                TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(user_id)
                REFERENCES users(id),

            FOREIGN KEY(subject_id)
                REFERENCES subjects(id)
        )
    """)


    # =====================================================
    # STUDY SESSIONS
    # =====================================================

    db.execute("""
        CREATE TABLE IF NOT EXISTS study_sessions (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER NOT NULL,

            subject_id INTEGER,

            duration INTEGER NOT NULL DEFAULT 0,

            created_at
                TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(user_id)
                REFERENCES users(id),

            FOREIGN KEY(subject_id)
                REFERENCES subjects(id)
        )
    """)


    # =====================================================
    # TASKS
    # =====================================================

    db.execute("""
        CREATE TABLE IF NOT EXISTS tasks (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER NOT NULL,

            title TEXT NOT NULL,

            completed INTEGER DEFAULT 0,

            created_at
                TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(user_id)
                REFERENCES users(id)
        )
    """)


    # =====================================================
    # MIGRATION: QUIZ RESULTS
    # =====================================================

    quiz_columns = db.execute(
        "PRAGMA table_info(quiz_results)"
    ).fetchall()

    quiz_column_names = [
        column["name"]
        for column in quiz_columns
    ]


    # Add subject_id

    if "subject_id" not in quiz_column_names:

        db.execute("""
            ALTER TABLE quiz_results
            ADD COLUMN subject_id INTEGER
        """)

        print(
            "Migration: quiz_results.subject_id added"
        )


    # Add score

    if "score" not in quiz_column_names:

        db.execute("""
            ALTER TABLE quiz_results
            ADD COLUMN score INTEGER NOT NULL DEFAULT 0
        """)

        print(
            "Migration: quiz_results.score added"
        )


    # Add total

    if "total" not in quiz_column_names:

        db.execute("""
            ALTER TABLE quiz_results
            ADD COLUMN total INTEGER NOT NULL DEFAULT 0
        """)

        print(
            "Migration: quiz_results.total added"
        )


    # =====================================================
    # MIGRATION: STUDY SESSIONS
    # =====================================================

    session_columns = db.execute(
        "PRAGMA table_info(study_sessions)"
    ).fetchall()

    session_column_names = [
        column["name"]
        for column in session_columns
    ]


    if "subject_id" not in session_column_names:

        db.execute("""
            ALTER TABLE study_sessions
            ADD COLUMN subject_id INTEGER
        """)

        print(
            "Migration: study_sessions.subject_id added"
        )


    if "duration" not in session_column_names:

        db.execute("""
            ALTER TABLE study_sessions
            ADD COLUMN duration INTEGER NOT NULL DEFAULT 0
        """)

        print(
            "Migration: study_sessions.duration added"
        )


    # =====================================================
    # COMMIT
    # =====================================================

    db.commit()

    print(
        "Database initialized successfully."
    )


# =========================================================
# LOGIN REQUIRED
# =========================================================

def login_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:

            return redirect(
                url_for("login")
            )

        return function(
            *args,
            **kwargs
        )

    return wrapper


# =========================================================
# GET USER SUBJECTS
# =========================================================

def get_user_subjects():

    db = get_db()

    return db.execute("""
        SELECT *
        FROM subjects

        WHERE user_id = ?

        ORDER BY name
    """, (
        session["user_id"],
    )).fetchall()


# =========================================================
# HOME
# =========================================================

@app.route("/")
def index():

    if "user_id" in session:

        return redirect(
            url_for("dashboard")
        )

    return redirect(
        url_for("login")
    )


# =========================================================
# REGISTER
# =========================================================

@app.route(
    "/register",
    methods=["GET", "POST"]
)
def register():

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )


        if not name or not email or not password:

            flash(
                "Please fill all fields.",
                "error"
            )

            return render_template(
                "register.html"
            )


        db = get_db()


        existing_user = db.execute("""
            SELECT id
            FROM users
            WHERE email = ?
        """, (
            email,
        )).fetchone()


        if existing_user:

            flash(
                "Email already registered.",
                "error"
            )

            return render_template(
                "register.html"
            )


        hashed_password = (
            generate_password_hash(password)
        )


        db.execute("""
            INSERT INTO users
            (
                name,
                email,
                password
            )

            VALUES (?, ?, ?)
        """, (
            name,
            email,
            hashed_password
        ))


        db.commit()


        flash(
            "Registration successful. Please login.",
            "success"
        )


        return redirect(
            url_for("login")
        )


    return render_template(
        "register.html"
    )


# =========================================================
# LOGIN
# =========================================================

@app.route(
    "/login",
    methods=["GET", "POST"]
)
def login():

    if request.method == "POST":

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )


        db = get_db()


        user = db.execute("""
            SELECT *
            FROM users
            WHERE email = ?
        """, (
            email,
        )).fetchone()


        if user and check_password_hash(
            user["password"],
            password
        ):

            session.clear()

            session["user_id"] = user["id"]

            session["user_name"] = user["name"]

            session["user_email"] = user["email"]


            return redirect(
                url_for("dashboard")
            )


        flash(
            "Invalid email or password.",
            "error"
        )


    return render_template(
        "login.html"
    )


# =========================================================
# LOGOUT
# =========================================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(
        url_for("login")
    )


# =========================================================
# DASHBOARD
# =========================================================

@app.route("/dashboard")
@login_required
def dashboard():

    db = get_db()

    user_id = session["user_id"]


    # -----------------------------------------------------
    # SUBJECT COUNT
    # -----------------------------------------------------

    subject_count = db.execute("""
        SELECT COUNT(*) AS count

        FROM subjects

        WHERE user_id = ?
    """, (
        user_id,
    )).fetchone()["count"]


    # -----------------------------------------------------
    # NOTE COUNT
    # -----------------------------------------------------

    note_count = db.execute("""
        SELECT COUNT(*) AS count

        FROM notes

        WHERE user_id = ?
    """, (
        user_id,
    )).fetchone()["count"]


    # -----------------------------------------------------
    # STUDY TIME
    # -----------------------------------------------------

    study_data = db.execute("""
        SELECT
            COALESCE(
                SUM(duration),
                0
            ) AS total

        FROM study_sessions

        WHERE user_id = ?
    """, (
        user_id,
    )).fetchone()


    study_minutes = study_data["total"]

    study_hours = round(
        study_minutes / 60,
        1
    )


    # -----------------------------------------------------
    # QUIZ STATISTICS
    # -----------------------------------------------------

    quiz_data = db.execute("""
        SELECT

            COALESCE(
                SUM(score),
                0
            ) AS score,

            COALESCE(
                SUM(total),
                0
            ) AS total,

            COUNT(*) AS quiz_count

        FROM quiz_results

        WHERE user_id = ?
    """, (
        user_id,
    )).fetchone()


    quiz_score = quiz_data["score"]

    quiz_total = quiz_data["total"]

    quiz_count = quiz_data["quiz_count"]


    quiz_accuracy = calculate_percentage(
        quiz_score,
        quiz_total
    )


    # -----------------------------------------------------
    # TASKS
    # -----------------------------------------------------

    tasks = db.execute("""
        SELECT *

        FROM tasks

        WHERE user_id = ?

        ORDER BY
            completed ASC,
            id DESC
    """, (
        user_id,
    )).fetchall()


    # -----------------------------------------------------
    # RECENT NOTES
    # -----------------------------------------------------

    recent_notes = db.execute("""
        SELECT

            notes.*,

            subjects.name AS subject_name

        FROM notes

        LEFT JOIN subjects
            ON notes.subject_id = subjects.id

        WHERE notes.user_id = ?

        ORDER BY notes.id DESC

        LIMIT 5
    """, (
        user_id,
    )).fetchall()


    # -----------------------------------------------------
    # RECENT QUIZZES
    # -----------------------------------------------------

    recent_quizzes = db.execute("""
        SELECT

            quiz_results.*,

            subjects.name AS subject_name

        FROM quiz_results

        LEFT JOIN subjects
            ON quiz_results.subject_id = subjects.id

        WHERE quiz_results.user_id = ?

        ORDER BY quiz_results.id DESC

        LIMIT 5
    """, (
        user_id,
    )).fetchall()


    # =====================================================
    # SMART REVISION
    # =====================================================

    subject_results = db.execute("""
        SELECT

            subjects.id AS subject_id,

            subjects.name AS subject_name,

            COALESCE(
                SUM(quiz_results.score),
                0
            ) AS score,

            COALESCE(
                SUM(quiz_results.total),
                0
            ) AS total

        FROM subjects

        LEFT JOIN quiz_results

            ON subjects.id =
               quiz_results.subject_id

            AND quiz_results.user_id = ?

        WHERE subjects.user_id = ?

        GROUP BY subjects.id

        ORDER BY subjects.name
    """, (
        user_id,
        user_id
    )).fetchall()


    smart_revision = analyze_all_subjects(
        subject_results
    )


    weak_subjects = get_weak_subjects(
        smart_revision
    )


    strong_subjects = get_strong_subjects(
        smart_revision
    )


    recommendations = get_recommendations(
        smart_revision
    )


    if recommendations:

        revision_message = (
            recommendations[0]["message"]
        )

        revision_priority = (
            recommendations[0]["priority"]
        )

        revision_subject = (
            recommendations[0]["subject"]
        )


    elif strong_subjects:

        revision_subject = (
            strong_subjects[0]["subject_name"]
        )

        revision_message = (
            f"Your performance in "
            f"{revision_subject} is strong. "
            f"Continue regular revision."
        )

        revision_priority = "Low"


    else:

        revision_subject = None

        revision_message = (
            "Take a quiz to generate "
            "personalized revision recommendations."
        )

        revision_priority = "Normal"


    return render_template(

        "dashboard.html",

        subject_count=subject_count,

        note_count=note_count,

        study_minutes=study_minutes,

        study_hours=study_hours,

        quiz_count=quiz_count,

        quiz_accuracy=quiz_accuracy,

        quiz_score=quiz_score,

        quiz_total=quiz_total,

        tasks=tasks,

        recent_notes=recent_notes,

        recent_quizzes=recent_quizzes,

        smart_revision=smart_revision,

        weak_subjects=weak_subjects,

        strong_subjects=strong_subjects,

        recommendations=recommendations,

        revision_message=revision_message,

        revision_priority=revision_priority,

        revision_subject=revision_subject
    )


# =========================================================
# SUBJECTS
# =========================================================

@app.route(
    "/subjects",
    methods=["GET", "POST"]
)
@login_required
def subjects():

    db = get_db()


    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()


        if name:

            db.execute("""
                INSERT INTO subjects
                (
                    user_id,
                    name
                )

                VALUES (?, ?)
            """, (
                session["user_id"],
                name
            ))

            db.commit()


            flash(
                "Subject added successfully.",
                "success"
            )


        else:

            flash(
                "Please enter a subject name.",
                "error"
            )


        return redirect(
            url_for("subjects")
        )


    subjects_list = get_user_subjects()


    return render_template(

        "subjects.html",

        subjects=subjects_list
    )


# =========================================================
# DELETE SUBJECT
# =========================================================

@app.route(
    "/subjects/delete/<int:subject_id>",
    methods=["GET", "POST"]
)
@login_required
def delete_subject(subject_id):

    db = get_db()


    db.execute("""
        DELETE FROM subjects

        WHERE id = ?

        AND user_id = ?
    """, (
        subject_id,
        session["user_id"]
    ))


    db.commit()


    flash(
        "Subject deleted.",
        "success"
    )


    return redirect(
        url_for("subjects")
    )


# =========================================================
# NOTES
# =========================================================

@app.route(
    "/notes",
    methods=["GET", "POST"]
)
@login_required
def notes():

    db = get_db()


    if request.method == "POST":

        title = request.form.get(
            "title",
            ""
        ).strip()

        content = request.form.get(
            "content",
            ""
        ).strip()

        subject_id = request.form.get(
            "subject_id",
            ""
        ).strip()


        if not title or not content:

            flash(
                "Title and content are required.",
                "error"
            )

            return redirect(
                url_for("notes")
            )


        if not subject_id:

            subject_id = None


        db.execute("""
            INSERT INTO notes

            (
                user_id,
                subject_id,
                title,
                content
            )

            VALUES (?, ?, ?, ?)
        """, (
            session["user_id"],
            subject_id,
            title,
            content
        ))


        db.commit()


        flash(
            "Note saved successfully.",
            "success"
        )


        return redirect(
            url_for("notes")
        )


    subjects_list = get_user_subjects()


    notes_list = db.execute("""
        SELECT

            notes.*,

            subjects.name AS subject_name

        FROM notes

        LEFT JOIN subjects
            ON notes.subject_id =
               subjects.id

        WHERE notes.user_id = ?

        ORDER BY notes.id DESC
    """, (
        session["user_id"],
    )).fetchall()


    return render_template(

        "notes.html",

        subjects=subjects_list,

        notes=notes_list
    )


# =========================================================
# DELETE NOTE
# =========================================================

@app.route(
    "/notes/delete/<int:note_id>",
    methods=["GET", "POST"]
)
@login_required
def delete_note(note_id):

    db = get_db()


    db.execute("""
        DELETE FROM notes

        WHERE id = ?

        AND user_id = ?
    """, (
        note_id,
        session["user_id"]
    ))


    db.commit()


    flash(
        "Note deleted.",
        "success"
    )


    return redirect(
        url_for("notes")
    )


# =========================================================
# AI STUDY ASSISTANT
# =========================================================

@app.route(
    "/ai-study",
    methods=["GET", "POST"]
)
@login_required
def ai_study():

    summary = ""

    keywords = []

    material = ""


    if request.method == "POST":

        material = request.form.get(
            "material",
            ""
        ).strip()


        if not material:

            flash(
                "Please enter study material first.",
                "error"
            )


        else:

            try:

                summary = summarize(
                    material,
                    sentence_count=5
                )


                keywords = extract_keywords(
                    material,
                    limit=10
                )


            except Exception as error:

                print(
                    "AI STUDY ERROR:",
                    error
                )


                flash(
                    "Unable to process study material.",
                    "error"
                )


    return render_template(

        "ai_study.html",

        summary=summary,

        keywords=keywords,

        material=material
    )


# =========================================================
# AI QUIZ
# =========================================================

@app.route(
    "/ai-quiz",
    methods=["GET", "POST"]
)
@login_required
def ai_quiz():

    subjects_list = get_user_subjects()

    questions = []

    result = None

    material = ""

    selected_subject_id = ""


    # =====================================================
    # GENERATE QUIZ
    # =====================================================

    if request.method == "POST":

        material = request.form.get(
            "material",
            ""
        ).strip()


        selected_subject_id = request.form.get(
            "subject_id",
            ""
        ).strip()


        question_count_raw = request.form.get(
            "question_count",
            "5"
        )


        try:

            question_count = int(
                question_count_raw
            )

        except ValueError:

            question_count = 5


        if question_count not in [5, 10, 15]:

            question_count = 5


        print("")
        print("================================")
        print("AI QUIZ REQUEST")
        print("Material length:", len(material))
        print("Subject:", selected_subject_id)
        print("Question count:", question_count)
        print("================================")
        print("")


        # -------------------------------------------------
        # EMPTY MATERIAL
        # -------------------------------------------------

        if not material:

            flash(
                "Please enter study material first.",
                "error"
            )


            return render_template(

                "ai_quiz.html",

                subjects=subjects_list,

                questions=[],

                result=None,

                material="",

                selected_subject_id=
                    selected_subject_id
            )


        # -------------------------------------------------
        # GENERATE QUESTIONS
        # -------------------------------------------------

        try:

            questions = generate_quiz(

                material,

                question_count
            )


            print(
                "Questions generated:",
                len(questions)
            )


            if not questions:

                flash(

                    "Could not generate questions. "
                    "Please enter detailed study material "
                    "with complete sentences.",

                    "error"
                )


            else:

                session[
                    "quiz_questions"
                ] = questions


                session[
                    "quiz_subject_id"
                ] = (
                    selected_subject_id
                    if selected_subject_id
                    else None
                )


                session[
                    "quiz_material"
                ] = material


        except Exception as error:

            print(
                "QUIZ GENERATION ERROR:",
                error
            )


            flash(
                "Quiz generation failed. Check the terminal.",
                "error"
            )


    # =====================================================
    # RESTORE STORED QUIZ
    # =====================================================

    if not questions:

        questions = session.get(
            "quiz_questions",
            []
        )


    if not material:

        material = session.get(
            "quiz_material",
            ""
        )


    if not selected_subject_id:

        selected_subject_id = session.get(
            "quiz_subject_id",
            ""
        )


    return render_template(

        "ai_quiz.html",

        subjects=subjects_list,

        questions=questions,

        result=result,

        material=material,

        selected_subject_id=
            selected_subject_id
    )


# =========================================================
# SUBMIT QUIZ
# =========================================================

@app.route(
    "/submit-quiz",
    methods=["POST"]
)
@login_required
def submit_quiz():

    questions = session.get(
        "quiz_questions",
        []
    )


    if not questions:

        flash(
            "No quiz found. Please generate a quiz first.",
            "error"
        )


        return redirect(
            url_for("ai_quiz")
        )


    answers = {}


    # -----------------------------------------------------
    # COLLECT ANSWERS
    # -----------------------------------------------------

    for key, value in request.form.items():

        if key.startswith(
            "question_"
        ):

            index = key.replace(
                "question_",
                ""
            )

            answers[index] = value


    # -----------------------------------------------------
    # CALCULATE SCORE
    # -----------------------------------------------------

    try:

        score, total = calculate_score(

            questions,

            answers
        )

    except Exception as error:

        print(
            "SCORE ERROR:",
            error
        )

        score = 0

        total = len(questions)


    percentage = calculate_percentage(

        score,

        total
    )


    # -----------------------------------------------------
    # SUBJECT
    # -----------------------------------------------------

    subject_id = session.get(
        "quiz_subject_id"
    )


    if subject_id == "":

        subject_id = None


    # -----------------------------------------------------
    # SAVE QUIZ RESULT
    # -----------------------------------------------------

    db = get_db()


    db.execute("""
        INSERT INTO quiz_results

        (
            user_id,
            subject_id,
            score,
            total
        )

        VALUES (?, ?, ?, ?)
    """, (
        session["user_id"],
        subject_id,
        score,
        total
    ))


    db.commit()


    # -----------------------------------------------------
    # SAVE RESULT TO SESSION
    # -----------------------------------------------------

    session[
        "quiz_result"
    ] = {

        "score": score,

        "total": total,

        "percentage": percentage
    }


    # -----------------------------------------------------
    # CLEAR OLD QUIZ
    # -----------------------------------------------------

    session.pop(
        "quiz_questions",
        None
    )


    session.pop(
        "quiz_subject_id",
        None
    )


    session.pop(
        "quiz_material",
        None
    )


    return redirect(
        url_for("quiz_result")
    )


# =========================================================
# QUIZ RESULT
# =========================================================

@app.route("/quiz-result")
@login_required
def quiz_result():

    result = session.get(
        "quiz_result"
    )


    if not result:

        return redirect(
            url_for("ai_quiz")
        )


    session.pop(
        "quiz_result",
        None
    )


    subjects_list = get_user_subjects()


    return render_template(

        "ai_quiz.html",

        subjects=subjects_list,

        questions=[],

        result=result,

        material="",

        selected_subject_id=""
    )


# =========================================================
# FLASHCARDS
# =========================================================

@app.route(
    "/flashcards",
    methods=["GET", "POST"]
)
@login_required
def flashcards():

    cards = []

    material = ""


    if request.method == "POST":

        material = request.form.get(
            "material",
            ""
        ).strip()


        card_count_raw = request.form.get(
            "card_count",
            "10"
        )


        try:

            card_count = int(
                card_count_raw
            )

        except ValueError:

            card_count = 10


        if card_count not in [5, 10, 15]:

            card_count = 10


        if not material:

            flash(
                "Please enter study material first.",
                "error"
            )


        else:

            try:

                cards = generate_flashcards(

                    material,

                    card_count
                )


                if not cards:

                    flash(

                        "Could not generate flashcards. "
                        "Please enter more detailed material.",

                        "error"
                    )


            except Exception as error:

                print(
                    "FLASHCARD ERROR:",
                    error
                )


                flash(
                    "Flashcard generation failed.",
                    "error"
                )


    return render_template(

        "flashcards.html",

        cards=cards,

        material=material
    )


# =========================================================
# STUDY SESSION
# =========================================================

@app.route(
    "/study-session",
    methods=["POST"]
)
@login_required
def study_session():

    duration_raw = request.form.get(
        "duration",
        "0"
    )


    subject_id = request.form.get(
        "subject_id",
        ""
    )


    try:

        duration = int(
            duration_raw
        )

    except ValueError:

        duration = 0


    if duration > 0:

        if not subject_id:

            subject_id = None


        db = get_db()


        db.execute("""
            INSERT INTO study_sessions

            (
                user_id,
                subject_id,
                duration
            )

            VALUES (?, ?, ?)
        """, (
            session["user_id"],
            subject_id,
            duration
        ))


        db.commit()


    return redirect(
        url_for("dashboard")
    )


# =========================================================
# ADD TASK
# =========================================================

@app.route(
    "/tasks/add",
    methods=["POST"]
)
@login_required
def add_task():

    title = request.form.get(
        "title",
        ""
    ).strip()


    if title:

        db = get_db()


        db.execute("""
            INSERT INTO tasks

            (
                user_id,
                title
            )

            VALUES (?, ?)
        """, (
            session["user_id"],
            title
        ))


        db.commit()


        flash(
            "Task added.",
            "success"
        )


    return redirect(
        url_for("dashboard")
    )


# =========================================================
# COMPLETE TASK
# =========================================================

@app.route(
    "/tasks/complete/<int:task_id>",
    methods=["GET", "POST"]
)
@login_required
def complete_task(task_id):

    db = get_db()


    task = db.execute("""
        SELECT *

        FROM tasks

        WHERE id = ?

        AND user_id = ?
    """, (
        task_id,
        session["user_id"]
    )).fetchone()


    if task:

        new_status = (
            0
            if task["completed"]
            else 1
        )


        db.execute("""
            UPDATE tasks

            SET completed = ?

            WHERE id = ?

            AND user_id = ?
        """, (
            new_status,
            task_id,
            session["user_id"]
        ))


        db.commit()


    return redirect(
        url_for("dashboard")
    )


# =========================================================
# DELETE TASK
# =========================================================

@app.route(
    "/tasks/delete/<int:task_id>",
    methods=["GET", "POST"]
)
@login_required
def delete_task(task_id):

    db = get_db()


    db.execute("""
        DELETE FROM tasks

        WHERE id = ?

        AND user_id = ?
    """, (
        task_id,
        session["user_id"]
    ))


    db.commit()


    return redirect(
        url_for("dashboard")
    )


# =========================================================
# STUDY PLANNER
# =========================================================

@app.route("/study-planner")
@login_required
def study_planner():

    db = get_db()

    user_id = session["user_id"]


    subject_results = db.execute("""
        SELECT

            subjects.id AS subject_id,

            subjects.name AS subject_name,

            COALESCE(
                SUM(quiz_results.score),
                0
            ) AS score,

            COALESCE(
                SUM(quiz_results.total),
                0
            ) AS total

        FROM subjects

        LEFT JOIN quiz_results

            ON subjects.id =
               quiz_results.subject_id

            AND quiz_results.user_id = ?

        WHERE subjects.user_id = ?

        GROUP BY subjects.id

        ORDER BY subjects.name
    """, (
        user_id,
        user_id
    )).fetchall()


    analysis = analyze_all_subjects(
        subject_results
    )


    weak_subjects = get_weak_subjects(
        analysis
    )


    strong_subjects = get_strong_subjects(
        analysis
    )


    recommendations = get_recommendations(
        analysis
    )


    # -----------------------------------------------------
    # REVISION PLAN
    # -----------------------------------------------------

    revision_plan = []


    for item in analysis:

        percentage = item["percentage"]


        if item["total"] == 0:

            priority = "Normal"

            duration = "30 minutes"

            message = (
                f"Start studying "
                f"{item['subject_name']} "
                f"and take your first quiz."
            )


        elif percentage < 40:

            priority = "High"

            duration = "60 minutes"

            message = (
                f"Focus strongly on "
                f"{item['subject_name']}."
            )


        elif percentage < 60:

            priority = "Medium"

            duration = "45 minutes"

            message = (
                f"Revise "
                f"{item['subject_name']} "
                f"and practice more questions."
            )


        elif percentage < 80:

            priority = "Low"

            duration = "30 minutes"

            message = (
                f"Practice "
                f"{item['subject_name']} "
                f"to improve your score."
            )


        else:

            priority = "Maintenance"

            duration = "20 minutes"

            message = (
                f"Quickly revise "
                f"{item['subject_name']} "
                f"to maintain your performance."
            )


        revision_plan.append({

            "subject_id":
                item["subject_id"],

            "subject_name":
                item["subject_name"],

            "percentage":
                percentage,

            "priority":
                priority,

            "duration":
                duration,

            "message":
                message
        })


    return render_template(

        "study_planner.html",

        analysis=analysis,

        revision_plan=revision_plan,

        weak_subjects=weak_subjects,

        strong_subjects=strong_subjects,

        recommendations=recommendations
    )


# =========================================================
# ANALYTICS
# =========================================================

@app.route("/analytics")
@login_required
def analytics():

    db = get_db()


    subject_results = db.execute("""
        SELECT

            subjects.id AS subject_id,

            subjects.name AS subject_name,

            COALESCE(
                SUM(quiz_results.score),
                0
            ) AS score,

            COALESCE(
                SUM(quiz_results.total),
                0
            ) AS total

        FROM subjects

        LEFT JOIN quiz_results

            ON subjects.id =
               quiz_results.subject_id

            AND quiz_results.user_id = ?

        WHERE subjects.user_id = ?

        GROUP BY subjects.id

        ORDER BY subjects.name
    """, (
        session["user_id"],
        session["user_id"]
    )).fetchall()


    analysis = analyze_all_subjects(
        subject_results
    )


    weak_subjects = get_weak_subjects(
        analysis
    )


    strong_subjects = get_strong_subjects(
        analysis
    )


    recommendations = get_recommendations(
        analysis
    )


    # -----------------------------------------------------
    # STUDY TIME
    # -----------------------------------------------------

    study_data = db.execute("""
        SELECT

            COALESCE(
                SUM(duration),
                0
            ) AS minutes

        FROM study_sessions

        WHERE user_id = ?
    """, (
        session["user_id"],
    )).fetchone()


    total_study_minutes = (
        study_data["minutes"]
    )


    total_study_hours = round(
        total_study_minutes / 60,
        1
    )


    # -----------------------------------------------------
    # QUIZ COUNT
    # -----------------------------------------------------

    quiz_count = db.execute("""
        SELECT COUNT(*) AS count

        FROM quiz_results

        WHERE user_id = ?
    """, (
        session["user_id"],
    )).fetchone()["count"]


    return render_template(

        "analytics.html",

        analysis=analysis,

        weak_subjects=weak_subjects,

        strong_subjects=strong_subjects,

        recommendations=recommendations,

        total_study_minutes=
            total_study_minutes,

        total_study_hours=
            total_study_hours,

        quiz_count=quiz_count
    )


# =========================================================
# 404 ERROR
# =========================================================

@app.errorhandler(404)
def page_not_found(error):

    return """
    <div style="
        font-family: Arial;
        text-align: center;
        padding: 80px;
    ">
        <h1>404</h1>
        <p>Page not found.</p>
        <a href="/dashboard">
            Back to Dashboard
        </a>
    </div>
    """, 404


# =========================================================
# 500 ERROR
# =========================================================

@app.errorhandler(500)
def internal_error(error):

    print("")
    print("================================")
    print("INTERNAL SERVER ERROR")
    print(error)
    print("================================")
    print("")


    return """
    <div style="
        font-family: Arial;
        padding: 40px;
    ">

        <h1>Something went wrong</h1>

        <p>
            Check the Flask terminal
            for the detailed error.
        </p>

    </div>
    """, 500


# =========================================================
# INITIALIZE DATABASE
# =========================================================

with app.app_context():

    init_db()


# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == "__main__":

    print("")
    print("========================================")
    print("      AI STUDY ASSISTANT - OFFLINE")
    print("========================================")
    print("")
    print("Database:")
    print(DATABASE_PATH)
    print("")
    print("Website:")
    print("http://127.0.0.1:5000")
    print("")
    print("========================================")
    print("")


    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
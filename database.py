"""SQLite database layer for Student Academic Record Management."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Any, Iterator

DB_PATH = Path(__file__).resolve().parent / "student_records.db"


@contextmanager
def get_connection(db_path: Path = DB_PATH) -> Iterator[sqlite3.Connection]:
    """Yield an SQLite connection with foreign-key enforcement enabled."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path = DB_PATH) -> None:
    """Create the two required tables (`students` and `marks`) if absent."""
    with get_connection(db_path) as conn:
        # Table 1: Basic student information with exactly 5 attributes.
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS students (
                student_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                course TEXT NOT NULL,
                semester INTEGER NOT NULL CHECK (semester >= 1),
                email TEXT NOT NULL
            );
            """
        )
        # Table 2: Student marks linked to Table 1 via student_id.
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS marks (
                mark_id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT NOT NULL,
                subject TEXT NOT NULL,
                marks_obtained REAL NOT NULL CHECK (marks_obtained >= 0),
                max_marks REAL NOT NULL CHECK (max_marks > 0 AND marks_obtained <= max_marks),
                UNIQUE (student_id, subject),
                FOREIGN KEY (student_id) REFERENCES students (student_id)
                    ON DELETE CASCADE
                    ON UPDATE CASCADE
            );
            """
        )


def _validate_student_fields(
    student_id: str,
    name: str,
    course: str,
    semester: int,
    email: str,
) -> tuple[str, str, str, int, str]:
    sid = student_id.strip()
    clean_name = name.strip()
    clean_course = course.strip()
    clean_email = email.strip()
    if not sid or not clean_name or not clean_course or not clean_email:
        raise ValueError("All 5 student fields are required.")
    if "@" not in clean_email or "." not in clean_email.split("@")[-1]:
        raise ValueError("Please enter a valid email address.")
    if int(semester) < 1:
        raise ValueError("Semester must be at least 1.")
    return sid, clean_name, clean_course, int(semester), clean_email


def _validate_mark_fields(
    subject: str,
    marks_obtained: float,
    max_marks: float,
) -> tuple[str, float, float]:
    clean_subject = subject.strip()
    if not clean_subject:
        raise ValueError("Subject name is required.")
    obtained = float(marks_obtained)
    maximum = float(max_marks)
    if maximum <= 0:
        raise ValueError("Maximum marks must be greater than 0.")
    if obtained < 0 or obtained > maximum:
        raise ValueError("Marks obtained must be between 0 and maximum marks.")
    return clean_subject, round(obtained, 2), round(maximum, 2)


# ---------------------------------------------------------------------------
# Table 1: Students CRUD
# ---------------------------------------------------------------------------


def create_student(
    student_id: str,
    name: str,
    course: str,
    semester: int,
    email: str,
    db_path: Path = DB_PATH,
) -> None:
    """Insert a new student record into Table 1."""
    sid, clean_name, clean_course, clean_sem, clean_email = _validate_student_fields(
        student_id, name, course, semester, email
    )
    with get_connection(db_path) as conn:
        try:
            conn.execute(
                """
                INSERT INTO students (student_id, name, course, semester, email)
                VALUES (?, ?, ?, ?, ?);
                """,
                (sid, clean_name, clean_course, clean_sem, clean_email),
            )
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"Student ID '{sid}' already exists.") from exc


def get_students(search: str = "", db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    """Fetch student records, optionally filtered by a search string."""
    query = search.strip()
    with get_connection(db_path) as conn:
        if query:
            pattern = f"%{query}%"
            rows = conn.execute(
                """
                SELECT student_id, name, course, semester, email
                FROM students
                WHERE student_id LIKE ?
                   OR name LIKE ?
                   OR course LIKE ?
                   OR email LIKE ?
                ORDER BY student_id ASC;
                """,
                (pattern, pattern, pattern, pattern),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT student_id, name, course, semester, email
                FROM students
                ORDER BY student_id ASC;
                """
            ).fetchall()
    return [dict(row) for row in rows]


def update_student(
    student_id: str,
    name: str,
    course: str,
    semester: int,
    email: str,
    db_path: Path = DB_PATH,
) -> bool:
    """Update an existing student's mutable attributes."""
    sid, clean_name, clean_course, clean_sem, clean_email = _validate_student_fields(
        student_id, name, course, semester, email
    )
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            UPDATE students
            SET name = ?, course = ?, semester = ?, email = ?
            WHERE student_id = ?;
            """,
            (clean_name, clean_course, clean_sem, clean_email, sid),
        )
        return cursor.rowcount > 0


def delete_student(student_id: str, db_path: Path = DB_PATH) -> bool:
    """Delete a student record (cascades to their marks)."""
    sid = student_id.strip()
    if not sid:
        return False
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM students WHERE student_id = ?;",
            (sid,),
        )
        return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Table 2: Marks CRUD
# ---------------------------------------------------------------------------


def create_mark(
    student_id: str,
    subject: str,
    marks_obtained: float,
    max_marks: float,
    db_path: Path = DB_PATH,
) -> None:
    """Insert a subject mark entry for an existing student in Table 2."""
    sid = student_id.strip()
    if not sid:
        raise ValueError("Please select a student.")
    clean_subject, obtained, maximum = _validate_mark_fields(
        subject, marks_obtained, max_marks
    )
    with get_connection(db_path) as conn:
        exists = conn.execute(
            "SELECT 1 FROM students WHERE student_id = ?;", (sid,)
        ).fetchone()
        if exists is None:
            raise ValueError(f"Student ID '{sid}' does not exist.")
        try:
            conn.execute(
                """
                INSERT INTO marks (student_id, subject, marks_obtained, max_marks)
                VALUES (?, ?, ?, ?);
                """,
                (sid, clean_subject, obtained, maximum),
            )
        except sqlite3.IntegrityError as exc:
            raise ValueError(
                f"Marks for '{clean_subject}' already exist for student '{sid}'."
            ) from exc


def get_marks(
    student_id: str | None = None, db_path: Path = DB_PATH
) -> list[dict[str, Any]]:
    """Fetch mark records joined with student name, optionally filtered by student."""
    with get_connection(db_path) as conn:
        if student_id:
            rows = conn.execute(
                """
                SELECT m.mark_id, m.student_id, s.name AS student_name,
                       m.subject, m.marks_obtained, m.max_marks,
                       ROUND((m.marks_obtained * 100.0) / m.max_marks, 2) AS percentage
                FROM marks m
                JOIN students s ON s.student_id = m.student_id
                WHERE m.student_id = ?
                ORDER BY m.student_id ASC, m.subject ASC;
                """,
                (student_id.strip(),),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT m.mark_id, m.student_id, s.name AS student_name,
                       m.subject, m.marks_obtained, m.max_marks,
                       ROUND((m.marks_obtained * 100.0) / m.max_marks, 2) AS percentage
                FROM marks m
                JOIN students s ON s.student_id = m.student_id
                ORDER BY m.student_id ASC, m.subject ASC;
                """
            ).fetchall()
    return [dict(row) for row in rows]


def update_mark(
    mark_id: int,
    subject: str,
    marks_obtained: float,
    max_marks: float,
    db_path: Path = DB_PATH,
) -> bool:
    """Update an existing mark record."""
    clean_subject, obtained, maximum = _validate_mark_fields(
        subject, marks_obtained, max_marks
    )
    with get_connection(db_path) as conn:
        try:
            cursor = conn.execute(
                """
                UPDATE marks
                SET subject = ?, marks_obtained = ?, max_marks = ?
                WHERE mark_id = ?;
                """,
                (clean_subject, obtained, maximum, int(mark_id)),
            )
        except sqlite3.IntegrityError as exc:
            raise ValueError(
                f"Another mark entry for '{clean_subject}' already exists for this student."
            ) from exc
        return cursor.rowcount > 0


def delete_mark(mark_id: int, db_path: Path = DB_PATH) -> bool:
    """Delete a mark record by mark_id."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM marks WHERE mark_id = ?;",
            (int(mark_id),),
        )
        return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Joined Academic Report Summary
# ---------------------------------------------------------------------------


def get_student_report_summary(db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    """Aggregate marks per student across both tables."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT s.student_id,
                   s.name,
                   s.course,
                   s.semester,
                   s.email,
                   COUNT(m.mark_id) AS subjects_count,
                   COALESCE(ROUND(SUM(m.marks_obtained), 2), 0.0) AS total_obtained,
                   COALESCE(ROUND(SUM(m.max_marks), 2), 0.0) AS total_max,
                   CASE
                       WHEN COALESCE(SUM(m.max_marks), 0) > 0
                       THEN ROUND((SUM(m.marks_obtained) * 100.0) / SUM(m.max_marks), 2)
                       ELSE 0.0
                   END AS overall_percentage
            FROM students s
            LEFT JOIN marks m ON s.student_id = m.student_id
            GROUP BY s.student_id, s.name, s.course, s.semester, s.email
            ORDER BY s.student_id ASC;
            """
        ).fetchall()
    return [dict(row) for row in rows]

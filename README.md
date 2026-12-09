# Student Academic Record Management

A pure **Python + Streamlit** web application for managing student profiles and academic marks using a two-table SQLite database (`student_records.db`) with full **CRUD** (Create, Read, Update, Delete) functionality.

## Database Schema (2 Tables)

1. **`students`** (5 attributes):
   - `student_id` (`TEXT PRIMARY KEY`)
   - `name` (`TEXT NOT NULL`)
   - `course` (`TEXT NOT NULL`)
   - `semester` (`INTEGER NOT NULL`)
   - `email` (`TEXT NOT NULL`)

2. **`marks`**:
   - `mark_id` (`INTEGER PRIMARY KEY AUTOINCREMENT`)
   - `student_id` (`TEXT NOT NULL`, Foreign Key -> `students.student_id` with `ON DELETE CASCADE`)
   - `subject` (`TEXT NOT NULL`)
   - `marks_obtained` (`REAL NOT NULL`)
   - `max_marks` (`REAL NOT NULL`)

## Features (Step 1)

- **Students (Table 1) CRUD**: Add, view/search, update, and delete students (with cascade delete warning).
- **Marks (Table 2) CRUD**: Add, view/filter by student, update, and delete subject marks with score validation.
- **Overview & Academic Report**: Aggregated student performance summary across both tables and individual student report cards.

## How to Run

```bash
pip install -r requirements.txt
python -m streamlit run app.py
```

"""Streamlit web app for Student Academic Record Management (Step 1)."""

from __future__ import annotations

import streamlit as st

import database as db

st.set_page_config(
    page_title="Student Academic Record Management",
    page_icon="🎓",
    layout="wide",
)

db.init_db()


def _set_flash(kind: str, message: str) -> None:
    """Store a one-time notification message across st.rerun()."""
    st.session_state["flash"] = (kind, message)


def _show_flash() -> None:
    """Display and clear any pending notification message."""
    flash = st.session_state.pop("flash", None)
    if not flash:
        return
    kind, message = flash
    if kind == "success":
        st.success(message)
    elif kind == "warning":
        st.warning(message)
    else:
        st.info(message)


def _format_student_option(student: dict) -> str:
    return f"{student['student_id']} — {student['name']} ({student['course']}, Sem {student['semester']})"


def _format_mark_option(mark: dict) -> str:
    return (
        f"#{mark['mark_id']} | {mark['student_id']} ({mark['student_name']}) "
        f"— {mark['subject']}: {mark['marks_obtained']}/{mark['max_marks']}"
    )


def render_overview_tab(students: list[dict], marks: list[dict]) -> None:
    """Render summary metrics, joined report table, and individual report view."""
    st.subheader("Academic Overview")

    summary_rows = db.get_student_report_summary()
    scored_students = [r for r in summary_rows if r["subjects_count"] > 0]
    avg_pct = (
        round(
            sum(r["overall_percentage"] for r in scored_students) / len(scored_students),
            2,
        )
        if scored_students
        else 0.0
    )

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Students (Table 1)", len(students))
    col2.metric("Total Mark Entries (Table 2)", len(marks))
    col3.metric("Class Average (%)", f"{avg_pct:.2f}%")

    st.divider()
    st.subheader("Consolidated Student Report (Table 1 + Table 2)")
    if summary_rows:
        st.dataframe(
            summary_rows,
            width="stretch",
            hide_index=True,
            column_config={
                "student_id": "Student ID",
                "name": "Name",
                "course": "Course",
                "semester": "Semester",
                "email": "Email",
                "subjects_count": "Subjects",
                "total_obtained": "Total Obtained",
                "total_max": "Total Max",
                "overall_percentage": st.column_config.NumberColumn(
                    "Overall %", format="%.2f%%"
                ),
            },
        )
    else:
        st.info("No students found yet. Add a student in the 'Students (Table 1)' tab.")

    if students:
        st.divider()
        st.subheader("Individual Student Report Card")
        selected = st.selectbox(
            "Select a student to view their profile and marks",
            options=students,
            format_func=_format_student_option,
            key="overview_student_select",
        )
        student_marks = db.get_marks(selected["student_id"])
        info_cols = st.columns(5)
        info_cols[0].write(f"**Student ID:** {selected['student_id']}")
        info_cols[1].write(f"**Name:** {selected['name']}")
        info_cols[2].write(f"**Course:** {selected['course']}")
        info_cols[3].write(f"**Semester:** {selected['semester']}")
        info_cols[4].write(f"**Email:** {selected['email']}")

        if student_marks:
            st.dataframe(
                student_marks,
                width="stretch",
                hide_index=True,
                column_order=[
                    "mark_id",
                    "subject",
                    "marks_obtained",
                    "max_marks",
                    "percentage",
                ],
                column_config={
                    "mark_id": "Mark ID",
                    "subject": "Subject",
                    "marks_obtained": "Marks Obtained",
                    "max_marks": "Max Marks",
                    "percentage": st.column_config.NumberColumn(
                        "Percentage", format="%.2f%%"
                    ),
                },
            )
        else:
            st.info("No marks recorded for this student yet.")


def render_students_tab(students: list[dict]) -> None:
    """Render full CRUD UI for Table 1 (students, strictly 5 attributes)."""
    st.subheader("Students — Table 1 (5 Attributes)")
    st.caption(
        "Attributes: `student_id`, `name`, `course`, `semester`, `email`"
    )

    view_tab, add_tab, edit_tab, delete_tab = st.tabs(
        ["View / Search", "Add Student", "Update Student", "Delete Student"]
    )

    with view_tab:
        search = st.text_input(
            "Search students by ID, name, course, or email",
            placeholder="Type to filter...",
            key="student_search_input",
        )
        filtered = db.get_students(search)
        if filtered:
            st.dataframe(
                filtered,
                width="stretch",
                hide_index=True,
                column_config={
                    "student_id": "Student ID",
                    "name": "Name",
                    "course": "Course",
                    "semester": "Semester",
                    "email": "Email",
                },
            )
        else:
            st.info("No matching student records found.")

    with add_tab:
        with st.form("add_student_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            student_id = c1.text_input("Student ID *", placeholder="e.g., 2310990001")
            name = c2.text_input("Full Name *", placeholder="e.g., Anushka Sharma")
            c3, c4, c5 = st.columns(3)
            course = c3.text_input("Course *", placeholder="e.g., B.Tech CSE")
            semester = c4.number_input("Semester *", min_value=1, max_value=12, value=3, step=1)
            email = c5.text_input("Email *", placeholder="e.g., student@chitkara.edu.in")
            submitted = st.form_submit_button("Add Student", type="primary")
            if submitted:
                try:
                    db.create_student(student_id, name, course, int(semester), email)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    _set_flash("success", f"Added student '{student_id.strip()}'.")
                    st.rerun()

    with edit_tab:
        if not students:
            st.info("No students available to update.")
        else:
            selected = st.selectbox(
                "Choose a student to update",
                options=students,
                format_func=_format_student_option,
                key="update_student_select",
            )
            with st.form(f"update_student_form_{selected['student_id']}"):
                st.text_input(
                    "Student ID (Primary Key)",
                    value=selected["student_id"],
                    disabled=True,
                )
                c1, c2 = st.columns(2)
                name = c1.text_input("Full Name *", value=selected["name"])
                course = c2.text_input("Course *", value=selected["course"])
                c3, c4 = st.columns(2)
                semester = c3.number_input(
                    "Semester *",
                    min_value=1,
                    max_value=12,
                    value=int(selected["semester"]),
                    step=1,
                )
                email = c4.text_input("Email *", value=selected["email"])
                submitted = st.form_submit_button("Save Changes", type="primary")
                if submitted:
                    try:
                        updated = db.update_student(
                            selected["student_id"], name, course, int(semester), email
                        )
                    except ValueError as exc:
                        st.error(str(exc))
                    else:
                        if updated:
                            _set_flash(
                                "success",
                                f"Updated student '{selected['student_id']}'.",
                            )
                            st.rerun()
                        else:
                            st.error("Student record was not found.")

    with delete_tab:
        if not students:
            st.info("No students available to delete.")
        else:
            selected = st.selectbox(
                "Choose a student to delete",
                options=students,
                format_func=_format_student_option,
                key="delete_student_select",
            )
            st.warning(
                f"Deleting **{selected['name']} ({selected['student_id']})** "
                "will also permanently delete all their marks from Table 2."
            )
            confirm = st.checkbox(
                "I understand and want to delete this student record.",
                key="confirm_delete_student",
            )
            if st.button(
                "Delete Student",
                type="primary",
                disabled=not confirm,
                key="delete_student_btn",
            ):
                if db.delete_student(selected["student_id"]):
                    _set_flash(
                        "success",
                        f"Deleted student '{selected['student_id']}' and linked marks.",
                    )
                    st.rerun()
                else:
                    st.error("Could not delete student.")


def render_marks_tab(students: list[dict], marks: list[dict]) -> None:
    """Render full CRUD UI for Table 2 (marks linked to students)."""
    st.subheader("Student Marks — Table 2")
    st.caption("Linked to Table 1 (`students`) via foreign key `student_id`.")

    view_tab, add_tab, edit_tab, delete_tab = st.tabs(
        ["View Marks", "Add Marks", "Update Marks", "Delete Marks"]
    )

    with view_tab:
        filter_options = ["All Students"] + [s["student_id"] for s in students]
        student_labels = {s["student_id"]: _format_student_option(s) for s in students}
        selected_filter = st.selectbox(
            "Filter by student",
            options=filter_options,
            format_func=lambda x: x if x == "All Students" else student_labels[x],
            key="marks_filter_select",
        )
        rows = (
            db.get_marks()
            if selected_filter == "All Students"
            else db.get_marks(selected_filter)
        )
        if rows:
            st.dataframe(
                rows,
                width="stretch",
                hide_index=True,
                column_config={
                    "mark_id": "Mark ID",
                    "student_id": "Student ID",
                    "student_name": "Student Name",
                    "subject": "Subject",
                    "marks_obtained": "Marks Obtained",
                    "max_marks": "Max Marks",
                    "percentage": st.column_config.NumberColumn(
                        "Percentage", format="%.2f%%"
                    ),
                },
            )
        else:
            st.info("No marks found for this selection.")

    with add_tab:
        if not students:
            st.info("Add at least one student in Table 1 before adding marks.")
        else:
            with st.form("add_mark_form", clear_on_submit=True):
                selected_student = st.selectbox(
                    "Student *",
                    options=students,
                    format_func=_format_student_option,
                )
                c1, c2, c3 = st.columns(3)
                subject = c1.text_input("Subject *", placeholder="e.g., Data Structures")
                marks_obtained = c2.number_input(
                    "Marks Obtained *", min_value=0.0, max_value=1000.0, value=0.0, step=1.0
                )
                max_marks = c3.number_input(
                    "Maximum Marks *", min_value=1.0, max_value=1000.0, value=100.0, step=1.0
                )
                submitted = st.form_submit_button("Add Marks", type="primary")
                if submitted:
                    try:
                        db.create_mark(
                            selected_student["student_id"],
                            subject,
                            marks_obtained,
                            max_marks,
                        )
                    except ValueError as exc:
                        st.error(str(exc))
                    else:
                        _set_flash(
                            "success",
                            f"Added marks for '{subject.strip()}' ({selected_student['student_id']}).",
                        )
                        st.rerun()

    with edit_tab:
        if not marks:
            st.info("No mark records available to update.")
        else:
            selected_mark = st.selectbox(
                "Select a mark record to update",
                options=marks,
                format_func=_format_mark_option,
                key="update_mark_select",
            )
            with st.form(f"update_mark_form_{selected_mark['mark_id']}"):
                st.text_input(
                    "Student",
                    value=f"{selected_mark['student_id']} — {selected_mark['student_name']}",
                    disabled=True,
                )
                c1, c2, c3 = st.columns(3)
                subject = c1.text_input("Subject *", value=selected_mark["subject"])
                max_marks = c3.number_input(
                    "Maximum Marks *",
                    min_value=1.0,
                    max_value=1000.0,
                    value=float(selected_mark["max_marks"]),
                    step=1.0,
                )
                marks_obtained = c2.number_input(
                    "Marks Obtained *",
                    min_value=0.0,
                    max_value=1000.0,
                    value=float(selected_mark["marks_obtained"]),
                    step=1.0,
                )
                submitted = st.form_submit_button("Save Mark Changes", type="primary")
                if submitted:
                    try:
                        updated = db.update_mark(
                            selected_mark["mark_id"],
                            subject,
                            marks_obtained,
                            max_marks,
                        )
                    except ValueError as exc:
                        st.error(str(exc))
                    else:
                        if updated:
                            _set_flash(
                                "success",
                                f"Updated mark record #{selected_mark['mark_id']}.",
                            )
                            st.rerun()
                        else:
                            st.error("Mark record was not found.")

    with delete_tab:
        if not marks:
            st.info("No mark records available to delete.")
        else:
            selected_mark = st.selectbox(
                "Select a mark record to delete",
                options=marks,
                format_func=_format_mark_option,
                key="delete_mark_select",
            )
            confirm = st.checkbox(
                f"Confirm deletion of mark #{selected_mark['mark_id']} ({selected_mark['subject']}).",
                key="confirm_delete_mark",
            )
            if st.button(
                "Delete Mark",
                type="primary",
                disabled=not confirm,
                key="delete_mark_btn",
            ):
                if db.delete_mark(selected_mark["mark_id"]):
                    _set_flash(
                        "success",
                        f"Deleted mark record #{selected_mark['mark_id']}.",
                    )
                    st.rerun()
                else:
                    st.error("Could not delete mark record.")


def main() -> None:
    """Application entry point."""
    st.title("🎓 Student Academic Record Management")
    st.caption(
        "Built strictly with Python & Streamlit | Two-table SQLite database with full CRUD operations."
    )

    _show_flash()

    students = db.get_students()
    marks = db.get_marks()

    with st.sidebar:
        st.header("Database Schema")
        st.markdown(
            "**Table 1: `students` (5 attributes)**\n"
            "- `student_id` (Primary Key)\n"
            "- `name`\n"
            "- `course`\n"
            "- `semester`\n"
            "- `email`\n\n"
            "**Table 2: `marks`**\n"
            "- `mark_id` (Primary Key)\n"
            "- `student_id` (Foreign Key)\n"
            "- `subject`\n"
            "- `marks_obtained`\n"
            "- `max_marks`"
        )
        st.divider()
        st.metric("Students", len(students))
        st.metric("Mark Records", len(marks))

    overview_tab, students_tab, marks_tab = st.tabs(
        ["📊 Overview & Reports", "👤 Students (Table 1)", "📝 Marks (Table 2)"]
    )

    with overview_tab:
        render_overview_tab(students, marks)
    with students_tab:
        render_students_tab(students)
    with marks_tab:
        render_marks_tab(students, marks)


if __name__ == "__main__":
    main()

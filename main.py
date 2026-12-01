"""main.py - Menu-driven program for the College Examination and Result Processing System.

Run:  python main.py
"""

from models import (Student, Subject, ResultError, ValidationError)
from result_processor import ResultProcessor


# ---------------------------------------------------------------------------
# Input helpers
# ---------------------------------------------------------------------------
def ask_text(prompt):
    return input(prompt).strip()


def ask_max(prompt, default=75):
    """Ask for a maximum mark; Enter keeps the default."""
    raw = input(f"{prompt} [{default}]: ").strip()
    if raw == "":
        return default
    try:
        value = float(raw)
    except ValueError:
        raise ValidationError(f"Maximum marks must be a number, got '{raw}'.")
    if value <= 0:
        raise ValidationError("Maximum marks must be greater than zero.")
    return value


def enter_subject_marks(student):
    """Loop: read subject name, maxima and marks (Enter on a mark = pending)."""
    print("\nEnter subject marks. Leave the subject name blank to finish.")
    print("Leave a mark blank if it is not available yet (it will be flagged PENDING).")
    while True:
        name = ask_text("\nSubject name: ")
        if name == "":
            break
        try:
            subject = Subject(name, ask_max("  Max internal"), ask_max("  Max external"))
            internal = ask_text("  Internal marks: ")
            external = ask_text("  External marks: ")
            student.add_marks(subject, internal, external)
            print(f"  -> Saved marks for {subject.name}.")
        except ResultError as err:
            print(f"  ! {err}  (subject not saved, try again)")


# ---------------------------------------------------------------------------
# Menu actions
# ---------------------------------------------------------------------------
def add_student_flow(processor):
    sid = ask_text("Student ID: ")
    name = ask_text("Student name: ")
    dept = ask_text("Department: ")
    student = Student(sid, name, dept)   # validates input
    processor.add_student(student)       # validates unique ID
    print(f"Student {student} added.")
    enter_subject_marks(student)


def update_marks_flow(processor):
    student = processor.get_student(ask_text("Student ID: "))
    print(f"Updating marks for {student}")
    enter_subject_marks(student)


def marksheet_flow(processor):
    student = processor.get_student(ask_text("Student ID: "))
    print(student.marksheet())


def all_marksheets_flow(processor):
    if len(processor) == 0:
        print("The class list is empty.")
        return
    for student in processor.sort_students("id", descending=False):
        print(student.marksheet())


def search_flow(processor):
    matches = processor.search(ask_text("Search (ID / name / department): "))
    if not matches:
        print("No matching students.")
        return
    for s in matches:
        r = s.result
        pct = "PENDING" if r.percentage is None else f"{r.percentage:.2f}%"
        print(f"  {s}  |  {pct}  |  {r.status}")


def sort_flow(processor):
    print("Sort by: 1) Percentage (high->low)  2) Name  3) ID  4) Department")
    choice = ask_text("Choice: ")
    options = {"1": ("percentage", True), "2": ("name", False),
               "3": ("id", False), "4": ("department", False)}
    if choice not in options:
        raise ValidationError("Please choose 1, 2, 3 or 4.")
    key, desc = options[choice]
    rows = processor.sort_students(key, desc)
    if not rows:
        print("The class list is empty.")
        return
    print(f"\n{'ID':<8}{'Name':<18}{'Dept':<8}{'Percent':>9}  Result")
    for s in rows:
        pct = s.result.percentage
        pct_txt = "PENDING" if pct is None else f"{pct:.2f}%"
        print(f"{s.student_id:<8}{s.name:<18}{s.department:<8}{pct_txt:>9}  {s.result.status}")


def export_flow(processor):
    path = ask_text("CSV file name [result_summary.csv]: ") or "result_summary.csv"
    print(f"Result summary exported to: {processor.export_csv(path)}")


def load_sample_data(processor):
    """Loads the PDF's sample student plus a few extra to demo every feature."""
    data = [
        ("S101", "Kavya", "CSE", [("Python", 24, 62), ("Database", 20, 55)]),
        ("S102", "Rahul", "CSE", [("Python", 30, 60), ("Database", 28, 62)]),
        ("S103", "Meena", "AIML", [("Python", 40, 68), ("Database", 38, 70)]),
        ("S104", "Aman", "AIML", [("Python", 10, 20), ("Database", 30, 50)]),   # fails
        ("S105", "Sneha", "ISE", [("Python", 24, 62), ("Database", None, None)]),  # pending
        ("S106", "Divya", "CSE", [("Python", 38, 70), ("Database", 40, 68)]),   # ties Meena
    ]
    added = 0
    for sid, name, dept, subjects in data:
        try:
            student = Student(sid, name, dept)
            for sub, internal, external in subjects:
                student.add_marks(Subject(sub, 75, 75), internal, external)
            processor.add_student(student)
            added += 1
        except ResultError as err:
            print(f"  skipped {sid}: {err}")
    print(f"Sample data loaded ({added} students added).")


MENU = """
================ COLLEGE EXAMINATION & RESULT SYSTEM ================
 1. Add student and enter marks
 2. Add / update marks of an existing student
 3. Show individual marksheet
 4. Show all marksheets
 5. Class performance report (pass/fail, average, topper)
 6. Search students
 7. Sort / list students
 8. Department-wise ranking        (bonus)
 9. Export result summary to CSV   (bonus)
10. Load sample data (Kavya S101 + demo students)
 0. Exit
======================================================================"""


def main():
    processor = ResultProcessor()
    actions = {
        "1": add_student_flow,
        "2": update_marks_flow,
        "3": marksheet_flow,
        "4": all_marksheets_flow,
        "5": lambda p: print(p.summary_text()),
        "6": search_flow,
        "7": sort_flow,
        "8": lambda p: print(p.department_ranking_text()),
        "9": export_flow,
        "10": load_sample_data,
    }
    while True:
        print(MENU)
        try:
            choice = input("Enter choice: ").strip()
            if choice == "0":
                print("Goodbye!")
                break
            action = actions.get(choice)
            if action is None:
                print("Invalid choice. Please enter a number from the menu.")
                continue
            action(processor)
        except ResultError as err:          # validation / duplicate / not found / empty class
            print(f"Error: {err}")
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break


if __name__ == "__main__":
    main()

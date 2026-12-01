"""test_cases.py - Unit tests (valid, invalid and boundary cases).

Run:  python -m unittest test_cases -v
"""

import os
import tempfile
import unittest

from models import (Student, Subject, ValidationError, DuplicateStudentError,
                    EmptyClassError, StudentNotFoundError, PASS, FAIL, PENDING)
from result_processor import ResultProcessor


def make_student(sid, name, dept, py, db):
    """py / db are (internal, external) tuples, max 75 each."""
    s = Student(sid, name, dept)
    s.add_marks(Subject("Python"), *py)
    s.add_marks(Subject("Database"), *db)
    return s


class TestResultSystem(unittest.TestCase):

    # TC1 - VALID: the sample input from the activity sheet
    def test_01_sample_input_from_sheet(self):
        kavya = make_student("S101", "Kavya", "CSE", (24, 62), (20, 55))
        r = kavya.result
        marks = {m.subject.name: m.total for m in r.subject_marks}
        self.assertEqual(marks, {"Python": 86, "Database": 75})
        self.assertEqual(r.total_obtained, 161)
        self.assertEqual(r.total_max, 300)
        self.assertEqual(f"{r.percentage:.2f}", "53.67")
        self.assertEqual(r.status, PASS)
        self.assertEqual(r.grade, "B")
        self.assertIn("Overall: 161/300 (53.67%)", kavya.marksheet())

    # TC2 - INVALID: marks above the maximum are rejected
    def test_02_marks_above_maximum_rejected(self):
        s = Student("S1", "Test", "CSE")
        with self.assertRaises(ValidationError):
            s.add_marks(Subject("Python"), 76, 50)

    # TC3 - INVALID: negative and non-numeric marks are rejected
    def test_03_negative_and_non_numeric_rejected(self):
        s = Student("S1", "Test", "CSE")
        with self.assertRaises(ValidationError):
            s.add_marks(Subject("Python"), -1, 50)
        with self.assertRaises(ValidationError):
            s.add_marks(Subject("Python"), "abc", 50)

    # TC4 - BOUNDARY: internal pass mark = 25% of 75 = 18.75 -> 18 fails, 19 passes
    def test_04_boundary_internal_pass_mark(self):
        just_fail = make_student("S1", "A", "CSE", (18, 60), (40, 40))
        just_pass = make_student("S2", "B", "CSE", (19, 60), (40, 40))
        self.assertEqual(just_fail.result.subject_marks[0].status, FAIL)
        self.assertEqual(just_pass.result.subject_marks[0].status, PASS)

    # TC5 - BOUNDARY: full marks (75+75) gives 100% and grade O; zero marks fails
    def test_05_boundary_full_and_zero_marks(self):
        top = make_student("S1", "Full", "CSE", (75, 75), (75, 75))
        zero = make_student("S2", "Zero", "CSE", (0, 0), (0, 0))
        self.assertEqual(top.result.percentage, 100)
        self.assertEqual(top.result.grade, "O")
        self.assertEqual(zero.result.status, FAIL)
        self.assertEqual(zero.result.grade, "F")

    # TC6 - one component fails although the total is high -> subject FAIL
    def test_06_component_fail_overrides_total(self):
        s = make_student("S1", "A", "CSE", (75, 20), (60, 60))  # external 20 < 26.25
        self.assertEqual(s.result.subject_marks[0].status, FAIL)
        self.assertEqual(s.result.status, FAIL)

    # TC7 - missing marks are PENDING, never silently zero
    def test_07_missing_marks_flagged_pending(self):
        s = make_student("S1", "A", "CSE", (24, 62), (None, None))
        self.assertEqual(s.result.subject_marks[1].status, PENDING)
        self.assertEqual(s.result.status, PENDING)
        self.assertIsNone(s.result.percentage)
        self.assertIn("PENDING", s.marksheet())

    # TC8 - student IDs must be unique
    def test_08_duplicate_student_id_rejected(self):
        p = ResultProcessor()
        p.add_student(Student("S101", "Kavya", "CSE"))
        with self.assertRaises(DuplicateStudentError):
            p.add_student(Student("s101", "Someone Else", "ISE"))   # case-insensitive

    # TC9 - empty class list is handled
    def test_09_empty_class_handled(self):
        p = ResultProcessor()
        with self.assertRaises(EmptyClassError):
            p.class_summary()
        self.assertEqual(p.toppers(), [])
        with self.assertRaises(StudentNotFoundError):
            p.get_student("S999")

    # TC10 - ties for highest score return every topper
    def test_10_tie_for_highest_score(self):
        p = ResultProcessor()
        p.add_student(make_student("S1", "Meena", "AIML", (40, 68), (38, 70)))
        p.add_student(make_student("S2", "Divya", "CSE", (38, 70), (40, 68)))
        p.add_student(make_student("S3", "Kavya", "CSE", (24, 62), (20, 55)))
        self.assertEqual({s.name for s in p.toppers()}, {"Meena", "Divya"})

    # TC11 - class statistics
    def test_11_class_summary_counts(self):
        p = ResultProcessor()
        p.add_student(make_student("S1", "Pass", "CSE", (40, 60), (40, 60)))
        p.add_student(make_student("S2", "Fail", "CSE", (5, 5), (5, 5)))
        p.add_student(make_student("S3", "Pend", "CSE", (40, 60), (None, None)))
        d = p.class_summary()
        self.assertEqual((d["total"], d["passed"], d["failed"], d["pending"]), (3, 1, 1, 1))

    # TC12 - search, sort, department ranking and CSV export
    def test_12_search_sort_rank_export(self):
        p = ResultProcessor()
        p.add_student(make_student("S1", "Asha", "CSE", (40, 60), (40, 60)))
        p.add_student(make_student("S2", "Bala", "CSE", (30, 50), (30, 50)))
        p.add_student(make_student("S3", "Chitra", "ISE", (35, 55), (35, 55)))
        self.assertEqual([s.name for s in p.search("cse")], ["Asha", "Bala"])
        self.assertEqual([s.name for s in p.sort_students("percentage")], ["Asha", "Chitra", "Bala"])
        ranks = {s.name: r for r, s in p.department_ranking()["CSE"]}
        self.assertEqual(ranks, {"Asha": 1, "Bala": 2})
        with tempfile.TemporaryDirectory() as tmp:
            path = p.export_csv(os.path.join(tmp, "out.csv"))
            with open(path, encoding="utf-8") as f:
                self.assertEqual(len(f.readlines()), 4)   # header + 3 students


if __name__ == "__main__":
    unittest.main(verbosity=2)

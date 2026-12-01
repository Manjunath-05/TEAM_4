"""models.py - Domain classes for the College Examination and Result Processing System.

Classes (OOP concepts used):
    Person        - base class (encapsulation with private attribute + property)
    Student       - inherits Person (inheritance), owns a Result (composition)
    Subject       - subject definition with maximum marks and pass rules
    SubjectMarks  - one subject's internal/external marks for one student
    Result        - collection of SubjectMarks + overall calculations

Relationships:
    Student  1 ---- 1  Result
    Result   1 ---- *  SubjectMarks
    SubjectMarks * -- 1 Subject
"""

import math

# ---------------------------------------------------------------------------
# DOCUMENTED RULES  (change them here only)
# ---------------------------------------------------------------------------
# Pass criteria (applied to EACH required component):
INTERNAL_PASS_PCT = 25   # internal marks must be >= 25% of internal maximum
EXTERNAL_PASS_PCT = 35   # external marks must be >= 35% of external maximum
SUBJECT_PASS_PCT = 40    # subject total must be >= 40% of subject maximum
OVERALL_PASS_PCT = 40    # overall percentage must be >= 40%

# Grade scale (applied to percentage). Any failed subject/overall result = "F".
GRADE_SCALE = [
    (90, "O"),    # 90 - 100  Outstanding
    (80, "A+"),   # 80 - 89.99
    (70, "A"),    # 70 - 79.99
    (60, "B+"),   # 60 - 69.99
    (50, "B"),    # 50 - 59.99
    (40, "C"),    # 40 - 49.99
    (0, "F"),     # below 40   Fail
]

PASS, FAIL, PENDING = "PASS", "FAIL", "PENDING"


# ---------------------------------------------------------------------------
# CUSTOM EXCEPTIONS
# ---------------------------------------------------------------------------
class ResultError(Exception):
    """Base class for all application errors."""


class ValidationError(ResultError):
    """Raised when input data is invalid."""


class DuplicateStudentError(ResultError):
    """Raised when a Student ID already exists."""


class StudentNotFoundError(ResultError):
    """Raised when a Student ID does not exist."""


class EmptyClassError(ResultError):
    """Raised when an operation needs students but the class list is empty."""


# ---------------------------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------------------------
def grade_for(percentage):
    """Return the letter grade for a percentage using GRADE_SCALE."""
    for cutoff, grade in GRADE_SCALE:
        if percentage >= cutoff:
            return grade
    return "F"


def parse_mark(value, maximum, label):
    """Validate one mark. Returns a float, or None if the mark is missing (pending).

    Raises ValidationError for non-numeric, negative, or above-maximum marks.
    """
    if value is None:
        return None
    if isinstance(value, str):
        value = value.strip()
        if value == "":
            return None
    try:
        mark = float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{label} marks must be a number, got '{value}'.")
    if not math.isfinite(mark):
        raise ValidationError(f"{label} marks must be a finite number.")
    if mark < 0 or mark > maximum:
        raise ValidationError(f"{label} marks must be between 0 and {maximum:g}, got {mark:g}.")
    return mark


def fmt(value):
    """Format a mark for display (24.0 -> '24', None -> 'PENDING')."""
    return "PENDING" if value is None else f"{value:g}"


# ---------------------------------------------------------------------------
# CLASSES
# ---------------------------------------------------------------------------
class Person:
    """Base class: anything with a name. Name is encapsulated (private + property)."""

    def __init__(self, name):
        self.name = name  # goes through the validating setter below

    @property
    def name(self):
        return self.__name

    @name.setter
    def name(self, value):
        if not isinstance(value, str) or not value.strip():
            raise ValidationError("Name cannot be empty.")
        self.__name = value.strip()


class Subject:
    """A subject with maximum internal/external marks and its pass rules."""

    def __init__(self, name, max_internal=75, max_external=75):
        if not isinstance(name, str) or not name.strip():
            raise ValidationError("Subject name cannot be empty.")
        if max_internal <= 0 or max_external <= 0:
            raise ValidationError("Maximum marks must be greater than zero.")
        self.__name = name.strip()
        self.__max_internal = max_internal
        self.__max_external = max_external

    @property
    def name(self):
        return self.__name

    @property
    def max_internal(self):
        return self.__max_internal

    @property
    def max_external(self):
        return self.__max_external

    @property
    def max_total(self):
        return self.__max_internal + self.__max_external

    def internal_passed(self, mark):
        return mark * 100 >= self.__max_internal * INTERNAL_PASS_PCT

    def external_passed(self, mark):
        return mark * 100 >= self.__max_external * EXTERNAL_PASS_PCT

    def total_passed(self, total):
        return total * 100 >= self.max_total * SUBJECT_PASS_PCT


class SubjectMarks:
    """Internal + external marks of one student in one subject (None = pending)."""

    def __init__(self, subject, internal=None, external=None):
        self.__subject = subject
        self.__internal = parse_mark(internal, subject.max_internal, f"{subject.name} internal")
        self.__external = parse_mark(external, subject.max_external, f"{subject.name} external")

    @property
    def subject(self):
        return self.__subject

    @property
    def internal(self):
        return self.__internal

    @property
    def external(self):
        return self.__external

    @property
    def is_complete(self):
        return self.__internal is not None and self.__external is not None

    @property
    def total(self):
        """Subject total, or None while any component is pending."""
        return (self.__internal + self.__external) if self.is_complete else None

    @property
    def percentage(self):
        return None if not self.is_complete else self.total * 100 / self.__subject.max_total

    @property
    def status(self):
        if not self.is_complete:
            return PENDING
        s = self.__subject
        ok = (s.internal_passed(self.__internal)
              and s.external_passed(self.__external)
              and s.total_passed(self.total))
        return PASS if ok else FAIL

    @property
    def grade(self):
        if self.status == PENDING:
            return "N/A"
        if self.status == FAIL:
            return "F"
        return grade_for(self.percentage)


class Result:
    """All subject marks of one student plus overall calculations."""

    def __init__(self):
        self.__marks = {}  # subject name (lower case) -> SubjectMarks

    def set_marks(self, subject, internal=None, external=None):
        """Add or replace marks for a subject (validates before storing)."""
        self.__marks[subject.name.lower()] = SubjectMarks(subject, internal, external)

    @property
    def subject_marks(self):
        return list(self.__marks.values())

    @property
    def has_pending(self):
        return (not self.__marks) or any(not m.is_complete for m in self.__marks.values())

    @property
    def total_obtained(self):
        return sum(m.total for m in self.__marks.values() if m.is_complete)

    @property
    def total_max(self):
        return sum(m.subject.max_total for m in self.__marks.values() if m.is_complete)

    @property
    def percentage(self):
        """Overall percentage, or None while any mark is pending."""
        if self.has_pending or self.total_max == 0:
            return None
        return self.total_obtained * 100 / self.total_max

    @property
    def status(self):
        if self.has_pending:
            return PENDING
        if any(m.status == FAIL for m in self.__marks.values()):
            return FAIL
        return PASS if self.percentage >= OVERALL_PASS_PCT else FAIL

    @property
    def grade(self):
        if self.status == PENDING:
            return "N/A"
        if self.status == FAIL:
            return "F"
        return grade_for(self.percentage)


class Student(Person):
    """A student (inherits Person). Owns exactly one Result."""

    def __init__(self, student_id, name, department):
        super().__init__(name)
        sid = str(student_id).strip().upper()
        dept = str(department).strip().upper()
        if not sid:
            raise ValidationError("Student ID cannot be empty.")
        if not dept:
            raise ValidationError("Department cannot be empty.")
        self.__student_id = sid
        self.__department = dept
        self.__result = Result()

    @property
    def student_id(self):
        return self.__student_id

    @property
    def department(self):
        return self.__department

    @property
    def result(self):
        return self.__result

    def add_marks(self, subject, internal=None, external=None):
        self.__result.set_marks(subject, internal, external)

    def marksheet(self):
        """Return the individual marksheet as a printable string."""
        r = self.__result
        lines = ["=" * 62,
                 f"Student: {self.name} ({self.student_id})  |  Dept: {self.department}",
                 "-" * 62]
        if not r.subject_marks:
            lines.append("No marks entered yet (result PENDING).")
        else:
            compact = []
            for m in r.subject_marks:
                if m.is_complete:
                    compact.append(f"{m.subject.name}: {m.total:g}/{m.subject.max_total:g}")
                else:
                    compact.append(f"{m.subject.name}: PENDING")
            lines.append(" | ".join(compact))
            lines.append("")
            for m in r.subject_marks:
                lines.append(
                    f"{m.subject.name:<14} Int {fmt(m.internal):>7}/{m.subject.max_internal:g}  "
                    f"Ext {fmt(m.external):>7}/{m.subject.max_external:g}  "
                    f"Grade {m.grade:<3} {m.status}")
        lines.append("-" * 62)
        if r.has_pending:
            lines.append(f"Overall: {r.total_obtained:g}/{r.total_max:g} (completed subjects only)"
                         f" | Result: PENDING")
        else:
            lines.append(f"Overall: {r.total_obtained:g}/{r.total_max:g} ({r.percentage:.2f}%)"
                         f" | Grade {r.grade} | Result: {r.status}")
        lines.append("=" * 62)
        return "\n".join(lines)

    def __str__(self):
        return f"{self.student_id} - {self.name} ({self.department})"

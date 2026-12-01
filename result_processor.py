"""result_processor.py - Class-level processing: add/search/sort, statistics, topper,
department ranking (bonus) and CSV export (bonus)."""

import csv

from models import (DuplicateStudentError, StudentNotFoundError, EmptyClassError,
                    ValidationError, PASS, FAIL, PENDING)


class ResultProcessor:
    """Holds all students of the class (dictionary keyed by unique Student ID)."""

    def __init__(self):
        self.__students = {}

    # ---- basic record handling -------------------------------------------
    def add_student(self, student):
        """Register a student. Student IDs must be unique."""
        if student.student_id in self.__students:
            raise DuplicateStudentError(f"Student ID '{student.student_id}' already exists.")
        self.__students[student.student_id] = student

    def get_student(self, student_id):
        sid = str(student_id).strip().upper()
        if sid not in self.__students:
            raise StudentNotFoundError(f"No student found with ID '{sid}'.")
        return self.__students[sid]

    @property
    def students(self):
        return list(self.__students.values())

    def __len__(self):
        return len(self.__students)

    # ---- search & sort -----------------------------------------------------
    def search(self, keyword):
        """Case-insensitive search on ID, name or department."""
        key = str(keyword).strip().lower()
        if not key:
            raise ValidationError("Search keyword cannot be empty.")
        return [s for s in self.students
                if key in s.student_id.lower() or key in s.name.lower()
                or key in s.department.lower()]

    def sort_students(self, by="percentage", descending=True):
        """Sort by 'percentage', 'name', 'id' or 'department'. Pending results go last."""
        if by == "name":
            return sorted(self.students, key=lambda s: s.name.lower(), reverse=descending)
        if by == "id":
            return sorted(self.students, key=lambda s: s.student_id, reverse=descending)
        if by == "department":
            return sorted(self.students, key=lambda s: (s.department, s.name.lower()),
                          reverse=descending)
        if by == "percentage":
            done = [s for s in self.students if s.result.percentage is not None]
            pending = [s for s in self.students if s.result.percentage is None]
            done.sort(key=lambda s: s.result.percentage, reverse=descending)
            return done + pending
        raise ValidationError("Sort key must be one of: percentage, name, id, department.")

    # ---- class performance -------------------------------------------------
    def toppers(self):
        """All students sharing the highest percentage (handles ties).
        Only students with a complete result are considered."""
        done = [s for s in self.students if s.result.percentage is not None]
        if not done:
            return []
        best = max(round(s.result.percentage, 2) for s in done)
        return [s for s in done if round(s.result.percentage, 2) == best]

    def class_summary(self):
        """Pass/fail/pending counts, average and highest percentage, toppers."""
        if not self.__students:
            raise EmptyClassError("The class list is empty. Add students first.")
        passed = sum(1 for s in self.students if s.result.status == PASS)
        failed = sum(1 for s in self.students if s.result.status == FAIL)
        pending = sum(1 for s in self.students if s.result.status == PENDING)
        done = [s.result.percentage for s in self.students if s.result.percentage is not None]
        toppers = self.toppers()
        return {
            "total": len(self.__students),
            "passed": passed,
            "failed": failed,
            "pending": pending,
            "average": (sum(done) / len(done)) if done else None,
            "highest": max(done) if done else None,
            "toppers": toppers,
        }

    def summary_text(self):
        d = self.class_summary()
        avg = "N/A" if d["average"] is None else f"{d['average']:.2f}%"
        high = "N/A" if d["highest"] is None else f"{d['highest']:.2f}%"
        names = ", ".join(f"{s.name} ({s.student_id})" for s in d["toppers"]) or "N/A"
        label = "Topper" if len(d["toppers"]) == 1 else "Toppers (tie)"
        return "\n".join([
            "=" * 50,
            "CLASS PERFORMANCE REPORT",
            "-" * 50,
            f"Total students : {d['total']}",
            f"Passed         : {d['passed']}",
            f"Failed         : {d['failed']}",
            f"Pending        : {d['pending']}",
            f"Class average  : {avg}  (completed results only)",
            f"Highest score  : {high}",
            f"{label:<15}: {names}",
            "=" * 50,
        ])

    # ---- BONUS: department-wise ranking -----------------------------------
    def department_ranking(self):
        """Return {department: [(rank, student), ...]}. Equal percentages share a rank."""
        if not self.__students:
            raise EmptyClassError("The class list is empty. Add students first.")
        ranking = {}
        for dept in sorted({s.department for s in self.students}):
            members = [s for s in self.students if s.department == dept]
            done = sorted((s for s in members if s.result.percentage is not None),
                          key=lambda s: s.result.percentage, reverse=True)
            rows, last_pct, last_rank = [], None, 0
            for position, s in enumerate(done, start=1):
                pct = round(s.result.percentage, 2)
                rank = last_rank if pct == last_pct else position
                rows.append((rank, s))
                last_pct, last_rank = pct, rank
            rows += [("-", s) for s in members if s.result.percentage is None]
            ranking[dept] = rows
        return ranking

    def department_ranking_text(self):
        lines = []
        for dept, rows in self.department_ranking().items():
            lines.append(f"\n[{dept}]")
            lines.append(f"{'Rank':<6}{'ID':<8}{'Name':<18}{'Percent':>9}  Result")
            for rank, s in rows:
                pct = s.result.percentage
                pct_txt = "PENDING" if pct is None else f"{pct:.2f}%"
                lines.append(f"{str(rank):<6}{s.student_id:<8}{s.name:<18}{pct_txt:>9}  {s.result.status}")
        return "\n".join(lines)

    # ---- BONUS: CSV export ------------------------------------------------
    def export_csv(self, path="result_summary.csv"):
        """Write a result summary CSV (with department rank). Returns the path."""
        if not self.__students:
            raise EmptyClassError("Nothing to export: the class list is empty.")
        rank_of = {}
        for rows in self.department_ranking().values():
            for rank, s in rows:
                rank_of[s.student_id] = rank
        try:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Student ID", "Name", "Department", "Subject Details",
                                 "Total Obtained", "Total Max", "Percentage", "Grade",
                                 "Result", "Dept Rank"])
                for s in self.sort_students("id", descending=False):
                    r = s.result
                    details = "; ".join(
                        f"{m.subject.name}={m.total:g}/{m.subject.max_total:g}" if m.is_complete
                        else f"{m.subject.name}=PENDING" for m in r.subject_marks)
                    pct = "" if r.percentage is None else f"{r.percentage:.2f}"
                    writer.writerow([s.student_id, s.name, s.department, details,
                                     f"{r.total_obtained:g}", f"{r.total_max:g}", pct,
                                     r.grade, r.status, rank_of[s.student_id]])
        except OSError as exc:
            raise ValidationError(f"Could not write CSV file '{path}': {exc}")
        return path

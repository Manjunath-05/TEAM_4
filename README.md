# College Examination and Result Processing System (POD 2 – Activity 4)

Python console application: stores students and subject-wise marks, applies pass
criteria and a documented grade scale, prints marksheets, class statistics,
topper(s), search/sort, department-wise ranking and CSV export.

## Files

| File | Purpose |
|------|---------|
| `models.py` | `Person`, `Student`, `Subject`, `SubjectMarks`, `Result`, rules, exceptions |
| `result_processor.py` | `ResultProcessor`: unique IDs, search, sort, class stats, topper, dept ranking, CSV |
| `main.py` | Menu-driven program (run this) |
| `test_cases.py` | 12 unit tests (valid, invalid, boundary) |

## Run in VS Code (Windows / Mac / Linux)

1. Install Python 3.9+ from python.org (tick **Add Python to PATH** on Windows).
   Install the **Python** extension in VS Code (Extensions tab -> search "Python").
2. Create a folder `exam_system`, put the 4 `.py` files inside it.
3. VS Code: **File -> Open Folder...** -> choose `exam_system`.
4. Open the terminal: **Terminal -> New Terminal** (Ctrl + `).
5. Check Python: `python --version`  (on Mac/Linux use `python3`).
6. Run the program: `python main.py`
7. In the menu press **10** (load sample data incl. Kavya S101), then try
   **3** (marksheet -> enter `S101`), **5** (class report), **6** (search),
   **7** (sort), **8** (department ranking), **9** (CSV export).
8. Run the tests: `python -m unittest test_cases -v`  -> all 12 should say `ok`.
   (Alternative: open `main.py` and click the ▶ Run button at top-right.)

No external libraries are needed (only the Python standard library).

## Sample run (Kavya)

Menu -> `1`, then:
```
Student ID: S101
Student name: Kavya
Department: CSE
Subject name: Python
  Max internal [75]:        (press Enter)
  Max external [75]:        (press Enter)
  Internal marks: 24
  External marks: 62
Subject name: Database
  Max internal [75]:
  Max external [75]:
  Internal marks: 20
  External marks: 55
Subject name:               (press Enter to finish)
```
Menu -> `3` -> `S101`:
```
Student: Kavya (S101)  |  Dept: CSE
Python: 86/150 | Database: 75/150
Overall: 161/300 (53.67%) | Grade B | Result: PASS
```

## Documented rules (edit at the top of `models.py`)

**Pass criteria (every required component):**
- Internal marks >= 25% of internal maximum (>= 18.75 of 75)
- External marks >= 35% of external maximum (>= 26.25 of 75)
- Subject total >= 40% of subject maximum (>= 60 of 150)
- Overall percentage >= 40% and no failed subject -> overall PASS

**Grade scale (percentage):** O 90–100, A+ 80–89.99, A 70–79.99, B+ 60–69.99,
B 50–59.99, C 40–49.99, F below 40 (or any failed component/subject).

**Pending:** a blank mark is stored as `None` and shown as PENDING; it is never
treated as zero. A student with any pending mark has overall result PENDING and is
excluded from average/topper calculations.

## Validation handled
Marks within 0..maximum, numeric only, unique Student IDs (case-insensitive),
empty names/IDs rejected, missing marks flagged pending, empty class list, ties
for highest score (all toppers shown), invalid menu choices, unknown student ID.

## Design (answer for viva)
- **Classes:** Person (base), Student(Person), Subject, SubjectMarks, Result, ResultProcessor
- **Relationships:** Student has-a Result; Result has many SubjectMarks; SubjectMarks refers to a Subject
- **OOP:** encapsulation (private `__attributes` + `@property`), inheritance (Student -> Person),
  constructors with validation, composition
- **Data structures:** dictionary (students by ID, marks by subject), lists, loops, conditions
- **Exceptions:** custom `ResultError` family caught in the menu loop with clear messages

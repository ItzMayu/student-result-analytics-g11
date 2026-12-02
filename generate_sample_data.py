"""Generate synthetic student marks datasets for testing and demonstration.

Creates both CSV and Excel (.xlsx) files inside the ``data/`` directory using
a fixed random seed so results are reproducible. Includes at least 120 records
with >= 100 valid rows plus intentional edge cases (absences, asterisk marks,
warnings, duplicates, and invalid rows) for validation testing.
"""

from pathlib import Path
import random
import openpyxl
import pandas as pd


# Fixed seed so the generated dataset is identical on every run.
RANDOM_SEED = 42

# Dictionary mapping each subject column name to its credit weight.
SUBJECTS = {
    "Python_Programming": 4,
    "Data_Structures": 4,
    "Database_Systems": 3,
    "Computer_Networks": 3,
    "Software_Engineering": 3,
}

BASE_COLUMNS = ["Roll_No", "Name", "Email", "Mobile", "Attendance"]
TAIL_COLUMNS = ["Previous_CGPA", "Previous_Credits"]
ALL_COLUMNS = BASE_COLUMNS + list(SUBJECTS.keys()) + TAIL_COLUMNS

# Paths managed with pathlib for cross-platform compatibility.
PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data"
OUTPUT_DIR = PROJECT_DIR / "output"
TESTS_DIR = PROJECT_DIR / "tests"

FIRST_NAMES = [
    "Aarav", "Aditi", "Ananya", "Arjun", "Bhavna", "Chirag", "Deepika", "Dev",
    "Diya", "Esha", "Gaurav", "Harsh", "Isha", "Karan", "Kavya", "Manish",
    "Meera", "Neha", "Nikhil", "Pooja", "Pranav", "Priya", "Rahul", "Riya",
    "Rohan", "Sanya", "Siddharth", "Sneha", "Tanvi", "Varun", "Vikram", "Yash",
]

LAST_NAMES = [
    "Sharma", "Verma", "Patel", "Nair", "Iyer", "Kulkarni", "Joshi", "Mehta",
    "Gupta", "Singh", "Reddy", "Rao", "Deshmukh", "Bhat", "Kapoor", "Malhotra",
]


def ensure_project_directories():
    """Create data/, output/, and tests/ folders if they do not exist."""
    for folder in (DATA_DIR, OUTPUT_DIR, TESTS_DIR):
        folder.mkdir(parents=True, exist_ok=True)


def make_roll_no(index):
    """Build a valid roll number like PG24CS001 from a 1-based integer index."""
    return f"PG24CS{index:03d}"


def make_email(name, index):
    """Build a valid synthetic college email address from student name and index."""
    clean_name = name.lower().replace(" ", ".")
    return f"{clean_name}.{index}@college.edu"


def make_mobile(rng):
    """Generate a valid 10-digit Indian-style mobile number as a string."""
    first_digit = rng.choice(["6", "7", "8", "9"])
    rest = "".join(rng.choices("0123456789", k=9))
    return first_digit + rest


def build_valid_record(roll_no, name, email, mobile, attendance, marks, prev_cgpa, prev_credits):
    """Return a single student record dictionary matching ALL_COLUMNS."""
    record = {
        "Roll_No": roll_no,
        "Name": name,
        "Email": email,
        "Mobile": str(mobile),
        "Attendance": attendance,
    }
    subject_names = list(SUBJECTS.keys())
    for idx, subject in enumerate(subject_names):
        record[subject] = marks[idx]
    record["Previous_CGPA"] = prev_cgpa
    record["Previous_Credits"] = prev_credits
    return record


def generate_synthetic_records(seed=RANDOM_SEED):
    """Create 131 synthetic student records (108 valid + 23 invalid/duplicate).

    Returns:
        list[dict]: Student records ready to be saved to CSV/Excel.
    """
    rng = random.Random(seed)
    records = []
    roll_counter = 1

    def next_person():
        nonlocal roll_counter
        roll = make_roll_no(roll_counter)
        name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
        email = make_email(name, roll_counter)
        mobile = make_mobile(rng)
        roll_counter += 1
        return roll, name, email, mobile

    # 1. Create 10 top/tied performers (includes exact ties to test rank-10 tie handling).
    top_profiles = [
        (96, [95, 94, 92, 93, 91], 9.2, 34),
        (95, [95, 94, 92, 93, 91], 9.1, 34),  # Tied at rank 1
        (93, [91, 90, 88, 89, 87], 8.8, 34),
        (92, [88, 87, 86, 85, 84], 8.5, 34),
        (90, [85, 84, 83, 82, 81], 8.2, 34),
        (89, [83, 82, 81, 80, 80], 8.0, 34),
        (88, [81, 80, 79, 78, 77], 7.8, 34),
        (87, [79, 78, 77, 76, 75], 7.6, 34),
        (86, [77, 76, 75, 74, 73], 7.4, 34),
        (85, [75, 74, 73, 72, 71], 7.2, 34),  # Rank 10
        (85, [75, 74, 73, 72, 71], 7.1, 34),  # Tied at rank 10!
    ]
    for att, marks, prev_cgpa, prev_cred in top_profiles:
        roll, name, email, mobile = next_person()
        records.append(build_valid_record(roll, name, email, mobile, att, marks, prev_cgpa, prev_cred))

    # 2. Create 67 standard passing/mixed students (some first-semester with 0 previous credits).
    for idx in range(67):
        roll, name, email, mobile = next_person()
        attendance = rng.randint(76, 98)
        marks = [rng.randint(48, 92) for _ in SUBJECTS]
        if idx < 10:
            # First-semester student: Previous_Credits = 0 -> CGPA equals SGPA.
            prev_cgpa = 0.0
            prev_credits = 0
        else:
            prev_cgpa = round(rng.uniform(5.5, 9.2), 2)
            prev_credits = rng.choice([17, 34, 51])
        records.append(build_valid_record(roll, name, email, mobile, attendance, marks, prev_cgpa, prev_credits))

    # 3. Create 8 students with boundary marks, decimals (e.g. 89.5), and '78*' asterisk flags.
    special_mark_sets = [
        [89.5, 79.5, 69.5, 59.5, 49.5],       # Decimal grade boundaries
        [90, 80, 70, 60, 40],                 # Exact lower boundaries
        ["78*", 65, 72, 81, 69],              # Asterisk mark
        [" 84* ", " 76 ", 68, 74, 79],        # Spaces + asterisk
        [100, 91, "92*", 88, 85],             # Top + asterisk
        [45, "55*", 62, 58, 49],              # Mid + asterisk
        [39.5, 52, 60, 55, 58],               # Just below pass (39.5 -> F)
        [0, 50, 55, 60, 65],                  # Real zero score (different from AB)
    ]
    for marks in special_mark_sets:
        roll, name, email, mobile = next_person()
        records.append(build_valid_record(roll, name, email, mobile, 84, marks, 7.0, 34))

    # 4. Create 6 students with 'AB' / 'ab' absences (accepted, counted as fail for SGPA, excluded from averages).
    ab_mark_sets = [
        ["AB", 72, 68, 75, 70],
        [65, "ab", 71, 64, 69],
        [" AB ", 58, "AB", 62, 60],
        [80, 78, 74, "ab", 76],
        [52, 48, 55, 50, "AB"],
        ["AB", "AB", 60, 62, 64],
    ]
    for marks in ab_mark_sets:
        roll, name, email, mobile = next_person()
        records.append(build_valid_record(roll, name, email, mobile, 80, marks, 6.5, 34))

    # 5. Create 8 accepted at-risk students covering attendance < 75, low SGPA/CGPA, and subject fails.
    at_risk_profiles = [
        (68, [72, 68, 70, 65, 74], 7.0, 34),   # Attendance < 75 only
        (62, [34, 55, 60, 48, 52], 6.0, 34),   # Attendance < 75 + subject fail
        (82, [25, 30, 38, 42, 45], 5.5, 34),   # Multiple fails + SGPA < 5.0
        (79, [35, 36, 39, 41, 44], 4.2, 34),   # Fail + SGPA < 5.0 + CGPA < 5.0
        (85, [42, 44, 41, 43, 40], 4.0, 34),   # Passed all subjects (P=4) -> SGPA=4.0 < 5.0, CGPA < 5.0
        (74.5, [60, 62, 64, 58, 61], 6.8, 17), # Decimal attendance < 75
        (90, [28, 75, 78, 80, 74], 7.4, 34),   # Single subject fail
        (71, [40, 42, 45, 44, 41], 4.5, 0),    # First-sem low attendance + SGPA/CGPA < 5.0
    ]
    for att, marks, prev_cgpa, prev_cred in at_risk_profiles:
        roll, name, email, mobile = next_person()
        records.append(build_valid_record(roll, name, email, mobile, att, marks, prev_cgpa, prev_cred))

    # 6. Create 8 valid records with invalid Email or Mobile (must be KEPT with warnings).
    warning_cases = [
        ("invalid-email", make_mobile(rng)),
        ("student@college", make_mobile(rng)),
        ("no_at_symbol.edu", make_mobile(rng)),
        ("", make_mobile(rng)),
        (None, "98765"),          # Mobile too short
        (None, "987654321012"),   # Mobile too long
        (None, "98765abcde"),     # Mobile has letters
        (None, "98-7654-3210"),   # Mobile has hyphens
    ]
    for bad_email, bad_mobile in warning_cases:
        roll, name, valid_email, _ = next_person()
        email_to_use = valid_email if bad_email is None else bad_email
        marks = [rng.randint(55, 88) for _ in SUBJECTS]
        records.append(build_valid_record(roll, name, email_to_use, bad_mobile, 85, marks, 7.2, 34))

    # Total valid accepted records so far: 11 + 67 + 8 + 6 + 8 + 8 = 108 (>= 100).

    # 7. Create 23 invalid/duplicate records (must be REJECTED and logged to validation_errors.csv).
    invalid_records = [
        # Invalid Roll_No (4 rows)
        build_valid_record("PG24CS17", "Rohan Kapoor", "rohan.bad1@college.edu", "9876500001", 82, [70, 72, 68, 74, 71], 7.0, 34),
        build_valid_record("pg24cs999", "Meera Joshi", "meera.bad2@college.edu", "9876500002", 85, [75, 71, 69, 72, 70], 7.1, 34),
        build_valid_record("24CS001", "Vikram Rao", "vikram.bad3@college.edu", "9876500003", 80, [65, 68, 70, 66, 69], 6.8, 34),
        build_valid_record("", "Ananya Patel", "ananya.bad4@college.edu", "9876500004", 88, [72, 74, 76, 71, 73], 7.3, 34),

        # Duplicate Roll_No (4 rows matching earlier valid roll numbers)
        build_valid_record("PG24CS001", "Duplicate One", "dup1@college.edu", "9876500005", 80, [60, 62, 64, 66, 68], 6.5, 34),
        build_valid_record("PG24CS015", "Duplicate Two", "dup2@college.edu", "9876500006", 81, [61, 63, 65, 67, 69], 6.6, 34),
        build_valid_record("PG24CS030", "Duplicate Three", "dup3@college.edu", "9876500007", 82, [62, 64, 66, 68, 70], 6.7, 34),
        build_valid_record("PG24CS045", "Duplicate Four", "dup4@college.edu", "9876500008", 83, [63, 65, 67, 69, 71], 6.8, 34),

        # Invalid Marks (7 rows)
        build_valid_record("PG24CS901", "Bad Mark One", "bm1@college.edu", "9876500009", 85, ["7a8", 70, 72, 74, 76], 7.0, 34),
        build_valid_record("PG24CS902", "Bad Mark Two", "bm2@college.edu", "9876500010", 85, [70, "-5", 72, 74, 76], 7.0, 34),
        build_valid_record("PG24CS903", "Bad Mark Three", "bm3@college.edu", "9876500011", 85, [70, 72, "105", 74, 76], 7.0, 34),
        build_valid_record("PG24CS904", "Bad Mark Four", "bm4@college.edu", "9876500012", 85, [70, 72, 74, "", 76], 7.0, 34),
        build_valid_record("PG24CS905", "Bad Mark Five", "bm5@college.edu", "9876500013", 85, [70, 72, 74, 76, "ABS"], 7.0, 34),
        build_valid_record("PG24CS906", "Bad Mark Six", "bm6@college.edu", "9876500014", 85, ["100.5", 72, 74, 76, 78], 7.0, 34),
        build_valid_record("PG24CS907", "Bad Mark Seven", "bm7@college.edu", "9876500015", 85, [70, "--", 74, 76, 78], 7.0, 34),

        # Invalid Attendance (4 rows)
        build_valid_record("PG24CS908", "Bad Att One", "ba1@college.edu", "9876500016", -10, [70, 72, 74, 76, 78], 7.0, 34),
        build_valid_record("PG24CS909", "Bad Att Two", "ba2@college.edu", "9876500017", 105, [70, 72, 74, 76, 78], 7.0, 34),
        build_valid_record("PG24CS910", "Bad Att Three", "ba3@college.edu", "9876500018", "eighty", [70, 72, 74, 76, 78], 7.0, 34),
        build_valid_record("PG24CS911", "Bad Att Four", "ba4@college.edu", "9876500019", "", [70, 72, 74, 76, 78], 7.0, 34),

        # Invalid Previous_CGPA or Previous_Credits (3 rows)
        build_valid_record("PG24CS912", "Bad Prev One", "bp1@college.edu", "9876500020", 85, [70, 72, 74, 76, 78], 10.5, 34),
        build_valid_record("PG24CS913", "Bad Prev Two", "bp2@college.edu", "9876500021", 85, [70, 72, 74, 76, 78], -0.5, 34),
        build_valid_record("PG24CS914", "Bad Prev Three", "bp3@college.edu", "9876500022", 85, [70, 72, 74, 76, 78], 7.0, -3),

        # Blank Name (1 row)
        build_valid_record("PG24CS915", "", "blankname@college.edu", "9876500023", 85, [70, 72, 74, 76, 78], 7.0, 34),
    ]

    records.extend(invalid_records)
    return records


def save_to_csv(records, csv_path):
    """Write student records to a UTF-8 CSV file."""
    df = pd.DataFrame(records, columns=ALL_COLUMNS)
    df.to_csv(csv_path, index=False, encoding="utf-8")


def save_to_excel(records, xlsx_path):
    """Write student records to an Excel (.xlsx) file, keeping Mobile as text."""
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Student_Marks"

    # Write header row.
    sheet.append(ALL_COLUMNS)

    mobile_col_idx = ALL_COLUMNS.index("Mobile") + 1

    for row_idx, record in enumerate(records, start=2):
        row_values = [record[col] for col in ALL_COLUMNS]
        sheet.append(row_values)

        # Explicitly format the Mobile cell as text so leading digits/zeros never break.
        mobile_cell = sheet.cell(row=row_idx, column=mobile_col_idx)
        mobile_cell.number_format = "@"
        mobile_cell.value = str(record["Mobile"])

    workbook.save(xlsx_path)


def main():
    """Create directories and generate sample CSV and Excel datasets."""
    ensure_project_directories()
    records = generate_synthetic_records(seed=RANDOM_SEED)

    csv_path = DATA_DIR / "sample_students.csv"
    xlsx_path = DATA_DIR / "sample_students.xlsx"

    save_to_csv(records, csv_path)
    save_to_excel(records, xlsx_path)

    print(f"Generated {len(records)} synthetic student records (seed={RANDOM_SEED}).")
    print(f"Saved CSV  : {csv_path}")
    print(f"Saved Excel: {xlsx_path}")


if __name__ == "__main__":
    main()

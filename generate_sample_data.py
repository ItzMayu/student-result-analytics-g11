"""Generate synthetic student marks datasets (CSV and Excel) for testing.

Run this script directly to create `data/sample_students.csv` and
`data/sample_students.xlsx` with a fixed random seed so results are repeatable.
"""

import csv
from pathlib import Path
import random
import openpyxl


RANDOM_SEED = 42

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
CSV_PATH = DATA_DIR / "sample_students.csv"
XLSX_PATH = DATA_DIR / "sample_students.xlsx"

# Keep subject names and credits in one dictionary so they are easy to update.
SUBJECT_CREDITS = {
    "Python_Programming": 4,
    "Data_Structures": 4,
    "Database_Systems": 3,
    "Computer_Networks": 3,
    "Discrete_Math": 4,
}

SUBJECT_NAMES = list(SUBJECT_CREDITS.keys())

COLUMNS = (
    ["Roll_No", "Name", "Email", "Mobile", "Attendance"]
    + SUBJECT_NAMES
    + ["Previous_CGPA", "Previous_Credits"]
)

FIRST_NAMES = [
    "Aarav", "Ananya", "Vivaan", "Diya", "Aditya", "Isha", "Rohan", "Kavya",
    "Arjun", "Meera", "Siddharth", "Neha", "Karan", "Pooja", "Nikhil", "Riya",
    "Varun", "Sneha", "Pranav", "Tanvi", "Harsh", "Shreya", "Rahul", "Nisha",
]

LAST_NAMES = [
    "Sharma", "Patel", "Verma", "Nair", "Iyer", "Reddy", "Gupta", "Kulkarni",
    "Mehta", "Joshi", "Singh", "Rao", "Desai", "Bhat", "Das", "Menon",
]


def make_student_name(rng: random.Random) -> str:
    """Return a synthetic full name."""
    return f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"


def make_email(name: str, index: int) -> str:
    """Return a synthetic college email address based on name and index."""
    clean_name = name.lower().replace(" ", ".")
    return f"{clean_name}{index:03d}@college.edu"


def make_mobile(rng: random.Random) -> str:
    """Return a synthetic 10-digit mobile number as text."""
    first_digit = rng.choice(["6", "7", "8", "9"])
    rest = "".join(str(rng.randint(0, 9)) for _ in range(9))
    return first_digit + rest


def make_marks_for_profile(rng: random.Random, profile: str) -> list:
    """Generate five subject marks matching a student performance profile."""
    if profile == "topper":
        return [rng.randint(85, 99) for _ in SUBJECT_NAMES]
    if profile == "good":
        return [rng.randint(65, 90) for _ in SUBJECT_NAMES]
    if profile == "average":
        return [rng.randint(48, 76) for _ in SUBJECT_NAMES]
    if profile == "at_risk_marks":
        marks = [rng.randint(42, 65) for _ in SUBJECT_NAMES]
        marks[rng.randint(0, len(SUBJECT_NAMES) - 1)] = rng.randint(18, 37)
        return marks
    # "first_sem" or fallback
    return [rng.randint(52, 88) for _ in SUBJECT_NAMES]


def build_base_record(index: int, rng: random.Random, profile: str) -> dict:
    """Create one synthetic student record with valid baseline fields."""
    name = make_student_name(rng)
    roll_no = f"PG24CS{index:03d}"
    email = make_email(name, index)
    mobile = make_mobile(rng)

    if profile == "at_risk_attendance":
        attendance = rng.randint(52, 72)
    else:
        attendance = rng.randint(75, 99)

    marks = make_marks_for_profile(rng, profile)

    if profile == "first_sem":
        prev_cgpa = 0.0
        prev_credits = 0
    elif profile == "at_risk_cgpa":
        prev_cgpa = round(rng.uniform(3.5, 4.8), 2)
        prev_credits = rng.choice([18, 36])
    elif profile == "topper":
        prev_cgpa = round(rng.uniform(8.6, 9.7), 2)
        prev_credits = rng.choice([18, 36, 54])
    else:
        prev_cgpa = round(rng.uniform(5.5, 8.8), 2)
        prev_credits = rng.choice([18, 36, 54])

    record = {
        "Roll_No": roll_no,
        "Name": name,
        "Email": email,
        "Mobile": mobile,
        "Attendance": attendance,
    }
    for subject, mark in zip(SUBJECT_NAMES, marks):
        record[subject] = mark
    record["Previous_CGPA"] = prev_cgpa
    record["Previous_Credits"] = prev_credits
    return record


def build_special_valid_records(start_index: int, rng: random.Random) -> list[dict]:
    """Create accepted edge-case records (AB, asterisks, decimals, ties, warnings)."""
    records = []
    idx = start_index

    # 1-2: Tied toppers so rank ties appear in top-10 analytics
    for _ in range(2):
        rec = build_base_record(idx, rng, "topper")
        for subject, score in zip(SUBJECT_NAMES, [94, 92, 91, 93, 95]):
            rec[subject] = score
        records.append(rec)
        idx += 1

    # 3: Decimal mark at boundary (89.5) and asterisk mark ('78*')
    rec = build_base_record(idx, rng, "good")
    rec["Python_Programming"] = 89.5
    rec["Data_Structures"] = "78*"
    rec["Database_Systems"] = " 64* "
    records.append(rec)
    idx += 1

    # 4: Absent ('AB') in one subject (counts as fail + at-risk, excluded from averages)
    rec = build_base_record(idx, rng, "good")
    rec["Computer_Networks"] = "AB"
    records.append(rec)
    idx += 1

    # 5: Lowercase ' ab ' with spaces (case-insensitive AB test) + real zero score
    rec = build_base_record(idx, rng, "average")
    rec["Discrete_Math"] = " ab "
    rec["Python_Programming"] = 0
    records.append(rec)
    idx += 1

    # 6: Real zero score without AB (counts in averages and histograms)
    rec = build_base_record(idx, rng, "average")
    rec["Database_Systems"] = 0
    records.append(rec)
    idx += 1

    # 7: Invalid email (accepted with warning)
    rec = build_base_record(idx, rng, "average")
    rec["Email"] = "invalid-email-format"
    records.append(rec)
    idx += 1

    # 8: Invalid mobile too short (accepted with warning)
    rec = build_base_record(idx, rng, "average")
    rec["Mobile"] = "98765"
    records.append(rec)
    idx += 1

    # 9: Invalid mobile with letters (accepted with warning)
    rec = build_base_record(idx, rng, "good")
    rec["Mobile"] = "98765abc10"
    records.append(rec)
    idx += 1

    # 10: Multiple at-risk reasons (low attendance + failed mark + low previous CGPA)
    rec = build_base_record(idx, rng, "at_risk_marks")
    rec["Attendance"] = 62
    rec["Previous_CGPA"] = 4.2
    rec["Previous_Credits"] = 36
    records.append(rec)

    return records


def build_invalid_records(rng: random.Random) -> list[dict]:
    """Create intentionally invalid and duplicate records that must be rejected."""
    invalid_rows = []

    # Duplicate roll numbers (PG24CS001 and PG24CS002 already exist)
    dup1 = build_base_record(1, rng, "good")
    dup1["Name"] = "Duplicate Student One"
    invalid_rows.append(dup1)

    dup2 = build_base_record(2, rng, "average")
    dup2["Name"] = "Duplicate Student Two"
    invalid_rows.append(dup2)

    # Invalid roll numbers
    bad_roll_lower = build_base_record(901, rng, "average")
    bad_roll_lower["Roll_No"] = "pg24cs901"
    invalid_rows.append(bad_roll_lower)

    bad_roll_short = build_base_record(902, rng, "average")
    bad_roll_short["Roll_No"] = "P24CS902"
    invalid_rows.append(bad_roll_short)

    bad_roll_digits = build_base_record(903, rng, "average")
    bad_roll_digits["Roll_No"] = "PG24CS99"
    invalid_rows.append(bad_roll_digits)

    blank_roll = build_base_record(904, rng, "average")
    blank_roll["Roll_No"] = ""
    invalid_rows.append(blank_roll)

    # Invalid marks: alphanumeric, negative, >100, blank
    bad_mark_alpha = build_base_record(905, rng, "average")
    bad_mark_alpha["Python_Programming"] = "7a8"
    invalid_rows.append(bad_mark_alpha)

    bad_mark_neg = build_base_record(906, rng, "average")
    bad_mark_neg["Data_Structures"] = -5
    invalid_rows.append(bad_mark_neg)

    bad_mark_high = build_base_record(907, rng, "average")
    bad_mark_high["Database_Systems"] = 105
    invalid_rows.append(bad_mark_high)

    bad_mark_blank = build_base_record(908, rng, "average")
    bad_mark_blank["Discrete_Math"] = ""
    invalid_rows.append(bad_mark_blank)

    # Invalid attendance
    bad_att_high = build_base_record(909, rng, "average")
    bad_att_high["Attendance"] = 104
    invalid_rows.append(bad_att_high)

    bad_att_neg = build_base_record(910, rng, "average")
    bad_att_neg["Attendance"] = -3
    invalid_rows.append(bad_att_neg)

    # Invalid Previous_CGPA and Previous_Credits
    bad_cgpa = build_base_record(911, rng, "average")
    bad_cgpa["Previous_CGPA"] = 10.5
    invalid_rows.append(bad_cgpa)

    bad_credits = build_base_record(912, rng, "average")
    bad_credits["Previous_Credits"] = -6
    invalid_rows.append(bad_credits)

    # Blank student name
    blank_name = build_base_record(913, rng, "average")
    blank_name["Name"] = ""
    invalid_rows.append(blank_name)

    return invalid_rows


def generate_records() -> list[dict]:
    """Generate 130 synthetic student records including valid, warning, and invalid cases."""
    rng = random.Random(RANDOM_SEED)
    records = []

    # 105 baseline records across varied academic profiles
    profile_cycle = (
        ["topper"] * 12
        + ["good"] * 35
        + ["average"] * 33
        + ["first_sem"] * 10
        + ["at_risk_marks"] * 7
        + ["at_risk_attendance"] * 5
        + ["at_risk_cgpa"] * 3
    )
    for index, profile in enumerate(profile_cycle, start=1):
        records.append(build_base_record(index, rng, profile))

    # 10 special accepted/warning records (indices 106..115) -> 115 accepted total
    records.extend(build_special_valid_records(len(profile_cycle) + 1, rng))

    # 15 invalid/duplicate records -> 130 total records
    records.extend(build_invalid_records(rng))

    return records


def save_to_csv(records: list[dict], path: Path) -> None:
    """Save student records to a CSV file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(records)


def save_to_xlsx(records: list[dict], path: Path) -> None:
    """Save student records to an Excel (.xlsx) file with text-formatted mobiles."""
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Student_Marks"

    sheet.append(COLUMNS)
    mobile_col_idx = COLUMNS.index("Mobile") + 1

    for row_idx, record in enumerate(records, start=2):
        row_values = [record[col] for col in COLUMNS]
        sheet.append(row_values)
        # Ensure mobile number stays text in Excel
        mobile_cell = sheet.cell(row=row_idx, column=mobile_col_idx)
        mobile_cell.value = str(record["Mobile"])
        mobile_cell.number_format = "@"

    workbook.save(path)


def main() -> None:
    """Generate and save synthetic CSV and Excel student datasets."""
    records = generate_records()
    save_to_csv(records, CSV_PATH)
    save_to_xlsx(records, XLSX_PATH)
    print(f"Generated {len(records)} synthetic student records.")
    print(f"Saved CSV  : {CSV_PATH}")
    print(f"Saved Excel: {XLSX_PATH}")


if __name__ == "__main__":
    main()

"""Validate and clean raw student marks data using regular expressions."""

from pathlib import Path
import re
import numpy as np
import pandas as pd

from data_loader import DEFAULT_SUBJECT_NAMES


# Regex patterns for required field validation
ROLL_NO_PATTERN = re.compile(r"^[A-Z]{2}\d{2}[A-Z]{2}\d{3}$")
EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
MOBILE_PATTERN = re.compile(r"^\d{10}$")
NUMERIC_PATTERN = re.compile(r"^[+-]?\d+(?:\.\d+)?$")
MARK_PATTERN = re.compile(r"^([+-]?\d+(?:\.\d+)?)(\*?)$")

DEFAULT_ERROR_LOG_PATH = Path(__file__).resolve().parent / "output" / "validation_errors.csv"


def validate_roll_no(raw_value: str) -> tuple[bool, str, str]:
    """Validate roll number format (e.g. PG24CS017).

    Returns (is_valid, cleaned_roll_no, error_message).
    """
    roll_no = str(raw_value).strip()
    if not roll_no:
        return False, "", "Roll_No is blank"
    if not ROLL_NO_PATTERN.match(roll_no):
        return (
            False,
            roll_no,
            f"Invalid Roll_No '{roll_no}' (expected format like PG24CS017)",
        )
    return True, roll_no, ""


def validate_email(raw_value: str) -> tuple[bool, str, str]:
    """Validate common email format. Invalid emails produce warnings, not rejections."""
    email = str(raw_value).strip()
    if not email:
        return False, "", "Email is blank"
    if not EMAIL_PATTERN.match(email):
        return False, email, f"Invalid email format '{email}'"
    return True, email, ""


def validate_mobile(raw_value: str) -> tuple[bool, str, str]:
    """Validate 10-digit mobile number as text. Invalid mobiles produce warnings."""
    mobile = str(raw_value).strip()
    if not mobile:
        return False, "", "Mobile is blank"
    if not MOBILE_PATTERN.match(mobile):
        return False, mobile, f"Invalid mobile '{mobile}' (must be exactly 10 digits)"
    return True, mobile, ""


def validate_numeric_range(
    raw_value: str,
    field_name: str,
    min_val: float,
    max_val: float | None = None,
) -> tuple[bool, float | None, str]:
    """Parse a numeric field strictly and verify it lies within [min_val, max_val]."""
    text = str(raw_value).strip()
    if not text:
        return False, None, f"{field_name} is blank"
    if not NUMERIC_PATTERN.match(text):
        return False, None, f"Non-numeric {field_name} '{text}'"

    value = float(text)
    if value < min_val or (max_val is not None and value > max_val):
        if max_val is not None:
            return (
                False,
                None,
                f"{field_name} {value:g} is outside {min_val:g}-{max_val:g}",
            )
        return False, None, f"{field_name} {value:g} cannot be less than {min_val:g}"

    return True, value, ""


def clean_mark(raw_value: str, subject_name: str) -> dict:
    """Clean and validate a single subject mark value.

    Handles 'AB' (case-insensitive) as absent and trailing '*' (e.g. '78*')
    with an asterisk flag, while rejecting non-numeric or out-of-range marks.
    """
    text = str(raw_value).strip()
    if not text:
        return {
            "is_valid": False,
            "score": None,
            "is_absent": False,
            "has_asterisk": False,
            "error": f"{subject_name} mark is blank",
        }

    if text.upper() == "AB":
        return {
            "is_valid": True,
            "score": None,
            "is_absent": True,
            "has_asterisk": False,
            "error": "",
        }

    match = MARK_PATTERN.match(text)
    if not match:
        return {
            "is_valid": False,
            "score": None,
            "is_absent": False,
            "has_asterisk": False,
            "error": f"Invalid {subject_name} mark '{text}'",
        }

    numeric_part, asterisk_part = match.groups()
    score = float(numeric_part)

    if score < 0 or score > 100:
        return {
            "is_valid": False,
            "score": None,
            "is_absent": False,
            "has_asterisk": False,
            "error": f"{subject_name} mark {score:g} is outside 0-100",
        }

    return {
        "is_valid": True,
        "score": score,
        "is_absent": False,
        "has_asterisk": asterisk_part == "*",
        "error": "",
    }


def save_validation_errors(error_records: list[dict], output_path: Path) -> Path:
    """Write rejected rows and warnings to output/validation_errors.csv."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    columns = ["Row_Number", "Roll_No", "Name", "Status", "Reason"]
    error_df = pd.DataFrame(error_records, columns=columns)
    error_df.to_csv(output_path, index=False)
    return output_path


def validate_student_data(
    raw_df: pd.DataFrame,
    subject_names: list[str] | None = None,
    error_log_path: str | Path = DEFAULT_ERROR_LOG_PATH,
) -> dict:
    """Validate all rows of a loaded student DataFrame and log errors/warnings.

    Returns a dictionary containing:
    - valid_df: cleaned DataFrame of accepted student records
    - error_records: list of rejected and warning log entries
    - error_log_path: Path where validation_errors.csv was saved
    - summary: counts of total, accepted, rejected, warning, absent, and asterisk entries
    """
    subjects = list(subject_names) if subject_names is not None else list(DEFAULT_SUBJECT_NAMES)

    accepted_rows = []
    error_records = []
    seen_rolls = set()
    rejected_count = 0
    warning_count = 0
    absent_count = 0
    asterisk_count = 0

    for idx, row in raw_df.iterrows():
        # Spreadsheet row number: header is row 1, first data row is row 2
        row_num = int(idx) + 2
        rejection_reasons = []
        warning_reasons = []

        roll_ok, roll_no, roll_err = validate_roll_no(row["Roll_No"])
        if not roll_ok:
            rejection_reasons.append(roll_err)
        elif roll_no in seen_rolls:
            rejection_reasons.append(
                f"Duplicate Roll_No '{roll_no}' (kept first valid record)"
            )

        name = str(row["Name"]).strip()
        if not name:
            rejection_reasons.append("Name is blank")

        email_ok, email, email_warn = validate_email(row["Email"])
        if not email_ok:
            warning_reasons.append(email_warn)

        mobile_ok, mobile, mobile_warn = validate_mobile(row["Mobile"])
        if not mobile_ok:
            warning_reasons.append(mobile_warn)

        att_ok, attendance, att_err = validate_numeric_range(
            row["Attendance"], "Attendance", 0, 100
        )
        if not att_ok:
            rejection_reasons.append(att_err)

        prev_cgpa_ok, prev_cgpa, cgpa_err = validate_numeric_range(
            row["Previous_CGPA"], "Previous_CGPA", 0, 10
        )
        if not prev_cgpa_ok:
            rejection_reasons.append(cgpa_err)

        prev_cred_ok, prev_credits, cred_err = validate_numeric_range(
            row["Previous_Credits"], "Previous_Credits", 0, None
        )
        if not prev_cred_ok:
            rejection_reasons.append(cred_err)

        cleaned_marks = {}
        row_absents = 0
        row_asterisks = 0
        for subject in subjects:
            result = clean_mark(row[subject], subject)
            cleaned_marks[subject] = result
            if not result["is_valid"]:
                rejection_reasons.append(result["error"])
            else:
                if result["is_absent"]:
                    row_absents += 1
                if result["has_asterisk"]:
                    row_asterisks += 1

        if rejection_reasons:
            rejected_count += 1
            error_records.append(
                {
                    "Row_Number": row_num,
                    "Roll_No": roll_no or str(row["Roll_No"]).strip(),
                    "Name": name,
                    "Status": "REJECTED",
                    "Reason": "; ".join(rejection_reasons),
                }
            )
            continue

        # Accept record and mark roll number as seen only after all checks pass.
        seen_rolls.add(roll_no)
        absent_count += row_absents
        asterisk_count += row_asterisks

        if warning_reasons:
            warning_count += 1
            error_records.append(
                {
                    "Row_Number": row_num,
                    "Roll_No": roll_no,
                    "Name": name,
                    "Status": "WARNING",
                    "Reason": "; ".join(warning_reasons),
                }
            )

        clean_record = {
            "Roll_No": roll_no,
            "Name": name,
            "Email": email,
            "Mobile": mobile,
            "Attendance": attendance,
        }
        for subject in subjects:
            mark_info = cleaned_marks[subject]
            clean_record[subject] = (
                np.nan if mark_info["is_absent"] else mark_info["score"]
            )
            clean_record[f"{subject}_Absent"] = mark_info["is_absent"]
            clean_record[f"{subject}_Asterisk"] = mark_info["has_asterisk"]

        clean_record["Previous_CGPA"] = prev_cgpa
        clean_record["Previous_Credits"] = prev_credits
        clean_record["Warnings"] = "; ".join(warning_reasons)
        accepted_rows.append(clean_record)

    valid_df = pd.DataFrame(accepted_rows)
    saved_error_path = save_validation_errors(error_records, Path(error_log_path))

    return {
        "valid_df": valid_df,
        "error_records": error_records,
        "error_log_path": saved_error_path,
        "summary": {
            "total_rows": len(raw_df),
            "accepted_rows": len(valid_df),
            "rejected_rows": rejected_count,
            "warning_rows": warning_count,
            "absent_marks": absent_count,
            "asterisk_marks": asterisk_count,
        },
    }

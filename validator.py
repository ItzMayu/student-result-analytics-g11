"""Validate and clean loaded student records using regular expressions.

Rejects rows with invalid or duplicate roll numbers, blank names, invalid
marks, invalid attendance, or invalid previous CGPA/credits. Keeps rows with
invalid email or mobile while logging warnings. Saves all errors and warnings
to ``output/validation_errors.csv``.
"""

from pathlib import Path
import re
import numpy as np
import pandas as pd


# Default subject dictionary (matches grading_rules.SUBJECTS).
SUBJECTS = {
    "Python_Programming": 4,
    "Data_Structures": 4,
    "Database_Systems": 3,
    "Computer_Networks": 3,
    "Software_Engineering": 3,
}

# Compiled regular expressions for fast and strict pattern matching.
ROLL_NO_PATTERN = re.compile(r"^[A-Z]{2}\d{2}[A-Z]{2}\d{3}$")
EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
MOBILE_PATTERN = re.compile(r"^\d{10}$")
NUMBER_PATTERN = re.compile(r"^-?\d+(?:\.\d+)?$")
MARK_PATTERN = re.compile(r"^(\d+(?:\.\d+)?)(\*?)$")
ABSENT_PATTERN = re.compile(r"^ab$", re.IGNORECASE)


def validate_roll_no(raw_value):
    """Validate roll number format (e.g. PG24CS017).

    Returns:
        tuple[bool, str, str]: (is_valid, cleaned_value, error_message)
    """
    cleaned = str(raw_value).strip()
    if not cleaned:
        return False, cleaned, "Blank Roll_No"
    if not ROLL_NO_PATTERN.fullmatch(cleaned):
        return (
            False,
            cleaned,
            f"Invalid Roll_No format '{cleaned}' (expected e.g. PG24CS017)",
        )
    return True, cleaned, ""


def validate_email(raw_value):
    """Validate common email format. Returns (is_valid, cleaned_value, warning_msg)."""
    cleaned = str(raw_value).strip()
    if not cleaned:
        return False, cleaned, "Blank Email (row kept with warning)"
    if not EMAIL_PATTERN.fullmatch(cleaned):
        return False, cleaned, f"Invalid Email '{cleaned}' (row kept with warning)"
    return True, cleaned, ""


def validate_mobile(raw_value):
    """Validate 10-digit mobile number kept as text. Returns (is_valid, cleaned, warning_msg)."""
    cleaned = str(raw_value).strip()
    if not cleaned:
        return False, cleaned, "Blank Mobile (row kept with warning)"
    if not MOBILE_PATTERN.fullmatch(cleaned):
        return (
            False,
            cleaned,
            f"Invalid Mobile '{cleaned}' (expected 10 digits; row kept with warning)",
        )
    return True, cleaned, ""


def parse_numeric_range(raw_value, field_name, min_val, max_val=None):
    """Parse a numeric field and verify its allowed bounds.

    Returns:
        tuple[bool, float | None, str]: (is_valid, parsed_float, error_message)
    """
    cleaned = str(raw_value).strip()
    if not cleaned:
        return False, None, f"Blank {field_name}"
    if not NUMBER_PATTERN.fullmatch(cleaned):
        return False, None, f"Non-numeric {field_name} '{cleaned}'"

    value = float(cleaned)
    if value < min_val:
        return False, None, f"{field_name} out of range ({value} < {min_val})"
    if max_val is not None and value > max_val:
        return False, None, f"{field_name} out of range ({value} > {max_val})"
    return True, value, ""


def clean_mark(raw_value, subject_name="Mark"):
    """Clean and validate a single subject mark cell.

    Rules:
    - Trim spaces and ignore case.
    - 'AB' / 'ab' is valid and marked as absent (score stored as NaN, separate from 0).
    - '78*' becomes 78.0 with ``has_asterisk=True``.
    - Numeric marks must be in [0, 100].
    - Rejects blanks, negatives, >100, and mixed text like '7a8'.

    Returns:
        dict: Keys ``is_valid``, ``score`` (float or np.nan), ``is_absent`` (bool),
            ``has_asterisk`` (bool), ``error`` (str).
    """
    cleaned = str(raw_value).strip()
    if not cleaned:
        return {
            "is_valid": False,
            "score": np.nan,
            "is_absent": False,
            "has_asterisk": False,
            "error": f"Blank mark in {subject_name}",
        }

    if ABSENT_PATTERN.fullmatch(cleaned):
        return {
            "is_valid": True,
            "score": np.nan,
            "is_absent": True,
            "has_asterisk": False,
            "error": "",
        }

    match = MARK_PATTERN.fullmatch(cleaned)
    if not match:
        return {
            "is_valid": False,
            "score": np.nan,
            "is_absent": False,
            "has_asterisk": False,
            "error": f"Invalid mark '{cleaned}' in {subject_name}",
        }

    numeric_score = float(match.group(1))
    has_asterisk = match.group(2) == "*"

    if numeric_score < 0 or numeric_score > 100:
        return {
            "is_valid": False,
            "score": np.nan,
            "is_absent": False,
            "has_asterisk": has_asterisk,
            "error": f"Mark out of range (0-100) in {subject_name}: {cleaned}",
        }

    return {
        "is_valid": True,
        "score": numeric_score,
        "is_absent": False,
        "has_asterisk": has_asterisk,
        "error": "",
    }


def save_validation_log(log_entries, log_path):
    """Save rejected rows and warnings to CSV with Row_Number and Reason."""
    output_path = Path(log_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    columns = ["Row_Number", "Status", "Roll_No", "Name", "Reason"]
    log_df = pd.DataFrame(log_entries, columns=columns)
    log_df.to_csv(output_path, index=False, encoding="utf-8")


def validate_dataset(df, subjects=None, log_path="output/validation_errors.csv"):
    """Validate every row of a loaded DataFrame and return clean records + summary.

    One bad row never crashes the pipeline: errors are caught per row and logged.
    Duplicates reject subsequent rows with the same valid Roll_No, keeping the
    first valid record.

    Args:
        df (pd.DataFrame): Raw DataFrame from ``data_loader.load_student_file``.
        subjects (dict | None): Mapping of subject column names to credits.
        log_path (str | Path): Destination CSV path for errors and warnings.

    Returns:
        tuple[pd.DataFrame, list[dict], dict]:
            - cleaned_df: Accepted student records with numeric marks and flags.
            - log_entries: List of rejected/warning log dictionaries.
            - summary: Counts of total, accepted, rejected, and warnings.
    """
    active_subjects = subjects if subjects is not None else SUBJECTS
    subject_names = list(active_subjects.keys())

    accepted_rows = []
    log_entries = []
    seen_roll_nos = set()
    rejected_count = 0
    warning_count = 0

    for idx, row in df.iterrows():
        # Row 1 in CSV/Excel is the header, so the first student row is Row 2.
        row_number = idx + 2
        raw_roll = str(row.get("Roll_No", "")).strip()
        raw_name = str(row.get("Name", "")).strip()

        try:
            row_errors = []
            row_warnings = []

            # 1. Roll_No format check
            roll_ok, roll_no, roll_err = validate_roll_no(raw_roll)
            if not roll_ok:
                row_errors.append(roll_err)
            elif roll_no in seen_roll_nos:
                row_errors.append(f"Duplicate Roll_No '{roll_no}' (first valid record kept)")

            # 2. Name blank check
            if not raw_name:
                row_errors.append("Blank Name")

            # 3. Attendance (0 - 100)
            att_ok, attendance, att_err = parse_numeric_range(
                row.get("Attendance", ""), "Attendance", 0.0, 100.0
            )
            if not att_ok:
                row_errors.append(att_err)

            # 4. Subject marks cleaning and validation
            cleaned_subjects = {}
            for subj in subject_names:
                result = clean_mark(row.get(subj, ""), subject_name=subj)
                if not result["is_valid"]:
                    row_errors.append(result["error"])
                cleaned_subjects[subj] = result

            # 5. Previous_CGPA (0 - 10) and Previous_Credits (>= 0)
            cgpa_ok, prev_cgpa, cgpa_err = parse_numeric_range(
                row.get("Previous_CGPA", ""), "Previous_CGPA", 0.0, 10.0
            )
            if not cgpa_ok:
                row_errors.append(cgpa_err)

            cred_ok, prev_credits, cred_err = parse_numeric_range(
                row.get("Previous_Credits", ""), "Previous_Credits", 0.0, None
            )
            if not cred_ok:
                row_errors.append(cred_err)

            # 6. Email and Mobile (warnings only; row is still accepted if core fields pass)
            email_ok, email, email_warn = validate_email(row.get("Email", ""))
            if not email_ok:
                row_warnings.append(email_warn)

            mobile_ok, mobile, mobile_warn = validate_mobile(row.get("Mobile", ""))
            if not mobile_ok:
                row_warnings.append(mobile_warn)

            # Reject if any critical error occurred.
            if row_errors:
                rejected_count += 1
                log_entries.append({
                    "Row_Number": row_number,
                    "Status": "REJECTED",
                    "Roll_No": raw_roll,
                    "Name": raw_name,
                    "Reason": "; ".join(row_errors),
                })
                continue

            # Record first valid occurrence of Roll_No.
            seen_roll_nos.add(roll_no)

            # Log warnings for kept rows with bad Email/Mobile.
            if row_warnings:
                warning_count += 1
                log_entries.append({
                    "Row_Number": row_number,
                    "Status": "WARNING",
                    "Roll_No": roll_no,
                    "Name": raw_name,
                    "Reason": "; ".join(row_warnings),
                })

            # Build cleaned student dictionary.
            clean_record = {
                "Roll_No": roll_no,
                "Name": raw_name,
                "Email": email,
                "Mobile": mobile,
                "Attendance": attendance,
            }
            for subj in subject_names:
                subj_res = cleaned_subjects[subj]
                clean_record[subj] = subj_res["score"]
                clean_record[f"{subj}_Absent"] = subj_res["is_absent"]
                clean_record[f"{subj}_Asterisk"] = subj_res["has_asterisk"]

            clean_record["Previous_CGPA"] = prev_cgpa
            clean_record["Previous_Credits"] = prev_credits
            accepted_rows.append(clean_record)

        except Exception as exc:
            rejected_count += 1
            log_entries.append({
                "Row_Number": row_number,
                "Status": "REJECTED",
                "Roll_No": raw_roll,
                "Name": raw_name,
                "Reason": f"Unexpected row error: {exc}",
            })

    save_validation_log(log_entries, log_path)
    cleaned_df = pd.DataFrame(accepted_rows)

    summary = {
        "total_rows": len(df),
        "accepted_rows": len(cleaned_df),
        "rejected_rows": rejected_count,
        "warning_rows": warning_count,
        "log_path": str(Path(log_path)),
    }
    return cleaned_df, log_entries, summary

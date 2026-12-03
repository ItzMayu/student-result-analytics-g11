"""Pytest unit and integration tests for the Student Result Management System."""

import pandas as pd
import pytest

from analytics import compute_subject_statistics, get_top_students
from data_loader import load_student_file
from grading_rules import (
    SUBJECT_CREDITS,
    apply_grading,
    calculate_cgpa,
    calculate_sgpa,
    evaluate_at_risk,
    get_grade_and_points,
)
from validator import (
    clean_mark,
    validate_email,
    validate_mobile,
    validate_roll_no,
    validate_student_data,
)


def test_roll_number_regex():
    assert validate_roll_no("PG24CS017")[0] is True
    assert validate_roll_no("  PG24CS017 ")[0] is True
    assert validate_roll_no("pg24cs017")[0] is False
    assert validate_roll_no("P24CS017")[0] is False
    assert validate_roll_no("PG24CS17")[0] is False
    assert validate_roll_no("")[0] is False


def test_email_and_mobile_regex():
    assert validate_email("student01@college.edu")[0] is True
    assert validate_email("invalid-email")[0] is False
    assert validate_email("")[0] is False

    # Mobile must be exactly 10 digits and preserve leading zero as text
    ok, cleaned, _ = validate_mobile("0123456789")
    assert ok is True
    assert cleaned == "0123456789"
    assert validate_mobile("98765")[0] is False
    assert validate_mobile("98765abc10")[0] is False


def test_mark_cleaning_rules():
    # Absent handling (case-insensitive + trimmed)
    ab_res = clean_mark("  ab ", "Python_Programming")
    assert ab_res["is_valid"] is True
    assert ab_res["is_absent"] is True
    assert ab_res["score"] is None
    assert ab_res["has_asterisk"] is False

    # Real zero vs AB
    zero_res = clean_mark("0", "Python_Programming")
    assert zero_res["is_valid"] is True
    assert zero_res["is_absent"] is False
    assert zero_res["score"] == 0.0

    # Asterisk handling
    star_res = clean_mark(" 78* ", "Data_Structures")
    assert star_res["is_valid"] is True
    assert star_res["score"] == 78.0
    assert star_res["has_asterisk"] is True

    # Decimal mark
    dec_res = clean_mark("89.5", "Python_Programming")
    assert dec_res["is_valid"] is True
    assert dec_res["score"] == 89.5

    # Invalid marks must be rejected cleanly
    for bad in ["7a8", "-5", "105", "", "78**", "*78", "N/A"]:
        res = clean_mark(bad, "Python_Programming")
        assert res["is_valid"] is False


@pytest.mark.parametrize(
    "marks,is_absent,expected",
    [
        (100, False, ("O", 10)),
        (90, False, ("O", 10)),
        (89.5, False, ("A+", 9)),
        (80, False, ("A+", 9)),
        (79.9, False, ("A", 8)),
        (70, False, ("A", 8)),
        (69.5, False, ("B+", 7)),
        (60, False, ("B+", 7)),
        (50, False, ("B", 6)),
        (40, False, ("P", 4)),
        (39.9, False, ("F", 0)),
        (0, False, ("F", 0)),
        (None, True, ("F", 0)),
    ],
)
def test_grade_boundaries(marks, is_absent, expected):
    assert get_grade_and_points(marks, is_absent=is_absent) == expected


def test_sgpa_and_cgpa_calculations():
    grade_points = {
        "Python_Programming": 10,  # 4 credits -> 40
        "Data_Structures": 9,      # 4 credits -> 36
        "Database_Systems": 8,     # 3 credits -> 24
        "Computer_Networks": 7,    # 3 credits -> 21
        "Discrete_Math": 0,        # 4 credits -> 0 (failed credits stay in denominator)
    }
    # Total weighted = 121, total registered credits = 18 -> 6.72
    sgpa = calculate_sgpa(grade_points, SUBJECT_CREDITS)
    assert sgpa == pytest.approx(6.72, abs=0.01)

    # First-semester student: Previous_Credits == 0 -> CGPA equals SGPA
    assert calculate_cgpa(0.0, 0, sgpa, 18) == sgpa

    # Continuing student
    cgpa = calculate_cgpa(8.0, 18, 6.72, 18)
    assert cgpa == pytest.approx(7.36, abs=0.01)


def test_at_risk_rules():
    passing_subjects = {
        "Python_Programming": {"marks": 65, "is_absent": False, "grade": "B+"},
        "Data_Structures": {"marks": 72, "is_absent": False, "grade": "A"},
    }

    # Exact boundary values should NOT trigger at-risk
    flagged, reasons = evaluate_at_risk(passing_subjects, sgpa=5.0, cgpa=5.0, attendance=75.0)
    assert flagged is False
    assert reasons == []

    # Multiple triggers must all be listed
    risky_subjects = {
        "Python_Programming": {"marks": 35, "is_absent": False, "grade": "F"},
        "Data_Structures": {"marks": None, "is_absent": True, "grade": "F"},
    }
    flagged, reasons = evaluate_at_risk(risky_subjects, sgpa=4.5, cgpa=4.8, attendance=70.0)
    assert flagged is True
    assert len(reasons) == 5
    assert any("Failed Python_Programming" in r for r in reasons)
    assert any("Absent in Data_Structures" in r for r in reasons)
    assert any("SGPA below 5.0" in r for r in reasons)
    assert any("CGPA below 5.0" in r for r in reasons)
    assert any("Attendance below 75%" in r for r in reasons)


def test_duplicate_keeps_first_valid_and_topper_ties(tmp_path):
    subjects = list(SUBJECT_CREDITS.keys())
    rows = [
        # First PG24CS001 has invalid mark -> rejected, should not block next valid PG24CS001
        {
            "Roll_No": "PG24CS001", "Name": "Bad First", "Email": "a@b.com", "Mobile": "9876543210",
            "Attendance": "90", "Python_Programming": "105", "Data_Structures": "80",
            "Database_Systems": "80", "Computer_Networks": "80", "Discrete_Math": "80",
            "Previous_CGPA": "8.0", "Previous_Credits": "18",
        },
        # Valid PG24CS001
        {
            "Roll_No": "PG24CS001", "Name": "Valid First", "Email": "bad-email", "Mobile": "9876543210",
            "Attendance": "90", "Python_Programming": "92", "Data_Structures": "92",
            "Database_Systems": "92", "Computer_Networks": "92", "Discrete_Math": "92",
            "Previous_CGPA": "8.0", "Previous_Credits": "18",
        },
        # Duplicate PG24CS001 -> rejected
        {
            "Roll_No": "PG24CS001", "Name": "Duplicate", "Email": "c@d.com", "Mobile": "9876543210",
            "Attendance": "90", "Python_Programming": "70", "Data_Structures": "70",
            "Database_Systems": "70", "Computer_Networks": "70", "Discrete_Math": "70",
            "Previous_CGPA": "8.0", "Previous_Credits": "18",
        },
        # PG24CS002 has AB in Python_Programming
        {
            "Roll_No": "PG24CS002", "Name": "Absent Student", "Email": "e@f.com", "Mobile": "9876543211",
            "Attendance": "90", "Python_Programming": "AB", "Data_Structures": "80",
            "Database_Systems": "80", "Computer_Networks": "80", "Discrete_Math": "80",
            "Previous_CGPA": "8.0", "Previous_Credits": "18",
        },
    ]
    raw_df = pd.DataFrame(rows)
    val_res = validate_student_data(
        raw_df,
        subject_names=subjects,
        error_log_path=tmp_path / "validation_errors.csv",
    )
    valid_df = val_res["valid_df"]
    assert len(valid_df) == 2
    assert list(valid_df["Roll_No"]) == ["PG24CS001", "PG24CS002"]
    assert valid_df.loc[0, "Name"] == "Valid First"
    assert val_res["summary"]["warning_rows"] == 1

    graded_df = apply_grading(valid_df, SUBJECT_CREDITS)
    stats_df = compute_subject_statistics(graded_df, subjects)
    py_row = stats_df.loc[stats_df["Subject"] == "Python_Programming"].iloc[0]
    # AB is excluded from subject average (only PG24CS001's 92 counts), but included in pass % (1/2 = 50%)
    assert py_row["Appeared"] == 1
    assert py_row["Absent"] == 1
    assert py_row["Average"] == 92.0
    assert py_row["Pass_Percentage"] == 50.0


def test_top_10_includes_ties_at_rank_10():
    # Create 11 passing students where #10 and #11 tie on SGPA and Total_Marks
    rows = []
    for i in range(1, 12):
        score = 480.0 - (i * 2) if i < 10 else 450.0
        sgpa = 9.9 - (i * 0.05) if i < 10 else 9.0
        rows.append(
            {
                "Roll_No": f"PG24CS{i:03d}",
                "Name": f"Student {i}",
                "SGPA": round(sgpa, 2),
                "CGPA": round(sgpa, 2),
                "Total_Marks": score,
                "Percentage": round(score / 5.0, 2),
                "Attendance": 90.0,
                "Overall_Result": "PASS",
            }
        )
    df = pd.DataFrame(rows)
    toppers = get_top_students(df, top_n=10)
    assert len(toppers) == 11
    assert list(toppers.tail(2)["Rank"]) == [10, 10]


def test_sample_csv_end_to_end(tmp_path):
    subjects = list(SUBJECT_CREDITS.keys())
    raw_df = load_student_file("data/sample_students.csv", subject_names=subjects)
    val_res = validate_student_data(
        raw_df,
        subject_names=subjects,
        error_log_path=tmp_path / "validation_errors.csv",
    )
    assert val_res["summary"]["accepted_rows"] >= 100
    graded_df = apply_grading(val_res["valid_df"], SUBJECT_CREDITS)
    assert len(graded_df) == val_res["summary"]["accepted_rows"]

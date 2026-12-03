"""Custom grading module for subject grades, SGPA/CGPA, and at-risk rules."""

import pandas as pd


# Keep subject names and credits in one dictionary so they are easy to change.
SUBJECT_CREDITS = {
    "Python_Programming": 4,
    "Data_Structures": 4,
    "Database_Systems": 3,
    "Computer_Networks": 3,
    "Discrete_Math": 4,
}

# Named threshold constants for pass/fail and at-risk rules
PASS_MARK_THRESHOLD = 40.0
AT_RISK_SGPA_THRESHOLD = 5.0
AT_RISK_CGPA_THRESHOLD = 5.0
AT_RISK_ATTENDANCE_THRESHOLD = 75.0


def get_grade_and_points(
    marks: float | None,
    is_absent: bool = False,
) -> tuple[str, int]:
    """Return (letter_grade, grade_point) for a subject mark using if/elif/else."""
    if is_absent or marks is None or pd.isna(marks):
        return "F", 0

    if marks < 0 or marks > 100:
        raise ValueError(f"Marks must be between 0 and 100, got {marks}")

    if marks >= 90:
        return "O", 10
    elif marks >= 80:
        return "A+", 9
    elif marks >= 70:
        return "A", 8
    elif marks >= 60:
        return "B+", 7
    elif marks >= 50:
        return "B", 6
    elif marks >= 40:
        return "P", 4
    else:
        return "F", 0


def calculate_sgpa(
    grade_points_by_subject: dict[str, int],
    subject_credits: dict[str, int | float] | None = None,
) -> float:
    """Compute SGPA = sum(grade_point * credit) / sum(all registered credits)."""
    credits_map = subject_credits if subject_credits is not None else SUBJECT_CREDITS
    total_credits = sum(credits_map.values())
    if total_credits <= 0:
        raise ValueError("Total registered credits must be greater than zero.")

    weighted_points = 0.0
    for subject, credit in credits_map.items():
        if subject not in grade_points_by_subject:
            raise KeyError(f"Missing grade points for subject '{subject}'")
        weighted_points += grade_points_by_subject[subject] * credit

    return round(weighted_points / total_credits, 2)


def calculate_cgpa(
    previous_cgpa: float,
    previous_credits: float,
    sgpa: float,
    current_credits: float,
) -> float:
    """Compute cumulative CGPA; equals SGPA when previous_credits is 0."""
    if previous_credits < 0 or current_credits <= 0:
        raise ValueError("Credits must be non-negative and current credits > 0.")

    if previous_credits == 0:
        return round(sgpa, 2)

    total_credits = previous_credits + current_credits
    cumulative = (previous_cgpa * previous_credits + sgpa * current_credits) / total_credits
    return round(cumulative, 2)


def evaluate_at_risk(
    subject_results: dict[str, dict],
    sgpa: float,
    cgpa: float,
    attendance: float,
) -> tuple[bool, list[str]]:
    """Check all at-risk conditions using loops and return (is_at_risk, reasons)."""
    reasons = []

    for subject, info in subject_results.items():
        if info["is_absent"]:
            reasons.append(f"Absent in {subject}")
        elif info["grade"] == "F":
            reasons.append(
                f"Failed {subject} ({info['marks']:g} < {PASS_MARK_THRESHOLD:g})"
            )

    if sgpa < AT_RISK_SGPA_THRESHOLD:
        reasons.append(f"SGPA below {AT_RISK_SGPA_THRESHOLD:.1f} ({sgpa:.2f})")

    if cgpa < AT_RISK_CGPA_THRESHOLD:
        reasons.append(f"CGPA below {AT_RISK_CGPA_THRESHOLD:.1f} ({cgpa:.2f})")

    if attendance < AT_RISK_ATTENDANCE_THRESHOLD:
        reasons.append(
            f"Attendance below {AT_RISK_ATTENDANCE_THRESHOLD:g}% ({attendance:g}%)"
        )

    return len(reasons) > 0, reasons


def apply_grading(
    valid_df: pd.DataFrame,
    subject_credits: dict[str, int | float] | None = None,
) -> pd.DataFrame:
    """Compute subject grades, totals, SGPA, CGPA, result, and at-risk flags for all rows."""
    credits_map = subject_credits if subject_credits is not None else SUBJECT_CREDITS
    current_credits = sum(credits_map.values())
    max_marks = 100.0 * len(credits_map)

    graded_df = valid_df.copy()
    if graded_df.empty:
        return graded_df

    computed_rows = []
    for _, row in graded_df.iterrows():
        subject_results = {}
        grade_points = {}
        total_marks = 0.0
        has_absence = False
        passed_all = True
        row_computed = {}

        for subject in credits_map:
            is_absent = bool(row[f"{subject}_Absent"])
            raw_mark = row[subject]
            grade, gp = get_grade_and_points(raw_mark, is_absent=is_absent)

            if is_absent:
                has_absence = True
                passed_all = False
                numeric_mark = 0.0
            else:
                numeric_mark = float(raw_mark)
                total_marks += numeric_mark
                if grade == "F":
                    passed_all = False

            subject_passed = (not is_absent) and (grade != "F")
            row_computed[f"{subject}_Grade"] = grade
            row_computed[f"{subject}_GP"] = gp
            row_computed[f"{subject}_Pass"] = subject_passed

            grade_points[subject] = gp
            subject_results[subject] = {
                "marks": None if is_absent else numeric_mark,
                "is_absent": is_absent,
                "grade": grade,
            }

        sgpa = calculate_sgpa(grade_points, credits_map)
        cgpa = calculate_cgpa(
            float(row["Previous_CGPA"]),
            float(row["Previous_Credits"]),
            sgpa,
            current_credits,
        )
        percentage = round((total_marks / max_marks) * 100.0, 2)
        is_at_risk, reasons = evaluate_at_risk(
            subject_results=subject_results,
            sgpa=sgpa,
            cgpa=cgpa,
            attendance=float(row["Attendance"]),
        )

        row_computed["Has_Absence"] = has_absence
        row_computed["Total_Marks"] = round(total_marks, 2)
        row_computed["Max_Marks"] = max_marks
        row_computed["Percentage"] = percentage
        row_computed["Current_Credits"] = current_credits
        row_computed["SGPA"] = sgpa
        row_computed["CGPA"] = cgpa
        row_computed["Overall_Result"] = "PASS" if passed_all else "FAIL"
        row_computed["Is_At_Risk"] = is_at_risk
        row_computed["At_Risk_Reasons"] = "; ".join(reasons)
        computed_rows.append(row_computed)

    computed_df = pd.DataFrame(computed_rows, index=graded_df.index)
    return pd.concat([graded_df, computed_df], axis=1)

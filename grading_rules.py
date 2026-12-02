"""Custom grading, SGPA/CGPA calculation, and at-risk rule definitions.

Keep subject names, credits, and at-risk thresholds here so policy changes
can be made in one place without rewriting downstream analytics or reports.
"""

import pandas as pd


# Subject names mapped to their credit weights (total = 17 credits).
SUBJECTS = {
    "Python_Programming": 4,
    "Data_Structures": 4,
    "Database_Systems": 3,
    "Computer_Networks": 3,
    "Software_Engineering": 3,
}

# Named constants for pass/fail and at-risk thresholds.
PASS_MARK = 40.0
MIN_SGPA = 5.0
MIN_CGPA = 5.0
MIN_ATTENDANCE = 75.0


def get_grade_and_points(mark, is_absent=False):
    """Return (grade_letter, grade_point) for a subject score using if/elif/else.

    Grade scale:
    - 90 to 100   : O  (10)
    - 80 to < 90  : A+ (9)
    - 70 to < 80  : A  (8)
    - 60 to < 70  : B+ (7)
    - 50 to < 60  : B  (6)
    - 40 to < 50  : P  (4)
    - < 40 or AB  : F  (0)
    """
    if is_absent or mark is None or pd.isna(mark):
        return "F", 0

    score = float(mark)
    if score < 0 or score > 100:
        raise ValueError(f"Mark must be between 0 and 100, got {score}")

    if score >= 90:
        return "O", 10
    elif score >= 80:
        return "A+", 9
    elif score >= 70:
        return "A", 8
    elif score >= 60:
        return "B+", 7
    elif score >= 50:
        return "B", 6
    elif score >= 40:
        return "P", 4
    else:
        return "F", 0


def calculate_sgpa(subject_grade_points, subjects=None):
    """Compute SGPA = sum(grade_point * credit) / sum(all registered credits).

    Failed/absent credits stay in the denominator (no backlog re-attempts).
    """
    active_subjects = subjects if subjects is not None else SUBJECTS
    total_credits = sum(active_subjects.values())
    if total_credits <= 0:
        raise ValueError("Total registered credits must be greater than 0.")

    weighted_sum = 0.0
    for subject_name, credit in active_subjects.items():
        grade_point = subject_grade_points.get(subject_name, 0)
        weighted_sum += grade_point * credit

    return round(weighted_sum / total_credits, 2)


def calculate_cgpa(previous_cgpa, previous_credits, sgpa, current_credits):
    """Compute cumulative CGPA across previous and current semesters.

    For a first-semester student with 0 previous credits, CGPA equals SGPA.
    """
    if previous_credits < 0 or current_credits < 0:
        raise ValueError("Credits cannot be negative.")

    if previous_credits == 0:
        return round(float(sgpa), 2)

    total_credits = previous_credits + current_credits
    if total_credits <= 0:
        raise ValueError("Total credits must be greater than 0.")

    weighted_cgpa = (
        (float(previous_cgpa) * float(previous_credits))
        + (float(sgpa) * float(current_credits))
    ) / float(total_credits)

    return round(weighted_cgpa, 2)


def get_at_risk_reasons(student_record, subjects=None):
    """Return a list of all reasons why a student is flagged as at-risk.

    A student is flagged if any of the following apply:
    - Any subject is failed (F) or absent (AB)
    - SGPA < MIN_SGPA (5.0)
    - CGPA < MIN_CGPA (5.0)
    - Attendance < MIN_ATTENDANCE (75.0)
    """
    active_subjects = subjects if subjects is not None else SUBJECTS
    reasons = []

    for subj in active_subjects:
        is_absent = bool(student_record.get(f"{subj}_Absent", False))
        grade = student_record.get(f"{subj}_Grade", "")
        mark = student_record.get(subj)

        if is_absent:
            reasons.append(f"Absent in {subj}")
        elif grade == "F":
            reasons.append(f"Failed {subj} ({float(mark):g}/100)")

    sgpa = float(student_record.get("SGPA", 0.0))
    if sgpa < MIN_SGPA:
        reasons.append(f"Low SGPA ({sgpa:.2f} < {MIN_SGPA:.1f})")

    cgpa = float(student_record.get("CGPA", 0.0))
    if cgpa < MIN_CGPA:
        reasons.append(f"Low CGPA ({cgpa:.2f} < {MIN_CGPA:.1f})")

    attendance = float(student_record.get("Attendance", 0.0))
    if attendance < MIN_ATTENDANCE:
        reasons.append(f"Low Attendance ({attendance:g}% < {MIN_ATTENDANCE:g}%)")

    return reasons


def grade_students(cleaned_df, subjects=None):
    """Apply subject grading, totals, percentages, SGPA, and CGPA to all rows.

    Args:
        cleaned_df (pd.DataFrame): Validated student records from ``validator.py``.
        subjects (dict | None): Mapping of subject column names to credits.

    Returns:
        pd.DataFrame: Copy of ``cleaned_df`` enriched with grade and GPA columns.
    """
    active_subjects = subjects if subjects is not None else SUBJECTS
    current_credits = sum(active_subjects.values())
    max_total_marks = len(active_subjects) * 100.0

    if cleaned_df.empty:
        return cleaned_df.copy()

    graded_rows = []
    for _, row in cleaned_df.iterrows():
        record = row.to_dict()
        subject_grade_points = {}
        total_marks = 0.0
        has_absence = False
        passed_all = True

        for subj in active_subjects:
            is_absent = bool(record.get(f"{subj}_Absent", False))
            score = record.get(subj)

            grade, grade_point = get_grade_and_points(score, is_absent=is_absent)
            record[f"{subj}_Grade"] = grade
            record[f"{subj}_Grade_Point"] = grade_point
            subject_grade_points[subj] = grade_point

            if is_absent:
                has_absence = True
                passed_all = False
                # Absent counts as 0 in total marks and percentage.
            else:
                total_marks += float(score)
                if grade == "F":
                    passed_all = False

        sgpa = calculate_sgpa(subject_grade_points, active_subjects)
        cgpa = calculate_cgpa(
            record["Previous_CGPA"],
            record["Previous_Credits"],
            sgpa,
            current_credits,
        )

        record["Total_Marks"] = round(total_marks, 2)
        record["Max_Marks"] = max_total_marks
        record["Percentage"] = round((total_marks / max_total_marks) * 100.0, 2)
        record["Has_Absence"] = has_absence
        record["Passed_All_Subjects"] = passed_all
        record["Result"] = "PASS" if passed_all else "FAIL"
        record["SGPA"] = sgpa
        record["CGPA"] = cgpa

        graded_rows.append(record)

    return pd.DataFrame(graded_rows)

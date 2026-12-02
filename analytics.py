"""Compute class-wide statistics, topper rankings, and at-risk student flags.

Uses Pandas and NumPy for subject statistics, pass percentages, grade
distributions, and competition ranking, and loops/conditions for at-risk checks.
"""

from pathlib import Path
import numpy as np
import pandas as pd

from grading_rules import SUBJECTS, get_at_risk_reasons


GRADE_ORDER = ["O", "A+", "A", "B+", "B", "P", "F"]


def compute_subject_statistics(graded_df, subjects=None):
    """Calculate subject-wise average, median, highest, lowest, std, and pass %.

    Absent ('AB') entries are stored as NaN in numeric mark columns, so they
    are excluded from average, median, highest, lowest, and standard deviation.
    However, absent students count as failed and ARE included in the total
    student count when computing pass percentage.

    Returns:
        pd.DataFrame: One row per subject with statistics rounded to 2 decimals.
    """
    active_subjects = subjects if subjects is not None else SUBJECTS
    total_students = len(graded_df)
    rows = []

    for subj, credit in active_subjects.items():
        valid_scores = graded_df[subj].dropna().to_numpy(dtype=float)
        absent_count = int(graded_df[f"{subj}_Absent"].sum())
        appeared_count = int(len(valid_scores))

        if appeared_count > 0:
            avg_val = round(float(np.mean(valid_scores)), 2)
            med_val = round(float(np.median(valid_scores)), 2)
            high_val = round(float(np.max(valid_scores)), 2)
            low_val = round(float(np.min(valid_scores)), 2)
            std_val = (
                round(float(np.std(valid_scores, ddof=1)), 2)
                if appeared_count > 1
                else 0.0
            )
        else:
            avg_val = med_val = high_val = low_val = std_val = 0.0

        passed_count = int((graded_df[f"{subj}_Grade"] != "F").sum())
        pass_pct = (
            round((passed_count / total_students) * 100.0, 2)
            if total_students > 0
            else 0.0
        )

        rows.append({
            "Subject": subj,
            "Credits": credit,
            "Appeared": appeared_count,
            "Absent": absent_count,
            "Average": avg_val,
            "Median": med_val,
            "Highest": high_val,
            "Lowest": low_val,
            "Std_Dev": std_val,
            "Passed": passed_count,
            "Total_Students": total_students,
            "Pass_Percentage": pass_pct,
        })

    return pd.DataFrame(rows)


def compute_grade_distribution(graded_df, subjects=None):
    """Count grades (O through F) per subject and overall across the class.

    Returns:
        tuple[dict, pd.DataFrame]:
            - overall_counts: Total count of each grade across all subjects.
            - per_subject_df: Table of grade counts for each subject.
    """
    active_subjects = subjects if subjects is not None else SUBJECTS
    overall_counts = {grade: 0 for grade in GRADE_ORDER}
    per_subject_rows = []

    for subj in active_subjects:
        grade_series = graded_df[f"{subj}_Grade"]
        counts = grade_series.value_counts().to_dict()
        row = {"Subject": subj}
        for grade in GRADE_ORDER:
            count = int(counts.get(grade, 0))
            row[grade] = count
            overall_counts[grade] += count
        per_subject_rows.append(row)

    return overall_counts, pd.DataFrame(per_subject_rows)


def get_top_students(graded_df, top_n=10):
    """Return top N passing students ranked by SGPA then Total_Marks.

    Uses standard competition ranking (e.g. 1, 1, 3, ...) so tied students
    receive the same rank, and all students tied at ``top_n`` (rank 10)
    are included.
    """
    if graded_df.empty:
        return pd.DataFrame()

    passed_df = graded_df[graded_df["Passed_All_Subjects"] == True].copy()
    if passed_df.empty:
        return pd.DataFrame()

    sorted_df = passed_df.sort_values(
        by=["SGPA", "Total_Marks", "Roll_No"],
        ascending=[False, False, True],
    ).reset_index(drop=True)

    ranks = []
    current_rank = 0
    previous_key = None

    for idx, row in sorted_df.iterrows():
        rank_key = (float(row["SGPA"]), float(row["Total_Marks"]))
        if rank_key != previous_key:
            current_rank = idx + 1
            previous_key = rank_key
        ranks.append(current_rank)

    sorted_df.insert(0, "Rank", ranks)
    toppers_df = sorted_df[sorted_df["Rank"] <= top_n].copy()
    return toppers_df


def flag_at_risk_students(graded_df, subjects=None, output_path="output/at_risk_students.csv"):
    """Identify at-risk students using loops/conditions and save to CSV.

    Returns:
        tuple[pd.DataFrame, pd.DataFrame]:
            - enriched_df: ``graded_df`` with ``At_Risk`` and ``At_Risk_Reasons`` columns.
            - at_risk_df: Subset of flagged students saved to ``output/at_risk_students.csv``.
    """
    active_subjects = subjects if subjects is not None else SUBJECTS
    enriched_df = graded_df.copy()

    at_risk_flags = []
    at_risk_reason_strings = []
    at_risk_records = []

    for _, row in enriched_df.iterrows():
        reasons = get_at_risk_reasons(row.to_dict(), active_subjects)
        is_at_risk = len(reasons) > 0
        reason_text = "; ".join(reasons)

        at_risk_flags.append(is_at_risk)
        at_risk_reason_strings.append(reason_text)

        if is_at_risk:
            at_risk_records.append({
                "Roll_No": row["Roll_No"],
                "Name": row["Name"],
                "Attendance": row["Attendance"],
                "SGPA": row["SGPA"],
                "CGPA": row["CGPA"],
                "Result": row["Result"],
                "Reason_Count": len(reasons),
                "At_Risk_Reasons": reason_text,
            })

    enriched_df["At_Risk"] = at_risk_flags
    enriched_df["At_Risk_Reasons"] = at_risk_reason_strings

    at_risk_columns = [
        "Roll_No",
        "Name",
        "Attendance",
        "SGPA",
        "CGPA",
        "Result",
        "Reason_Count",
        "At_Risk_Reasons",
    ]
    at_risk_df = pd.DataFrame(at_risk_records, columns=at_risk_columns)

    csv_path = Path(output_path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    at_risk_df.to_csv(csv_path, index=False, encoding="utf-8")

    return enriched_df, at_risk_df


def compute_class_analytics(graded_df, subjects=None, at_risk_path="output/at_risk_students.csv"):
    """Run all class analytics and at-risk flagging in one call.

    Returns:
        dict: Contains ``graded_df`` (with at-risk columns), ``subject_stats``,
            ``overall_pass_count``, ``total_students``, ``overall_pass_percentage``,
            ``overall_grade_distribution``, ``subject_grade_distribution``,
            ``top_students``, and ``at_risk_students``.
    """
    active_subjects = subjects if subjects is not None else SUBJECTS
    enriched_df, at_risk_df = flag_at_risk_students(
        graded_df, active_subjects, output_path=at_risk_path
    )

    total_students = len(enriched_df)
    overall_pass_count = int((enriched_df["Passed_All_Subjects"] == True).sum()) if total_students > 0 else 0
    overall_pass_pct = (
        round((overall_pass_count / total_students) * 100.0, 2)
        if total_students > 0
        else 0.0
    )

    subject_stats = compute_subject_statistics(enriched_df, active_subjects)
    overall_grades, subject_grades = compute_grade_distribution(enriched_df, active_subjects)
    top_students = get_top_students(enriched_df, top_n=10)

    return {
        "graded_df": enriched_df,
        "subject_stats": subject_stats,
        "total_students": total_students,
        "overall_pass_count": overall_pass_count,
        "overall_pass_percentage": overall_pass_pct,
        "overall_grade_distribution": overall_grades,
        "subject_grade_distribution": subject_grades,
        "top_students": top_students,
        "at_risk_students": at_risk_df,
    }

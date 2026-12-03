"""Compute class-wide statistics, grade distributions, toppers, and at-risk exports."""

from pathlib import Path
import numpy as np
import pandas as pd

from grading_rules import SUBJECT_CREDITS


GRADE_ORDER = ["O", "A+", "A", "B+", "B", "P", "F"]
DEFAULT_AT_RISK_PATH = Path(__file__).resolve().parent / "output" / "at_risk_students.csv"


def compute_subject_statistics(
    graded_df: pd.DataFrame,
    subject_names: list[str] | None = None,
) -> pd.DataFrame:
    """Compute subject-wise average, median, high, low, std dev, and pass percentage.

    Absent ('AB') marks are excluded from numeric statistics (average, median,
    highest, lowest, std dev), but absent students remain in the denominator
    for subject pass percentage.
    """
    subjects = list(subject_names) if subject_names is not None else list(SUBJECT_CREDITS.keys())
    total_students = len(graded_df)
    rows = []

    for subject in subjects:
        # AB values are stored as NaN, while real 0 scores remain numeric 0.0
        scores = graded_df[subject].dropna().to_numpy(dtype=float)
        absent_count = int(graded_df[f"{subject}_Absent"].sum()) if total_students > 0 else 0
        appeared_count = len(scores)

        if appeared_count > 0:
            avg_val = round(float(np.mean(scores)), 2)
            median_val = round(float(np.median(scores)), 2)
            high_val = round(float(np.max(scores)), 2)
            low_val = round(float(np.min(scores)), 2)
            std_val = (
                round(float(np.std(scores, ddof=1)), 2) if appeared_count > 1 else 0.0
            )
        else:
            avg_val = 0.0
            median_val = 0.0
            high_val = 0.0
            low_val = 0.0
            std_val = 0.0

        pass_count = int(graded_df[f"{subject}_Pass"].sum()) if total_students > 0 else 0
        pass_pct = (
            round((pass_count / total_students) * 100.0, 2) if total_students > 0 else 0.0
        )

        rows.append(
            {
                "Subject": subject,
                "Appeared": appeared_count,
                "Absent": absent_count,
                "Average": avg_val,
                "Median": median_val,
                "Highest": high_val,
                "Lowest": low_val,
                "Std_Dev": std_val,
                "Pass_Count": pass_count,
                "Pass_Percentage": pass_pct,
            }
        )

    return pd.DataFrame(rows)


def compute_overall_statistics(graded_df: pd.DataFrame) -> dict:
    """Compute class-level pass counts, pass percentage, SGPA/CGPA, and risk counts."""
    total_students = len(graded_df)
    if total_students == 0:
        return {
            "total_students": 0,
            "passed_students": 0,
            "failed_students": 0,
            "overall_pass_percentage": 0.0,
            "at_risk_students": 0,
            "students_with_absence": 0,
            "mean_sgpa": 0.0,
            "mean_cgpa": 0.0,
            "highest_sgpa": 0.0,
            "lowest_sgpa": 0.0,
        }

    passed_students = int((graded_df["Overall_Result"] == "PASS").sum())
    failed_students = total_students - passed_students
    overall_pass_pct = round((passed_students / total_students) * 100.0, 2)

    sgpa_values = graded_df["SGPA"].to_numpy(dtype=float)
    cgpa_values = graded_df["CGPA"].to_numpy(dtype=float)

    return {
        "total_students": total_students,
        "passed_students": passed_students,
        "failed_students": failed_students,
        "overall_pass_percentage": overall_pass_pct,
        "at_risk_students": int(graded_df["Is_At_Risk"].sum()),
        "students_with_absence": int(graded_df["Has_Absence"].sum()),
        "mean_sgpa": round(float(np.mean(sgpa_values)), 2),
        "mean_cgpa": round(float(np.mean(cgpa_values)), 2),
        "highest_sgpa": round(float(np.max(sgpa_values)), 2),
        "lowest_sgpa": round(float(np.min(sgpa_values)), 2),
    }


def compute_grade_distribution(
    graded_df: pd.DataFrame,
    subject_names: list[str] | None = None,
) -> tuple[dict[str, int], pd.DataFrame]:
    """Return overall grade counts and a per-subject grade breakdown DataFrame."""
    subjects = list(subject_names) if subject_names is not None else list(SUBJECT_CREDITS.keys())
    overall_counts = {grade: 0 for grade in GRADE_ORDER}
    subject_rows = []

    for subject in subjects:
        grade_col = f"{subject}_Grade"
        counts = graded_df[grade_col].value_counts().to_dict() if not graded_df.empty else {}
        row = {"Subject": subject}
        for grade in GRADE_ORDER:
            count = int(counts.get(grade, 0))
            row[grade] = count
            overall_counts[grade] += count
        subject_rows.append(row)

    return overall_counts, pd.DataFrame(subject_rows)


def get_top_students(graded_df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    """Return top N students who passed all subjects, ranked by SGPA then Total_Marks.

    Equal scores get the same competition rank, and all students tied at rank N
    are included.
    """
    if graded_df.empty:
        return pd.DataFrame()

    passed_df = graded_df[graded_df["Overall_Result"] == "PASS"].copy()
    if passed_df.empty:
        return pd.DataFrame()

    sorted_df = passed_df.sort_values(
        by=["SGPA", "Total_Marks", "Roll_No"],
        ascending=[False, False, True],
    ).reset_index(drop=True)

    ranks = []
    prev_key = None
    current_rank = 0
    for idx, row in sorted_df.iterrows():
        key = (float(row["SGPA"]), float(row["Total_Marks"]))
        if key != prev_key:
            current_rank = idx + 1
            prev_key = key
        ranks.append(current_rank)

    sorted_df["Rank"] = ranks
    top_df = sorted_df[sorted_df["Rank"] <= top_n].copy()

    display_cols = [
        "Rank",
        "Roll_No",
        "Name",
        "SGPA",
        "CGPA",
        "Total_Marks",
        "Percentage",
        "Attendance",
    ]
    return top_df[display_cols].reset_index(drop=True)


def get_at_risk_students(graded_df: pd.DataFrame) -> pd.DataFrame:
    """Return a DataFrame of all flagged at-risk students and their reasons."""
    columns = [
        "Roll_No",
        "Name",
        "Email",
        "Mobile",
        "Attendance",
        "Total_Marks",
        "Percentage",
        "SGPA",
        "CGPA",
        "Overall_Result",
        "At_Risk_Reasons",
    ]
    if graded_df.empty:
        return pd.DataFrame(columns=columns)

    flagged = graded_df[graded_df["Is_At_Risk"] == True].copy()  # noqa: E712
    if flagged.empty:
        return pd.DataFrame(columns=columns)

    return flagged[columns].sort_values(by="Roll_No").reset_index(drop=True)


def save_at_risk_students(
    graded_df: pd.DataFrame,
    output_path: str | Path = DEFAULT_AT_RISK_PATH,
) -> Path:
    """Save flagged at-risk students and all their reasons to CSV."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    at_risk_df = get_at_risk_students(graded_df)
    at_risk_df.to_csv(path, index=False)
    return path


def analyze_class_performance(
    graded_df: pd.DataFrame,
    subject_names: list[str] | None = None,
    at_risk_path: str | Path = DEFAULT_AT_RISK_PATH,
) -> dict:
    """Run all class analytics and save output/at_risk_students.csv."""
    subjects = list(subject_names) if subject_names is not None else list(SUBJECT_CREDITS.keys())
    subject_stats_df = compute_subject_statistics(graded_df, subjects)
    overall_stats = compute_overall_statistics(graded_df)
    grade_distribution, subject_grade_df = compute_grade_distribution(graded_df, subjects)
    toppers_df = get_top_students(graded_df, top_n=10)
    at_risk_df = get_at_risk_students(graded_df)
    saved_at_risk_path = save_at_risk_students(graded_df, at_risk_path)

    return {
        "subject_stats_df": subject_stats_df,
        "overall_stats": overall_stats,
        "grade_distribution": grade_distribution,
        "subject_grade_df": subject_grade_df,
        "toppers_df": toppers_df,
        "at_risk_df": at_risk_df,
        "at_risk_path": saved_at_risk_path,
    }

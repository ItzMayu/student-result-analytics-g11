"""Generate individual student report cards, combined CSV, topper list, and class summary."""

from pathlib import Path
import pandas as pd

from grading_rules import SUBJECTS


def format_mark_display(row, subject_name):
    """Format a subject mark for display (e.g. 'AB', '78*', or '89.5')."""
    if bool(row.get(f"{subject_name}_Absent", False)):
        return "AB"

    score = float(row[subject_name])
    score_text = f"{score:g}"
    if bool(row.get(f"{subject_name}_Asterisk", False)):
        return f"{score_text}*"
    return score_text


def build_student_report_text(row, subjects=None):
    """Format a single student's complete text report card."""
    active_subjects = subjects if subjects is not None else SUBJECTS
    lines = [
        "=" * 72,
        "                   STUDENT PERFORMANCE REPORT CARD",
        "=" * 72,
        f"Roll No    : {row['Roll_No']}",
        f"Name       : {row['Name']}",
        f"Email      : {row['Email'] if row['Email'] else 'N/A'}",
        f"Mobile     : {row['Mobile'] if row['Mobile'] else 'N/A'}",
        f"Attendance : {float(row['Attendance']):g}%",
        "-" * 72,
        f"{'Subject':<24} {'Credits':>7} {'Marks':>10} {'Grade':>7} {'Points':>8}  {'Note'}",
        "-" * 72,
    ]

    for subj, credit in active_subjects.items():
        mark_str = format_mark_display(row, subj)
        grade = row[f"{subj}_Grade"]
        points = int(row[f"{subj}_Grade_Point"])

        note = ""
        if bool(row.get(f"{subj}_Absent", False)):
            note = "Absent (Fail)"
        elif bool(row.get(f"{subj}_Asterisk", False)):
            note = "Asterisk (*) recorded"

        lines.append(
            f"{subj:<24} {credit:>7} {mark_str:>10} {grade:>7} {points:>8}  {note}"
        )

    lines.append("-" * 72)

    has_absence = bool(row.get("Has_Absence", False))
    total_str = f"{float(row['Total_Marks']):g} / {float(row['Max_Marks']):g}"
    pct_str = f"{float(row['Percentage']):.2f}%"

    if has_absence:
        lines.append(f"Total Marks (AB counted as 0) : {total_str}")
        lines.append(f"Percentage  (AB counted as 0) : {pct_str}")
    else:
        lines.append(f"Total Marks                   : {total_str}")
        lines.append(f"Percentage                    : {pct_str}")

    lines.extend([
        f"Previous CGPA / Credits       : {float(row['Previous_CGPA']):.2f} / {float(row['Previous_Credits']):g}",
        f"SGPA                          : {float(row['SGPA']):.2f}",
        f"CGPA                          : {float(row['CGPA']):.2f}",
        f"Result                        : {row['Result']}",
        "-" * 72,
    ])

    is_at_risk = bool(row.get("At_Risk", False))
    reasons_text = str(row.get("At_Risk_Reasons", "")).strip()
    lines.append(f"At-Risk Status : {'YES' if is_at_risk else 'NO'}")
    if is_at_risk and reasons_text:
        lines.append("At-Risk Reasons:")
        for reason in reasons_text.split("; "):
            lines.append(f"  - {reason}")
    else:
        lines.append("At-Risk Reasons: None")

    lines.append("=" * 72)
    return "\n".join(lines) + "\n"


def generate_individual_report_cards(graded_df, subjects=None, report_dir="output/report_cards"):
    """Write one .txt report card file per accepted student."""
    active_subjects = subjects if subjects is not None else SUBJECTS
    target_dir = Path(report_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    generated_paths = []
    for _, row in graded_df.iterrows():
        row_dict = row.to_dict()
        card_text = build_student_report_text(row_dict, active_subjects)
        file_path = target_dir / f"{row_dict['Roll_No']}.txt"
        file_path.write_text(card_text, encoding="utf-8")
        generated_paths.append(file_path)

    return generated_paths


def save_combined_results(graded_df, subjects=None, output_path="output/combined_results.csv"):
    """Save the combined processed results table for all accepted students."""
    active_subjects = subjects if subjects is not None else SUBJECTS
    save_path = Path(output_path)
    save_path.parent.mkdir(parents=True, exist_ok=True)

    rows = []
    for _, row in graded_df.iterrows():
        row_dict = row.to_dict()
        entry = {
            "Roll_No": row_dict["Roll_No"],
            "Name": row_dict["Name"],
            "Email": row_dict["Email"],
            "Mobile": str(row_dict["Mobile"]),
            "Attendance": row_dict["Attendance"],
        }
        for subj in active_subjects:
            entry[subj] = format_mark_display(row_dict, subj)
            entry[f"{subj}_Grade"] = row_dict[f"{subj}_Grade"]
            entry[f"{subj}_Grade_Point"] = int(row_dict[f"{subj}_Grade_Point"])

        entry["Previous_CGPA"] = row_dict["Previous_CGPA"]
        entry["Previous_Credits"] = row_dict["Previous_Credits"]
        entry["Total_Marks"] = row_dict["Total_Marks"]
        entry["Percentage"] = row_dict["Percentage"]
        entry["Has_Absence"] = row_dict["Has_Absence"]
        entry["SGPA"] = row_dict["SGPA"]
        entry["CGPA"] = row_dict["CGPA"]
        entry["Result"] = row_dict["Result"]
        entry["At_Risk"] = row_dict.get("At_Risk", False)
        entry["At_Risk_Reasons"] = row_dict.get("At_Risk_Reasons", "")
        rows.append(entry)

    combined_df = pd.DataFrame(rows)
    combined_df.to_csv(save_path, index=False, encoding="utf-8")
    return str(save_path)


def save_toppers_list(top_students_df, output_path="output/toppers_list.csv"):
    """Save the ranked topper list (including rank-10 ties) to CSV."""
    save_path = Path(output_path)
    save_path.parent.mkdir(parents=True, exist_ok=True)

    columns = [
        "Rank",
        "Roll_No",
        "Name",
        "SGPA",
        "Total_Marks",
        "Percentage",
        "CGPA",
        "Attendance",
    ]
    if top_students_df.empty:
        pd.DataFrame(columns=columns).to_csv(save_path, index=False, encoding="utf-8")
    else:
        top_students_df[columns].to_csv(save_path, index=False, encoding="utf-8")

    return str(save_path)


def save_class_summary(analytics_results, validation_summary=None, output_path="output/class_summary.txt"):
    """Write a comprehensive human-readable class performance summary report."""
    save_path = Path(output_path)
    save_path.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        "=" * 78,
        "           CLASS PERFORMANCE ANALYTICS SUMMARY (GROUP G11)",
        "=" * 78,
    ]

    if validation_summary:
        lines.extend([
            "DATA VALIDATION OVERVIEW:",
            f"  Total Input Rows : {validation_summary.get('total_rows', 0)}",
            f"  Accepted Rows    : {validation_summary.get('accepted_rows', 0)}",
            f"  Rejected Rows    : {validation_summary.get('rejected_rows', 0)}",
            f"  Warning Rows     : {validation_summary.get('warning_rows', 0)}",
            "-" * 78,
        ])

    lines.extend([
        "OVERALL CLASS RESULT:",
        f"  Total Accepted Students : {analytics_results['total_students']}",
        f"  Students Passed (All)   : {analytics_results['overall_pass_count']}",
        f"  Overall Pass Percentage : {analytics_results['overall_pass_percentage']:.2f}%",
        f"  At-Risk Students Count  : {len(analytics_results['at_risk_students'])}",
        "-" * 78,
        "SUBJECT-WISE STATISTICS (Absences excluded from Mean/Median/Min/Max/SD; included in Pass %):",
        analytics_results["subject_stats"].to_string(index=False),
        "-" * 78,
        "OVERALL GRADE DISTRIBUTION (Across all subject enrollments):",
        "  " + ", ".join(
            f"{grade}: {count}"
            for grade, count in analytics_results["overall_grade_distribution"].items()
        ),
        "",
        "PER-SUBJECT GRADE DISTRIBUTION:",
        analytics_results["subject_grade_distribution"].to_string(index=False),
        "-" * 78,
        "TOP 10 PASSING STUDENTS (Ranked by SGPA, then Total Marks; ties included):",
    ])

    top_df = analytics_results["top_students"]
    if top_df.empty:
        lines.append("  No passing students to rank.")
    else:
        display_cols = ["Rank", "Roll_No", "Name", "SGPA", "Total_Marks", "Percentage", "CGPA"]
        lines.append(top_df[display_cols].to_string(index=False))

    lines.append("=" * 78)
    save_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(save_path)


def generate_all_reports(analytics_results, validation_summary=None, subjects=None, output_dir="output"):
    """Generate report cards, combined results CSV, topper list, and class summary."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    graded_df = analytics_results["graded_df"]
    card_paths = generate_individual_report_cards(
        graded_df, subjects=subjects, report_dir=out_dir / "report_cards"
    )
    combined_path = save_combined_results(
        graded_df, subjects=subjects, output_path=out_dir / "combined_results.csv"
    )
    toppers_path = save_toppers_list(
        analytics_results["top_students"], output_path=out_dir / "toppers_list.csv"
    )
    summary_path = save_class_summary(
        analytics_results,
        validation_summary=validation_summary,
        output_path=out_dir / "class_summary.txt",
    )

    return {
        "report_cards_count": len(card_paths),
        "report_cards_dir": str(out_dir / "report_cards"),
        "combined_results_path": combined_path,
        "toppers_list_path": toppers_path,
        "class_summary_path": summary_path,
    }

"""Generate individual student report cards, combined CSV, topper list, and class summary."""

from pathlib import Path
import pandas as pd

from grading_rules import SUBJECT_CREDITS


DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent / "output"


def format_mark_display(mark_value, is_absent: bool, has_asterisk: bool) -> str:
    """Format a subject mark for display, preserving AB and asterisk flags."""
    if is_absent or pd.isna(mark_value):
        return "AB"
    numeric = float(mark_value)
    text = f"{int(numeric)}" if numeric.is_integer() else f"{numeric:.2f}".rstrip("0").rstrip(".")
    return f"{text}*" if has_asterisk else text


def build_student_report_text(
    row: pd.Series,
    subject_credits: dict[str, int | float] | None = None,
) -> str:
    """Build the formatted text content for one student's report card."""
    credits_map = subject_credits if subject_credits is not None else SUBJECT_CREDITS
    has_absence = bool(row["Has_Absence"])
    has_any_asterisk = any(bool(row[f"{subj}_Asterisk"]) for subj in credits_map)

    lines = [
        "=" * 72,
        "                AUTOMATED STUDENT RESULT REPORT CARD",
        "=" * 72,
        f"Roll No          : {row['Roll_No']}",
        f"Name             : {row['Name']}",
        f"Email            : {row['Email'] or 'N/A'}",
        f"Mobile           : {row['Mobile'] or 'N/A'}",
        f"Attendance       : {float(row['Attendance']):g}%",
        f"Previous CGPA    : {float(row['Previous_CGPA']):.2f} "
        f"(Previous Credits: {float(row['Previous_Credits']):g})",
    ]

    if str(row.get("Warnings", "")).strip():
        lines.append(f"Data Warning(s)  : {row['Warnings']}")

    lines.extend(
        [
            "-" * 72,
            f"{'Subject':<24} {'Marks':>8} {'Grade':>7} {'GP':>5} {'Credits':>9} {'Status':>10}",
            "-" * 72,
        ]
    )

    for subject, credit in credits_map.items():
        is_absent = bool(row[f"{subject}_Absent"])
        has_asterisk = bool(row[f"{subject}_Asterisk"])
        mark_str = format_mark_display(row[subject], is_absent, has_asterisk)
        grade = row[f"{subject}_Grade"]
        gp = int(row[f"{subject}_GP"])
        status = "ABSENT" if is_absent else ("PASS" if bool(row[f"{subject}_Pass"]) else "FAIL")
        lines.append(
            f"{subject:<24} {mark_str:>8} {grade:>7} {gp:>5} {credit:>9g} {status:>10}"
        )

    lines.append("-" * 72)

    if has_any_asterisk:
        lines.append("* Note: Asterisk recorded from input marks file.")

    total_str = f"{float(row['Total_Marks']):g} / {float(row['Max_Marks']):g}"
    pct_str = f"{float(row['Percentage']):.2f}%"

    if has_absence:
        lines.append(f"Total Marks (counting AB as 0) : {total_str}")
        lines.append(f"Percentage  (counting AB as 0) : {pct_str}")
    else:
        lines.append(f"Total Marks                    : {total_str}")
        lines.append(f"Percentage                     : {pct_str}")

    lines.extend(
        [
            f"Current Semester Credits       : {float(row['Current_Credits']):g}",
            f"SGPA                           : {float(row['SGPA']):.2f}",
            f"CGPA                           : {float(row['CGPA']):.2f}",
            f"Overall Result                 : {row['Overall_Result']}",
            "-" * 72,
        ]
    )

    if bool(row["Is_At_Risk"]):
        lines.append("At-Risk Status   : FLAGGED")
        lines.append("At-Risk Reasons  :")
        for reason in str(row["At_Risk_Reasons"]).split("; "):
            if reason:
                lines.append(f"  - {reason}")
    else:
        lines.append("At-Risk Status   : NOT AT RISK")
        lines.append("At-Risk Reasons  : None")

    lines.append("=" * 72)
    return "\n".join(lines) + "\n"


def generate_report_cards(
    graded_df: pd.DataFrame,
    subject_credits: dict[str, int | float] | None = None,
    report_cards_dir: str | Path = DEFAULT_OUTPUT_DIR / "report_cards",
) -> tuple[Path, int]:
    """Write one .txt report card per accepted student and return (dir_path, count)."""
    out_dir = Path(report_cards_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    credits_map = subject_credits if subject_credits is not None else SUBJECT_CREDITS
    count = 0
    for _, row in graded_df.iterrows():
        card_text = build_student_report_text(row, credits_map)
        card_path = out_dir / f"{row['Roll_No']}.txt"
        card_path.write_text(card_text, encoding="utf-8")
        count += 1

    return out_dir, count


def save_combined_results(
    graded_df: pd.DataFrame,
    subject_credits: dict[str, int | float] | None = None,
    output_path: str | Path = DEFAULT_OUTPUT_DIR / "combined_results.csv",
) -> Path:
    """Save the complete graded dataset with clearly ordered columns to CSV."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    credits_map = subject_credits if subject_credits is not None else SUBJECT_CREDITS
    export_df = graded_df.copy()

    # Format subject display columns so AB shows clearly in combined results too.
    ordered_cols = ["Roll_No", "Name", "Email", "Mobile", "Attendance"]
    for subject in credits_map:
        export_df[subject] = [
            "AB" if bool(row[f"{subject}_Absent"]) else row[subject]
            for _, row in export_df.iterrows()
        ]
        ordered_cols.extend(
            [
                subject,
                f"{subject}_Asterisk",
                f"{subject}_Grade",
                f"{subject}_GP",
                f"{subject}_Pass",
            ]
        )

    ordered_cols.extend(
        [
            "Previous_CGPA",
            "Previous_Credits",
            "Current_Credits",
            "Has_Absence",
            "Total_Marks",
            "Max_Marks",
            "Percentage",
            "SGPA",
            "CGPA",
            "Overall_Result",
            "Is_At_Risk",
            "At_Risk_Reasons",
            "Warnings",
        ]
    )

    available_cols = [col for col in ordered_cols if col in export_df.columns]
    export_df[available_cols].to_csv(path, index=False)
    return path


def save_toppers_list(
    toppers_df: pd.DataFrame,
    output_path: str | Path = DEFAULT_OUTPUT_DIR / "toppers.csv",
) -> Path:
    """Save the top 10 (including ties) passed students to CSV."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    toppers_df.to_csv(path, index=False)
    return path


def save_class_summary(
    analytics_result: dict,
    validation_summary: dict | None = None,
    output_path: str | Path = DEFAULT_OUTPUT_DIR / "class_summary.txt",
) -> Path:
    """Write a readable class-wide performance summary report to a text file."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    overall = analytics_result["overall_stats"]
    subject_stats_df = analytics_result["subject_stats_df"]
    grade_dist = analytics_result["grade_distribution"]
    toppers_df = analytics_result["toppers_df"]

    lines = [
        "=" * 78,
        "          CLASS-WIDE PERFORMANCE SUMMARY (GROUP G11)",
        "=" * 78,
    ]

    if validation_summary:
        lines.extend(
            [
                "VALIDATION SUMMARY",
                f"  Total Input Rows   : {validation_summary['total_rows']}",
                f"  Accepted Rows      : {validation_summary['accepted_rows']}",
                f"  Rejected Rows      : {validation_summary['rejected_rows']}",
                f"  Warning Rows       : {validation_summary['warning_rows']}",
                "-" * 78,
            ]
        )

    lines.extend(
        [
            "OVERALL CLASS METRICS",
            f"  Accepted Students      : {overall['total_students']}",
            f"  Passed All Subjects    : {overall['passed_students']}",
            f"  Failed / Absent        : {overall['failed_students']}",
            f"  Overall Pass %         : {overall['overall_pass_percentage']:.2f}%",
            f"  Students with Absence  : {overall['students_with_absence']}",
            f"  At-Risk Students       : {overall['at_risk_students']}",
            f"  Mean SGPA              : {overall['mean_sgpa']:.2f}",
            f"  Mean CGPA              : {overall['mean_cgpa']:.2f}",
            f"  Highest SGPA           : {overall['highest_sgpa']:.2f}",
            f"  Lowest SGPA            : {overall['lowest_sgpa']:.2f}",
            "-" * 78,
            "SUBJECT-WISE STATISTICS (AB excluded from averages; included in Pass %)",
            subject_stats_df.to_string(index=False) if not subject_stats_df.empty else "  No data",
            "-" * 78,
            "OVERALL GRADE DISTRIBUTION (Across All Subjects)",
            "  " + " | ".join(f"{grade}: {count}" for grade, count in grade_dist.items()),
            "-" * 78,
            "TOP 10 STUDENTS (Passed All Subjects; Tied Ranks Included)",
            toppers_df.to_string(index=False) if not toppers_df.empty else "  No passing students",
            "-" * 78,
            "Note: Failed credits stay in the SGPA/CGPA denominator; backlog re-attempts are not handled.",
            "=" * 78,
        ]
    )

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def generate_all_reports(
    graded_df: pd.DataFrame,
    analytics_result: dict,
    subject_credits: dict[str, int | float] | None = None,
    output_dir: str | Path = DEFAULT_OUTPUT_DIR,
    validation_summary: dict | None = None,
) -> dict:
    """Generate individual report cards, combined CSV, topper CSV, and class summary."""
    out_dir = Path(output_dir)
    cards_dir, card_count = generate_report_cards(
        graded_df,
        subject_credits=subject_credits,
        report_cards_dir=out_dir / "report_cards",
    )
    combined_path = save_combined_results(
        graded_df,
        subject_credits=subject_credits,
        output_path=out_dir / "combined_results.csv",
    )
    toppers_path = save_toppers_list(
        analytics_result["toppers_df"],
        output_path=out_dir / "toppers.csv",
    )
    summary_path = save_class_summary(
        analytics_result,
        validation_summary=validation_summary,
        output_path=out_dir / "class_summary.txt",
    )

    return {
        "report_cards_dir": cards_dir,
        "report_card_count": card_count,
        "combined_results_path": combined_path,
        "toppers_path": toppers_path,
        "class_summary_path": summary_path,
    }

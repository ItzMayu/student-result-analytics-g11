"""Menu-driven CLI for the Automated Student Result Management & Performance Analytics System."""

from pathlib import Path
import sys

from analytics import compute_class_analytics
from data_loader import load_student_file
from generate_sample_data import main as generate_sample_datasets
from grading_rules import SUBJECTS, grade_students
from report_generator import build_student_report_text, generate_all_reports
from validator import validate_dataset
from visualizer import generate_all_charts


DEFAULT_DATA_FILE = Path("data/sample_students.csv")
OUTPUT_DIR = Path("output")


def run_pipeline(file_path, output_dir=OUTPUT_DIR):
    """Run load, validation, grading, analytics, charts, and reports end-to-end."""
    raw_df = load_student_file(file_path, subjects=SUBJECTS)
    clean_df, log_entries, validation_summary = validate_dataset(
        raw_df,
        subjects=SUBJECTS,
        log_path=Path(output_dir) / "validation_errors.csv",
    )

    if clean_df.empty:
        raise ValueError(
            "No valid student records remained after validation. "
            f"Check {validation_summary['log_path']} for details."
        )

    graded_df = grade_students(clean_df, subjects=SUBJECTS)
    analytics_results = compute_class_analytics(
        graded_df,
        subjects=SUBJECTS,
        at_risk_path=Path(output_dir) / "at_risk_students.csv",
    )
    charts_info = generate_all_charts(analytics_results, output_dir=output_dir)
    reports_info = generate_all_reports(
        analytics_results,
        validation_summary=validation_summary,
        subjects=SUBJECTS,
        output_dir=output_dir,
    )

    return {
        "file_path": str(file_path),
        "validation_summary": validation_summary,
        "log_entries": log_entries,
        "analytics": analytics_results,
        "charts": charts_info,
        "reports": reports_info,
    }


def load_and_process_only(file_path, output_dir=OUTPUT_DIR):
    """Load, validate, grade, and compute analytics without generating charts/reports yet."""
    raw_df = load_student_file(file_path, subjects=SUBJECTS)
    clean_df, log_entries, validation_summary = validate_dataset(
        raw_df,
        subjects=SUBJECTS,
        log_path=Path(output_dir) / "validation_errors.csv",
    )

    if clean_df.empty:
        raise ValueError(
            "No valid student records remained after validation. "
            f"Check {validation_summary['log_path']} for details."
        )

    graded_df = grade_students(clean_df, subjects=SUBJECTS)
    analytics_results = compute_class_analytics(
        graded_df,
        subjects=SUBJECTS,
        at_risk_path=Path(output_dir) / "at_risk_students.csv",
    )

    return {
        "file_path": str(file_path),
        "validation_summary": validation_summary,
        "log_entries": log_entries,
        "analytics": analytics_results,
        "charts": None,
        "reports": None,
    }


def print_validation_summary(summary):
    """Display row counts from validation."""
    print("\n--- Validation Summary ---")
    print(f"Total rows read   : {summary['total_rows']}")
    print(f"Accepted rows     : {summary['accepted_rows']}")
    print(f"Rejected rows     : {summary['rejected_rows']}")
    print(f"Rows with warnings: {summary['warning_rows']}")
    print(f"Validation log    : {summary['log_path']}")


def display_class_analytics(analytics_results):
    """Print subject statistics, grade distribution, and top 10 students."""
    print("\n=== SUBJECT-WISE STATISTICS ===")
    print(analytics_results["subject_stats"].to_string(index=False))

    print(
        f"\nOverall Pass: {analytics_results['overall_pass_count']} / "
        f"{analytics_results['total_students']} "
        f"({analytics_results['overall_pass_percentage']:.2f}%)"
    )

    print("\n=== OVERALL GRADE DISTRIBUTION ===")
    dist_text = " | ".join(
        f"{grade}: {count}"
        for grade, count in analytics_results["overall_grade_distribution"].items()
    )
    print(dist_text)

    print("\n=== TOP 10 PASSING STUDENTS (Ties Included) ===")
    top_df = analytics_results["top_students"]
    if top_df.empty:
        print("No passing students found.")
    else:
        cols = ["Rank", "Roll_No", "Name", "SGPA", "Total_Marks", "Percentage", "CGPA"]
        print(top_df[cols].to_string(index=False))


def display_at_risk_students(analytics_results):
    """Print all flagged at-risk students and their reasons."""
    at_risk_df = analytics_results["at_risk_students"]
    print(f"\n=== AT-RISK STUDENTS ({len(at_risk_df)} flagged) ===")
    if at_risk_df.empty:
        print("No students were flagged as at-risk.")
        return

    for _, row in at_risk_df.iterrows():
        print(
            f"- {row['Roll_No']} | {row['Name']} | Att: {row['Attendance']:g}% | "
            f"SGPA: {row['SGPA']:.2f} | CGPA: {row['CGPA']:.2f} | Result: {row['Result']}"
        )
        print(f"  Reasons: {row['At_Risk_Reasons']}")


def view_single_student_card(analytics_results):
    """Prompt for a Roll_No and display that student's text report card."""
    roll_no = input("Enter Roll No (e.g. PG24CS001): ").strip()
    graded_df = analytics_results["graded_df"]
    match = graded_df[graded_df["Roll_No"] == roll_no]

    if match.empty:
        print(f"No accepted student found with Roll No '{roll_no}'.")
        return

    card_text = build_student_report_text(match.iloc[0].to_dict(), SUBJECTS)
    print("\n" + card_text)


def prompt_file_path():
    """Ask user for input CSV/XLSX path with a sensible default."""
    raw = input(
        f"Enter path to CSV/XLSX file [Press Enter for {DEFAULT_DATA_FILE}]: "
    ).strip()
    return Path(raw) if raw else DEFAULT_DATA_FILE


def print_menu():
    """Display the CLI main menu."""
    print("\n" + "=" * 64)
    print("  AUTOMATED STUDENT RESULT & ANALYTICS SYSTEM (GROUP G11)")
    print("=" * 64)
    print("1. Generate sample dataset (CSV & Excel)")
    print("2. Load, validate, grade & analyze a student file")
    print("3. View class statistics, grade distribution & toppers")
    print("4. View at-risk students and reasons")
    print("5. View an individual student report card (by Roll No)")
    print("6. Generate Matplotlib charts & save all report files")
    print("7. Run complete pipeline automatically (default/custom file)")
    print("0. Exit")
    print("-" * 64)


def main():
    """Run interactive menu loop (or auto-run when passed --auto)."""
    if "--auto" in sys.argv:
        try:
            result = run_pipeline(DEFAULT_DATA_FILE, output_dir=OUTPUT_DIR)
            print_validation_summary(result["validation_summary"])
            display_class_analytics(result["analytics"])
            print(f"\nAt-risk students flagged: {len(result['analytics']['at_risk_students'])}")
            print(f"Histogram saved : {result['charts']['histogram']['path']}")
            print(f"Bar chart saved : {result['charts']['subject_averages_path']}")
            print(f"Report cards    : {result['reports']['report_cards_count']} files in {result['reports']['report_cards_dir']}")
            print(f"Combined CSV    : {result['reports']['combined_results_path']}")
            print(f"Toppers CSV     : {result['reports']['toppers_list_path']}")
            print(f"Class summary   : {result['reports']['class_summary_path']}")
        except Exception as exc:
            print(f"Error running pipeline: {exc}")
            sys.exit(1)
        return

    state = None

    while True:
        print_menu()
        try:
            choice = input("Choose an option (0-7): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting program. Goodbye!")
            break

        if choice == "1":
            try:
                generate_sample_datasets()
            except Exception as exc:
                print(f"Error generating sample data: {exc}")

        elif choice == "2":
            file_path = prompt_file_path()
            try:
                state = load_and_process_only(file_path, output_dir=OUTPUT_DIR)
                print(f"\nSuccessfully processed: {state['file_path']}")
                print_validation_summary(state["validation_summary"])
            except (FileNotFoundError, ValueError) as exc:
                print(f"Error: {exc}")
            except Exception as exc:
                print(f"Unexpected error: {exc}")

        elif choice == "3":
            if state is None:
                print("Please load and process a dataset first (Option 2 or 7).")
            else:
                display_class_analytics(state["analytics"])

        elif choice == "4":
            if state is None:
                print("Please load and process a dataset first (Option 2 or 7).")
            else:
                display_at_risk_students(state["analytics"])

        elif choice == "5":
            if state is None:
                print("Please load and process a dataset first (Option 2 or 7).")
            else:
                view_single_student_card(state["analytics"])

        elif choice == "6":
            if state is None:
                print("Please load and process a dataset first (Option 2 or 7).")
            else:
                try:
                    charts = generate_all_charts(state["analytics"], output_dir=OUTPUT_DIR)
                    reports = generate_all_reports(
                        state["analytics"],
                        validation_summary=state["validation_summary"],
                        subjects=SUBJECTS,
                        output_dir=OUTPUT_DIR,
                    )
                    state["charts"] = charts
                    state["reports"] = reports
                    print("\nCharts and reports generated successfully:")
                    print(f"  Histogram      : {charts['histogram']['path']}")
                    print(f"  Subject Avg    : {charts['subject_averages_path']}")
                    print(f"  Report Cards   : {reports['report_cards_count']} files in {reports['report_cards_dir']}")
                    print(f"  Combined CSV   : {reports['combined_results_path']}")
                    print(f"  Toppers CSV    : {reports['toppers_list_path']}")
                    print(f"  Class Summary  : {reports['class_summary_path']}")
                except Exception as exc:
                    print(f"Error generating outputs: {exc}")

        elif choice == "7":
            file_path = prompt_file_path()
            try:
                state = run_pipeline(file_path, output_dir=OUTPUT_DIR)
                print(f"\nComplete pipeline finished for: {state['file_path']}")
                print_validation_summary(state["validation_summary"])
                print(f"Overall Pass %   : {state['analytics']['overall_pass_percentage']:.2f}%")
                print(f"At-risk flagged  : {len(state['analytics']['at_risk_students'])}")
                print(f"Charts saved     : {state['charts']['histogram']['path']}, {state['charts']['subject_averages_path']}")
                print(f"Report cards     : {state['reports']['report_cards_count']} files")
                print(f"Class summary    : {state['reports']['class_summary_path']}")
            except (FileNotFoundError, ValueError) as exc:
                print(f"Error: {exc}")
            except Exception as exc:
                print(f"Unexpected error: {exc}")

        elif choice == "0":
            print("Exiting program. Goodbye!")
            break

        else:
            print("Invalid choice. Please enter a number between 0 and 7.")


if __name__ == "__main__":
    main()

"""Menu-driven CLI for the Automated Student Result Management & Performance Analytics System."""

from pathlib import Path

from analytics import analyze_class_performance
from data_loader import load_student_file
from generate_sample_data import main as generate_sample_dataset
from grading_rules import SUBJECT_CREDITS, apply_grading
from report_generator import generate_all_reports
from validator import validate_student_data
from visualizer import generate_all_charts


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DATASET_PATH = BASE_DIR / "data" / "sample_students.csv"
OUTPUT_DIR = BASE_DIR / "output"


def print_menu() -> None:
    """Display the main interactive CLI menu."""
    print("\n" + "=" * 64)
    print("  AUTOMATED STUDENT RESULT MANAGEMENT & ANALYTICS (GROUP G11)")
    print("=" * 64)
    print("1. Generate Synthetic Sample Dataset (data/sample_students.*)")
    print("2. Load & Validate Student Marks File (CSV / XLSX)")
    print("3. Compute Grades, SGPA/CGPA, Analytics & Export At-Risk CSV")
    print("4. Generate Matplotlib Charts (Histogram & Subject Averages)")
    print("5. Generate Report Cards, Combined CSV, Toppers & Summary")
    print("6. Run Complete Pipeline (Steps 2 -> 5)")
    print("7. View Top 10 / At-Risk Students / Student Report Card")
    print("0. Exit")
    print("=" * 64)


def run_load_and_validate(state: dict, file_path: Path | None = None) -> bool:
    """Load a CSV/Excel file and validate all student rows."""
    if file_path is None:
        prompt = f"Enter CSV/XLSX path [default: {DEFAULT_DATASET_PATH}]: "
        user_input = input(prompt).strip()
        target_path = Path(user_input) if user_input else DEFAULT_DATASET_PATH
    else:
        target_path = file_path

    subject_names = list(SUBJECT_CREDITS.keys())
    try:
        raw_df = load_student_file(target_path, subject_names=subject_names)
        validation_res = validate_student_data(
            raw_df,
            subject_names=subject_names,
            error_log_path=OUTPUT_DIR / "validation_errors.csv",
        )
    except (FileNotFoundError, ValueError) as exc:
        print(f"\n[ERROR] {exc}")
        return False

    state["raw_df"] = raw_df
    state["valid_df"] = validation_res["valid_df"]
    state["validation_summary"] = validation_res["summary"]
    state["graded_df"] = None
    state["analytics_result"] = None

    summary = validation_res["summary"]
    print("\n--- Validation Complete ---")
    print(f"Total rows read  : {summary['total_rows']}")
    print(f"Accepted rows    : {summary['accepted_rows']}")
    print(f"Rejected rows    : {summary['rejected_rows']}")
    print(f"Warning rows     : {summary['warning_rows']}")
    print(f"Absent ('AB')    : {summary['absent_marks']}")
    print(f"Asterisk ('*')   : {summary['asterisk_marks']}")
    print(f"Error log saved  : {validation_res['error_log_path']}")
    return True


def run_grading_and_analytics(state: dict) -> bool:
    """Apply grading rules, compute class analytics, and export at-risk students."""
    valid_df = state.get("valid_df")
    if valid_df is None or valid_df.empty:
        print("\n[INFO] Please load and validate a dataset first (Option 2).")
        return False

    subject_names = list(SUBJECT_CREDITS.keys())
    graded_df = apply_grading(valid_df, subject_credits=SUBJECT_CREDITS)
    analytics_res = analyze_class_performance(
        graded_df,
        subject_names=subject_names,
        at_risk_path=OUTPUT_DIR / "at_risk_students.csv",
    )

    state["graded_df"] = graded_df
    state["analytics_result"] = analytics_res

    overall = analytics_res["overall_stats"]
    print("\n--- Grading & Class Analytics Complete ---")
    print(f"Students Processed : {overall['total_students']}")
    print(f"Passed All Subjects: {overall['passed_students']}")
    print(f"Failed / Absent    : {overall['failed_students']}")
    print(f"Overall Pass %     : {overall['overall_pass_percentage']:.2f}%")
    print(f"Mean SGPA / CGPA   : {overall['mean_sgpa']:.2f} / {overall['mean_cgpa']:.2f}")
    print(f"At-Risk Flagged    : {overall['at_risk_students']}")
    print(f"At-Risk CSV saved  : {analytics_res['at_risk_path']}")
    return True


def run_charts(state: dict) -> bool:
    """Generate and save Matplotlib PNG charts."""
    graded_df = state.get("graded_df")
    analytics_res = state.get("analytics_result")
    if graded_df is None or analytics_res is None:
        print("\n[INFO] Please compute grades and analytics first (Option 3).")
        return False

    charts = generate_all_charts(
        graded_df,
        analytics_res["subject_stats_df"],
        output_dir=OUTPUT_DIR,
    )
    print("\n--- Charts Saved ---")
    print(f"Percentage Histogram : {charts['percentage_histogram']}")
    print(f"Subject Averages     : {charts['subject_averages']}")
    return True


def run_reports(state: dict) -> bool:
    """Generate individual student report cards and class summary files."""
    graded_df = state.get("graded_df")
    analytics_res = state.get("analytics_result")
    if graded_df is None or analytics_res is None:
        print("\n[INFO] Please compute grades and analytics first (Option 3).")
        return False

    reports = generate_all_reports(
        graded_df,
        analytics_res,
        subject_credits=SUBJECT_CREDITS,
        output_dir=OUTPUT_DIR,
        validation_summary=state.get("validation_summary"),
    )
    print("\n--- Reports Saved ---")
    print(f"Report Cards ({reports['report_card_count']}) : {reports['report_cards_dir']}")
    print(f"Combined Results   : {reports['combined_results_path']}")
    print(f"Toppers List       : {reports['toppers_path']}")
    print(f"Class Summary      : {reports['class_summary_path']}")
    return True


def view_results_submenu(state: dict) -> None:
    """Display top 10 students, at-risk students, or a specific student's report card."""
    graded_df = state.get("graded_df")
    analytics_res = state.get("analytics_result")
    if graded_df is None or analytics_res is None:
        print("\n[INFO] Please run grading and analytics first (Option 3 or 6).")
        return

    print("\n1. View Top 10 Students")
    print("2. View At-Risk Students")
    print("3. View Individual Report Card by Roll No")
    sub_choice = input("Choose view option: ").strip()

    if sub_choice == "1":
        toppers_df = analytics_res["toppers_df"]
        print("\n--- Top 10 Students (Passed All Subjects) ---")
        print(toppers_df.to_string(index=False) if not toppers_df.empty else "No passing students.")
    elif sub_choice == "2":
        at_risk_df = analytics_res["at_risk_df"]
        print("\n--- At-Risk Students ---")
        if at_risk_df.empty:
            print("No at-risk students flagged.")
        else:
            print(at_risk_df[["Roll_No", "Name", "SGPA", "CGPA", "Attendance", "At_Risk_Reasons"]].to_string(index=False))
    elif sub_choice == "3":
        roll_no = input("Enter Roll No (e.g. PG24CS001): ").strip().upper()
        card_path = OUTPUT_DIR / "report_cards" / f"{roll_no}.txt"
        if card_path.exists():
            print("\n" + card_path.read_text(encoding="utf-8"))
        else:
            print(f"[INFO] Report card not found at {card_path}. Run Option 5 or 6 first.")
    else:
        print("[ERROR] Invalid sub-menu option.")


def main() -> None:
    """Run the interactive menu loop."""
    state = {
        "raw_df": None,
        "valid_df": None,
        "validation_summary": None,
        "graded_df": None,
        "analytics_result": None,
    }

    while True:
        print_menu()
        choice = input("Enter your choice (0-7): ").strip()

        if choice == "1":
            generate_sample_dataset()
        elif choice == "2":
            run_load_and_validate(state)
        elif choice == "3":
            run_grading_and_analytics(state)
        elif choice == "4":
            run_charts(state)
        elif choice == "5":
            run_reports(state)
        elif choice == "6":
            if run_load_and_validate(state) and run_grading_and_analytics(state):
                run_charts(state)
                run_reports(state)
        elif choice == "7":
            view_results_submenu(state)
        elif choice == "0":
            print("Exiting Student Result Management System. Goodbye!")
            break
        else:
            print("[ERROR] Invalid choice. Please enter a number from 0 to 7.")


if __name__ == "__main__":
    main()

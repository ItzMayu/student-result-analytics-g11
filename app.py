"""Streamlit web interface for the Student Result Management & Performance Analytics System."""

import io
from pathlib import Path
import tempfile
import pandas as pd
import streamlit as st

from analytics import analyze_class_performance
from data_loader import load_student_file
from grading_rules import SUBJECT_CREDITS, apply_grading
from report_generator import build_student_report_text, generate_all_reports
from validator import validate_student_data
from visualizer import generate_all_charts


BASE_DIR = Path(__file__).resolve().parent
SAMPLE_CSV_PATH = BASE_DIR / "data" / "sample_students.csv"
SAMPLE_XLSX_PATH = BASE_DIR / "data" / "sample_students.xlsx"

st.set_page_config(
    page_title="Student Result & Analytics System (G11)",
    page_icon="🎓",
    layout="wide",
)


def process_dataset(input_path: Path) -> dict:
    """Run load, validation, grading, analytics, charts, and reports in a temp folder."""
    subject_names = list(SUBJECT_CREDITS.keys())
    raw_df = load_student_file(input_path, subject_names=subject_names)

    with tempfile.TemporaryDirectory() as tmp_dir:
        out_dir = Path(tmp_dir)
        val_res = validate_student_data(
            raw_df,
            subject_names=subject_names,
            error_log_path=out_dir / "validation_errors.csv",
        )
        valid_df = val_res["valid_df"]
        if valid_df.empty:
            raise ValueError("All rows were rejected during validation. Check validation errors.")

        graded_df = apply_grading(valid_df, subject_credits=SUBJECT_CREDITS)
        analytics_res = analyze_class_performance(
            graded_df,
            subject_names=subject_names,
            at_risk_path=out_dir / "at_risk_students.csv",
        )
        charts = generate_all_charts(
            graded_df,
            analytics_res["subject_stats_df"],
            output_dir=out_dir,
        )
        reports = generate_all_reports(
            graded_df,
            analytics_res,
            subject_credits=SUBJECT_CREDITS,
            output_dir=out_dir,
            validation_summary=val_res["summary"],
        )

        # Read generated files into memory before TemporaryDirectory cleans up.
        return {
            "validation_summary": val_res["summary"],
            "error_records": pd.DataFrame(
                val_res["error_records"],
                columns=["Row_Number", "Roll_No", "Name", "Status", "Reason"],
            ),
            "validation_errors_bytes": val_res["error_log_path"].read_bytes(),
            "graded_df": graded_df,
            "analytics": analytics_res,
            "hist_bytes": charts["percentage_histogram"].read_bytes(),
            "avg_chart_bytes": charts["subject_averages"].read_bytes(),
            "combined_csv_bytes": reports["combined_results_path"].read_bytes(),
            "toppers_csv_bytes": reports["toppers_path"].read_bytes(),
            "at_risk_csv_bytes": analytics_res["at_risk_path"].read_bytes(),
            "class_summary_text": reports["class_summary_path"].read_text(encoding="utf-8"),
        }


def main() -> None:
    """Render the Streamlit dashboard."""
    st.title("Automated Student Result Management & Performance Analytics (Group G11)")
    st.caption(
        "Upload a student marks file (.csv or .xlsx) or test with the built-in synthetic dataset."
    )

    with st.sidebar:
        st.header("Dataset Input")
        source_mode = st.radio(
            "Choose data source",
            ["Built-in Sample CSV", "Built-in Sample Excel", "Upload CSV / XLSX"],
        )

        uploaded_file = None
        if source_mode == "Upload CSV / XLSX":
            uploaded_file = st.file_uploader(
                "Upload student marks file",
                type=["csv", "xlsx"],
            )

        st.divider()
        st.subheader("Subject Credits")
        for subj, credit in SUBJECT_CREDITS.items():
            st.write(f"- **{subj.replace('_', ' ')}**: {credit} credits")

    try:
        if source_mode == "Built-in Sample CSV":
            result = process_dataset(SAMPLE_CSV_PATH)
        elif source_mode == "Built-in Sample Excel":
            result = process_dataset(SAMPLE_XLSX_PATH)
        else:
            if uploaded_file is None:
                st.info("Upload a `.csv` or `.xlsx` file from the sidebar to begin.")
                return
            with tempfile.TemporaryDirectory() as upload_dir:
                temp_file = Path(upload_dir) / uploaded_file.name
                temp_file.write_bytes(uploaded_file.getbuffer())
                result = process_dataset(temp_file)
    except (FileNotFoundError, ValueError) as exc:
        st.error(f"Could not process dataset: {exc}")
        return

    val_sum = result["validation_summary"]
    overall = result["analytics"]["overall_stats"]

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Accepted Students", val_sum["accepted_rows"], f"-{val_sum['rejected_rows']} rejected")
    col2.metric("Overall Pass %", f"{overall['overall_pass_percentage']:.2f}%")
    col3.metric("Mean SGPA", f"{overall['mean_sgpa']:.2f}")
    col4.metric("Mean CGPA", f"{overall['mean_cgpa']:.2f}")
    col5.metric("At-Risk Students", overall["at_risk_students"])

    tab1, tab2, tab3, tab4 = st.tabs(
        ["Charts & Class Stats", "Toppers & Results", "At-Risk & Validation Log", "Report Cards"]
    )

    with tab1:
        c1, c2 = st.columns(2)
        with c1:
            st.image(result["hist_bytes"], use_container_width=True)
        with c2:
            st.image(result["avg_chart_bytes"], use_container_width=True)

        st.subheader("Subject-wise Statistics (AB excluded from averages; included in Pass %)")
        st.dataframe(result["analytics"]["subject_stats_df"], use_container_width=True, hide_index=True)

        st.subheader("Overall Grade Distribution")
        grade_df = pd.DataFrame(
            [result["analytics"]["grade_distribution"]]
        )
        st.dataframe(grade_df, use_container_width=True, hide_index=True)

    with tab2:
        st.subheader("Top 10 Students (Passed All Subjects, Ties Included)")
        st.dataframe(result["analytics"]["toppers_df"], use_container_width=True, hide_index=True)
        st.download_button(
            "Download Toppers CSV",
            data=result["toppers_csv_bytes"],
            file_name="toppers.csv",
            mime="text/csv",
        )

        st.subheader("All Accepted Student Results")
        combined_preview = pd.read_csv(io.BytesIO(result["combined_csv_bytes"]), dtype={"Mobile": str})
        st.dataframe(combined_preview, use_container_width=True, hide_index=True)
        st.download_button(
            "Download Combined Results CSV",
            data=result["combined_csv_bytes"],
            file_name="combined_results.csv",
            mime="text/csv",
        )

    with tab3:
        st.subheader("Flagged At-Risk Students")
        st.dataframe(result["analytics"]["at_risk_df"], use_container_width=True, hide_index=True)
        st.download_button(
            "Download At-Risk Students CSV",
            data=result["at_risk_csv_bytes"],
            file_name="at_risk_students.csv",
            mime="text/csv",
        )

        st.subheader("Validation Errors & Warnings")
        st.dataframe(result["error_records"], use_container_width=True, hide_index=True)
        st.download_button(
            "Download Validation Errors CSV",
            data=result["validation_errors_bytes"],
            file_name="validation_errors.csv",
            mime="text/csv",
        )

    with tab4:
        st.subheader("Individual Student Report Card")
        graded_df = result["graded_df"]
        options = [
            f"{row['Roll_No']} - {row['Name']}"
            for _, row in graded_df.iterrows()
        ]
        selected = st.selectbox("Select Student", options)
        selected_roll = selected.split(" - ")[0]
        student_row = graded_df.loc[graded_df["Roll_No"] == selected_roll].iloc[0]
        card_text = build_student_report_text(student_row, SUBJECT_CREDITS)

        st.code(card_text, language="text")
        st.download_button(
            f"Download {selected_roll} Report Card (.txt)",
            data=card_text.encode("utf-8"),
            file_name=f"{selected_roll}.txt",
            mime="text/plain",
        )

        st.subheader("Class Summary Report")
        st.code(result["class_summary_text"], language="text")
        st.download_button(
            "Download Class Summary (.txt)",
            data=result["class_summary_text"].encode("utf-8"),
            file_name="class_summary.txt",
            mime="text/plain",
        )


if __name__ == "__main__":
    main()

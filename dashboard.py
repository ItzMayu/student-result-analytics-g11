"""Interactive Python dashboard for the Student Result & Analytics System.

Run with:
    streamlit run dashboard.py
"""

from pathlib import Path
import tempfile
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from analytics import GRADE_ORDER, compute_class_analytics
from data_loader import load_student_file
from grading_rules import SUBJECTS, grade_students
from report_generator import build_student_report_text, generate_all_reports
from validator import validate_dataset
from visualizer import generate_all_charts


DEFAULT_CSV = Path("data/sample_students.csv")
DEFAULT_XLSX = Path("data/sample_students.xlsx")
OUTPUT_DIR = Path("output")


def process_student_file(file_path):
    """Run load, validation, grading, and analytics for the dashboard."""
    raw_df = load_student_file(file_path, subjects=SUBJECTS)
    clean_df, log_entries, validation_summary = validate_dataset(
        raw_df,
        subjects=SUBJECTS,
        log_path=OUTPUT_DIR / "validation_errors.csv",
    )
    if clean_df.empty:
        raise ValueError("No valid student records remained after validation.")

    graded_df = grade_students(clean_df, subjects=SUBJECTS)
    analytics_results = compute_class_analytics(
        graded_df,
        subjects=SUBJECTS,
        at_risk_path=OUTPUT_DIR / "at_risk_students.csv",
    )
    return {
        "validation_summary": validation_summary,
        "log_entries": log_entries,
        "analytics": analytics_results,
    }


def make_histogram_figure(graded_df):
    """Create the Matplotlib percentage histogram figure (excluding absences)."""
    attended_df = graded_df[graded_df["Has_Absence"] == False]
    excluded_count = int((graded_df["Has_Absence"] == True).sum())
    included_count = len(attended_df)

    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    bins = list(range(0, 105, 10))
    counts, _, patches = ax.hist(
        attended_df["Percentage"].tolist(),
        bins=bins,
        color="#3b82f6",
        edgecolor="#1e3a8a",
        alpha=0.85,
    )
    for count, patch in zip(counts, patches):
        if count > 0:
            ax.text(
                patch.get_x() + patch.get_width() / 2.0,
                count + 0.4,
                f"{int(count)}",
                ha="center",
                va="bottom",
                fontsize=9,
                fontweight="bold",
            )

    ax.set_title(
        f"Percentage Score Distribution\n"
        f"(Included: {included_count} | Excluded due to absence: {excluded_count})",
        fontsize=11,
        fontweight="bold",
    )
    ax.set_xlabel("Percentage (%)")
    ax.set_ylabel("Number of Students")
    ax.set_xticks(bins)
    ax.set_ylim(0, max(counts, default=1) + 4)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.tight_layout()
    return fig


def make_subject_averages_figure(subject_stats_df):
    """Create the Matplotlib subject-wise average bar chart figure."""
    labels = [subj.replace("_", "\n") for subj in subject_stats_df["Subject"]]
    averages = subject_stats_df["Average"].tolist()

    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    colors = ["#2563eb", "#0ea5e9", "#14b8a6", "#f59e0b", "#8b5cf6"]
    bars = ax.bar(labels, averages, color=colors[: len(labels)], edgecolor="#1f2937", width=0.55)
    for bar, avg in zip(bars, averages):
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            bar.get_height() + 1.2,
            f"{avg:.2f}",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
        )

    ax.set_title("Subject-wise Average Marks (Excluding Absences)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Subjects")
    ax.set_ylabel("Average Marks (Out of 100)")
    ax.set_ylim(0, 108)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.tight_layout()
    return fig


def make_grade_distribution_figure(overall_grade_dist):
    """Create a Matplotlib bar chart for overall grade counts (O to F)."""
    grades = GRADE_ORDER
    counts = [overall_grade_dist.get(g, 0) for g in grades]

    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    bars = ax.bar(grades, counts, color="#10b981", edgecolor="#065f46", width=0.55)
    for bar, count in zip(bars, counts):
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            bar.get_height() + 1.5,
            str(count),
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
        )

    ax.set_title("Overall Grade Distribution (All Subject Enrollments)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Grade")
    ax.set_ylabel("Count")
    ax.set_ylim(0, max(counts, default=1) + 18)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.tight_layout()
    return fig


def load_uploaded_to_temp(uploaded_file):
    """Save an uploaded Streamlit file to a temporary path for data_loader."""
    suffix = Path(uploaded_file.name).suffix.lower()
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded_file.getvalue())
        return Path(tmp.name)


def main():
    """Render the Streamlit dashboard UI."""
    st.set_page_config(
        page_title="Student Result & Performance Analytics Dashboard",
        page_icon="🎓",
        layout="wide",
    )

    st.title("Automated Student Result Management & Performance Analytics")
    st.caption("Group G11 | Python, Pandas, NumPy, Matplotlib, Regex Validation & Custom Grading")

    # Sidebar controls for choosing or uploading data.
    st.sidebar.header("Dataset Source")
    source_mode = st.sidebar.radio(
        "Choose input source",
        ["Sample CSV (data/sample_students.csv)", "Sample Excel (data/sample_students.xlsx)", "Upload CSV/XLSX"],
    )

    data_path = None
    temp_path = None

    if source_mode == "Sample CSV (data/sample_students.csv)":
        data_path = DEFAULT_CSV
    elif source_mode == "Sample Excel (data/sample_students.xlsx)":
        data_path = DEFAULT_XLSX
    else:
        uploaded = st.sidebar.file_uploader("Upload student marks file", type=["csv", "xlsx"])
        if uploaded is not None:
            temp_path = load_uploaded_to_temp(uploaded)
            data_path = temp_path

    if data_path is None:
        st.info("Upload a `.csv` or `.xlsx` file from the sidebar to view analytics.")
        return

    try:
        results = process_student_file(data_path)
    except Exception as exc:
        st.error(f"Could not process file: {exc}")
        return
    finally:
        if temp_path is not None and temp_path.exists():
            temp_path.unlink(missing_ok=True)

    val_summary = results["validation_summary"]
    analytics = results["analytics"]
    graded_df = analytics["graded_df"]

    if st.sidebar.button("Save All Charts & Reports to output/"):
        charts_info = generate_all_charts(analytics, output_dir=OUTPUT_DIR)
        reports_info = generate_all_reports(
            analytics,
            validation_summary=val_summary,
            subjects=SUBJECTS,
            output_dir=OUTPUT_DIR,
        )
        st.sidebar.success(
            f"Saved {reports_info['report_cards_count']} report cards, "
            f"CSVs, summary, and 2 PNG charts to output/."
        )

    # Top KPI metrics row.
    col1, col2, col3, col4, col5, col6 = st.columns(6)
    col1.metric("Total Rows", val_summary["total_rows"])
    col2.metric("Accepted", val_summary["accepted_rows"])
    col3.metric("Rejected", val_summary["rejected_rows"])
    col4.metric("Warnings", val_summary["warning_rows"])
    col5.metric("Overall Pass %", f"{analytics['overall_pass_percentage']:.2f}%")
    col6.metric("At-Risk Students", len(analytics["at_risk_students"]))

    tab_overview, tab_toppers, tab_at_risk, tab_cards, tab_logs = st.tabs([
        "Class Overview & Charts",
        "Top 10 Students",
        "At-Risk Students",
        "Student Report Cards",
        "Validation Log",
    ])

    with tab_overview:
        st.subheader("Subject-wise Statistics")
        st.dataframe(analytics["subject_stats"], width="stretch", hide_index=True)

        c1, c2 = st.columns(2)
        with c1:
            hist_fig = make_histogram_figure(graded_df)
            st.pyplot(hist_fig)
            plt.close(hist_fig)
        with c2:
            bar_fig = make_subject_averages_figure(analytics["subject_stats"])
            st.pyplot(bar_fig)
            plt.close(bar_fig)

        st.subheader("Grade Distribution")
        g1, g2 = st.columns([1.2, 1])
        with g1:
            grade_fig = make_grade_distribution_figure(analytics["overall_grade_distribution"])
            st.pyplot(grade_fig)
            plt.close(grade_fig)
        with g2:
            st.dataframe(analytics["subject_grade_distribution"], width="stretch", hide_index=True)

    with tab_toppers:
        st.subheader("Top 10 Passing Students (Ranked by SGPA, then Total Marks)")
        top_df = analytics["top_students"]
        if top_df.empty:
            st.warning("No passing students found.")
        else:
            display_cols = ["Rank", "Roll_No", "Name", "SGPA", "Total_Marks", "Percentage", "CGPA", "Attendance"]
            st.dataframe(top_df[display_cols], width="stretch", hide_index=True)

    with tab_at_risk:
        st.subheader("Flagged At-Risk Students")
        at_risk_df = analytics["at_risk_students"]
        if at_risk_df.empty:
            st.success("No students are flagged as at-risk.")
        else:
            reason_filter = st.text_input("Filter by reason keyword (e.g. Attendance, SGPA, Absent, Failed)")
            filtered_risk = at_risk_df
            if reason_filter.strip():
                filtered_risk = at_risk_df[
                    at_risk_df["At_Risk_Reasons"].str.contains(reason_filter.strip(), case=False, na=False)
                ]
            st.write(f"Showing **{len(filtered_risk)}** of **{len(at_risk_df)}** flagged students:")
            st.dataframe(filtered_risk, width="stretch", hide_index=True)
            st.download_button(
                "Download At-Risk CSV",
                data=filtered_risk.to_csv(index=False).encode("utf-8"),
                file_name="at_risk_students.csv",
                mime="text/csv",
            )

    with tab_cards:
        st.subheader("Individual Student Report Card")
        roll_options = graded_df["Roll_No"].tolist()
        selected_roll = st.selectbox("Select Roll No", roll_options)
        student_row = graded_df[graded_df["Roll_No"] == selected_roll].iloc[0].to_dict()
        card_text = build_student_report_text(student_row, SUBJECTS)
        st.code(card_text, language="text")
        st.download_button(
            f"Download {selected_roll}.txt",
            data=card_text.encode("utf-8"),
            file_name=f"{selected_roll}.txt",
            mime="text/plain",
        )

    with tab_logs:
        st.subheader("Validation Errors & Warnings")
        log_df = pd.DataFrame(results["log_entries"], columns=["Row_Number", "Status", "Roll_No", "Name", "Reason"])
        if log_df.empty:
            st.success("No validation errors or warnings logged.")
        else:
            status_choice = st.multiselect(
                "Filter Status",
                options=["REJECTED", "WARNING"],
                default=["REJECTED", "WARNING"],
            )
            filtered_logs = log_df[log_df["Status"].isin(status_choice)]
            st.dataframe(filtered_logs, width="stretch", hide_index=True)


if __name__ == "__main__":
    main()

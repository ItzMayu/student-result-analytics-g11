"""Generate Matplotlib charts for student percentages and subject averages.

Saves charts as PNG files in the ``output/`` directory with titles,
axis labels, value labels, and clear exclusion counts for absences.
"""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def plot_percentage_histogram(graded_df, output_path="output/percentage_histogram.png"):
    """Plot and save a histogram of percentage scores for fully-attended students.

    Students with any absence ('AB') are excluded from the histogram, and the
    exact number of excluded students is shown on the chart.

    Returns:
        dict: Summary containing ``path``, ``included_count``, and ``excluded_count``.
    """
    save_path = Path(output_path)
    save_path.parent.mkdir(parents=True, exist_ok=True)

    attended_df = graded_df[graded_df["Has_Absence"] == False]
    excluded_count = int((graded_df["Has_Absence"] == True).sum())
    included_count = len(attended_df)

    percentages = attended_df["Percentage"].tolist()
    bins = list(range(0, 105, 10))

    fig, ax = plt.subplots(figsize=(9, 5.5))
    counts, bin_edges, patches = ax.hist(
        percentages,
        bins=bins,
        color="#3b82f6",
        edgecolor="#1e3a8a",
        alpha=0.85,
    )

    # Add value labels on top of non-empty bars.
    for count, patch in zip(counts, patches):
        if count > 0:
            x_pos = patch.get_x() + patch.get_width() / 2.0
            ax.text(
                x_pos,
                count + 0.4,
                f"{int(count)}",
                ha="center",
                va="bottom",
                fontsize=9,
                fontweight="bold",
            )

    ax.set_title(
        "Distribution of Student Percentage Scores\n"
        f"(Included: {included_count} students with full attendance | "
        f"Excluded due to absence: {excluded_count})",
        fontsize=12,
        fontweight="bold",
        pad=12,
    )
    ax.set_xlabel("Percentage Score (%)", fontsize=11)
    ax.set_ylabel("Number of Students", fontsize=11)
    ax.set_xticks(bins)
    ax.set_ylim(0, max(counts, default=1) + 4)
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    plt.tight_layout()
    fig.savefig(save_path, dpi=150)
    plt.close(fig)

    return {
        "path": str(save_path),
        "included_count": included_count,
        "excluded_count": excluded_count,
    }


def plot_subject_averages(subject_stats_df, output_path="output/subject_averages.png"):
    """Plot and save a bar chart of subject-wise average marks.

    Returns:
        str: Path to the saved PNG file.
    """
    save_path = Path(output_path)
    save_path.parent.mkdir(parents=True, exist_ok=True)

    labels = [subj.replace("_", "\n") for subj in subject_stats_df["Subject"]]
    averages = subject_stats_df["Average"].tolist()

    fig, ax = plt.subplots(figsize=(9, 5.5))
    colors = ["#2563eb", "#0ea5e9", "#14b8a6", "#f59e0b", "#8b5cf6"]
    bars = ax.bar(
        labels,
        averages,
        color=colors[: len(labels)],
        edgecolor="#1f2937",
        width=0.55,
    )

    # Add value labels above each bar.
    for bar, avg in zip(bars, averages):
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            bar.get_height() + 1.2,
            f"{avg:.2f}",
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
        )

    ax.set_title(
        "Subject-wise Average Marks (Excluding Absences)",
        fontsize=13,
        fontweight="bold",
        pad=12,
    )
    ax.set_xlabel("Subjects", fontsize=11)
    ax.set_ylabel("Average Marks (Out of 100)", fontsize=11)
    ax.set_ylim(0, 108)
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    plt.tight_layout()
    fig.savefig(save_path, dpi=150)
    plt.close(fig)

    return str(save_path)


def generate_all_charts(analytics_results, output_dir="output"):
    """Generate both required charts and return metadata/paths."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    hist_info = plot_percentage_histogram(
        analytics_results["graded_df"],
        output_path=out_dir / "percentage_histogram.png",
    )
    bar_path = plot_subject_averages(
        analytics_results["subject_stats"],
        output_path=out_dir / "subject_averages.png",
    )

    return {
        "histogram": hist_info,
        "subject_averages_path": bar_path,
    }

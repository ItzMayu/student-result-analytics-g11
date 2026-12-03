"""Generate Matplotlib charts for student percentages and subject averages."""

from pathlib import Path
import matplotlib

# Use a non-interactive backend so chart generation works cleanly from CLI/tests.
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent / "output"


def plot_percentage_histogram(
    graded_df: pd.DataFrame,
    output_path: str | Path = DEFAULT_OUTPUT_DIR / "percentage_histogram.png",
) -> Path:
    """Save a histogram of student percentage scores, excluding students with AB."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    if graded_df.empty:
        included_scores = np.array([], dtype=float)
        excluded_count = 0
    else:
        included_mask = ~graded_df["Has_Absence"].astype(bool)
        included_scores = graded_df.loc[included_mask, "Percentage"].to_numpy(dtype=float)
        excluded_count = int((~included_mask).sum())

    fig, ax = plt.subplots(figsize=(9, 5))
    bins = list(range(0, 105, 10))
    counts, edges, patches = ax.hist(
        included_scores,
        bins=bins,
        edgecolor="black",
        color="#4C78A8",
        alpha=0.85,
    )

    # Add value labels on top of non-empty bars
    for count, patch in zip(counts, patches):
        if count > 0:
            x_center = patch.get_x() + patch.get_width() / 2
            ax.text(
                x_center,
                count + 0.3,
                f"{int(count)}",
                ha="center",
                va="bottom",
                fontsize=9,
                fontweight="bold",
            )

    ax.set_title(
        "Distribution of Student Percentage Scores\n"
        f"(Included: {len(included_scores)} students | Excluded due to AB: {excluded_count})",
        fontsize=12,
        fontweight="bold",
        pad=12,
    )
    ax.set_xlabel("Percentage Score (%)", fontsize=10)
    ax.set_ylabel("Number of Students", fontsize=10)
    ax.set_xticks(bins)
    ax.set_ylim(0, max(counts, default=1) + 4)
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_subject_averages(
    subject_stats_df: pd.DataFrame,
    output_path: str | Path = DEFAULT_OUTPUT_DIR / "subject_averages.png",
) -> Path:
    """Save a bar chart of subject-wise average marks (excluding AB entries)."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(9, 5))

    if not subject_stats_df.empty:
        labels = [str(s).replace("_", "\n") for s in subject_stats_df["Subject"]]
        averages = subject_stats_df["Average"].to_numpy(dtype=float)
        bars = ax.bar(labels, averages, color="#59A14F", edgecolor="black", width=0.55)

        for bar, avg in zip(bars, averages):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 1.2,
                f"{avg:.2f}",
                ha="center",
                va="bottom",
                fontsize=9,
                fontweight="bold",
            )

    ax.set_title(
        "Subject-wise Average Marks (Excluding Absent 'AB' Entries)",
        fontsize=12,
        fontweight="bold",
        pad=12,
    )
    ax.set_xlabel("Subject", fontsize=10)
    ax.set_ylabel("Average Marks (out of 100)", fontsize=10)
    ax.set_ylim(0, 108)
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def generate_all_charts(
    graded_df: pd.DataFrame,
    subject_stats_df: pd.DataFrame,
    output_dir: str | Path = DEFAULT_OUTPUT_DIR,
) -> dict[str, Path]:
    """Generate and save all required Matplotlib PNG charts."""
    out_dir = Path(output_dir)
    hist_path = plot_percentage_histogram(
        graded_df, out_dir / "percentage_histogram.png"
    )
    avg_path = plot_subject_averages(
        subject_stats_df, out_dir / "subject_averages.png"
    )
    return {
        "percentage_histogram": hist_path,
        "subject_averages": avg_path,
    }

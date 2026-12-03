"""Load student marks datasets from CSV or Excel (.xlsx) files."""

from pathlib import Path
import pandas as pd


DEFAULT_SUBJECT_NAMES = [
    "Python_Programming",
    "Data_Structures",
    "Database_Systems",
    "Computer_Networks",
    "Discrete_Math",
]

SUPPORTED_EXTENSIONS = {".csv", ".xlsx"}


def get_required_columns(subject_names: list[str] | None = None) -> list[str]:
    """Return the required input column names in expected order."""
    subjects = subject_names if subject_names is not None else DEFAULT_SUBJECT_NAMES
    return (
        ["Roll_No", "Name", "Email", "Mobile", "Attendance"]
        + list(subjects)
        + ["Previous_CGPA", "Previous_Credits"]
    )


def validate_file_path(file_path: str | Path) -> Path:
    """Validate that the input file exists, is non-empty, and has a supported format."""
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Input file not found: {path}")

    if path.stat().st_size == 0:
        raise ValueError(f"Input file is empty (0 bytes): {path}")

    ext = path.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file format '{ext}'. Please provide a .csv or .xlsx file."
        )

    return path


def load_raw_dataframe(path: Path) -> pd.DataFrame:
    """Read a CSV or Excel file into a DataFrame with all values preserved as strings."""
    ext = path.suffix.lower()
    try:
        if ext == ".csv":
            df = pd.read_csv(path, dtype=str, keep_default_na=False)
        else:
            df = pd.read_excel(
                path,
                dtype=str,
                keep_default_na=False,
                engine="openpyxl",
            )
    except pd.errors.EmptyDataError as exc:
        raise ValueError(f"Input file contains no data or headers: {path}") from exc
    except Exception as exc:
        raise ValueError(f"Failed to read '{path.name}': {exc}") from exc

    # Clean whitespace around column names so minor header spacing does not fail.
    df.columns = [str(col).strip() for col in df.columns]
    return df


def check_required_columns(
    df: pd.DataFrame,
    subject_names: list[str] | None = None,
) -> None:
    """Ensure the loaded DataFrame is non-empty and contains all required columns."""
    required = get_required_columns(subject_names)
    missing = [col for col in required if col not in df.columns]
    if missing:
        raise ValueError(
            f"Missing required column(s): {', '.join(missing)}"
        )

    if df.empty:
        raise ValueError("Input file has headers but contains 0 student rows.")


def load_student_file(
    file_path: str | Path,
    subject_names: list[str] | None = None,
) -> pd.DataFrame:
    """Load and perform structural checks on a CSV or Excel student marks file."""
    path = validate_file_path(file_path)
    df = load_raw_dataframe(path)
    check_required_columns(df, subject_names=subject_names)
    return df

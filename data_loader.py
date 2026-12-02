"""Load student marks datasets from CSV and Excel (.xlsx) files.

Handles file existence checks, empty files, unsupported extensions,
missing required columns, and reading Mobile numbers safely as text.
"""

from pathlib import Path
import pandas as pd


# Default subject dictionary (matches grading_rules.SUBJECTS).
SUBJECTS = {
    "Python_Programming": 4,
    "Data_Structures": 4,
    "Database_Systems": 3,
    "Computer_Networks": 3,
    "Software_Engineering": 3,
}

BASE_COLUMNS = ["Roll_No", "Name", "Email", "Mobile", "Attendance"]
TAIL_COLUMNS = ["Previous_CGPA", "Previous_Credits"]
SUPPORTED_EXTENSIONS = {".csv", ".xlsx"}


def get_required_columns(subjects=None):
    """Return the ordered list of required input column names."""
    active_subjects = subjects if subjects is not None else SUBJECTS
    return BASE_COLUMNS + list(active_subjects.keys()) + TAIL_COLUMNS


def load_student_file(file_path, subjects=None):
    """Load a CSV or Excel student marks file as raw string columns.

    Reading all columns as strings (``dtype=str`` with ``keep_default_na=False``)
    prevents Pandas from altering Mobile numbers, stripping leading zeros, or
    turning marks like '78*' and 'AB' into mixed types before validation.

    Args:
        file_path (str | Path): Path to the input ``.csv`` or ``.xlsx`` file.
        subjects (dict | None): Optional mapping of subject names to credits.

    Returns:
        pd.DataFrame: Raw loaded data with stripped column header names.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the format is unsupported, the file is empty,
            the file cannot be parsed, or required columns are missing.
    """
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Input file not found: {path}")

    extension = path.suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file format '{extension}'. Please provide a .csv or .xlsx file."
        )

    if path.stat().st_size == 0:
        raise ValueError(f"Input file is empty: {path}")

    try:
        if extension == ".csv":
            df = pd.read_csv(path, dtype=str, keep_default_na=False)
        else:
            df = pd.read_excel(path, dtype=str, keep_default_na=False, engine="openpyxl")
    except pd.errors.EmptyDataError as exc:
        raise ValueError(f"Input file has no data: {path}") from exc
    except Exception as exc:
        raise ValueError(f"Failed to read file '{path}': {exc}") from exc

    # Clean accidental whitespace in column headers.
    df.columns = [str(col).strip() for col in df.columns]

    if df.empty:
        raise ValueError(f"Input file contains no student records: {path}")

    required_columns = get_required_columns(subjects)
    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        raise ValueError(
            f"Missing required column(s): {', '.join(missing_columns)}"
        )

    return df

# Automated Student Result Management & Performance Analytics System (Group G11)

A Python-based academic result processing and performance analytics system that validates bulk student marks (CSV/Excel), computes grades, SGPA, CGPA, and at-risk flags, generates Matplotlib charts and individual report cards, and provides both a **menu-driven CLI** (`main.py`) and a **Streamlit web app** (`app.py`) ready for GitHub deployment.

---

## Project Structure

```text
.
├── app.py                     # Streamlit web interface (for local web use & Streamlit Cloud)
├── main.py                    # Menu-driven command-line interface (CLI)
├── generate_sample_data.py    # Creates synthetic CSV & Excel datasets (seed=42)
├── data_loader.py             # Loads and checks .csv / .xlsx files
├── validator.py               # Regex validation, mark cleaning, duplicate checks, error log
├── grading_rules.py           # Subject credits dict, grade ladder, SGPA/CGPA, at-risk rules
├── analytics.py               # Subject & class statistics, grade distribution, top 10, at-risk CSV
├── visualizer.py              # Matplotlib histogram & subject average bar chart (PNG)
├── report_generator.py        # Individual .txt report cards, combined CSV, toppers, class summary
├── tests/
│   └── test_system.py         # Pytest unit and integration tests
├── data/
│   ├── sample_students.csv
│   └── sample_students.xlsx
├── output/                    # Generated logs, charts, CSVs, and report cards
├── requirements.txt
├── .gitignore
└── README.md
```

---

## Grading & Validation Rules

### Input Columns
`Roll_No`, `Name`, `Email`, `Mobile`, `Attendance`, five subject mark columns (`Python_Programming`, `Data_Structures`, `Database_Systems`, `Computer_Networks`, `Discrete_Math`), `Previous_CGPA`, `Previous_Credits`.

Subject names and credits are stored in `SUBJECT_CREDITS` inside `grading_rules.py` so they can be changed easily.

### Validation Rules (`re` module)
- **Roll_No**: `^[A-Z]{2}\d{2}[A-Z]{2}\d{3}$` (e.g., `PG24CS017`). Invalid or duplicate roll numbers are rejected (for duplicates, the **first valid record** is kept).
- **Email & Mobile**: Invalid email or non-10-digit mobile logs a `WARNING` in `output/validation_errors.csv` while keeping the student record. Mobile numbers are read as text.
- **Marks**:
  - Spaces trimmed and case ignored.
  - `'AB'` means absent (stored separately from real `0`, counts as fail with `0` grade points, excluded from subject averages and percentage histogram, included in total student count for pass percentage).
  - `'78*'` becomes `78` with an asterisk flag recorded.
  - Non-numeric values (`'7a8'`), out-of-range marks (`'-5'`, `'105'`), and blanks are rejected without stripping invalid characters.

### Grade Scale (`if/elif/else`)
| Marks | Grade | Grade Point |
|---|---|---|
| 90 – 100 | O | 10 |
| 80 to < 90 | A+ | 9 |
| 70 to < 80 | A | 8 |
| 60 to < 70 | B+ | 7 |
| 50 to < 60 | B | 6 |
| 40 to < 50 | P | 4 |
| Below 40 or `AB` | F | 0 |

### SGPA & CGPA Formulas
- `SGPA = sum(grade_point × credit) / sum(all registered credits)`
- `CGPA = (Previous_CGPA × Previous_Credits + SGPA × current_credits) / (Previous_Credits + current_credits)`
- For first-semester students with `Previous_Credits = 0`, `CGPA` equals `SGPA`.
- **Important Grading Scope**: Failed credits stay in the denominator for both SGPA and CGPA, and backlog re-attempts are not handled.

### At-Risk Flagging Rules
A student is flagged in `output/at_risk_students.csv` with every applicable reason if any of the following hold:
- Any subject is failed (`< 40`) or absent (`AB`)
- `SGPA < 5.0`
- `CGPA < 5.0`
- `Attendance < 75%`

---

## Local Setup & Run Instructions

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Generate Sample Data (Optional — already included in `data/`)
```bash
python generate_sample_data.py
```

### 3. Run the Menu-Driven CLI
```bash
python main.py
```
Choose option `6` to run the complete pipeline on `data/sample_students.csv` (or enter any `.csv`/`.xlsx` file path).

### 4. Run the Streamlit Web App Locally
```bash
streamlit run app.py
```

### 5. Run Unit & Integration Tests
```bash
python -m pytest -v
```

---

## Deploying to Streamlit Community Cloud from GitHub

1. **Create a GitHub Repository**:
   - Sign in at https://github.com and create a new repository (for example, `student-result-analytics-g11`).
   - Either upload this project folder via **Add file -> Upload files** on GitHub, **or** install Git for Windows (https://git-scm.com/download/win) and run:
     ```bash
     git init
     git add .
     git commit -m "Initial commit: Student Result Analytics System (Group G11)"
     git branch -M main
     git remote add origin https://github.com/<your-username>/<your-repo>.git
     git push -u origin main
     ```
2. **Deploy on Streamlit Community Cloud**:
   - Go to https://share.streamlit.io and sign in with your GitHub account.
   - Click **Create app** -> **Yup, I have an app**.
   - Select your GitHub repository, branch (`main`), and set **Main file path** to `app.py`.
   - Click **Deploy**. Streamlit Cloud installs dependencies from `requirements.txt` and gives you a live public URL.

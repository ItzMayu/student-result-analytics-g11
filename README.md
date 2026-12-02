# Automated Student Result Management & Performance Analytics System (Group G11)

A menu-driven Python 3 command-line application for processing bulk student marks (CSV/Excel), validating records with regular expressions, computing subject grades, SGPA, CGPA, class statistics, at-risk student flags, Matplotlib charts, and individual report cards.

---

## Project Structure

```text
mayuri python project/
├── main.py                    # Menu-driven CLI and full pipeline runner
├── dashboard.py               # Interactive Streamlit Python dashboard
├── data_loader.py             # Load .csv and .xlsx files safely (Mobile as text)
├── validator.py               # Regex validation, mark cleaning, error/warning logging
├── grading_rules.py           # Subject credits, grade scale, SGPA/CGPA, at-risk rules
├── analytics.py               # Subject statistics, grade counts, toppers, at-risk CSV
├── visualizer.py              # Matplotlib histogram and subject average bar chart
├── report_generator.py        # Individual report cards, combined CSV, toppers, summary
├── generate_sample_data.py    # Deterministic synthetic dataset generator (seed=42)
├── requirements.txt           # Python dependencies
├── data/                      # Input CSV and Excel datasets
├── output/                    # Generated logs, CSVs, charts, summary, report_cards/
└── tests/                     # Pytest unit and integration tests
```

---

## Grading & Academic Policy Notes

- **Subject Dictionary (`grading_rules.SUBJECTS`)**:
  - `Python_Programming`: 4 credits
  - `Data_Structures`: 4 credits
  - `Database_Systems`: 3 credits
  - `Computer_Networks`: 3 credits
  - `Software_Engineering`: 3 credits
  - **Total current semester credits**: `17`
- **Grade Scale**:
  - `90 - 100`: `O` (`10` grade points)
  - `80 to < 90`: `A+` (`9` grade points)
  - `70 to < 80`: `A` (`8` grade points)
  - `60 to < 70`: `B+` (`7` grade points)
  - `50 to < 60`: `B` (`6` grade points)
  - `40 to < 50`: `P` (`4` grade points)
  - `< 40` or `AB`: `F` (`0` grade points)
- **SGPA & CGPA Policy**:
  - `SGPA = sum(grade_point * credit) / sum(all registered credits)`
  - **Important**: **Failed credits stay in the denominator, and backlog re-attempts are not handled.**
  - `CGPA = (Previous_CGPA * Previous_Credits + SGPA * current_credits) / (Previous_Credits + current_credits)`
  - For first-semester students (`Previous_Credits == 0`), **CGPA equals SGPA**.
- **At-Risk Flagging Thresholds**:
  A student is flagged if any of these apply:
  1. Any subject is failed (`F`) or absent (`AB`)
  2. `SGPA < 5.0`
  3. `CGPA < 5.0`
  4. `Attendance < 75%`

---

## Setup & Run Instructions

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Generate sample data (optional, already included in `data/`)
```bash
python generate_sample_data.py
```

### 3. Run the interactive CLI menu
```bash
python main.py
```

### 4. Run the complete pipeline automatically (non-interactive)
```bash
python main.py --auto
```

### 5. Launch the interactive Python dashboard
```bash
streamlit run dashboard.py
```

### 6. Run the automated tests
```bash
python -m pytest -v
```

---

## Generated Output Files (`output/`)

- `output/validation_errors.csv` — Rejected rows and kept-with-warning rows (`Row_Number`, `Status`, `Roll_No`, `Name`, `Reason`)
- `output/at_risk_students.csv` — Flagged at-risk students with every matching reason
- `output/combined_results.csv` — Full cleaned & graded results table
- `output/toppers_list.csv` — Top 10 passing students (including ties at rank 10)
- `output/class_summary.txt` — Class overview, subject stats, grade distribution, and toppers
- `output/percentage_histogram.png` — Histogram of percentage scores (fully attended students only, exclusion count shown)
- `output/subject_averages.png` — Bar chart of subject-wise average marks
- `output/report_cards/<Roll_No>.txt` — Individual report cards for every accepted student

---

## Deploy via GitHub & Streamlit Community Cloud

### 1. Push this project to GitHub
1. Create a new empty repository on [GitHub](https://github.com/new) (e.g., `student-result-analytics-g11`) without initializing a README or `.gitignore`.
2. In your project folder, set your Git identity (if not already set), commit, and push:
   ```bash
   git config --global user.name "Your Name"
   git config --global user.email "your-email@example.com"
   git add .
   git commit -m "Initial commit: Student Result & Analytics System (Group G11)"
   git remote add origin https://github.com/<your-username>/<your-repo>.git
   git push -u origin main
   ```
3. GitHub Actions ([.github/workflows/ci.yml](.github/workflows/ci.yml)) will automatically run `pytest -v` and `python main.py --auto` on every push.

### 2. Deploy the Live Dashboard on Streamlit Community Cloud (Free)
1. Go to [share.streamlit.io](https://share.streamlit.io/) and sign in with GitHub.
2. Click **Create app** -> select your GitHub repository, branch `main`, and main file path `dashboard.py`.
3. Click **Deploy** — Streamlit Cloud will install `requirements.txt` and give you a live public URL for your dashboard.

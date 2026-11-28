# Student Academic Performance Estimation & Explainable Analytics

A 7th-semester major-project prototype demonstrating public-data attribution, regression model comparison, cross-validation, separate early/late prediction questions, local what-if sensitivity, a responsive web app, authenticated personal history, and reproducible evaluation.

> **Scope and responsible use:** The data is from 649 Portuguese secondary-school records in the UCI Student Performance dataset—not university students and not your college. Estimates must not be used to grade, rank, admit, discipline, or allocate support to actual students. Do not enter real student data in the public demo. The [dataset card](docs/DATASET_CARD.md) documents provenance, license, adaptation, and limitations.

## What makes this a major project?

- **Two research questions:** an early scenario without previous period grades and a later scenario that includes G1/G2.
- **Four regression benchmarks:** mean baseline, linear regression, random forest, and gradient boosting.
- **Reproducible evaluation:** fixed 80/20 holdout and shuffled five-fold cross-validation on the training partition.
- **Explainability:** test-set permutation importance and one-feature-at-a-time what-if comparisons, clearly labeled as non-causal.
- **Full-stack application:** responsive frontend, FastAPI validation, password hashing, expiring sessions, personal prediction history, and CSV export.
- **Presentation package:** dataset card, architecture diagram, full report, viva questions, and a 10-slide presentation outline in `docs/`.

## Verified dataset and current baseline

The project adapts the Portuguese-language subset of the [UCI Student Performance dataset](https://archive.ics.uci.edu/dataset/320/student+performance), DOI [10.24432/C5TG7T](https://doi.org/10.24432/C5TG7T), under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The original target G3 is a Portuguese subject grade from 0 to 20; the UI also displays `G3 × 5` as a percentage-style scale. The included CSV retains `studytime`, `failures`, `absences`, G1, G2, and G3, and drops other source columns.

With the included fixed-seed split and installed package versions, the current training run reports:

| Scenario | Selected by training CV | Holdout MAE /20 | Holdout RMSE /20 | Holdout R² |
|---|---|---:|---:|---:|
| Early, excludes G1/G2 | Gradient boosting | 2.249 | 2.903 | 0.136 |
| Late, includes G1/G2 | Linear regression | 0.746 | 1.155 | 0.863 |

These are one within-dataset test split, not "accuracy" and not evidence of performance at another institution. G1/G2 are strongly associated with G3; the later-term task has more information and is easier. Rerunning training saves detailed current metrics and all comparisons to `backend/ml/evaluation.json`.

## Run locally on Windows

Requirements: Python 3.10 or later.

Open PowerShell in this project folder:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m ml.train_model
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

Keep that terminal open. Browse to [http://127.0.0.1:8000](http://127.0.0.1:8000). API documentation is at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs), and the health check is [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health). Stop the app by focusing the terminal and pressing **Ctrl+C**. Locally it uses SQLite.

## Run tests

From `backend`:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

## View demo accounts on this computer (local admin)

The admin page shows registered demo account names/emails and saved prediction inputs/results. It does **not** show passwords or session tokens. Keep this information private, and only inspect records from people who know this demonstration stores their details.

Open a second PowerShell terminal. Set a local admin username and generate a strong password in this terminal:

```powershell
$env:ADMIN_USERNAME = "project-admin"
$env:ADMIN_PASSWORD = python -c "import secrets; print(secrets.token_urlsafe(32))"
$env:ADMIN_PASSWORD
```

Copy the printed password for this browser session; do not share it or commit it. The environment settings apply to the backend process started from this same terminal. Start the server from that terminal:

```powershell
cd "C:\Nikhil chauhan\AI _based_student_performance\Student_Performance_Prediction\backend"
python -m uvicorn main:app --reload
```

Open [http://127.0.0.1:8000/admin.html](http://127.0.0.1:8000/admin.html), then sign in with `project-admin` and the generated password. The data endpoint accepts requests only from this computer and the admin password must be at least 16 characters. The password is kept in the running process and current page memory, not in the database. Restarting the terminal requires setting it again. The local admin endpoint is **not available from a public or remote deployment**. Do not treat this demo as an authorized student-record administration system.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Check API and trained model |
| `GET` | `/api/model-info` | Dataset metadata, model comparison, importance, and metrics |
| `POST` | `/api/register` | Create a demo account |
| `POST` | `/api/login` | Sign in |
| `POST` | `/api/predict` | Estimate early or late final grade (requires `X-Session-Token`) |
| `GET` | `/api/history` | Read the signed-in user's predictions |
| `GET` | `/api/history.csv` | Download personal prediction history (requires `X-Session-Token`) |
| `GET` | `/api/admin/overview` | Local-only account/prediction overview (HTTP Basic admin credentials) |
| `POST` | `/api/logout` | Revoke the current session |

## Project layout

```text
backend/main.py                  FastAPI endpoints and frontend hosting
backend/database.py              SQLite/PostgreSQL persistence
backend/models.py                SQLAlchemy tables and range constraints
backend/ml/train_model.py        Cross-validated model comparison and holdout evaluation
backend/ml/predict.py             Scenario-aware estimates and what-if values
backend/tests/                    Dataset, model, input, and persistence tests
backend/ml/evaluation.json        Generated, reproducible evaluation report
dataset/students.csv              UCI-attributed, reduced feature subset
dataset/README.md                Dataset source and adaptation attribution
docs/PROJECT_REPORT.md            Major-project report and viva preparation
docs/PRESENTATION_OUTLINE.md      10-slide outline with speaker prompts
docs/PROJECT_PRESENTATION.pptx    Editable PowerPoint presentation
docs/PROJECT_ARCHITECTURE.md      Architecture and evaluation flow
docs/DATASET_CARD.md              Dataset documentation and use limits
render.yaml                       Render blueprint for hosted demonstration
```

## Next steps for a real institutional research project

Before studying your own university, obtain institutional/ethics approval and authorized de-identified data; define an outcome and prediction date; exclude inputs that would not be known on that date; test on a later cohort or a different institution; evaluate error and uncertainty across relevant groups; and involve students/faculty in reviewing the intended use. The supplied Portuguese secondary-school data cannot answer those institution-specific questions.

For Render/GitHub deployment of the **demo**, read the deployment section further down or use the existing blueprint. The hosted demo requires a persistent PostgreSQL `DATABASE_URL`; never commit database URLs, student records, or secrets.

## Publish a public demo with GitHub and Render

1. Review the project before publishing. The bundled CSV is the reduced UCI dataset, not private institutional data. `.gitignore` excludes local database files, secrets, Python environments, and the generated pickle model.
2. In VS Code, open this folder, initialize Git in Source Control, review the staged files, commit, and use **Publish to GitHub**. Choose public only after confirming the repository contains no personal data, credentials, or `.env` files.
3. Create a managed PostgreSQL database in Render and a Blueprint for the repository. Render reads `render.yaml`; set the web service's `DATABASE_URL` to the database's internal connection URL in its environment settings.
4. Wait for the deployment. Open the Render URL and confirm `/api/health`, registration, both prediction stages, history, CSV export, and sign-out.

The Render account, persistence, retention, and charges depend on current provider terms. Review the provider dashboard before provisioning. This app is still a coursework demo, not a production educational decision service.

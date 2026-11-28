# Student Performance Prediction Project — Explanation Guide

Use this guide to understand the project, explain it to someone else, and remember
how to run and test it. It describes the code as it is currently implemented.

> **Important:** This is a coursework demonstration, not a real grading or
> decision-making tool. The data comes from two Portuguese secondary schools,
> not from this college. Use sample values only; do not enter real student data.

## 1. Short explanation

This project is a web application that estimates a final Portuguese-course grade
from historical student records. It compares two prediction times: an early
estimate that does not use previous grades, and a later estimate that does.
Users can inspect model comparisons, save their own example estimates, and
review how the model responds to changes in inputs.

The estimate is for learning about a machine-learning workflow. It is not a
real grade, a guarantee about an individual, or evidence that the model works
at another school.

## 2. What happens when someone uses the app

1. The browser opens the landing page. FastAPI serves the HTML, CSS, JavaScript,
   and API from the same local server.
2. A user creates a demo account or signs in. The backend verifies the account
   and gives the browser a random session token.
3. The user opens the estimator and chooses a stage:
   - **Early:** study-time category, past failures, and absences.
   - **Late:** those same inputs plus first- and second-period grades (G1 and G2).
4. The browser sends the values to the prediction API. The backend validates
   them and checks that late-stage estimates include both prior grades.
5. The appropriate saved model estimates G3 on its original 0–20 scale. The
   app clamps the estimate to that scale and multiplies by five for the
   percentage-style 0–100 display.
6. The app displays the estimate, a simple performance-band label, and
   one-feature-at-a-time what-if comparisons.
7. The backend saves the input values, stage, model name, and result to the
   signed-in user's history. The user can view recent estimates or download a
   CSV of their history.

## 3. Dataset and prediction inputs

The project uses 649 records from the Portuguese-language course in the UCI
Student Performance dataset. The source target **G3** is a final course grade
between 0 and 20. The project keeps five model inputs:

| Input | Meaning | Used in |
|---|---|---|
| `studytime` | Source dataset's weekly study-time category, 1–4 | Early and late |
| `failures` | Past class failures recorded in the source, 0–3 | Early and late |
| `absences` | Recorded school absences, 0–93 in this data | Early and late |
| `g1` | First-period grade, 0–20 | Late only |
| `g2` | Second-period grade, 0–20 | Late only |

The source is historical data from two Portuguese secondary schools. It is not
college data, and a random test split from this dataset cannot prove performance
at another institution, in another year, or on another population. G1 and G2
are strongly related to G3, so the late-stage question has more information and
is easier than the early-stage question.

See the [dataset card](DATASET_CARD.md) for source, license, adaptation, and
limitations.

## 4. How model training and evaluation work

The training program compares four regression models:

1. **Mean baseline:** predicts the average grade; a simple benchmark.
2. **Linear regression:** estimates a linear relationship between inputs and
   grade.
3. **Random forest:** combines predictions from many decision trees.
4. **Gradient boosting:** builds trees in sequence to improve earlier errors.

The script makes a fixed 80/20 split using random seed 42. On the 80% training
portion, it runs shuffled five-fold cross-validation and selects the model
with the lowest average MAE. It reports the selected model's results on the
separate 20% holdout. After evaluation, it fits the selected model on all the
available records and saves it for the web app.

The reported baseline results in the project documentation are:

| Scenario | Selected model | Holdout MAE /20 | Holdout RMSE /20 | Holdout R² |
|---|---|---:|---:|---:|
| Early, without G1/G2 | Gradient boosting | 2.249 | 2.903 | 0.136 |
| Late, with G1/G2 | Linear regression | 0.746 | 1.155 | 0.863 |

These are results on one holdout split, not "accuracy" and not a promise of
future performance.

### Metric glossary

- **MAE:** average absolute prediction error, measured in grade points on the
  0–20 scale. Smaller is better.
- **RMSE:** error metric that penalizes larger mistakes more than MAE.
  Smaller is better.
- **R²:** describes how much of the target variation the model explains on
  that test split. It is not a percent-correct or accuracy score.
- **Cross-validation:** repeatedly evaluates candidate models on folds of the
  training data to help select a model.
- **Holdout:** records kept separate from that selection process for reporting
  test performance.

The training script also computes permutation importance by shuffling one
feature at a time on the holdout and observing the change in error. It measures
model dependence on the feature in this dataset; it does not show causation.

## 5. What the explanations mean

The estimator's **local what-if** section changes one input to that input's
training-data median while holding all the other inputs fixed. It compares the
model's estimate before and after that one change.

These are sensitivity comparisons, not causal effects. They do not add up to
the total estimate and should not be read as advice about what a real student
should do.

The labels **Needs support**, **Developing**, and **On track** are fixed display
bands based on the 0–100-style estimate. They are not a separate trained model
or an assessment of an actual student.

## 6. Main technical parts

| Part | Responsibility |
|---|---|
| Browser frontend | HTML pages, styles, form interaction, and rendering results |
| FastAPI backend | Serves the frontend, validates requests, handles accounts, predictions, and history |
| Pydantic schemas | Define acceptable request and response data and input ranges |
| scikit-learn | Trains, compares, evaluates, and runs regression models |
| SQLAlchemy and database | Store accounts, sessions, and prediction history |
| Model artifact | Saved trained estimators and metadata loaded for prediction |

Locally the app uses SQLite. With a configured `DATABASE_URL`, it can use
PostgreSQL for hosting.

### Useful source files

- [`backend/main.py`](../backend/main.py) — API routes, authentication checks,
  prediction requests, and static-file hosting.
- [`backend/schemas.py`](../backend/schemas.py) — input/output validation.
- [`backend/database.py`](../backend/database.py) — database setup and queries.
- [`backend/models.py`](../backend/models.py) — database table definitions.
- [`backend/ml/train_model.py`](../backend/ml/train_model.py) — dataset loading,
  model comparison, evaluation, and artifact creation.
- [`backend/ml/predict.py`](../backend/ml/predict.py) — loading the saved model,
  generating estimates, and local what-if values.
- [`frontend/`](../frontend/) — landing, login, registration, dashboard,
  estimator, research, and admin pages.
- [`dataset/students.csv`](../dataset/students.csv) — reduced dataset used by
  the training program.
- [`docs/PROJECT_ARCHITECTURE.md`](PROJECT_ARCHITECTURE.md) — request and model
  flow diagram.
- [`docs/PRESENTATION_OUTLINE.md`](PRESENTATION_OUTLINE.md) — ten-slide
  presentation outline and likely questions.

## 7. Accounts, sessions, and admin

- Student passwords are not stored as readable text. The backend hashes each
  password with PBKDF2-HMAC-SHA256 and a random salt.
- The browser sends a session token in the `X-Session-Token` header for
  protected features. The database stores a hash of the token, and sessions
  expire after seven days.
- A user's history is filtered by their account ID. The CSV export contains
  that user's history.
- The admin page is separate from student sign-in. Its username and password
  are set in the backend process environment. The admin endpoint requires a
  loopback connection, and the password must be at least 16 characters.
- The admin page can display account names, email addresses, and submitted
  prediction details. It does not display student passwords or session tokens.

**Never save passwords, session tokens, database URLs, or other secrets in this
guide or commit them to the project.** Use only example information in the demo,
and only inspect admin data with users' knowledge.

## 8. Running and checking the app on Windows

Open the project folder in VS Code, open its integrated PowerShell terminal,
and run:

```powershell
cd "C:\Nikhil chauhan\AI _based_student_performance\Student_Performance_Prediction\backend"
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

Keep that terminal open. Visit:

- App: http://127.0.0.1:8000
- API documentation: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/api/health
- Admin page: http://127.0.0.1:8000/admin.html

The `--reload` option restarts the backend after saved code changes. Stop the
server from the terminal running it with **Ctrl+C**.

To retrain the saved model, from the `backend` folder run:

```powershell
.\.venv\Scripts\python.exe -m ml.train_model
```

To run tests, install the development requirements if needed, then run:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Last recorded workspace check: **9 backend tests passed**, and the app,
documentation, health, and model-info routes returned HTTP 200 on
27 November 2026. Re-run the commands above to check the current state.

## 9. API route overview

| Method and route | Purpose |
|---|---|
| `GET /api/health` | Check API and model readiness |
| `GET /api/model-info` | Return dataset, model comparison, metrics, and feature importance |
| `POST /api/register` | Create a demo account |
| `POST /api/login` | Sign in and create a session |
| `POST /api/predict` | Make and save a prediction; requires a session token |
| `GET /api/history` | Read the signed-in user's recent predictions |
| `GET /api/history.csv` | Download the signed-in user's prediction history |
| `POST /api/logout` | Revoke the current session |
| `GET /api/admin/overview` | Local-only admin account and prediction overview |

## 10. Presentation script

> “My project demonstrates an end-to-end machine-learning application for
> estimating a historical course grade. It uses 649 records from the UCI
> Portuguese Student Performance dataset. I compare an early model using study
> time, past failures, and absences with a later model that also uses G1 and G2.
> I evaluate a mean baseline, linear regression, random forest, and gradient
> boosting using five-fold cross-validation on the training data and a separate
> holdout test set. The selected model is served through a FastAPI application
> with a browser interface and saved demo-user history. The later scenario
> performs better because it includes prior grades, but the dataset is from two
> Portuguese secondary schools, so the results do not establish performance at
> my college. The project is for education and must not be used to make
> decisions about real students.”

## 11. Questions to prepare for

**Why have early and late scenarios?**  
They represent different times. G1 and G2 are not available early, but they
are available later. The later model therefore answers a different question.

**Does R² = 0.863 mean 86.3% accuracy?**  
No. R² is a metric for variation explained on the late scenario's test split.
It is not accuracy and does not prove that the model transfers elsewhere.

**Why use both cross-validation and a holdout?**  
Cross-validation helps choose among candidate models using training data. The
separate holdout is used to report test metrics.

**Are feature importance and what-if values causal?**  
No. They describe how a fitted model responds to inputs in this dataset. They
do not prove that changing an input causes a real student's grade to change.

**What is the most important limitation?**  
The records are historical data from two Portuguese secondary schools, not
from this college or a population on which the app has been externally tested.

**What would be needed before real institutional research?**  
Ethics and institutional approval, authorized de-identified data, a clearly
defined prediction time, external validation, and careful privacy and subgroup
analysis.

## 12. Responsible-use summary

Do not use this app or its estimates to grade, rank, admit, discipline, or
allocate support to real students. Do not describe the data as college data,
the metric as accuracy, or the what-if values as causes. Its contribution is a
transparent educational demonstration of model comparison, evaluation, and
communication of limitations.

# 7th-semester presentation outline

Suggested 8–10 minute presentation. Replace bracketed personal/college details and rehearse in your own words. Do not present the historical secondary-school dataset as college data.

An editable PowerPoint deck with these 10 slides is available as [`PROJECT_PRESENTATION.pptx`](./PROJECT_PRESENTATION.pptx).

## Slide 1 — Title

**Student Academic Performance Estimation and Explainable Analytics**

- [Student name], [enrollment number]
- [Department], [institution], 7th semester
- Project guide: [guide name]

**Say:** “This project demonstrates a web-based regression and model-evaluation workflow. It is a coursework prototype, not an automated grading system.”

## Slide 2 — Problem and motivation

- Academic performance data can be explored using regression.
- A useful research question is whether prediction changes with the time at which inputs are available.
- The project compares an early scenario with a later scenario that has prior grades.

**Say:** “The prediction timepoint matters. Information from previous grades should not be mistaken for an early warning signal.”

## Slide 3 — Dataset and provenance

- UCI Student Performance, Portuguese subject file.
- 649 rows; source target G3 is a final course grade from 0 to 20.
- Source: two Portuguese secondary schools; CC BY 4.0.
- Reduced features: studytime, failures, absences, G1, G2; demographic and family fields are excluded.

**Say:** “These records are not from my college and do not represent its students. I cite the UCI source and the dataset license.”

## Slide 4 — Two prediction scenarios

| Early | Late |
|---|---|
| Study-time category | Early features plus G1 |
| Past failures | Early features plus G2 |
| Absences | Later-term estimate |

**Say:** “The early model is weaker but uses information available earlier. The late model is a different task because G1 and G2 are strongly associated with G3.”

## Slide 5 — System architecture

- Browser frontend: HTML, CSS, JavaScript
- FastAPI request validation and API
- scikit-learn model training and inference
- SQLAlchemy persistence: SQLite locally; PostgreSQL for hosting
- Authenticated prediction history and CSV export

**Demo:** Show the landing page, then the estimator stage selector and research page.

## Slide 6 — Model development

- Mean baseline, Linear Regression, Random Forest, Gradient Boosting
- Fixed 80/20 train/holdout split, random seed 42
- Five-fold shuffled CV on training data to select by MAE
- Holdout MAE, RMSE, and R²; permutation importance

**Say:** “The holdout is for reporting, not model selection. The training script can be rerun and writes its evaluation JSON.”

## Slide 7 — Results

Use the latest values from `backend/ml/evaluation.json`.

| Scenario | Selected model | MAE /20 | RMSE /20 | R² |
|---|---:|---:|---:|---:|
| Early | Gradient Boosting | 2.249 | 2.903 | 0.136 |
| Late | Linear Regression | 0.746 | 1.155 | 0.863 |

**Say:** “The late result improves substantially when prior grades are available. This is expected, and it does not mean 86.3% accuracy or prove performance at a different school.”

## Slide 8 — Explainability and interface

- Global permutation importance: model-level sensitivity to shuffled inputs.
- Local one-feature what-if: compare with the training-set median, holding other inputs fixed.
- Personal history and CSV download.
- These values describe a model, not causes; local what-if values are not additive.

**Demo:** Submit a sample estimate and show the research comparison table.

## Slide 9 — Ethics, limitations, and responsible use

- Historical data from two secondary schools; not a college dataset.
- No external validation on the user's institution.
- Early scenario has limited predictive signal.
- Not for grading, admission, ranking, discipline, or allocation of support.
- Do not enter real student data in the demo.

## Slide 10 — Conclusion and future work

- Demonstrates end-to-end regression, model selection, evaluation, and web delivery.
- Shows the effect of prediction timing and prior-grade inputs.
- Future: institution-approved de-identified data, external validation, uncertainty and subgroup analysis, privacy/ethics review.

**Closing:** “The key contribution is a transparent educational prototype and an honest comparison of prediction scenarios—not a claim of real-world student prediction accuracy.”

## Questions to prepare for

1. What are MAE, RMSE, and R², and why report all three?
2. Why separate the early and late prediction scenarios?
3. What is the difference between cross-validation and a holdout test set?
4. Why can a random split fail to measure transfer to another institution?
5. Why is feature importance not causal explanation?
6. What safeguards and validation would be required before any real-world use?

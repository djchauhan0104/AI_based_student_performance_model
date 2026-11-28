# Student Academic Performance Estimation and Explainable Analytics

## Major-project report

**Submitted by:** [Student name]  
**Enrollment number:** [Enrollment number]  
**Department:** [Department name]  
**Institution:** [College/university name]  
**Semester:** 7th semester  
**Academic year:** [Academic year]  
**Project guide:** [Guide name]

> Replace bracketed details with your own information. The project results below are generated from the included fixed split; rerun training before your examination and verify the saved `backend/ml/evaluation.json`. Do not claim that these results generalize to your college.

## Abstract

This project implements a web-based educational research demonstration for estimating the final Portuguese-course grade (G3) in the UCI Student Performance dataset. It compares early-term estimation, using study-time category, past failures, and absences, with a later-term scenario that adds first- and second-period grades (G1/G2). Four regressors—a mean baseline, linear regression, random forest, and gradient boosting—are compared using shuffled five-fold cross-validation on the training partition. A separate 20% holdout is used to report mean absolute error (MAE), root mean squared error (RMSE), and R². The selected models are exposed through a FastAPI service and a responsive browser interface with authenticated prediction history, CSV export, model comparison, global permutation importance, and local one-feature what-if sensitivity. The results show substantially higher error for the early scenario and much lower error for the late scenario. This difference is consistent with the dataset documentation noting the strong association between G1/G2 and G3. The dataset covers two Portuguese secondary schools and does not validate use in a college, another country, or consequential student decisions.

## 1. Introduction

Educational data mining explores patterns in student records to support research and learning. This project demonstrates the end-to-end software and machine-learning workflow while deliberately showing how the timing and availability of inputs change the prediction task. It is a classroom prototype, not a system for assigning grades or deciding what happens to individual students.

## 2. Problem statement

Can regression models estimate a student's final Portuguese-course grade from a small subset of earlier academic information, and how does held-out error change when first- and second-period grades become available?

## 3. Objectives

1. Prepare and document a public, attributed educational dataset.
2. Implement distinct early- and late-term model scenarios.
3. Compare multiple regression algorithms against a mean baseline.
4. Use cross-validation for model selection and a separate holdout for evaluation.
5. Present estimates, model comparisons, and limitations in a web app.
6. Keep user accounts and prediction history separate and provide CSV export.
7. Communicate privacy, applicability, and non-causal interpretation limits.

## 4. Dataset and attribution

The project uses 649 rows from the Portuguese-course file in the [UCI Student Performance dataset](https://archive.ics.uci.edu/dataset/320/student+performance), DOI [10.24432/C5TG7T](https://doi.org/10.24432/C5TG7T), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Attribution: UCI Machine Learning Repository; Cortez, P., & Silva, A. M. G. (2008), *Using data mining to predict secondary school student performance*, Proceedings of 5th Future Business Technology Conference. This project's CSV is an adapted subset of the original: it retains studytime, failures, absences, G1, G2, and G3 and omits demographic and family attributes. See the [dataset card](DATASET_CARD.md).

**Applicability warning:** source records describe two Portuguese secondary schools. They do not represent this project's college students.

## 5. Methodology

### 5.1 Prediction target and features

The source target `G3` is the final Portuguese subject grade from 0 to 20. The app preserves that scale for model evaluation and also displays `G3 × 5` as a 0–100 visualization.

| Scenario | Inputs | Intended timepoint |
|---|---|---|
| Early | Weekly study-time category, recorded past failures, absences | Before the first- and second-period grades are available |
| Late | Early inputs plus G1 and G2 | After two period grades are available |

The early and late metrics answer different questions and should not be compared as if they were the same forecasting setup.

### 5.2 Algorithms

- Mean `DummyRegressor` baseline
- Linear regression
- Random forest regression
- Gradient boosting regression

### 5.3 Evaluation

The script uses a fixed random 80/20 train/holdout split (`random_state=42`). Model selection uses shuffled five-fold cross-validation on the training portion and the candidate with the lowest average validation MAE. Final MAE, RMSE, and R² are computed on the held-out 20%. Values are in original grade points out of 20. Permutation feature importance is computed only on the holdout; it is descriptive, not causal.

## 6. Implementation architecture

The app uses a static HTML/CSS/JavaScript frontend served by FastAPI, Pydantic for request validation, scikit-learn for model training and inference, and SQLAlchemy over SQLite locally or PostgreSQL for hosted deployment. A training command saves the scenario models and evaluation JSON. Authenticated API routes support account creation, sign-in, score prediction, personal history, CSV download, and sign-out. The demo also includes a local-only, separately credentialed admin overview for inspecting registered demo accounts and saved estimates; it omits password hashes, salts, and session tokens and is not exposed for remote use. See the [architecture diagram](PROJECT_ARCHITECTURE.md).

## 7. Results

The included fixed-seed training run selected gradient boosting for the early scenario and linear regression for the late scenario. The values in this table are **reproducible demo results from this dataset split**, not externally validated performance.

| Scenario | Selected model by CV | Holdout MAE /20 | Holdout RMSE /20 | Holdout R² |
|---|---:|---:|---:|---:|
| Early (no G1/G2) | Gradient boosting | 2.249 | 2.903 | 0.136 |
| Late (G1/G2 included) | Linear regression | 0.746 | 1.155 | 0.863 |

**Interpretation:** Early-stage error is much higher and R² is low. Late-stage performance is substantially better, but this scenario includes grades that are strongly correlated with the final grade. This is not evidence that the app can accurately predict a university student's future score.

For all four model comparisons, CV values, feature importance values, and precise run metadata, see [`backend/ml/evaluation.json`](../backend/ml/evaluation.json) after training.

## 8. Responsible-use and privacy considerations

- Estimates are not grades or facts about an individual's ability or future.
- Do not use the app for grading, admissions, ranking, discipline, access to support, or any other consequential decision.
- The source and this dataset do not validate predictions for a college population.
- The public demo asks users to enter illustrative values only; do not input real student records.
- Passwords are hashed and sessions expire, but the application remains a coursework demo and has not undergone institutional privacy/security review.
- Feature sensitivity and importance are not causal explanations.

## 9. Limitations

1. Only 649 Portuguese-course records from two secondary schools are used.
2. The random holdout is from the same historical data source; there is no school-wise or time-wise external validation.
3. The three early features have limited predictive signal.
4. G1 and G2 provide strong information for the late scenario and can make its metric look much stronger.
5. A single split has uncertainty; results may vary across seeds or subgroups.
6. The public dataset's context, grading, language, and population differ from a modern college setting.
7. No causal inference, fairness certification, prospective validation, or deployment assessment is claimed.

## 10. Future work

- Obtain an institution-approved, de-identified university dataset with a documented target and consent/legal basis.
- Pre-register the prediction timepoint and avoid using information not available at that time.
- Validate on a separate institution or later academic cohort.
- Report uncertainty intervals and subgroup metrics with adequate sample sizes.
- Have students, faculty, privacy officers, and ethics reviewers assess intended use.
- Consider support-oriented user research without ranking or high-stakes automated decisions.

## 11. Conclusion

The project demonstrates a reproducible regression pipeline and a usable full-stack interface for two carefully separated prediction timepoints. Its main educational finding is that including G1/G2 changes task difficulty, while the early scenario remains weak. The implementation is suitable for academic demonstration and discussion of evaluation and limitations; it is not suitable for real student assessment.

## 12. References

1. Cortez, P., & Silva, A. M. G. (2008). *Using data mining to predict secondary school student performance.* Proceedings of 5th Future Business Technology Conference.
2. UCI Machine Learning Repository. *Student Performance.* DOI: [10.24432/C5TG7T](https://doi.org/10.24432/C5TG7T). License: CC BY 4.0.
3. scikit-learn documentation: [Model evaluation](https://scikit-learn.org/stable/modules/model_evaluation.html).
4. scikit-learn documentation: [Cross-validation](https://scikit-learn.org/stable/modules/cross_validation.html).

## Viva preparation: likely questions

**Why are there early and late models?** G1 and G2 are previous grades. The early model excludes them; the late model includes them and answers a different question.

**Why not say the model is 86% accurate?** R²=0.863 is one held-out split on a specific historical dataset. It is not a percentage of accuracy, nor evidence of transfer to this college.

**What does MAE 0.746 mean?** On this holdout, the late model's mean absolute error was about 0.746 source grade points on the 0–20 scale.

**What does feature importance mean here?** It describes how the fitted model's holdout MAE changes after shuffling a feature. It is not causal evidence.

**What would be needed for real use?** An approved representative university dataset, privacy/ethics review, time-aware and external validation, fairness and calibration analysis, security review, uncertainty reporting, and human governance. This prototype does not meet those requirements.

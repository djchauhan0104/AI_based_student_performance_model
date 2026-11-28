# Dataset card: UCI Student Performance (Portuguese course)

## Summary

This project uses a reduced, de-identified feature subset of the Portuguese-language course data in the UCI Student Performance dataset. The source describes students at two Portuguese secondary schools. It is not a university/college dataset and is not representative evidence for another country, institution, or current student population.

## Source, license, and attribution

- **Dataset record:** [UCI Machine Learning Repository, Student Performance](https://archive.ics.uci.edu/dataset/320/student+performance)
- **DOI:** [10.24432/C5TG7T](https://doi.org/10.24432/C5TG7T)
- **Source file:** `student-por.csv`, 649 records, semicolon-delimited.
- **License:** [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/).
- **Attribution:** UCI Machine Learning Repository; Cortez, P., & Silva, A. M. G. (2008), *Using data mining to predict secondary school student performance*, Proceedings of 5th Future Business Technology Conference.
- **Adaptation in this project:** The source file was reduced to `studytime`, `failures`, `absences`, `G1`, `G2`, and `G3`; columns were renamed to `studytime`, `failures`, `absences`, `g1`, `g2`, and `final_grade`. Demographic, family, health, social, and school-identifying attributes are not included in the model input file. This reduction and column renaming are changes under CC BY 4.0.

## Intended use

Coursework demonstration of regression, train/test splitting, cross-validation, model comparison, prediction sensitivity, and responsible communication of model limitations.

## Excluded uses

Do not use the estimates to assign or change real grades, rank or admit students, allocate support, discipline students, or make other consequential decisions. This project has no validated transfer to a student's institution.

## Target and features

The original target **G3** is the final subject grade on a 0–20 scale. The project keeps this target as `final_grade` for training and displays a rescaled estimate (`G3 × 5`) on a 0–100 screen for readability.

The **early scenario** uses:

- `studytime`: source's ordinal weekly study-time category, 1–4 (less than 2 hours; 2–5; 5–10; more than 10 hours).
- `failures`: source-coded count of past class failures (0–3 in this file).
- `absences`: source-recorded absences.

The **late scenario** adds:

- `g1`: first-period grade, 0–20.
- `g2`: second-period grade, 0–20.

UCI explicitly notes that G1 and G2 strongly correlate with G3. Thus, the late model answers a different and easier question; it must not be presented as an early-warning estimate.

## Known limitations and bias considerations

- The dataset is historical and comes from only two Portuguese secondary schools.
- A random holdout from this same source does not establish accuracy on another school, year, country, age group, or university.
- The target concerns Portuguese secondary-school subject grades, not college GPA or a score at this institution.
- The early estimate has limited signal in this selected feature subset and has higher error than the late estimate.
- The reported holdout is one split, so its metrics have sampling uncertainty. Cross-validation is run on the training partition to select a model, not to prove external validity.
- Feature what-if comparisons change one input to its training-set median while holding all other inputs fixed. They are model sensitivities, not causal effects, and are not additive.
- The retained fields still describe individuals' prior academic outcomes and attendance. Use only example values in the public demo.

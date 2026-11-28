# Dataset provenance and attribution

`students.csv` is a de-identified, reduced feature subset of the Portuguese-language course file in the UCI Student Performance dataset:

- **Source:** [UCI Machine Learning Repository — Student Performance](https://archive.ics.uci.edu/dataset/320/student+performance)
- **DOI:** [10.24432/C5TG7T](https://doi.org/10.24432/C5TG7T)
- **Source file:** `student-por.csv` (649 rows)
- **License:** [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/)
- **Citation:** Cortez, P., & Silva, A. M. G. (2008). *Using data mining to predict secondary school student performance.* Proceedings of 5th Future Business Technology Conference.
- **Changes made:** retained only `studytime`, `failures`, `absences`, `G1`, `G2`, and `G3`; renamed these columns to lowercase/descriptive names. The target `final_grade` corresponds to source `G3`.

The original records concern secondary-school students in two Portuguese schools, not university students. They must not be presented as representative of this project's college, institution, country, or current student population. The original source reports that earlier grades G1/G2 are strongly correlated with G3. The late-term model uses those earlier grades; the early model excludes them. Both are retrospective educational research demonstrations, not suitable for grading, admissions, student placement, or intervention decisions.

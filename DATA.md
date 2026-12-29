# Data card • Portuguese language course

## Source and licence

Paulo Cortez (2008). [Student Performance](https://doi.org/10.24432/C5TG7T). UCI Machine Learning Repository. [Dataset 320 and variable definitions](https://archive.ics.uci.edu/dataset/320/student+performance) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

The [project extract](student_portuguese.csv) adapts the original under CC BY 4.0. It keeps nine columns of the Portuguese language file, reorders them, validates codes, standardizes labels and switches from semicolon to comma delimiters. All 649 observations remain. Credit for the source data belongs to Paulo Cortez. The analysis and its interpretations are independent of the dataset creator and UCI.

Cortez and Silva's 2008 paper, *Using Data Mining to Predict Secondary School Student Performance*, describes the binary grade cutoff used here. The [UCI record](https://archive.ics.uci.edu/dataset/320/student+performance) links the original paper. This study uses a smaller feature set and a different validation design, so its scores cannot reproduce the paper's experiments.

## Sampling and privacy

The data combine school reports and questionnaires from two Portuguese secondary schools. Each observation belongs to the Portuguese language course. The mathematics file may overlap with this cohort, so the analysis neither joins nor stacks the courses. Neither school represents a national sample. The sample offers no evidence about students in India or about a future cohort.

The projection drops 24 of 33 source fields, including age, sex, family circumstances, parents' jobs, health, alcohol use and earlier grades. There are no names, contact details, student identifiers or private school records. School codes are public and serve only for aggregate comparisons. Some combinations remain rare. The reduced extract is linkable to the public source, so do not combine it with external records or attempt re-identification. The published results contain aggregate summaries and one invented example. The dashboard has no roster, upload or individual scoring workflow.

## Data dictionary

| Field | Source meaning and allowed values | Use |
|---|---|---|
| `school` | GP or MS, the two school codes | Compare performance across school contexts |
| `studytime` | Weekly study band, 1 below two hours, 2 two to five, 3 five to ten, 4 over ten | Predictor and descriptive grouping |
| `failures` | Recorded prior class failure code, observed 0–3 | Indicator of any prior failure |
| `traveltime` | Journey band, 1 below 15 minutes, 2 15–30, 3 30–60, 4 over 60 | Ordered predictor |
| `higher` | Intends to pursue higher education, yes or no | Predictor |
| `internet` | Home internet access, yes or no | Predictor |
| `activities` | Extracurricular participation, yes or no | Predictor |
| `absences` | Recorded school absence count, allowed 0–93, observed 0–32 | Descriptive analysis only |
| `G3` | Final course grade on a 0–20 scale, observed 0–19 | Outcome and descriptive analysis |

Band labels follow UCI's descriptions. The source does not resolve every shared boundary between adjacent bands. We use the recorded bands and never infer exact hours or minutes. The UCI prose about the upper failure code is ambiguous. The model distinguishes zero from any positive value without assigning a precise count to the highest code.

The final grade defines the binary outcome. A grade of 10 is in the higher group. Absences are counts without a denominator or dated observation window. They cannot be converted to attendance rates or treated as evidence of disengagement. The files cannot establish that the six model inputs were all available before a specific prediction date.

## Audit trail

1. Download [UCI's public archive](https://archive.ics.uci.edu/static/public/320/student+performance.zip) outside the repository. Use the outer download, which contains `student.zip`.
2. Install the packages listed in the README. Run `python prepare.py "/path/to/student+performance.zip"` from the project root.
3. The importer checks SHA-256 at each stage and reads just `student.zip` → `student-por.csv` in memory. It skips the old archive and all other files. It parses the nine permitted fields and verifies the exact exported bytes. An existing, different file is left untouched.
4. Run `python study.py --db study.sqlite` with a fresh database path. The same analysis can run in memory with `python study.py`. Run `python -m unittest discover -v` to check the projected source, split, statistical summaries and model outputs.

| Object | SHA-256 |
|---|---|
| Outer UCI download | `82ae9d66437b9808df42e8c89d2bb179c46e9cfbcf06f38abc1d20b3b747e177` |
| Nested ZIP | `4f671ae4598c20bb4e64de0f65931c98a609a52e383604e2601bd8f7e3822427` |
| Portuguese source CSV | `a7594a11d7771c0efe1a740824e0e833da9c4cad07c39a9766a874575563fb3f` |
| Nine-column extract | `1e4fea6efb7589b589c36b6cdfcf9a25f8d1da64a2ae8a16815b04759904da8a` |

The extract has **zero missing cells** and **97 repeated combinations** beyond their first occurrence. Different people can share the same nine codes. Removing those combinations would change the frequency distribution without establishing that any person was counted twice. The split uses disjoint source positions. The reduced fields alone cannot verify identity or independence.

Fifteen final grades are zero. They fall inside the published range, so they remain in the main analysis. A sensitivity check in [the report](REPORT.md) shows how the rank correlations change if those rows are excluded. We do not assign a reason for a zero.

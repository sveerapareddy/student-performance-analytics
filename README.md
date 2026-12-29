# Student Performance and Educational Risk Analytics Platform

[**Open the dashboard**](https://sravani-student-performance.streamlit.app/) · [Research report](REPORT.md) · [Jupyter notebook](Study.ipynb) · [Data and licence](DATA.md) · [Interview guide](INTERVIEW.md)

**What would an educator miss by relying on a grade prediction alone?** In a test set of 130 course records, the selected model identified **9 of the 20** final grades below 10/20. It missed 11. A simple rule that always predicted the more common outcome achieved 84.6% accuracy while missing all 20.

This research prototype explores study habits, absences and grades in two Portuguese secondary schools. Its goal is to make the consequences of prediction errors visible before anyone considers using a model to guide outreach.

[![Overview of final grades and study-time groups across 649 Portuguese-language course records](screenshots/overview.png)](https://sravani-student-performance.streamlit.app/)

[Models](screenshots/models.png) · [Audit](screenshots/audit.png) · [Mobile](screenshots/mobile.png)

## Three questions to explore

1. **How do study habits relate to grades?** In **Overview**, switch between study time and absences. Of 212 records in the lowest study-time band, 50 had a grade below 10. In the highest band, 2 of 35 did. The groups differ in size and may differ in other ways. The comparison cannot establish that more study time caused higher grades.
2. **How many extra reviews would a lower threshold require?** In **Models**, select logistic regression and move the cutoff from 0.50 to 0.30. The number of records flagged rises from 25 to 64. Reviewing 39 additional records would identify seven more below-cutoff grades. The data cannot tell us how many learners would benefit.
3. **Do errors differ across schools?** In **Audit**, compare recall of 5/7 at one school with 4/13 at the other. Small counts make both estimates uncertain. Explore feature importance and see how an invented example produces a model score.

## Model comparison

The analysis reserves 130 records for testing and uses five stratified folds on the remaining 519 to select a model by mean F1. The positive outcome is a final grade below 10. Test metrics use the same 0.50 score threshold throughout.

| Model | Training CV F1 | Test precision | Test recall | Test F1 |
|---|---:|---:|---:|---:|
| Majority baseline | 0.000 | Undefined | 0.000 | 0.000 |
| **Logistic regression** | **0.538** | 0.360 | 0.450 | 0.400 |
| Decision tree | 0.487 | 0.458 | 0.550 | 0.500 |
| Random forest | 0.492 | 0.429 | 0.450 | 0.439 |

Logistic regression led during cross-validation. The decision tree scored higher on the test set. Keeping the original choice preserves the separation between selection and evaluation. The baseline never predicted a positive outcome, so its precision has a zero denominator.

See the [full report](REPORT.md) for Spearman correlations, bootstrap intervals, confusion counts, permutation importance and the school-level audit. [Inspect the computed results](results.json).

## Architecture

```mermaid
flowchart TD
    A["UCI Portuguese course data"] --> B["Select nine fields and verify checksums"]
    B --> C["Validate 649 rows with pandas and SQLite"]
    C --> D["SQL summaries and SciPy rank correlations"]
    C --> E["Stratified split, training folds and held-out evaluation"]
    E --> F["Error analysis, feature importance and school audit"]
    D --> G["Aggregate results and one synthetic example"]
    F --> G
    G --> H["Streamlit and Plotly dashboard"]
```

[The importer](prepare.py) creates the reduced [CSV](student_portuguese.csv). [The analysis](study.py) runs the [SQL schema and views](study.sql), fits the scikit-learn models and writes a results snapshot. [The app](app.py) checks that the snapshot matches the CSV checksum before rendering [the charts](charts.py). Changing a dashboard control displays precomputed comparisons without retraining a model.

## Run locally

Use Python 3.12 with SQLite 3.37 or newer. The public extract and computed results are included.

```sh
git clone https://github.com/sveerapareddy/student-performance-analytics.git
cd student-performance-analytics
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -v
python -m streamlit run app.py
```

On Windows, use `py -3.12 -m venv .venv` and activate with `.venv\Scripts\Activate.ps1` in PowerShell.

The [analysis tests](test_study.py) refit the models and compare key metrics with the saved results. They also check the input fields, grade cutoff, split boundaries and error counts. To save a separate reproduction, use fresh output paths.

```sh
python study.py --db study.sqlite --out reproduced.json
```

To run the notebook, install JupyterLab with `python -m pip install jupyterlab` in the same environment, then run `python -m jupyter lab Study.ipynb`. The [data card](DATA.md) explains how to recreate the CSV from the original UCI archive.

## Responsible use

- **Scope.** The outcome measures grades. Disengagement, dropout and need for support are unobserved. Two schools in Portugal cannot establish performance in a different region or a future cohort.
- **Timing.** Earlier grades and full-course absence counts stay out of the six model inputs. School is reserved for comparison. The available dates do not establish that all inputs were known early enough for an intervention.
- **Use.** The dashboard provides aggregate exploration with no student lookup, uploads or individual scoring. Never use it to determine grades, eligibility, discipline or access to support. A practical follow-up would test voluntary study sessions open to everyone and measure participation and learning separately.

[Project requirements](SCOPE.md) · [Paulo Cortez, Student Performance (2008), UCI Machine Learning Repository](https://doi.org/10.24432/C5TG7T) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The adapted extract retains nine of the original 33 fields and preserves all 649 course records.

**[Sravani Veerapareddy](https://github.com/sveerapareddy)** · Independent educational research prototype developed with AI assistance for implementation, analysis, testing and documentation.

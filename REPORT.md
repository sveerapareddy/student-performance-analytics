# What would a grade model miss?

**An exploratory study of 649 Portuguese language course records**  
Sravani Veerapareddy · Independent portfolio research with AI assistance in implementation, analysis and documentation

[Source and data audit](DATA.md) · [Notebook](Study.ipynb) · [Computed results](results.json) · [SQL](study.sql)

## Abstract

Using final grades from two schools, this study asks whether recorded study habits and absences relate to grades, and whether six background and school variables distinguish grades below 10 out of 20. The model selected by cross-validation found **9 of 20** below-cutoff outcomes on a held-out sample. It missed 11 and generated 16 false positives. The results support testing a broadly available study programme with voluntary check-ins. They do not justify allocating services by model score.

## 1. Cohort and research design

The [UCI Student Performance dataset](https://doi.org/10.24432/C5TG7T) contains school records and questionnaire responses from Portugal. We use only the Portuguese language course to avoid cross-course overlap. The 649 grades have a mean of **11.91** and a median of **12**. The analysis defines a positive outcome as a recorded final grade below 10. Exactly **100 of 649** meet that definition (15.4%). The outcome measures grades. Neither disengagement nor dropout is a measured label.

Pandas validates the approved fields. SQLite checks their domains, computes the outcome and produces the grouped summaries. Invalid codes stop the build. All 649 observations remain, including 15 zero grades and 97 rows sharing a reduced combination with an earlier row. [The data card](DATA.md) explains these choices.

## 2. Study time and absence patterns

| Weekly study band | Records | Mean grade / 20 | Below 10 | Share |
|---|---:|---:|---:|---:|
| Under 2 hours | 212 | 10.84 | 50 | 23.6% |
| 2–5 hours | 305 | 12.09 | 41 | 13.4% |
| 5–10 hours | 97 | 13.23 | 7 | 7.2% |
| Over 10 hours | 35 | 13.06 | 2 | 5.7% |

The lowest and highest study bands differ by 17.9 percentage points in the share below 10. Only 35 observations fall in the highest band. The mean grade changes little between the two highest bands. Treating each additional hour as equally beneficial would go beyond these data.

| Recorded absences | Records | Mean grade / 20 | Below 10 | Share |
|---|---:|---:|---:|---:|
| 0 | 244 | 12.04 | 34 | 13.9% |
| 1–5 | 234 | 12.06 | 32 | 13.7% |
| 6–10 | 122 | 11.85 | 22 | 18.0% |
| 11 or more | 49 | 10.65 | 12 | 24.5% |

The first two absence bands have similar means. Higher absence counts accompany lower grades in this sample, but the data give no reason for a missed class. The absence bands are a descriptive grouping chosen for this display.

### Rank correlations with final grade

| Variable | Spearman ρ | 95% bootstrap interval | Approximate two-sided p | ρ without 15 zero grades |
|---|---:|---:|---:|---:|
| Study-time band | +0.275 | +0.200 to +0.346 | 1.06 × 10⁻¹² | +0.264 |
| Recorded absences | −0.159 | −0.237 to −0.081 | 4.99 × 10⁻⁵ | −0.214 |

Spearman correlation compares ranks and gives tied values their average rank. The study bands have unequal widths, so ranks avoid assigning each band an invented number of hours. Intervals use the 2.5th and 97.5th percentiles of 2,000 paired row resamples with seed 42. SciPy supplies approximate two-sided p-values for zero rank correlation. These exploratory comparisons have no multiple-testing adjustment. Resampling rows ignores within-school dependence, and two schools provide little information about school-level variation. The intervals can understate uncertainty.

Both relationships retain their direction without zero grades. Earlier learning, resources, school context and self-report error may affect the relationships. The study does not establish that an intervention changing study hours or attendance would change grades.

## 3. Prediction experiment

**Partition.** A stratified 80/20 split with seed 42 reserved 130 observations, including 20 positives. The other 519 observations, including 80 positives, supplied five shuffled stratified training folds. Each candidate used the same folds. No hyperparameters were tuned on the holdout. This tests another sample from the same two schools. It provides no temporal or new-school validation.

**Features.** Study-time band, travel-time band, prior failure indicator, higher education plans, extracurricular participation and home internet access. The two ordered bands enter as integer codes, so the logistic model assumes equal changes in log-odds between adjacent bands. Binary fields use zero and one. Schools are reserved for auditing. Earlier grades G1 and G2 are closely related to the final grade, and full-course absences may include future information. All three are excluded. The timing of the remaining questionnaire answers is insufficiently precise to claim an early warning system.

**Candidates.** The baseline always chooses the training majority. The other models use inverse class-frequency weights within each fit. Logistic regression uses a training-fold standardizer and L2 regularization with C = 1. The decision tree has maximum depth 3 and a minimum of 12 records per leaf. The random forest uses 200 trees, maximum depth 6 and a minimum of 5 per leaf. Tree randomness uses seed 42.

**Selection.** The comparison uses a fixed positive-class score threshold of 0.50, including ties. Training-fold mean F1 determines model selection. F1 gives precision and recall equal weight in a harmonic mean. This is an illustrative convention. It does not define the cost of missing someone or offering unnecessary support. Class weighting changes the scores, which have no calibration guarantee.

## 4. Model comparison

| Model | CV F1 ± fold SD | Precision | Recall | F1 | Accuracy | Average precision |
|---|---:|---:|---:|---:|---:|---:|
| Majority baseline | 0.000 ± 0.000 | — | 0.000 | 0.000 | **0.846** | 0.154 |
| **Logistic regression** | **0.538 ± 0.083** | 0.360 | 0.450 | 0.400 | 0.792 | 0.357 |
| Decision tree | 0.487 ± 0.152 | **0.458** | **0.550** | **0.500** | 0.831 | 0.369 |
| Random forest | 0.492 ± 0.067 | 0.429 | 0.450 | 0.439 | 0.823 | **0.377** |

Only the CV column uses the training folds. All other columns describe the same 130 held-out observations. Fold standard deviation measures variation across folds. It is not a confidence interval. The majority baseline issues no positive predictions, so its precision is undefined. The comparison code assigns it zero for numeric scoring. Average precision summarizes the precision–recall ranking across score thresholds.

Logistic regression led during training. The decision tree had the highest holdout F1. Switching the selection after seeing those results would use the test data for model selection. The results remain a descriptive comparison on a single split. One additional detected positive would shift recall by five percentage points.

### Held-out counts for the selected model

| Recorded outcome | Score ≥ 0.50 | Score < 0.50 | Total |
|---|---:|---:|---:|
| Grade below 10 | 9 | 11 | 20 |
| Grade 10 or above | 16 | 94 | 110 |
| Total | 25 | 105 | 130 |

Precision is 9/25 = 36%. Recall is 9/20 = 45% with a 95% Wilson interval of 25.8–65.8%. Eleven of the 20 lower grades would be overlooked if a fixed score controlled access to support. The 16 other flagged observations have grades at or above 10. That label tells us nothing about whether they would benefit from support.

### Workload sensitivity

| Score threshold | Records flagged | Below 10 detected | Other flags | Missed | Recall |
|---|---:|---:|---:|---:|---:|
| 0.30 | 64 | 16 | 48 | 4 | 80% |
| 0.50 | 25 | 9 | 16 | 11 | 45% |
| 0.70 | 17 | 7 | 10 | 13 | 35% |

Moving from 0.50 to 0.30 would mean 39 more reviews for seven additional below-cutoff outcomes. The comparison illustrates a capacity trade-off on historical data. A future study should set any decision rule independently, with educators, then evaluate it on new data.

## 5. Explanations and school audit

For each of the three trained classifiers, shuffling one held-out feature 20 times measures how much average precision changes. For logistic regression, shuffling the prior-failure indicator reduced average precision by 0.130 on average, followed by higher education plans at 0.077. The reported standard deviations describe shuffle variation only.

Study time illustrates the distinction between association and prediction. Its positive rank correlation with grades describes the full cohort. In the selected model, shuffling study time actually improved average precision by 0.042 on average on this small holdout. Correlated inputs, chance and poor generalization can all contribute. A negative permutation value offers no reason to discourage studying.

**A worked example.** The notebook uses an invented combination with study band 2, travel band 1, no prior failure, higher education plans, home internet access and no extracurricular activity. Adding the six standardized contributions to the intercept of −0.427 gives −0.907. The logistic transformation yields a score of 0.288. This checks the arithmetic of a weighted classifier. It does not mean a person has a 28.8% chance of a low grade.

| School | Holdout n | Recall | 95% Wilson interval | False positive rate |
|---|---:|---:|---:|---:|
| GP | 84 | 5/7 = 71.4% | 35.9–91.8% | 7/77 = 9.1% |
| MS | 46 | 4/13 = 30.8% | 12.7–57.6% | 9/33 = 27.3% |

School was excluded from training, yet error rates differ. The full cohort's share below 10 is 7.6% at GP and 30.1% at MS. Available features may encode school context and socioeconomic opportunity. The small denominators and overlapping intervals limit interpretation. This exercise cannot establish fairness, discrimination or differences in teaching quality. The projected data cannot audit unobserved groups.

## 6. What an educator could test

1. **Offer an optional study-planning workshop to everyone.** Include short practice routines and materials usable offline. Compare take-up and later completion using aggregate counts with clear denominators. Wider access avoids relying on a model that missed more than half the lower grades.
2. **Offer voluntary catch-up sessions after missed lessons.** Ask learners which obstacles matter before assuming a reason for absence. Count the share completing a missed task within a predefined period.
3. **Evaluate the offer prospectively.** Define outcomes, access protections and review effort up front. If appropriate and approved, compare alternative outreach methods with the same basic support available to everyone. Measure participation and learning separately. Avoid automated eligibility, grading or disciplinary decisions.

Reproduction uses [study.py](study.py), [study.sql](study.sql) and [results.json](results.json). The source audit and all assumptions needed to rerun the study are in [DATA.md](DATA.md).

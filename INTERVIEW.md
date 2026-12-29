# Explain the study in your own words

## A one-minute introduction

> My question was practical. If an educator relied on a grade model alone, who might miss an offer of help? I explored 649 public course records from two schools in Portugal. I kept earlier grades and full-course absence counts out of the model to reduce the chance of using information that arrives too late. Logistic regression did best across the training folds. On 130 held-out observations, it identified nine of the twenty grades below ten. It missed eleven. That is why I would test an optional study programme open to everyone and measure participation and learning separately.

Use this as a starting point. Explain which parts you reviewed, ran or changed yourself. AI assisted with implementation, analysis and documentation. Avoid claiming independent development or a real school implementation.

## Demonstrate the result in three steps

1. **Start with the study-time bands.** In the lowest band, 50 of 212 grades were below 10. In the highest band, only 2 of 35 were below 10. Explain why the smaller group's percentage is sensitive to a few observations.
2. **Compare the models.** The majority baseline gets 110 of 130 right by always predicting the more common outcome. It misses all 20 lower grades. Show the selected model's errors before discussing its accuracy.
3. **Inspect the trade-off.** At a threshold of 0.50, 25 records are flagged. At 0.30, 64 are flagged. Those extra 39 reviews catch seven more below-cutoff outcomes and introduce 32 more false positives. This is an illustration of staff workload. It gives no estimate of how many learners would benefit.

## Questions worth rehearsing

### Why study Portuguese data if your experience is in India?

The public UCI dataset has documented variables, clear reuse rights and enough detail to learn model evaluation without private government records. Schools, grading systems and student experiences differ. Applying these findings in Andhra Pradesh would require separate research with local partners and appropriate protections.

### What is the outcome?

A final grade from 0 to 9 is the positive class. A grade from 10 to 20 is the other class. A lower grade reveals neither the reason for the result nor whether a learner is disengaged.

### What is data leakage?

A model can appear useful if its inputs contain information unavailable at the time a prediction would be needed. G1 and G2 are earlier grades during the same year. Full-course absences could include events after a hypothetical check-in. None enters the predictors. The source does not establish a precise timestamp for every remaining field, so this remains a retrospective experiment.

### How did you clean the data?

Pandas checks the allowed fields, standardizes yes/no codes and rejects missing or invalid values. SQL repeats the domain checks and derives the cutoff. There were 97 repeated combinations of the nine retained values. Two people could share those values, so deleting them would be unjustified. Source position is used only to reproduce the split.

### Why Spearman correlation?

The study categories have different widths. Spearman correlation compares the ordering of study bands and grades without pretending that each step means the same number of hours. The observed positive association of about 0.275 is modest. It cannot tell us what would happen if someone studied one extra hour.

### What is a bootstrap interval?

Repeatedly draw 649 rows with replacement, keeping each pair of values together. Recalculate the correlation each time. Here the middle 95% of 2,000 estimates gives a rough interval. It assumes independent rows and may understate uncertainty when learners share schools.

### How do the three models differ?

| Model | What it learns | One limitation |
|---|---|---|
| Logistic regression | Adds weighted, standardized inputs and converts the sum into a score between zero and one | Ordered bands make a linearity assumption in the log-odds |
| Decision tree | Splits observations by a series of if/then rules | Small changes to the training set can change the splits |
| Random forest | Averages scores from many trees trained with resampling and feature variation | Harder to explain as one rule |

Training gives the less common class more weight. This can help recover positives, but the scores should not be presented as individual probabilities.

### What is stratified cross-validation?

Set aside 130 records. Divide the other 519 into five parts with similar proportions below the cutoff. Train on four parts and evaluate on the fifth, rotating until each part has been the validation sample. Compare mean F1. Refit each model on all 519 training rows before evaluating the holdout.

### Which model performed best?

Specify the metric and the sample. Logistic regression had the highest mean training-fold F1 at 0.538. The decision tree had the highest holdout F1 at 0.500. The random forest had the highest holdout average precision at 0.377. Keeping the original selection protects the holdout from becoming another tuning set.

### Can you calculate precision, recall and F1 without code?

From the logistic model's confusion matrix, there were nine true positives, sixteen false positives and eleven false negatives.

- **Precision** asks how many flagged observations were actually below 10. The answer is 9 ÷ 25 = 36%.
- **Recall** asks how many below-10 observations were caught. The answer is 9 ÷ 20 = 45%.
- **F1** combines both measures. Twice the true positives divided by twice the true positives plus the two error counts gives 18 ÷ 45 = 0.40.

### What does feature importance tell you?

Shuffle values in one column, retain the other columns and recalculate average precision. The larger the decrease, the more that model relied on the feature for that sample. Previous failure mattered most for logistic regression by this measure. A high importance value does not establish causation.

### Did the model perform equally well across schools?

Recall was 5 of 7 at one school and 4 of 13 at the other. The small denominators make those rates uncertain. Removing school from training cannot remove every proxy for school context. The analysis cannot establish fairness.

## Hands-on checks

Open [Study.ipynb](Study.ipynb) and run the cells in order. Then try these exercises.

- In the SQL grouping query, filter to `WHERE dimension = 'absences'` before ordering. Check that the counts sum to 649.
- In the workload table, compare 0.50 with 0.70. Eight fewer records would be reviewed and two additional lower grades missed.
- Explain why the prior-failure feature can be useful for ranking without being a reason to deny a learner support.

If a question calls for an answer beyond the data, say which evidence would be needed. A new school and a later cohort would test transfer. A prospective comparison of outreach strategies would address effectiveness.

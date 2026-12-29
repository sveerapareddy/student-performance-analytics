# Research design

**Question** — What can two schools’ historical course data tell us about study habits and performance, and how often would a model overlook lower final grades?

The unit is a Portuguese-language course record. Use one subject to avoid double counting students across courses. Define the study outcome as a final grade below 10/20. This is an analytic cut-off. There is no direct measure of dropout or disengagement.

| Requirement | How to verify |
|---|---|
| Trace and minimise | Reproduce nine allowed columns from the licensed UCI archive. Validate domains and the number of observations. |
| Explore patterns | Show group sizes, grade distributions and rank associations with uncertainty. Treat full-year absences as retrospective. |
| Evaluate prediction | Compare a majority baseline with three classifiers. Keep earlier grades, school identity and absences out of the feature set. Select a model by training-fold F1 before inspecting held-out results. |
| Explain limitations | Report missed cases, false positives, group counts, uncertainty, feature sensitivity and an explicitly synthetic example. |
| Demonstrate responsible use | Offer aggregate exploration and a hypothetical support pilot. No upload, person lookup, real-life scoring, allocation or eligibility decisions. |

The application is a descriptive research prototype. A useful pilot would need local validation, consent and independent educational oversight.

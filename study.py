"""Reproduce aggregate analysis from the minimized UCI Portuguese language data."""

import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, confusion_matrix, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "student_portuguese.csv"
COLUMNS = "school studytime failures traveltime higher internet activities absences G3".split()
NUMERIC = {"studytime": (1, 4), "failures": (0, 3), "traveltime": (1, 4),
           "absences": (0, 93), "G3": (0, 20)}
BINARY = ["higher", "internet", "activities"]
FEATURES = {
    "studytime": "Weekly study time",
    "failures": "Any prior failure",
    "traveltime": "Travel time",
    "higher": "Higher education plans",
    "internet": "Internet at home",
    "activities": "Extracurricular activities",
}
LEVELS = {
    "studytime": {1: "<2 hours", 2: "2–5 hours", 3: "5–10 hours", 4: ">10 hours"},
    "absences": {0: "0", 1: "1–5", 2: "6–10", 3: "11+"},
    "schools": {"GP": "GP", "MS": "MS"},
}
SEED = 42
CUTOFF = 10
THRESHOLD = 0.5
BASELINE = "Majority baseline"


def validate(raw):
    """Reject unexpected fields and malformed categories instead of filling them."""
    if list(raw.columns) != COLUMNS or len(raw) != 649:
        raise ValueError("Expected exactly the nine approved fields and 649 records.")
    clean = raw.copy()
    if clean.isna().any().any():
        raise ValueError("This source should have no missing entries.")
    for name, (low, high) in NUMERIC.items():
        s = pd.to_numeric(clean[name], errors="raise")
        if not (s.between(low, high) & s.mod(1).eq(0)).all():
            raise ValueError(f"Invalid integer code in {name}.")
        clean[name] = s.astype("int64")
    for name in ["school", *BINARY]:
        text = clean[name].astype(str).str.strip()
        text = text.str.upper() if name == "school" else text.str.lower()
        expected = set(LEVELS["schools"]) if name == "school" else {"yes", "no"}
        if set(text) != expected:
            raise ValueError(f"Unexpected or missing category in {name}.")
        clean[name] = text
    return clean


def build_db(data):
    """Create a new private SQLite connection and cross-check the SQL label."""
    clean = validate(data)
    db = sqlite3.connect(":memory:")
    try:
        db.executescript((ROOT / "study.sql").read_text(encoding="utf-8"))
        clean.to_sql("course", db, if_exists="append", index=False)
        check = pd.read_sql_query("SELECT * FROM outcomes ORDER BY position", db)
        if not np.array_equal(check.below_cutoff, (clean.G3 < CUTOFF).astype(int)):
            raise ValueError("SQL and Python definitions of the outcome disagree.")
        return db
    except Exception:
        db.close()
        raise


def summarize(db):
    result = {}
    rows = pd.read_sql_query("SELECT * FROM outcomes ORDER BY position", db)
    profiles = pd.read_sql_query("SELECT * FROM group_profiles ORDER BY dimension, category", db)
    for name, labels in LEVELS.items():
        group = profiles.loc[profiles.dimension == name].copy()
        group["label"] = group.category.map(labels)
        if group.label.isna().any() or group.n.sum() != len(rows):
            raise ValueError("Missing or inconsistent profile labels.")
        result[name] = group[["label", "n", "mean_grade", "positive", "rate"]].to_dict("records")
    counts = dict(db.execute("SELECT grade, n FROM grade_distribution"))
    result["grades"] = [{"grade": g, "n": counts.get(g, 0)} for g in range(21)]
    result.update(n=len(rows), positive=int(rows.below_cutoff.sum()), cutoff=CUTOFF,
                  mean_grade=float(rows.G3.mean()), median_grade=float(rows.G3.median()),
                  mean_absences=float(rows.absences.mean()), zero_grades=int(rows.G3.eq(0).sum()),
                  duplicates=int(rows[COLUMNS].duplicated().sum()))
    return rows, result


def association(rows, name, draws=2000):
    """Spearman rank association with a paired percentile bootstrap interval."""
    x, y = rows[name].to_numpy(), rows.G3.to_numpy()
    est = stats.spearmanr(x, y)
    rng = np.random.default_rng(SEED)
    sample = []
    for start in range(0, draws, 100):
        ix = rng.integers(0, len(y), (min(draws - start, 100), len(y)))
        a, b = (stats.rankdata(v[ix], axis=1) for v in (x, y))
        a -= a.mean(axis=1, keepdims=True)
        b -= b.mean(axis=1, keepdims=True)
        sample.extend((a * b).sum(axis=1) / np.sqrt((a*a).sum(axis=1) * (b*b).sum(axis=1)))
    lo, hi = np.quantile(sample, [.025, .975])
    observed = rows.loc[rows.G3 > 0]
    return dict(variable=name, rho=float(est.statistic), p=float(est.pvalue),
                low=float(lo), high=float(hi),
                rho_without_zeros=float(stats.spearmanr(observed[name], observed.G3).statistic))


def predictors(rows):
    """A fixed allowlist blocks school, absences, grades and import order."""
    x = rows[list(FEATURES)].copy()
    x["failures"] = x["failures"].gt(0).astype(int)
    for field in BINARY:
        x[field] = x[field].eq("yes").astype(int)
    return x


def candidates():
    return {
        BASELINE: DummyClassifier(strategy="most_frequent"),
        "Logistic regression": make_pipeline(
            StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=1000)
        ),
        "Decision tree": DecisionTreeClassifier(
            max_depth=3, min_samples_leaf=12, class_weight="balanced", random_state=SEED
        ),
        "Random forest": RandomForestClassifier(
            n_estimators=200, max_depth=6, min_samples_leaf=5, class_weight="balanced",
            n_jobs=1, random_state=SEED
        ),
    }


def confusion(y, scores, threshold=THRESHOLD):
    tn, fp, fn, tp = map(int, confusion_matrix(y, scores >= threshold, labels=[0, 1]).ravel())
    return dict(threshold=threshold, tn=tn, fp=fp, fn=fn, tp=tp, flagged=tp+fp,
                precision=tp/(tp+fp) if tp+fp else 0.0, recall=tp/(tp+fn) if tp+fn else 0.0,
                f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0.0, accuracy=(tp+tn)/len(y))


def wilson(tp, fn):
    if not tp + fn:
        return dict(recall_low=None, recall_high=None)
    ci = stats.binomtest(tp, tp+fn).proportion_ci(method="wilson")
    return dict(recall_low=float(ci.low), recall_high=float(ci.high))


def audit(y, scores, school):
    groups = []
    for code in sorted(school.unique()):
        mask = school == code
        m = confusion(y[mask], scores[mask])
        if not m["flagged"]:
            m["precision"] = None
        pos = m["tp"] + m["fn"]
        neg = m["fp"] + m["tn"]
        if not pos:
            m["recall"] = None
        m.update(school=code, n=int(mask.sum()), positive=pos, fpr=m["fp"]/neg if neg else None,
                 **wilson(m["tp"], m["fn"]))
        groups.append(m)
    return groups


def shuffle_effects(model, x, y):
    imp = permutation_importance(model, x, y, n_repeats=20, random_state=SEED,
                                 scoring="average_precision", n_jobs=1)
    items = [dict(feature=f, label=FEATURES[f], mean=float(m), sd=float(s))
             for f, m, s in zip(x.columns, imp.importances_mean, imp.importances_std)]
    return sorted(items, key=lambda v: v["mean"], reverse=True)


def split(rows):
    return train_test_split(rows, test_size=.2, stratify=rows.below_cutoff, random_state=SEED)


def score_fold(estimator, x, y):
    """Apply the same threshold and precision convention to every fold."""
    values = confusion(y, estimator.predict_proba(x)[:, 1])
    return {metric: values[metric] for metric in ("precision", "recall", "f1")}


def worked_example(pipeline):
    """Decompose a fixed, invented feature vector. There is no scoring form."""
    # Ordered study and travel bands, any prior failure, and three binary codes.
    example = dict(studytime=2, failures=0, traveltime=1, higher=1, internet=1, activities=0)
    x = pd.DataFrame([example], columns=list(FEATURES))
    scaled = pipeline[0].transform(x)[0]
    weights = pipeline[-1].coef_[0]
    intercept = float(pipeline[-1].intercept_[0])
    contributions = {k: float(v) for k, v in zip(FEATURES, scaled * weights)}
    logit = intercept + sum(contributions.values())
    score = float(pipeline.predict_proba(x)[0, 1])
    if not np.isclose(score, 1 / (1 + np.exp(-logit))):
        raise ArithmeticError("Coefficient decomposition failed.")
    return dict(inputs=example, intercept=intercept, contributions=contributions,
                logit=logit, score=score, synthetic=True)


def fit_models(rows):
    train, holdout = split(rows)
    x, y = predictors(train), train.below_cutoff
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    estimators = candidates()
    results = []
    for name, model in estimators.items():
        cv = cross_validate(model, x, y, cv=folds, scoring=score_fold, error_score="raise")
        results.append(dict(name=name, cv_f1=float(cv["test_f1"].mean()),
                            cv_sd=float(cv["test_f1"].std(ddof=1)),
                            cv_precision=float(cv["test_precision"].mean()),
                            cv_recall=float(cv["test_recall"].mean()),
                            fold_f1=cv["test_f1"].tolist()))
    selected = max(results[1:], key=lambda r: r["cv_f1"])["name"]

    test_x, test_y = predictors(holdout), holdout.below_cutoff
    for r in results:
        model = estimators[r["name"]].fit(x, y)
        scores = model.predict_proba(test_x)[:, 1]
        r.update(confusion(test_y, scores))
        r.update(wilson(r["tp"], r["fn"]))
        r.update(auc=float(roc_auc_score(test_y, scores)),
                 average_precision=float(average_precision_score(test_y, scores)),
                 audit=audit(test_y, scores, holdout.school),
                 importance=shuffle_effects(model, test_x, test_y) if r["name"] != BASELINE else [],
                 thresholds=[confusion(test_y, scores, v) for v in (.3, .4, .5, .6, .7)])
    coefs = estimators["Logistic regression"][-1].coef_[0]
    return dict(train_n=len(train), test_n=len(holdout), train_positive=int(y.sum()),
                test_positive=int(test_y.sum()), selected=selected, models=results, threshold=THRESHOLD,
                synthetic_example=worked_example(estimators["Logistic regression"]),
                logistic_coefficients=[dict(feature=f, label=FEATURES[f], coefficient=float(c))
                                       for f, c in zip(x.columns, coefs)])


def run(db_path=None):
    """Return aggregates only. An optional output database must have a new path."""
    data = pd.read_csv(DATA)
    with closing(build_db(data)) as db:
        rows, summary = summarize(db)
        if db_path is not None:
            path = Path(db_path)
            path.touch(exist_ok=False)
            with closing(sqlite3.connect(path)) as output:
                db.backup(output)
    with threadpool_limits(limits=1):
        summary.update(fit_models(rows))
        summary["correlations"] = [association(rows, f) for f in ("studytime", "absences")]
    summary.update(seed=SEED, sha256=sha256(DATA.read_bytes()).hexdigest())
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, help="Optional fresh SQLite output path")
    parser.add_argument("--out", type=Path, default=ROOT / "results.json")
    args = parser.parse_args()
    summary = run(args.db)
    args.out.write_text(json.dumps(summary, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
                        encoding="utf-8")
    print(f'{summary["n"]} rows. Selected by training CV F1: {summary["selected"]}.')

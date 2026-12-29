"""Offline checks for provenance, model boundaries and numerical claims."""

from contextlib import closing
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

import numpy as np
import pandas as pd
from scipy import stats

from prepare import PROJECTED, project, verified
from study import (BASELINE, DATA, FEATURES, ROOT, THRESHOLD, build_db, confusion,
                   predictors, run, split, summarize, validate)


class DataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frame = pd.read_csv(DATA)

    def test_only_reviewed_projection_is_accepted(self):
        verified(DATA.read_bytes(), PROJECTED)
        with self.assertRaises(ValueError):
            validate(self.frame.assign(G2=10))
        with self.assertRaises(ValueError):
            validate(self.frame.iloc[:-1])
        with TemporaryDirectory() as tmp:
            wrong = Path(tmp) / "untrusted.zip"
            wrong.write_bytes(b"not the public archive")
            with self.assertRaisesRegex(ValueError, "digest"):
                project(wrong)

    def test_invalid_codes_and_missing_values_fail(self):
        for col, value in (("G3", 21), ("absences", -1), ("studytime", 1.5),
                           ("internet", "unknown"), ("school", "NA"), ("higher", None)):
            with self.subTest(column=col), self.assertRaises(ValueError):
                changed = self.frame.astype(object)
                changed.loc[0, col] = value
                validate(changed)

    def test_cleaning_does_not_drop_repeated_combinations(self):
        frame = self.frame.copy()
        frame.loc[0, "school"] = " gp  "
        frame["internet"] = frame.internet.str.upper()
        clean = validate(frame)
        pd.testing.assert_frame_equal(clean, self.frame)
        self.assertEqual(int(clean.duplicated().sum()), 97)

    def test_database_checks_and_sql_cutoff(self):
        with closing(build_db(self.frame)) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE course SET G3 = 21 WHERE rowid = 1")
            rows, result = summarize(db)
            self.assertTrue((rows.loc[rows.G3.eq(10), "below_cutoff"] == 0).all())
            self.assertTrue((rows.loc[rows.G3.eq(9), "below_cutoff"] == 1).all())
            self.assertEqual((len(rows), result["positive"]), (649, 100))
            self.assertEqual(sum(x["n"] for x in result["grades"]), 649)
            for group in ("studytime", "absences", "schools"):
                self.assertEqual(sum(x["n"] for x in result[group]), 649)
                self.assertEqual(sum(x["positive"] for x in result[group]), 100)

    def test_split_excludes_leakage_and_audit_columns(self):
        with closing(build_db(self.frame)) as db:
            rows, _ = summarize(db)
        train, test = split(rows)
        self.assertEqual((len(train), len(test), int(test.below_cutoff.sum())), (519, 130, 20))
        self.assertFalse(set(train.position) & set(test.position))
        x = predictors(rows)
        self.assertEqual(list(x), list(FEATURES))
        changed = rows.assign(G1=0, G2=0, G3=0, school="MS", absences=0, below_cutoff=0)
        pd.testing.assert_frame_equal(predictors(changed), x)


class AnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = run()
        cls.saved = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
        cls.chosen = next(r for r in cls.result["models"] if r["name"] == cls.result["selected"])

    def test_fixed_threshold_includes_exact_ties(self):
        m = confusion(np.array([0, 1, 1, 0]), np.array([.1, .5, .1, .5]))
        self.assertEqual((m["tn"], m["fp"], m["fn"], m["tp"]), (1, 1, 1, 1))

    def test_selection_uses_training_cv(self):
        candidate = max(self.result["models"][1:], key=lambda row: row["cv_f1"])
        self.assertEqual(candidate["name"], self.result["selected"])
        self.assertEqual(self.result["selected"], "Logistic regression")
        self.assertAlmostEqual(candidate["cv_f1"], .53823, places=4)
        for model in self.result["models"]:
            self.assertEqual(len(model["fold_f1"]), 5)
            self.assertAlmostEqual(np.mean(model["fold_f1"]), model["cv_f1"])

    def test_saved_metrics_match_independent_refit(self):
        self.assertEqual(self.saved["sha256"], self.result["sha256"])
        self.assertEqual(self.saved["selected"], self.result["selected"])
        self.assertEqual(len(self.saved["models"]), 4)
        for current, saved in zip(self.result["models"], self.saved["models"]):
            self.assertEqual(current["name"], saved["name"])
            for key in ("cv_f1", "precision", "recall", "f1", "accuracy", "tp", "fn", "fp", "tn"):
                self.assertAlmostEqual(current[key], saved[key], places=6)
        self.assertEqual((self.chosen["tp"], self.chosen["fp"], self.chosen["fn"]), (9, 16, 11))

    def test_audit_and_threshold_counts_reconcile(self):
        for model in self.result["models"]:
            self.assertEqual(model["tp"] + model["fn"], 20)
            self.assertEqual(model["tn"] + model["fp"], 110)
            self.assertEqual(len(model["importance"]), 0 if model["name"] == BASELINE else 6)
            table = model["thresholds"]
            self.assertTrue(all(a["flagged"] >= b["flagged"] for a, b in zip(table, table[1:])))
            fixed = next(r for r in table if r["threshold"] == THRESHOLD)
            for key in ("tp", "tn", "fp", "fn"):
                self.assertEqual(sum(a[key] for a in model["audit"]), model[key])
                self.assertEqual(fixed[key], model[key])

    def test_rank_associations_and_bounds(self):
        df = pd.read_csv(DATA)
        for entry in self.result["correlations"]:
            var = entry["variable"]
            rho = stats.spearmanr(df[var], df.G3).statistic
            self.assertAlmostEqual(entry["rho"], rho)
            self.assertLess(entry["low"], rho)
            self.assertGreater(entry["high"], rho)

    def test_synthetic_explanation_recovers_the_score(self):
        example = self.result["synthetic_example"]
        self.assertTrue(example["synthetic"])
        self.assertEqual(set(example["inputs"]), set(FEATURES))
        logit = example["intercept"] + sum(example["contributions"].values())
        self.assertAlmostEqual(example["score"], 1 / (1 + np.exp(-logit)))

    def test_existing_database_survives_rebuild(self):
        with TemporaryDirectory() as tmp:
            db = Path(tmp) / "analysis.sqlite"
            db.write_bytes(b"keep me")
            with self.assertRaises(FileExistsError):
                run(db)
            self.assertEqual(db.read_bytes(), b"keep me")


if __name__ == "__main__":
    unittest.main()

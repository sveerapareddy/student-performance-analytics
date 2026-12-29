"""Check the aggregate dashboard against the saved, independently tested analysis."""

import json
from pathlib import Path
import unittest
from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent
APP = ROOT / "app.py"
DATA = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))


def traces(app, index=0):
    return json.loads(app.get("plotly_chart")[index].proto.spec)["data"]


def words(app):
    return "\n".join(item.value for item in [*app.markdown, *app.caption])


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(APP), default_timeout=20).run()
        self.check_page()

    def check_page(self):
        self.assertFalse(self.app.exception)
        self.assertFalse(self.app.error)
        self.assertFalse(self.app.get("file_uploader"))
        self.assertFalse(self.app.text_input)
        self.assertFalse(self.app.text_area)

    def page(self, name):
        self.app.button_group(key="view").select(name).run()
        self.check_page()

    def test_grade_distribution_and_rank_statistics_match_source(self):
        app = self.app
        grade = traces(app)[0]
        self.assertEqual(grade["x"], list(range(21)))
        self.assertEqual(sum(grade["y"]), DATA["n"])
        self.assertEqual(sum(grade["y"][:10]), DATA["positive"])
        self.assertEqual(app.dataframe[1].value.to_dict("records"), DATA["grades"])
        self.assertNotEqual(grade["marker"]["color"][9], grade["marker"]["color"][10])
        for row in DATA["correlations"]:
            for metric in ("rho", "low", "high"):
                self.assertIn(f'{row[metric]:+.3f}', words(app))

    def test_every_group_and_measure_updates_bars_counts_and_table(self):
        app = self.app
        for dimension in ("studytime", "absences", "schools"):
            rows = DATA[dimension]
            for measure in ("rate", "mean_grade"):
                with self.subTest(dimension=dimension, measure=measure):
                    app.selectbox[0].select(dimension)
                    app.selectbox[1].select(measure).run()
                    self.check_page()
                    group = traces(app, 1)[0]
                    self.assertEqual(group["x"], [r["label"] for r in rows])
                    self.assertEqual(group["y"], [r[measure] for r in rows])
                    self.assertEqual(group["customdata"], [[r["n"], r["positive"]] for r in rows])
                    table = app.dataframe[0].value
                    self.assertEqual(table.iloc[:, 0].tolist(), group["x"])
                    self.assertEqual(table["Records"].sum(), DATA["n"])
                    self.assertEqual(table["Below 10"].sum(), DATA["positive"])
                    self.assertEqual(app.get("download_button")[0].label, "Download table")

    def test_model_comparison_separates_cv_from_held_out_results(self):
        self.page("Models")
        app = self.app
        self.assertEqual(app.selectbox[0].value, DATA["selected"])
        self.assertEqual(app.select_slider[0].value, DATA["threshold"])
        training, holdout = traces(app)
        self.assertEqual(training["y"], [r["cv_f1"] for r in DATA["models"]])
        self.assertEqual(holdout["y"], [r["f1"] for r in DATA["models"]])
        table = app.dataframe[0].value
        self.assertEqual(table["Model"].tolist(), training["x"])
        self.assertTrue(pd.isna(table.loc[0, "Precision"]))
        self.assertEqual(table["Test F1"].tolist(), holdout["y"])
        self.assertEqual(app.get("download_button")[0].label, "Download table")

    def test_all_twenty_model_cutoff_pairs_show_correct_error_counts(self):
        self.page("Models")
        app = self.app
        for model in DATA["models"]:
            for r in model["thresholds"]:
                with self.subTest(model=model["name"], threshold=r["threshold"]):
                    app.selectbox[0].select(model["name"])
                    app.select_slider[0].set_value(r["threshold"]).run()
                    self.check_page()
                    self.assertIn(f'{r["flagged"]} of {DATA["test_n"]} flagged', words(app))
                    matrix = next(h.proto.body for h in app.get("html") if "<table" in h.proto.body)
                    for key, label in (("tp", "Detected"), ("fn", "Missed"),
                                       ("fp", "False alarms"), ("tn", "Correctly unflagged")):
                        self.assertIn(f'<b>{r[key]}</b>{label}', matrix)
                    self.assertIn(f'F1 {r["f1"]:.3f}', words(app))
                    if not r["flagged"]:
                        self.assertIn("Precision undefined", words(app))

    def test_audit_matches_importance_and_school_counts_for_each_classifier(self):
        self.page("Audit")
        app = self.app
        models = [r for r in DATA["models"] if r["importance"]]
        self.assertEqual(app.selectbox[0].options, [r["name"] for r in models])
        for r in models:
            with self.subTest(model=r["name"]):
                app.selectbox[0].select(r["name"]).run()
                self.check_page()
                bars = traces(app)[0]
                self.assertEqual(dict(zip(bars["y"], bars["x"])),
                                 {row["label"]: row["mean"] for row in r["importance"]})
                for school in r["audit"]:
                    self.assertIn(f'Detected {school["tp"]} of {school["positive"]}', words(app))
                    self.assertIn(f'{school["recall_low"]:.1%}–{school["recall_high"]:.1%}', words(app))
                if r["name"] == "Logistic regression":
                    score = DATA["synthetic_example"]["score"]
                    self.assertIn(f"{score:.3f}", words(app))
                    self.assertIn("fictional", words(app))
                    self.assertEqual(len(app.get("plotly_chart")), 2)
                else:
                    self.assertEqual(len(app.get("plotly_chart")), 1)

    def test_methods_include_sources_and_the_intended_use_boundary(self):
        self.page("Methods")
        text = words(self.app)
        for ref in ("10.24432/C5TG7T", "CC BY 4.0", "REPORT.md", "Study.ipynb", "DATA.md"):
            self.assertIn(ref, text)
        self.assertIn("dropout", text)
        self.assertIn("access to support", text)
        self.assertEqual(self.app.get("download_button")[0].label, "Download aggregate results")

    def test_changed_csv_stops_rendering_before_any_charts_or_exports(self):
        read = Path.read_bytes

        def changed(path):
            if path.name == "student_portuguese.csv":
                return b"changed"
            return read(path)

        with patch.object(Path, "read_bytes", changed):
            self.app.run()
        self.assertFalse(self.app.exception)
        self.assertIn("rebuilt", self.app.error[0].value)
        self.assertFalse(self.app.get("plotly_chart"))
        self.assertFalse(self.app.get("download_button"))


if __name__ == "__main__":
    unittest.main()

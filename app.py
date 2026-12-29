"""A read-only frontend for the reproducible analysis in study.py."""
from hashlib import sha256
from html import escape
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from charts import band_chart, comparison, distribution, effect_chart

ROOT = Path(__file__).resolve().parent
URL = "https://github.com/sveerapareddy/student-performance-analytics"
st.set_page_config(page_title="Student performance · Study explorer", page_icon="📊", layout="wide")
st.html("""
<style>
[data-testid="stMainBlockContainer"]{max-width:1180px;padding:4.1rem 2.4rem 2rem}
[data-testid="stVerticalBlock"]{gap:.9rem}
[data-testid="stVerticalBlockBorderWrapper"]{box-shadow:none}
[data-testid="stButtonGroup"] button{min-height:42px}
[data-testid="stButtonGroup"] button p{font-weight:600}
[data-testid="stHeading"] h2{font-size:1.45rem;padding-top:.15rem;line-height:1.28}
[data-testid="stHeading"] h3{font-size:1.12rem;padding-top:.12rem}
[data-testid="stWidgetLabel"] p{font-weight:600;color:#39435A}
[data-testid="stMarkdownContainer"] a{color:#42319C}
.sp-mast{display:flex;align-items:center;gap:11px;border-bottom:1px solid #D8DAE5;padding:0 0 14px}
.sp-mast svg{width:30px;height:30px}
.sp-mast b{font-size:1.02rem;letter-spacing:-.25px}
.sp-mast span{margin-left:auto;color:#445069;font-size:.88rem}
.sp-title h1{font:600 clamp(2rem,4.6vw,3.25rem)/1.12 Georgia,serif;letter-spacing:-1.1px;color:#1B2541;margin:9px 0 8px;padding:0}
.sp-title p{font-size:1rem;color:#4a556b;margin:0 0 5px;line-height:1.52}
.sp-stats{display:grid;grid-template-columns:repeat(4,1fr);padding:21px 0;border-radius:15px;background:#252453;color:white}
.sp-stats div{border-left:1px solid #52537a;padding:0 24px}
.sp-stats div:first-child{border:0}
.sp-stats div:last-child b{color:#ffd580}
.sp-stats b{display:block;font-size:1.9rem;font-variant-numeric:tabular-nums;letter-spacing:-.55px;line-height:1.19}
.sp-stats span{display:block;font-size:.88rem;color:#e0e0f9;margin-bottom:4px}
.sp-call{background:#E8F3EF;color:#164942;padding:16px 20px;border-left:4px solid #08786D;border-radius:0 9px 9px 0;font-size:1rem;line-height:1.5}
.sp-note{margin-top:5px;color:#465267;font-size:.94rem;line-height:1.47}
.sp-matrix{width:100%;border-spacing:5px;border-collapse:separate;color:#283752;text-align:center;font-size:14px}
.sp-matrix td{background:#E7F3EE;border-radius:10px;padding:12px 8px;width:36%}
.sp-matrix td b{display:block;font-size:23px}
.sp-matrix td.err{background:#FCECE2;color:#953C16}
.sp-matrix th{font-weight:600;text-align:center;padding:4px}
@media(max-width:720px){
[data-testid="stMainBlockContainer"]{padding:3.8rem 1rem 1.6rem}
.sp-stats{grid-template-columns:repeat(2,1fr);gap:14px 0;padding:16px 0}
.sp-stats div{padding:0 12px}.sp-stats div:nth-child(3){border:0}
.sp-stats b{font-size:1.5rem}.sp-mast span{font-size:.74rem}
[data-testid="stButtonGroup"] button{padding:5px 8px}
}
</style>""")
try:
    payload = (ROOT / "results.json").read_bytes()
    data = json.loads(payload)
    if data["sha256"] != sha256((ROOT / "student_portuguese.csv").read_bytes()).hexdigest():
        raise ValueError("The snapshot and extract differ.")
except (OSError, KeyError, ValueError):
    st.error("The research snapshot needs to be rebuilt. Run python study.py from the project directory.")
    st.stop()

MODELS = {m["name"]:m for m in data["models"]}


def chart(fig):
    st.plotly_chart(fig, theme=None, config={"displayModeBar":False, "scrollZoom":False})


def metrics(items):
    st.html('<div class="sp-stats">' + ''.join(
        f'<div><span>{escape(k)}</span><b>{escape(str(v))}</b></div>' for k,v in items) + '</div>')


def point(text):
    st.html(f'<div class="sp-call">{escape(text)}</div>')


def export(frame, name):
    st.download_button("Download table",frame.to_csv(index=False),f"{name}.csv","text/csv",key=name)


def overview():
    metrics([("Course records",data["n"]), ("Mean grade",f'{data["mean_grade"]:.2f} / 20'),
             ("Below 10",f'{data["positive"]} of {data["n"]}'),
             ("Below-cutoff share",f'{data["positive"]/data["n"]:.1%}')])
    dim, measure = st.columns(2)
    labels = {"studytime":"Weekly study time","absences":"Recorded absences","schools":"School"}
    d = dim.selectbox("Compare groups",list(labels),format_func=labels.get)
    m = measure.selectbox("Measure", ["rate","mean_grade"], format_func={"rate":"Share below 10","mean_grade":"Mean final grade"}.get)
    rows = data[d]
    a,b = st.columns(2,gap="medium")
    with a.container(border=True):
        st.subheader("Final grade distribution")
        st.caption("All records · Orange bars show grades below 10.")
        chart(distribution(data))
    with b.container(border=True):
        st.subheader("Share below 10" if m=="rate" else "Mean final grade")
        st.caption(f'{labels[d]} · Hover or tap for group counts.')
        chart(band_chart(rows,m,d))
    if m == "rate":
        values = [f'{r["rate"]:.1%}' for r in rows]
    else:
        values = [f'{r["mean_grade"]:.2f}' for r in rows]
    statement = "the share below 10 was" if m == "rate" else "the average grade was"
    point(f'For {labels[d].lower()}, {statement} {values[0]} in the first group ({rows[0]["label"]}, n={rows[0]["n"]}) '
          f'and {values[-1]} in the last ({rows[-1]["label"]}, n={rows[-1]["n"]}). '
          'Differences between these groups cannot establish cause and effect.')
    st.subheader("Numbers behind the charts")
    table=pd.DataFrame(rows).rename(columns={"label":labels[d],"mean_grade":"Mean grade","n":"Records",
                                            "positive":"Below 10","rate":"Share below 10"})
    st.dataframe(table.style.format({"Mean grade":"{:.2f}","Share below 10":"{:.1%}"}),hide_index=True,width="stretch")
    export(table, d)
    with st.expander("Grade counts from 0 to 20"):
        st.dataframe(data["grades"],hide_index=True,width="stretch")
    st.subheader("How strong are the associations?")
    st.write("Spearman’s ρ measures how consistently two variables move together in rank order. "
             "Positive values indicate a tendency to rise together. The intervals come from 2,000 paired bootstrap samples.")
    for row in data["correlations"]:
        st.markdown(f'**{labels[row["variable"]]} and grade** · ρ = {row["rho"]:+.3f} · '
                    f'95% interval [{row["low"]:+.3f}, {row["high"]:+.3f}] · approximate p = {row["p"]:.2g}')
    st.caption("Resampling individual rows ignores clustering within schools. Actual uncertainty could be greater.")


def matrix(s):
    st.html(f"""<table class="sp-matrix" aria-label="Counts of model errors"><thead><tr><th>Actual grade</th>
    <th>Flagged</th><th>Unflagged</th></tr></thead><tbody>
    <tr><th>Below 10</th><td><b>{s['tp']}</b>Detected</td><td class="err"><b>{s['fn']}</b>Missed</td></tr>
    <tr><th>10 or above</th><td class="err"><b>{s['fp']}</b>False alarms</td><td><b>{s['tn']}</b>Correctly unflagged</td></tr>
    </tbody></table>""")


def models():
    chosen = MODELS[data["selected"]]
    metrics([("Training set",data["train_n"]),("Held-out set",data["test_n"]),
             ("Below 10 in test",data["test_positive"]), ("Selected model F1", f'{chosen["f1"]:.3f}')])
    st.subheader("How well did the models transfer to the test set?")
    st.write(f'{chosen["name"]} led on average F1 across five training folds. We kept this choice when the decision tree '
             'scored higher on the held-out records. Selecting again on the test set would overstate performance.')
    chart(comparison(data["models"]))
    frame=pd.DataFrame([{"Model":name,"CV F1":r["cv_f1"],"Test F1":r["f1"],
                         "Precision":r["precision"] if r["flagged"] else None,
                         "Recall":r["recall"],"Accuracy":r["accuracy"],"Avg. precision":r["average_precision"]}
                        for name,r in MODELS.items()])
    st.dataframe(frame.style.format(precision=3, na_rep="—"), width="stretch",hide_index=True)
    st.caption("The baseline makes no positive predictions, so precision is undefined. All test metrics above use a 0.50 cutoff except average precision, which summarizes ranking across thresholds.")
    export(frame, "model-comparison")
    st.subheader("What changes when the score cutoff moves?")
    st.caption("Explore workload on the same test set. This simulation cannot determine a cutoff for real use.")
    cols = st.columns([1,1.1],gap="large")
    with cols[0]:
        name = st.selectbox("Classifier",list(MODELS),index=list(MODELS).index(data["selected"]))
        cutoff = st.select_slider("Score cutoff",options=[.3,.4,.5,.6,.7],value=.5, format_func=lambda x:f"{x:.2f}")
        r = next(row for row in MODELS[name]["thresholds"] if row["threshold"] == cutoff)
        st.write(f'**{r["flagged"]} of {data["test_n"]} flagged.** The model detected {r["tp"]} of the '
                 f'{data["test_positive"]} grades below 10 and missed {r["fn"]}.')
        precision=f'{r["precision"]:.1%}' if r["flagged"] else "undefined"
        st.caption(f'Precision {precision} · Recall {r["recall"]:.1%} · F1 {r["f1"]:.3f}')
    with cols[1]:
        matrix(r)
    point("High accuracy can hide missed cases. The majority baseline is right on most records while missing every grade below 10.")


def explain():
    name = st.selectbox("Inspect model", [n for n,r in MODELS.items() if r["importance"]])
    model = MODELS[name]
    st.subheader("Which features helped the model rank outcomes?")
    st.write("Shuffle one input at a time and measure the drop in average precision on the test set. "
             "Larger drops indicate greater reliance. A negative value means the ranking improved after shuffling.")
    rows = model["importance"]
    chart(effect_chart([{**r,"value":r["mean"]} for r in rows],"Drop in average precision"))
    st.dataframe(pd.DataFrame(rows)[["label","mean","sd"]].rename(columns={"label":"Feature","mean":"Mean drop","sd":"Shuffle SD"}).round(4),
                 hide_index=True,width="stretch")
    st.caption("These are model dependencies, not causal effects. Correlated inputs can share or mask importance.")
    if name=="Logistic regression":
        st.subheader("A worked example using invented inputs")
        ex=data["synthetic_example"]
        st.write("Consider a fictional study profile with 2–5 hours of weekly study, under 15 minutes of travel, "
                 "no previous failure, plans for higher education, home internet and no extracurricular activity.")
        contributions=[{"label":r["label"],"value":ex["contributions"][r["feature"]]} for r in rows]
        chart(effect_chart(contributions,"Contribution to log-odds"))
        st.write(f'The starting log-odds of {ex["intercept"]:.3f} plus the six contributions give {ex["logit"]:.3f}. '
                 f'The logistic function converts that to a score of {ex["score"]:.3f}.')
        st.caption("The model weights classes unequally. This score is not a calibrated probability.")
    st.subheader("Does recall vary by school?")
    st.caption("School was excluded from prediction. Results below use the original 0.50 cutoff and 95% Wilson intervals.")
    for group in model["audit"]:
        st.markdown(f'**{group["school"]}** · {group["n"]} records · '
                    f'Detected {group["tp"]} of {group["positive"]} · Recall {group["recall"]:.1%} '
                    f'({group["recall_low"]:.1%}–{group["recall_high"]:.1%}) · False positive rate {group["fpr"]:.1%}')
    point("The small counts make estimates uncertain. Two schools cannot establish fairness, and removing the school code cannot remove all proxies for disadvantage.")


def methods():
    st.subheader("From public data to a support hypothesis")
    st.markdown("""The [UCI Student Performance dataset](https://doi.org/10.24432/C5TG7T) by Paulo Cortez (2008) is available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This analysis uses only the Portuguese-language course. The two schools are in Portugal. These findings do not automatically transfer to another setting.

**Outcome.** A final grade below 10/20 is the study cutoff. The data do not directly measure disengagement or dropout.

**Features.** Study and travel time bands, prior failure, plans for higher education, extracurricular participation and home internet. Earlier grades and full-year absences could reveal later information. They stay outside the model.

**Evaluation.** The split preserves the share below 10. Five training folds guide model selection. A final test on 130 reserved records estimates performance on this sample. F1 balances precision, the share of flags that match the outcome, and recall, the share of below-cutoff grades detected.
""")
    st.write(f'The reduced sample retains {data["duplicates"]} repeated combinations and {data["zero_grades"]} zero grades. '
             'Values may coincide after removing identifiers and other fields. Equal values alone do not prove duplicate records.')
    st.subheader("A practical next study")
    point("Pilot voluntary study sessions open to everyone. Compare take-up, completion and learner feedback across groups. "
          "Use local consent procedures and investigate barriers before testing impact.")
    st.write("The prototype has no student lookup, upload or individual scoring tool. It must never determine admission, "
             "grading, benefits, discipline or access to support.")
    st.markdown(f'[Research report]({URL}/blob/main/REPORT.md) · [Reproducible notebook]({URL}/blob/main/Study.ipynb) · [Source notes]({URL}/blob/main/DATA.md)')
    st.download_button("Download aggregate results",payload,"results.json","application/json")


st.html("""<header class="sp-mast"><svg viewBox="0 0 32 32" aria-hidden="true">
<rect x="0" y="18" width="8" height="14" rx="2" fill="#C95023"/>
<rect x="11" y="8" width="8" height="24" rx="2" fill="#08786D"/>
<rect x="22" y="0" width="8" height="32" rx="2" fill="#4C46AE"/></svg>
<b>Education research</b><span>Portugal &nbsp; / &nbsp; Two schools</span></header>
<div class="sp-title"><h1>Student performance</h1>
<p>Explore study habits, absences and final grades in a Portuguese language course. Test what a model would miss.</p></div>""")
views={"Overview":overview,"Models":models,"Audit":explain,"Methods":methods}
view=st.segmented_control("Section",list(views),default="Overview",key="view",required=True,
                          label_visibility="collapsed",width="stretch")
views[view]()
st.divider()
st.caption(f"Research prototype · Aggregate analysis only · [UCI dataset](https://doi.org/10.24432/C5TG7T) · "
           f"[Sravani Veerapareddy]({URL}) · Developed with AI assistance")

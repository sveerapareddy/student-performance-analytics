"""Plotly figures for aggregate groups and validation diagnostics."""
import plotly.graph_objects as go

INK, BLUE, TEAL, ORANGE = "#1A253D", "#4C46AE", "#08786D", "#BC5028"
GRID = "#E4E7EF"


def style(fig, height, left=10):
    fig.update_layout(
        template="none", height=height, margin=dict(l=left, r=18, t=24, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Arial, sans-serif", size=13, color=INK),
        hoverlabel=dict(bgcolor=INK, font_color="white"), showlegend=False,
    )
    fig.update_xaxes(automargin=True, showgrid=False, fixedrange=True, zeroline=False)
    fig.update_yaxes(automargin=True, gridcolor=GRID, fixedrange=True, zeroline=False)
    return fig


def distribution(results):
    rows = results["grades"]
    x = [v["grade"] for v in rows]
    y = [v["n"] for v in rows]
    fig = go.Figure(go.Bar(
        x=x, y=y, marker_color=[ORANGE if i < results["cutoff"] else BLUE for i in x],
        hovertemplate="Grade %{x} / 20<br>%{y} records<extra></extra>"))
    fig.add_vline(x=results["cutoff"]-.5, line_width=1.5, line_dash="dot", line_color="#756561")
    fig.add_annotation(x=9.1, y=max(y)*.88, text="Below 10", xanchor="right", font_color=ORANGE,
                       showarrow=False)
    fig.update_xaxes(title="Final grade out of 20", dtick=2, range=[-.6,20.6])
    fig.update_yaxes(title="Records", rangemode="tozero")
    return style(fig, 292)


def band_chart(rows, measure, dimension):
    is_rate = measure == "rate"
    x = [r["label"] for r in rows]
    y = [r[measure] for r in rows]
    text = [f"{v:.1%}" if is_rate else f"{v:.2f}" for v in y]
    fig = go.Figure(go.Bar(
        x=x, y=y, text=text, marker_color=TEAL, textposition="outside", textfont_size=14,
        customdata=[[r["n"], r["positive"]] for r in rows],
        hovertemplate="%{x}<br>%{text}<br>%{customdata[1]} below 10 of %{customdata[0]}<extra></extra>"))
    fig.update_yaxes(tickformat=".0%" if is_rate else ".0f", range=[0, max(y)*1.32 if is_rate else 20])
    fig.update_xaxes(type="category",
                     title={"studytime":"Weekly study time", "absences":"Recorded absences",
                            "schools":"School code"}[dimension])
    fig.update_layout(bargap=.37)
    return style(fig, 292)


def comparison(models):
    fig = go.Figure()
    for metric, label, color in [("cv_f1","Training CV",BLUE),("f1","Test",TEAL)]:
        fig.add_trace(go.Bar(name=label, x=[m["name"] for m in models],
                             y=[m[metric] for m in models], marker_color=color,
                             texttemplate="%{y:.3f}", textposition="outside",
                             hovertemplate=label + " · %{x}<br>F1 %{y:.3f}<extra></extra>"))
    fig.update_yaxes(title="F1 score",range=[0,.72],dtick=.2)
    style(fig,320)
    fig.update_layout(showlegend=True, barmode="group", bargap=.30, bargroupgap=.1,
                      legend=dict(orientation="h", x=0, y=1.17, yanchor="top"))
    return fig


def effect_chart(rows, label):
    rows = sorted(rows, key=lambda r: r["value"])
    y = [r["label"] for r in rows]
    x = [r["value"] for r in rows]
    limit = max(abs(v) for v in x) or .1
    fig = go.Figure(go.Bar(
        x=x, y=y, orientation="h", marker_color=[TEAL if v>=0 else ORANGE for v in x],
        hovertemplate="%{y}<br>%{x:+.3f}<extra></extra>"))
    fig.update_xaxes(title=label, range=[min(min(x),0)-.08*limit,max(max(x),0)+.08*limit])
    fig.add_vline(x=0,line_color=INK,line_width=1)
    style(fig,310)
    fig.update_yaxes(showgrid=False)
    fig.update_xaxes(showgrid=True, gridcolor=GRID)
    return fig

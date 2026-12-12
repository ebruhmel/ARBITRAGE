"""Plotly charts in the ARBITRAGE style."""
import math

import pandas as pd
import plotly.graph_objects as go

from arbitrage.insights import SHORT_LABELS, value_text
from arbitrage.scoring import FACTORS

PANEL, GRID, BORDER = "#0A1222", "#1C2940", "#23324C"
TEXT, MUTED = "#E8EDF4", "#9AA8BD"
GREEN, BLUE = "#1DB584", "#8AA4FF"   # first county, second county
SCORE_SCALE = [[0, "#24424E"], [0.25, "#215659"], [0.5, "#1C7A66"],
               [0.75, "#35BD90"], [1, "#A5F8DB"]]
# Where five years of salary goes. Savings stand out; the rest recede.
SPLIT = (("savings", "Saved", "#E8EDF4", "#0A1222"),
         ("rent", "Rent", "#7C8FB0", "#0A1222"),
         ("tax", "Tax", "#4A5C7C", "#E8EDF4"),
         ("other_expenses", "Other expenses", "#33435F", "#E8EDF4"))
COUNTY_SHAPES = ("https://raw.githubusercontent.com/plotly/datasets/master/"
                 "geojson-counties-fips.json")
CONFIG = {"displayModeBar": False, "responsive": True}


def _style(fig: go.Figure, height: int, legend: bool = False,
           left: int = 62) -> go.Figure:
    fig.update_layout(
        height=height, margin=dict(l=left, r=8, t=34 if legend else 8, b=24),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="IBM Plex Sans, sans-serif", size=13, color=MUTED),
        showlegend=legend,
        legend=dict(orientation="h", x=0, y=1.02, yanchor="bottom",
                    font=dict(color=TEXT)),
        hoverlabel=dict(bgcolor="#16233A", bordercolor=BORDER,
                        font=dict(family="IBM Plex Sans, sans-serif",
                                  color=TEXT)))
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor=BORDER,
                     automargin=True, fixedrange=True)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=BORDER,
                     automargin=True, fixedrange=True)
    return fig


def score_map(shown: pd.DataFrame, others: pd.DataFrame) -> go.Figure:
    """Shown counties shaded by fit score; the rest in gray."""
    fig = go.Figure()
    if len(others):
        fig.add_choropleth(
            geojson=COUNTY_SHAPES, locations=others["fips"],
            z=[0] * len(others), showscale=False,
            colorscale=[[0, "#3A4050"], [1, "#3A4050"]],
            marker=dict(line=dict(color=PANEL, width=0.3)),
            customdata=others[["name", "note"]].to_numpy(),
            hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}"
                          "<extra></extra>")
    if len(shown):
        details = pd.DataFrame({
            "name": shown["name"],
            "rank": shown["rank"].map("{:,}".format),
            "pay": shown["finance_pay"].map(
                lambda v: "not available" if pd.isna(v) else f"${v:,.0f}"),
            "rent": shown["monthly_rent"].map("${:,.0f}".format),
            "share": shown["rent_share"].map(
                lambda v: "" if pd.isna(v) else f" ({v:.1%} of pay)")})
        fig.add_choropleth(
            geojson=COUNTY_SHAPES, locations=shown["fips"],
            z=shown["fit_score"], zmin=0, zmax=100,
            colorscale=SCORE_SCALE,
            marker=dict(line=dict(color=PANEL, width=0.3)),
            colorbar=dict(title=dict(text="Fit score", side="top"),
                          orientation="h", thickness=8, len=0.28, x=0.02,
                          xanchor="left", y=-0.02, yanchor="top",
                          outlinewidth=0, tickvals=[0, 25, 50, 75, 100]),
            customdata=details.to_numpy(),
            hovertemplate="<b>%{customdata[0]}</b><br>"
                          "Fit score %{z:.1f}, rank %{customdata[1]}<br>"
                          "Avg. finance pay %{customdata[2]}<br>"
                          "Rent %{customdata[3]} a month"
                          "%{customdata[4]}<extra></extra>")
    fig.update_geos(scope="usa", bgcolor="rgba(0,0,0,0)", showlakes=False,
                    landcolor="#131E32", subunitcolor="#3A4A66",
                    countrycolor="#3A4A66", showframe=False)
    _style(fig, 500)
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=40), dragmode="pan")
    return fig


def _label_end(fig, x, y, text, shift=0) -> None:
    fig.add_annotation(x=x, y=y, text=f"<b>{text}</b>", showarrow=False,
                       xanchor="left", xshift=8, yshift=shift,
                       font=dict(color=TEXT, size=14))


def _label_ends(fig, ends) -> None:
    """Label line ends, nudging two labels apart when they would touch."""
    lowest, highest = min(e[1] for e in ends), max(e[1] for e in ends)
    traces = [v for t in fig.data for v in t.y if pd.notna(v)]
    close = len(ends) == 2 and (highest - lowest) < 0.06 * (
        max(traces) - min(traces) or 1)
    for x, y, text, color in ends:
        shift = 0 if not close else (9 if (x, y, text, color) == max(
            ends, key=lambda e: e[1]) else -9)
        _label_end(fig, x, y, text, shift)


def pay_against_rent(counties: pd.DataFrame, top: pd.DataFrame,
                     share: float) -> go.Figure:
    """Average finance pay and rent. The line marks the median rent share.

    Counties without reported finance pay can't be placed, so they are left
    out, and the top match is labeled only if it can be placed.
    """
    counties = counties[counties["finance_pay"].notna()]
    labeled = len(top) and pd.notna(top.iloc[0]["finance_pay"])
    top = top[top["finance_pay"].notna()]
    low = counties["finance_pay"].min() * 0.95
    high = counties["finance_pay"].max() * 1.1
    fig = go.Figure()
    rest = counties[~counties["fips"].isin(top["fips"])]
    shade = dict(size=6, color="#6C7F9E", opacity=0.6)
    if len(top):                       # brightest dots drawn last, on top
        rest = rest.sort_values("fit_score")
        shade = dict(size=6, color=rest["fit_score"], cmin=0, cmax=100,
                     colorscale=SCORE_SCALE)
    for rows, style in ((rest, shade),
                        (top, dict(size=12, color=SCORE_SCALE[-1][1],
                                   line=dict(color="#FFFFFF", width=2)))):
        fig.add_scatter(
            x=rows["finance_pay"], y=rows["monthly_rent"], mode="markers",
            marker=style, customdata=rows[["name", "rent_share"]].to_numpy(),
            hovertemplate="<b>%{customdata[0]}</b><br>Avg. finance pay "
                          "%{x:$,.0f}<br>Rent %{y:$,.0f} a month "
                          "(%{customdata[1]:.1%} of pay)<extra></extra>")
    fig.add_scatter(x=[low, high], y=[low * share / 12, high * share / 12],
                    mode="lines", hoverinfo="skip",
                    line=dict(color=MUTED, width=1, dash="dash"))
    for text, y, place in (("Rent takes a bigger share of pay", 0.97, "top"),
                           ("Rent takes a smaller share of pay", 0.03,
                            "bottom")):
        left = place == "top"
        fig.add_annotation(text=text, xref="paper", yref="paper",
                           x=0.01 if left else 0.99, y=y, showarrow=False,
                           xanchor="left" if left else "right", yanchor=place,
                           font=dict(color=MUTED, size=12))
    if labeled:
        best = top.iloc[0]
        fig.add_annotation(      # sits in the empty corner at any screen size
            x=math.log10(best["finance_pay"]),
            y=math.log10(best["monthly_rent"]), axref="x", ayref="y",
            ax=math.log10(low * 1.06), ay=math.log10(5500),
            text=f"<b>{best['name']}</b><br>Your top match", align="left",
            arrowcolor=TEXT, arrowwidth=1, arrowhead=0, standoff=8,
            xanchor="left", bgcolor=PANEL, borderpad=3,
            font=dict(color=TEXT, size=13))
    _style(fig, 400, left=56)
    fig.update_xaxes(type="log", range=[math.log10(low), math.log10(high)],
                     tickvals=[50_000, 100_000, 200_000, 400_000],
                     ticktext=["$50k", "$100k", "$200k", "$400k"],
                     title=dict(text="Average finance industry pay",
                                font=dict(size=12)))
    fig.update_yaxes(type="log", tickvals=[750, 1500, 3000, 6000, 12000],
                     tickprefix="$", tickformat=",",
                     title=dict(text="Monthly rent", font=dict(size=12)))
    return fig


def factor_bars(county: pd.Series) -> go.Figure:
    """One county's seven percentile scores. Unscored ones stay empty."""
    keys = list(FACTORS)[::-1]
    scores = [county[f"pct_{k}"] for k in keys]
    fig = go.Figure(go.Bar(      # pale track: every bar is out of 100
        x=[100] * len(keys), y=[SHORT_LABELS[k] for k in keys],
        orientation="h", width=0.5, hoverinfo="skip",
        marker=dict(color="#1A2740", cornerradius=3)))
    fig.add_trace(go.Bar(
        x=scores, y=[SHORT_LABELS[k] for k in keys], orientation="h",
        width=0.5, marker=dict(color=GREEN, cornerradius=3),
        text=["" if pd.isna(v) else f"<b>{v:.0f}</b>" for v in scores],
        textposition="outside",
        textfont=dict(color=TEXT, size=14), cliponaxis=False,
        customdata=[value_text(county, k) for k in keys],
        hovertemplate="%{y}: %{customdata}<br>Score %{x:.1f}<extra></extra>"))
    fig.add_vline(x=50, line=dict(color="#3A4A66", width=1))
    fig.update_xaxes(range=[0, 108], tickvals=[0, 25, 50, 75, 100],
                     showgrid=False)
    fig.update_yaxes(showgrid=False)
    fig.update_layout(barmode="overlay")
    return _style(fig, 340, left=140)


def dumbbell(a: pd.Series, b: pd.Series) -> go.Figure:
    """Two counties' percentile scores on the seven factors."""
    keys = list(FACTORS)[::-1]
    rows = range(len(keys))
    nudge = 0.13     # keeps both marks visible when scores are equal
    fig = go.Figure()
    for k, row in zip(keys, rows):
        ends = [a[f"pct_{k}"], b[f"pct_{k}"]]
        if pd.notna(ends).all():
            fig.add_scatter(x=ends, y=[row + nudge, row - nudge], mode="lines",
                            line=dict(color="#3A4A66", width=2),
                            showlegend=False, hoverinfo="skip")
    for county, color, symbol, shift in ((a, GREEN, "circle", nudge),
                                         (b, BLUE, "diamond", -nudge)):
        fig.add_scatter(
            x=[county[f"pct_{k}"] for k in keys], mode="markers",
            y=[row + shift for row in rows],
            name=county["name"],
            marker=dict(size=14, color=color, symbol=symbol,
                        line=dict(color=PANEL, width=2)),
            customdata=[[SHORT_LABELS[k], value_text(county, k)]
                        for k in keys],
            hovertemplate="<b>" + county["name"] + "</b><br>%{customdata[0]}: "
                          "%{customdata[1]}<br>Score %{x:.1f}<extra></extra>")
    fig.update_xaxes(range=[-3, 103], tickvals=[0, 25, 50, 75, 100])
    fig.update_yaxes(showgrid=False, tickvals=list(rows),
                     ticktext=[SHORT_LABELS[k] for k in keys],
                     range=[-0.6, len(keys) - 0.4])
    return _style(fig, 400, legend=True, left=140)


def rent_lines(series: list[tuple[str, pd.Series]]) -> go.Figure:
    """Monthly rent. Missing months stay blank."""
    fig = go.Figure()
    for (name, rent), color in zip(series, (GREEN, BLUE)):
        fig.add_scatter(x=rent.index, y=rent.values, name=name,
                        # Dots keep months with gaps on both sides visible.
                        mode="lines+markers",
                        marker=dict(size=2.5, color=color),
                        connectgaps=False, line=dict(color=color, width=2),
                        hovertemplate="$%{y:,.0f}")
    fig.update_yaxes(tickprefix="$", tickformat=",.0f")
    fig.update_xaxes(showgrid=False, hoverformat="%B %Y")
    fig.update_layout(hovermode="x unified")
    _style(fig, 360, legend=len(series) > 1)
    ends = [(rent.last_valid_index(), rent.dropna().iloc[-1],
             f"${rent.dropna().iloc[-1]:,.0f}", color)
            for (_, rent), color in zip(series, (GREEN, BLUE))
            if rent.notna().any()]
    if ends:
        _label_ends(fig, ends)
    fig.update_layout(margin_r=62)
    return fig


def _money(value: float) -> str:
    return f"-${-value:,.0f}" if round(value) < 0 else f"${value:,.0f}"


def wealth_paths(a: tuple[str, pd.Series], b: tuple[str, pd.Series],
                 example: bool) -> go.Figure:
    """Balances from month 0 to month 60, with the gap between them shaded."""
    years = [m / 12 for m in range(len(a[1]))]
    fig = go.Figure()
    for i, ((name, balance), color) in enumerate(((b, BLUE), (a, GREEN))):
        fig.add_scatter(x=years, y=balance.values, name=name, mode="lines",
                        legendrank=2 - i, line=dict(color=color, width=3),
                        fill="tonexty" if i else None,
                        fillcolor="rgba(166,179,199,0.10)",
                        hovertemplate="$%{y:,.0f}")
        fig.add_scatter(x=years[12::12], y=balance.values[12::12],
                        mode="markers", showlegend=False, hoverinfo="skip",
                        marker=dict(size=9, color=color,
                                    symbol="circle" if i else "diamond",
                                    line=dict(color=PANEL, width=2)))
    # Shade between the two lines, not between a line and the markers.
    fig.data = (fig.data[0], fig.data[2], fig.data[1], fig.data[3])
    fig.add_hline(y=0, line=dict(color="#3A4A66", width=1))
    values = [*a[1], *b[1]]
    spread = max(values) - min(values) or 1
    fig.update_xaxes(showgrid=False, tickvals=list(range(6)), hoverformat=".1f",
                     ticktext=list("012345"),
                     range=[-0.05, 5.1], title=dict(text="Years from now",
                                                   font=dict(size=12)))
    fig.update_yaxes(tickprefix="$", tickformat="~s",
                     range=[min(values) - 0.08 * spread,
                            max(values) + 0.16 * spread])
    fig.update_layout(hovermode="x unified")
    _style(fig, 430, legend=True)
    # Above each end point, but below the lower one when the two are close.
    ends = sorted((path.iloc[-1] for _, path in (a, b)), reverse=True)
    close = ends[0] - ends[1] < 0.12 * spread
    for end, below in zip(ends, (False, close)):
        fig.add_annotation(x=5, y=end, text=f"<b>{_money(end)}</b>",
                           showarrow=False, xanchor="right",
                           yshift=-18 if below else 18,
                           font=dict(color=TEXT, size=15))
    fig.update_layout(legend_traceorder="normal")
    if example:
        fig.add_annotation(text="Illustrative example", xref="paper",
                           yref="paper", x=0.015, y=0.97, showarrow=False,
                           xanchor="left", yanchor="top",
                           bordercolor="#5AD6AE", borderpad=5,
                           font=dict(color="#5AD6AE", size=13))
    return fig


def salary_split(a: tuple[str, pd.DataFrame], b: tuple[str, pd.DataFrame],
                 example: bool) -> go.Figure:
    """Where five years of salary goes in each county."""
    fig = go.Figure()
    for column, label, color, ink in SPLIT:
        totals = [annual[column].sum() for _, annual in (b, a)]
        shown = [v if v > 0 else None for v in totals]   # shortfalls: no bar
        if not any(shown):
            continue
        fig.add_bar(
            y=[b[0], a[0]], x=shown, name=label, orientation="h", width=0.55,
            marker=dict(color=color, line=dict(color=PANEL, width=2)),
            text=[_money(v) if v else "" for v in shown],
            textposition="inside", insidetextanchor="middle", textangle=0,
            constraintext="inside", textfont=dict(color=ink, size=13),
            hovertemplate="%{y}<br>" + label + " $%{x:,.0f}<extra></extra>")
    fig.update_xaxes(tickprefix="$", tickformat=",.0f", rangemode="tozero")
    fig.update_yaxes(showgrid=False, automargin=True)
    _style(fig, 270, legend=True, left=8)
    fig.update_layout(barmode="stack", legend_traceorder="normal",
                      uniformtext=dict(mode="hide", minsize=12))
    if example:
        fig.update_xaxes(title=dict(text="Illustrative example",
                                    font=dict(color="#5AD6AE", size=13)))
    return fig

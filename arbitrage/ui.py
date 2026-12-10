"""Look and feel: styles and small HTML components."""
from html import escape
from urllib.parse import quote

import pandas as pd
import streamlit as st

from arbitrage.charts import CONFIG

RENT_CREDIT = "Rent: Data Provided by Zillow Group."

ICONS = {
    "towers": '<path d="M4 21V9l6-3M10 21V3l10 5v13M2 21h20M14 11h2M14 15h2"/>',
    "coins": '<ellipse cx="12" cy="6" rx="7" ry="3"/><path d="M5 6v6c0 1.7 3.1 '
             '3 7 3s7-1.3 7-3V6M5 12v6c0 1.7 3.1 3 7 3s7-1.3 7-3v-6"/>',
    "compass": '<circle cx="12" cy="12" r="9"/>'
               '<path d="M15.5 8.5l-2 5-5 2 2-5z"/>',
    "shield": '<path d="M12 3l8 3v6c0 4.5-3.2 7.8-8 9-4.8-1.2-8-4.5-8-9V6z"/>'
              '<path d="M8.5 12l2.5 2.5 4.5-5"/>',
}


def _icon_css(name: str) -> str:
    """Streamlit removes inline SVG, so icons are drawn as CSS masks."""
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
           'fill="none" stroke="#000" stroke-width="1.6" '
           'stroke-linecap="round" stroke-linejoin="round">'
           f"{ICONS[name]}</svg>")
    url = f'url("data:image/svg+xml,{quote(svg)}") center/contain no-repeat'
    return f".ico.{name}{{-webkit-mask:{url};mask:{url}}}"


CSS = """<style>
:root{--line:#263650;--soft:#1A2740;--panel:#111B2E;--raised:#16233A;
--muted:#A6B3C7;--green:#1DB584;--mint:#5AD6AE;--blue:#8AA4FF}
[data-testid="stMainBlockContainer"]{max-width:1240px;padding:5.2rem 2rem 3rem}
[data-testid="stHeader"]{background:#0A1222;border-bottom:1px solid var(--line)}
[data-testid="stMain"]{font-variant-numeric:tabular-nums}
[data-testid="stHeaderActionElements"]{display:none}
h1{font-size:2.5rem!important;letter-spacing:-.025em;line-height:1.1!important;
max-width:22ch;padding:0 0 .6rem!important;text-wrap:balance}
h2{font-size:1.45rem!important;letter-spacing:-.015em;padding:2.2rem 0 .35rem!important}
h3{font-size:1.08rem!important;padding:.2rem 0!important;margin:0!important}
.lede{color:var(--muted);font-size:1.1rem;line-height:1.6;max-width:62ch;margin:0 0 .8rem}
.small{color:var(--muted);font-size:.9rem;line-height:1.55;max-width:80ch;margin:.2rem 0}
.say{font-size:1.15rem;line-height:1.6;max-width:72ch;margin:.7rem 0}
.hero{font-size:3.4rem!important;max-width:none;font-weight:600;letter-spacing:-.035em;line-height:1.05;
margin:.6rem 0 1rem;text-wrap:balance}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:0 2rem;
border-top:1px solid var(--line);border-bottom:1px solid var(--line);
padding:1.15rem 0;margin:.6rem 0}
.stats b{display:block;font-size:1.75rem;font-weight:600;letter-spacing:-.025em;line-height:1.2}
.stats span{color:var(--muted);font-size:.9rem;line-height:1.4}
.step{display:flex;gap:.75rem;align-items:baseline}
.step i{font-style:normal;font-weight:600;color:var(--mint)}
.step b{font-weight:600}.step p{color:var(--muted);font-size:.9rem;line-height:1.5;margin:.15rem 0 0}
.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:1px;background:var(--line);
border:1px solid var(--line);border-radius:6px;overflow:hidden;margin:.5rem 0}
.card{background:var(--panel);padding:1.1rem 1.2rem;display:flex;flex-direction:column}
.card .k{color:var(--muted);font-size:.88rem;line-height:1.35}
.card .v{font-size:1.6rem;font-weight:600;margin:auto 0 .1rem;padding-top:.45rem;
letter-spacing:-.02em;line-height:1.2}
.card .v.text{font-size:1.12rem;letter-spacing:-.005em;line-height:1.35}
.card .s{color:var(--muted);font-size:.84rem;line-height:1.4}
.card.lead{background:#10282F}.card.lead .v{color:var(--mint)}
[data-testid="stBaseButton-primary"],[data-testid="stBaseButton-primary"] p{
color:#04140E!important;font-weight:600}
[data-testid="stBaseButton-primary"]:disabled,[data-testid="stBaseButton-primary"]:disabled p{
color:var(--muted)!important}
.scroll{overflow-x:auto;border:1px solid var(--line);border-radius:6px;margin:.5rem 0}
table.t{border-collapse:collapse;width:100%;font-size:.94rem;background:var(--panel)}
table.t th{font-weight:500;color:var(--muted);text-align:left;padding:.7rem 1rem;
border-bottom:1px solid var(--line);font-size:.88rem;vertical-align:bottom}
table.t td{padding:.7rem 1rem;border-bottom:1px solid var(--soft);vertical-align:top}
table.t tr:last-child td{border-bottom:0}
table.t .n{text-align:right;white-space:nowrap}
table.t tr.total td{font-weight:600;background:var(--raised)}
.bar{display:grid;grid-template-columns:9.5rem 1fr 3.6rem;gap:.8rem;align-items:center;
padding:.34rem 0;font-size:.94rem}
.bar .track{height:9px;background:var(--soft);border-radius:3px;overflow:hidden}
.bar .fill{height:9px;background:var(--green)}
.bar .n{text-align:right;font-weight:600}
.bar.axis{padding:0;font-size:.82rem;color:var(--muted)}
.bar.axis div{display:flex;justify-content:space-between}
.duo{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;gap:1px;background:var(--line);
border:1px solid var(--line);border-radius:6px;overflow:hidden;margin:.5rem 0}
.duo>div{background:var(--panel);padding:1.2rem 1.35rem}
.duo .score{font-size:2.6rem;font-weight:600;letter-spacing:-.035em;line-height:1.2}
.duo .gap .score{color:var(--mint)}
.key{display:inline-block;width:10px;height:10px;margin-right:.5rem}
.key.a{background:var(--green);border-radius:50%}
.key.b{background:var(--blue);transform:rotate(45deg) scale(.85)}
.lede,.small,.say,.insights p{text-wrap:pretty}
.insights{display:grid;grid-template-columns:1fr 1fr;
gap:1px;background:var(--line);border:1px solid var(--line);border-radius:6px;
overflow:hidden;margin:.5rem 0}
.insights>div{background:var(--panel);padding:1.1rem 1.25rem}
.insights>div:last-child:nth-child(odd){grid-column:1/-1}
.insights b{display:block;font-weight:600;margin-bottom:.3rem}
.insights p{margin:0;line-height:1.55;color:#CBD5E3;max-width:62ch}
.notes{border:1px solid var(--line);border-radius:6px;background:var(--panel);
padding:.9rem 1.2rem;margin:.5rem 0}
.notes ul{margin:0;padding-left:1.1rem}.notes li{margin:.35rem 0;line-height:1.55}
.tag{display:inline-block;border:1px solid var(--mint);color:var(--mint);border-radius:4px;
padding:.1rem .5rem;font-size:.85rem;font-weight:600}
.arch{display:flex;justify-content:space-between;align-items:center;min-height:2.6rem}
.ico{width:2.4rem;height:2.4rem;background:var(--muted)}
.arch-name{font-size:1.25rem;font-weight:600;letter-spacing:-.01em;margin:.5rem 0 .1rem}
.arch-sum{line-height:1.5;margin:0 0 .7rem}
.arch-top{border-top:1px solid var(--line);padding-top:.7rem;margin-top:.7rem;font-size:.9rem;
line-height:1.45}.arch-top span{color:var(--muted);display:block}
[class*="st-key-arch-on"]{background:#10282F;border-color:var(--green)!important;
box-shadow:inset 0 0 0 1px var(--green)}
[class*="st-key-arch-on"] .ico{background:var(--mint)}
[class*="st-key-type_"]{margin-top:auto}
.foot{border-top:1px solid var(--line);margin-top:3rem;padding-top:1.1rem;
color:var(--muted);font-size:.86rem;line-height:1.6}
.sr,[data-testid="stNumberInput"] label em{position:absolute;width:1px;height:1px;
overflow:hidden;clip-path:inset(50%);white-space:nowrap}
[data-testid="stElementContainer"]:has(.sr){position:absolute;
width:1px!important;overflow:hidden}
.st-key-map_area{position:relative}
.st-key-map_area [data-testid="stElementContainer"]:has(.mapnote){position:absolute;z-index:1;
top:38%;left:50%;transform:translate(-50%,-50%);width:min(27rem,88%)}
.st-key-map_area:has(.choroplethlayer path) [data-testid="stElementContainer"]:has(.mapnote){
display:none}
.mapnote{visibility:hidden;animation:mapnote 0s 8s forwards;background:var(--raised);
border:1px solid var(--line);border-radius:6px;padding:1rem 1.2rem;line-height:1.55}
@keyframes mapnote{to{visibility:visible}}
@media(min-width:900px){.arch-sum{min-height:3rem}.arch-sum+.small{min-height:4.4rem}}
@media(max-width:640px){[data-testid="stMainBlockContainer"]{padding:4.8rem 1rem 2rem}
h1{font-size:1.9rem!important}.hero{font-size:2.35rem!important}
.duo{grid-auto-flow:row}.insights{grid-template-columns:1fr}.stats{grid-template-columns:1fr 1fr;gap:1rem}
.cards{grid-template-columns:1fr 1fr}.card{padding:.85rem .9rem}.card .v{font-size:1.25rem}
.bar{grid-template-columns:8rem 1fr 3.2rem}}
""" + "".join(map(_icon_css, ICONS)) + "</style>"


class Markup(str):
    """Text that is already safe HTML, so it is not escaped again."""


def html(markup: str) -> None:
    st.html(markup)


def title(heading: str, lede: str) -> None:
    st.title(heading, anchor=False)
    html(f'<p class="lede">{escape(lede)}</p>')


def small(text: str) -> None:
    html(f'<p class="small">{escape(text)}</p>')


def say(text: str) -> None:
    """The one-sentence takeaway."""
    html(f'<p class="say">{escape(text)}</p>')


def stats(items: list[tuple[str, str]]) -> None:
    """A strip of headline numbers: (number, what it counts)."""
    html('<div class="stats">' + "".join(
        f"<div><b>{escape(number)}</b><span>{escape(label)}</span></div>"
        for number, label in items) + "</div>")


def cards(items: list[tuple], lead: bool = False) -> None:
    """Metric cards: (label, value, detail). `lead` stresses the first."""
    cells = []
    for i, (label, value, detail) in enumerate(items):
        first = " lead" if lead and i == 0 else ""
        kind = "v" if any(c.isdigit() for c in value) else "v text"
        cells.append(f'<div class="card{first}"><div class="k">{escape(label)}</div>'
                     f'<div class="{kind}">{escape(value)}</div>'
                     f'<div class="s">{escape(detail)}</div></div>')
    html(f'<div class="cards">{"".join(cells)}</div>')


def table(headers: list[str], rows: list[list], numeric: set = frozenset(),
          total: bool = False) -> None:
    """HTML table. `numeric` holds right-aligned column positions."""
    def cell(tag, i, text):
        css = ' class="n"' if i in numeric else ""
        inner = text if isinstance(text, Markup) else escape(str(text))
        return f"<{tag}{css}>{inner}</{tag}>"

    head = "".join(cell("th", i, h) for i, h in enumerate(headers))
    body = ""
    for r, row in enumerate(rows):
        css = ' class="total"' if total and r == len(rows) - 1 else ""
        body += f"<tr{css}>" + "".join(
            cell("td", i, c) for i, c in enumerate(row)) + "</tr>"
    html(f'<div class="scroll"><table class="t"><thead><tr>{head}</tr></thead>'
         f"<tbody>{body}</tbody></table></div>")


def weight_bars(items: list[tuple[str, float]]) -> None:
    """Shares from 0 to 1. A full track is always 100%, so bars compare fairly."""
    rows = "".join(
        f'<div class="bar"><span>{escape(label)}</span><div class="track">'
        f'<div class="fill" style="width:{v:.1%}"></div></div>'
        f'<span class="n">{v:.1%}</span></div>' for label, v in items)
    html(rows + '<div class="bar axis"><span></span><div><span>0%</span>'
         "<span>50%</span><span>100%</span></div><span></span></div>")


def duo(a: tuple, b: tuple, gap: tuple | None = None) -> None:
    """Two-county header, plus an optional difference: (name, value, detail)."""
    parts = [("", Markup(f'<span class="key {css}"></span>{escape(item[0])}'),
              *item[1:]) for css, item in (("a", a), ("b", b))]
    if gap:
        parts.append(("gap", escape(gap[0]), *gap[1:]))
    html('<div class="duo">' + "".join(
        f'<div class="{css}"><div>{name}</div>'
        f'<div class="score">{escape(value)}</div>'
        f'<div class="small">{escape(detail)}</div></div>'
        for css, name, value, detail in parts) + "</div>")


def insights(items: list[tuple[str, str]]) -> None:
    """Short calculated findings: (heading, sentence)."""
    html('<div class="insights">' + "".join(
        f"<div><b>{escape(heading)}</b><p>{escape(text)}</p></div>"
        for heading, text in items) + "</div>")


def notes(items: list[str]) -> None:
    html('<div class="notes"><ul>' + "".join(
        f"<li>{escape(i)}</li>" for i in items) + "</ul></div>")


def chart(fig, key: str, description: str, **config) -> None:
    """A chart, with a hidden description for screen readers."""
    html(f'<p class="sr">{escape(description)}</p>')
    st.plotly_chart(fig, width="stretch", theme=None, key=key,
                    config={**CONFIG, **config})


def score_text(value) -> str:
    return "Not scored" if pd.isna(value) else f"{value:.1f}"


def map_notice() -> None:
    """Shown over the map after 8 seconds, unless its counties have drawn.

    The outlines load in the visitor's browser, so only the CSS can tell.
    """
    html('<div class="mapnote" role="status"><b>The map hasn\'t loaded.</b> Its '
         "county outlines come from an outside source that isn't responding. "
         "The rankings above are complete and unaffected.</div>")


def data_unavailable(problem: str) -> None:
    st.title("Rent data is unavailable", anchor=False)
    st.error(f"{problem} ARBITRAGE needs rent to score counties, and we never "
             "estimate it. Please try again in a few minutes.")
    st.button("Try again", type="primary")


def footer() -> None:
    html(f'<div class="foot">{RENT_CREDIT} Pay and jobs: '
         "U.S. Bureau of Labor Statistics. Migration: U.S. Census Bureau. "
         "Unemployment: BLS via USDA. Disasters: FEMA.<br>For education only. "
         "Average pay is not a starting salary, and nothing here is financial "
         "advice.</div>")

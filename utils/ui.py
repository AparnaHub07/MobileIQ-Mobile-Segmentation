"""Small HTML building blocks (cards, KPI tiles, pills) used by every page."""
from __future__ import annotations

from html import escape

import streamlit as st

from utils.theme import SEGMENT_COLORS, SEGMENT_ICONS

ASPECT_LABELS = [("Battery", "battery"), ("Camera", "camera"), ("Performance", "performance"),
                 ("Design", "design"), ("Display", "display")]


def _h(s: str) -> str:
    """Collapse whitespace so Markdown never treats indented HTML as a code block."""
    return " ".join(s.split())


def md(html: str):
    st.markdown(_h(html), unsafe_allow_html=True)


def hero(title: str, subtitle: str, eyebrow: str = ""):
    md(f'<div class="hero"><div class="eyebrow">{escape(eyebrow)}</div><h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>')


def section(title: str, subtitle: str = ""):
    sub = f"<p>{escape(subtitle)}</p>" if subtitle else ""
    md(f'<div class="sec"><h3>{escape(title)}</h3>{sub}<div class="bar"></div></div>')


def kpi(label: str, value: str, sub: str = "", icon: str = "") -> str:
    sub_html = f'<div class="sub">{escape(sub)}</div>' if sub else ""
    return _h(f'<div class="kpi"><span class="icon">{icon}</span><div class="label">{escape(label)}</div>'
              f'<div class="value">{escape(value)}</div>{sub_html}</div>')


def pill(segment: str) -> str:
    color = SEGMENT_COLORS.get(segment, "#A855F7")
    icon = SEGMENT_ICONS.get(segment, "")
    return f'<span class="pill" style="--seg:{color}">{icon} {escape(segment)}</span>'


def card(title: str, body: str, tag: str = "") -> str:
    tag_html = f'<div class="tagline">{escape(tag)}</div>' if tag else ""
    return _h(f'<div class="card">{tag_html}<h4>{escape(title)}</h4><p>{escape(body)}</p></div>')


def insight(title: str, body: str) -> str:
    return _h(f'<div class="insight"><div class="it">{escape(title)}</div><div class="ib">{escape(body)}</div></div>')


def segment_card(name: str, row) -> str:
    color = SEGMENT_COLORS.get(name, "#A855F7")
    icon = SEGMENT_ICONS.get(name, "")
    return _h(f'''
    <div class="segcard" style="--seg:{color}">
      <div class="t">{icon} {escape(name)}</div>
      <div class="big">{int(row["phones"])} phones</div>
      <div class="row"><span>Price range</span><b>${row["min_price"]:,.0f} - ${row["max_price"]:,.0f}</b></div>
      <div class="row"><span>Average price</span><b>${row["avg_price"]:,.0f}</b></div>
      <div class="row"><span>Average rating</span><b>{row["avg_rating"]:.2f}</b></div>
      <div class="row"><span>Positive reviews</span><b>{row["positive_pct"]:.1f}%</b></div>
      <div class="row"><span>Reviews</span><b>{int(row["reviews"]):,}</b></div>
      <div class="brands">{escape(str(row["brands"]))}</div>
    </div>''')


def phone_card(row) -> str:
    """Product card for the Explore page."""
    seg = row["segment"]
    color = SEGMENT_COLORS.get(seg, "#A855F7")
    bars = "".join(
        f'<div class="arow"><span>{label}</span><div class="atrack"><div class="afill" style="width:{row[key] / 5 * 100:.0f}%"></div></div>'
        f'<b>{row[key]:.2f}</b></div>'
        for label, key in ASPECT_LABELS
    )
    return _h(f'''
    <div class="pcard" style="--seg:{color}">
      <div class="top"><span class="brand-name">{escape(str(row["brand"]))}</span>{pill(seg)}</div>
      <div class="pname">{escape(str(row["model"]))}</div>
      <div class="pprice">${row["avg_price"]:,.0f}</div>
      <div class="prate"><span class="star">★</span> {row["avg_rating"]:.2f}
        <span class="muted">· {row["positive_pct"]:.0f}% positive · {int(row["review_count"]):,} reviews</span></div>
      {bars}
    </div>''')


def rec_card(rank: int, row) -> str:
    """One ranked recommendation."""
    color = SEGMENT_COLORS.get(row["segment"], "#A855F7")
    sim = float(row["similarity"])
    width = max(0.0, min(100.0, (sim + 1) / 2 * 100))
    diff = float(row["price_diff"])
    diff_txt = "same price" if abs(diff) < 0.5 else (f"${abs(diff):,.0f} cheaper" if diff < 0 else f"${diff:,.0f} pricier")
    same = " · ✓ same segment" if row["same_segment"] else ""
    return _h(f'''
    <div class="rec" style="--seg:{color}">
      <div class="rank">{rank}</div>
      <div class="mid">
        <div class="nm">{escape(str(row["model"]))}</div>
        <div class="meta">{escape(str(row["brand"]))} · ★ {row["avg_rating"]:.2f} · {pill(row["segment"])}</div>
        <div class="simbar"><div class="simfill" style="width:{width:.0f}%"></div></div>
        <div class="simtxt">Cosine similarity {sim:+.3f}{same}</div>
      </div>
      <div class="right"><div class="price">${row["avg_price"]:,.0f}</div><div class="delta">{diff_txt}</div></div>
    </div>''')


def setup_screen(missing: list[str]):
    """Friendly screen shown when the model / data files have not been added yet."""
    hero("Almost ready", "The app needs your trained files from Colab. Add them to the project folder and refresh this page.",
         "Setup required")
    items = "".join(f"<li><code>{escape(m)}</code></li>" for m in missing)
    md(f'''<div class="card"><div class="tagline">Missing files</div><h4>These files were not found</h4>
        <ul style="color:#B8BEDC;line-height:1.9">{items}</ul>
        <p style="margin-top:10px">1. Unzip the <b>model_files.zip</b> from Colab (Step 14) into the <code>model_files/</code> folder.<br>
        2. Put <code>mobile_reviews_cleaned.csv</code> (Colab Cell 10) into the <code>data/</code> folder.<br>
        3. Refresh this page.</p></div>''')


def error_screen(err: Exception):
    hero("Could not load the files", "The files were found but could not be read.", "Loading problem")
    st.error(f"{type(err).__name__}: {err}")
    st.info("If the message mentions scikit-learn or pickle, install the same scikit-learn version that was used in Colab "
            "(printed in Colab Cell 48) with:  pip install scikit-learn==<that version>")

"""Page 5 - Analytics & Insights: price vs rating, aspect ratings, brand comparison, sentiment, statistical tests."""
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils import data, ui
from utils.theme import PLOT_CONFIG, PURPLE_SCALE, SEGMENT_COLORS, SENTIMENT_COLORS, style_fig

b = data.load_bundle()
sig = data._signature()
rev, cat = b.reviews, b.products
order = b.segment_order
ASP = data.ASPECTS

ui.hero(
    "Analytics & Insights",
    "Price-rating analysis, aspect ratings, brand comparisons and statistical tests, all calculated from the cleaned review data.",
    "Deep dive",
)

zoom = st.toggle("Zoom charts to the data range", value=True,
                 help="Ratings are very close between phones. Zoom shows the small differences; switch it off to see the full 0 to 5 scale.")


def y_range(values, pad=0.02):
    """Zoomed axis around the data, or the honest full 0-5 scale."""
    if not zoom:
        return [0, 5]
    lo, hi = float(np.min(values)), float(np.max(values))
    gap = max(hi - lo, 0.05)
    return [lo - gap * 0.35 - pad, hi + gap * 0.35 + pad]


def rank_chart(labels, values, colors, title, height, fmt=".3f"):
    """Ranking of ratings. Zoomed view uses dots (not bars) so a cut axis never exaggerates bar lengths."""
    values = [float(v) for v in values]
    labels = list(labels)
    hover = f"%{{y}}: %{{x:{fmt}}}<extra></extra>"
    if not zoom:
        fig = go.Figure(go.Bar(x=values, y=labels, orientation="h", marker_color=colors, hovertemplate=hover))
        fig.update_xaxes(range=[0, 5])
    else:
        rng = y_range(values)
        fig = go.Figure()
        for lab, v in zip(labels, values):
            fig.add_trace(go.Scatter(x=[rng[0], v], y=[lab, lab], mode="lines", hoverinfo="skip", showlegend=False,
                                     line=dict(color="rgba(168,85,247,0.35)", width=2)))
        fig.add_trace(go.Scatter(x=values, y=labels, mode="markers", showlegend=False, hovertemplate=hover,
                                 marker=dict(size=13, color=colors, line=dict(color="#FFFFFF", width=1))))
        fig.update_xaxes(range=rng)
    fig.update_layout(title=title)
    return style_fig(fig, height, legend=False)


t_price, t_aspect, t_brand, t_sent, t_stats = st.tabs(
    ["💰 Price vs rating", "🎯 Aspect ratings", "🏷️ Brands", "💬 Sentiment & markets", "🧪 Statistical tests"])

# ------------------------------------------------------------------ price vs rating
with t_price:
    r_rev = rev["price_usd"].corr(rev["rating"])
    r_phone = cat["avg_price"].corr(cat["avg_rating"])
    m1, m2, m3 = st.columns(3)
    m1.markdown(ui.kpi("Correlation (all reviews)", f"{r_rev:+.3f}", f"n = {len(rev):,}", "📈"), unsafe_allow_html=True)
    m2.markdown(ui.kpi("Correlation (22 phones)", f"{r_phone:+.3f}", "average price vs average rating", "📉"), unsafe_allow_html=True)
    m3.markdown(ui.kpi("Rating range across phones", f"{cat['avg_rating'].min():.2f} - {cat['avg_rating'].max():.2f}", "average rating per phone", "⭐"), unsafe_allow_html=True)
    st.write("")

    c1, c2 = st.columns(2)
    names_on = c1.checkbox("Show phone names", value=False)
    sc = px.scatter(cat, x="avg_price", y="avg_rating", color="segment", color_discrete_map=SEGMENT_COLORS,
                    category_orders={"segment": order}, size="review_count", size_max=24, text="model" if names_on else None,
                    hover_name="model", hover_data={"brand": True, "avg_price": ":$,.0f", "avg_rating": ":.2f", "review_count": ":,"})
    sc.update_traces(textposition="top center", textfont=dict(size=9), marker=dict(line=dict(color="#0B1020", width=1)))
    sc.update_layout(title="Average price vs average rating (one dot per phone)", xaxis_title="Average price (USD)",
                     yaxis=dict(title="Average rating", range=y_range(cat["avg_rating"])))
    c1.plotly_chart(style_fig(sc, 460), width="stretch", config=PLOT_CONFIG)

    bands = pd.qcut(rev["price_usd"], 5)
    g = rev.groupby(bands, observed=True)["rating"].agg(["mean", "std", "count"])
    g["ci"] = 1.96 * g["std"] / np.sqrt(g["count"])
    labels = [f"${iv.left:,.0f} - ${iv.right:,.0f}" for iv in g.index]
    hov = "%{x}<br>mean rating %{y:.3f}<extra></extra>"
    err = dict(type="data", array=g["ci"], color="#E9D5FF")
    if zoom:    # dots, because a cut bar axis would exaggerate differences
        band = go.Figure(go.Scatter(x=labels, y=g["mean"], mode="lines+markers", error_y=err, hovertemplate=hov,
                                    marker=dict(size=12, color="#C084FC", line=dict(color="#fff", width=1)),
                                    line=dict(color="rgba(168,85,247,0.45)", width=2)))
    else:
        band = go.Figure(go.Bar(x=labels, y=g["mean"], error_y=err, marker_color="#A855F7", hovertemplate=hov))
    band.update_layout(title="Rating by price band (whiskers = 95% CI)",
                       xaxis_title="Price band (5 equal groups of reviews)",
                       yaxis=dict(title="Average rating",
                                  range=y_range(np.concatenate([(g["mean"] - g["ci"]).values, (g["mean"] + g["ci"]).values]))))
    c2.plotly_chart(style_fig(band, 460, legend=False), width="stretch", config=PLOT_CONFIG)
    st.caption("A correlation near zero and overlapping confidence intervals mean the data shows no clear link between price and rating.")

# ------------------------------------------------------------------ aspects
with t_aspect:
    aspect_names = list(ASP.keys())
    c1, c2 = st.columns([1.15, 1])
    z = cat.set_index("model")[aspect_names]
    heat = go.Figure(go.Heatmap(z=z.values, x=[a.capitalize() for a in aspect_names], y=list(z.index), colorscale=PURPLE_SCALE,
                                zmin=(float(z.values.min()) if zoom else 1), zmax=(float(z.values.max()) if zoom else 5),
                                text=np.round(z.values, 2), texttemplate="%{text}", hovertemplate="%{y} · %{x}: %{z:.2f}<extra></extra>"))
    heat.update_layout(title="Average aspect rating per phone (sorted by segment, then price)", yaxis=dict(autorange="reversed"))
    c1.plotly_chart(style_fig(heat, 640, legend=False), width="stretch", config=PLOT_CONFIG)

    seg_asp = rev.groupby("segment")[list(ASP.values())].mean().reindex(order)
    lo, hi = float(seg_asp.values.min()), float(seg_asp.values.max())
    radar = go.Figure()
    for s in order:
        vals = list(seg_asp.loc[s].values)
        radar.add_trace(go.Scatterpolar(r=vals + vals[:1], theta=[a.capitalize() for a in aspect_names] + [aspect_names[0].capitalize()],
                                        name=s, fill="toself", opacity=0.5, line=dict(color=SEGMENT_COLORS[s], width=2)))
    rng = [lo - 0.03, hi + 0.03] if zoom else [0, 5]
    radar.update_layout(title="Aspect profile of each segment", polar=dict(bgcolor="rgba(0,0,0,0)", radialaxis=dict(range=rng, gridcolor="rgba(255,255,255,0.1)"),
                                                                           angularaxis=dict(gridcolor="rgba(255,255,255,0.1)")))
    c2.plotly_chart(style_fig(radar, 380), width="stretch", config=PLOT_CONFIG)

    pick = c2.selectbox("Rank phones by", [a.capitalize() for a in aspect_names] + ["Overall rating"])
    col = "avg_rating" if pick == "Overall rating" else pick.lower()
    rk = cat.sort_values(col)
    c2.plotly_chart(rank_chart(rk["model"], rk[col], [SEGMENT_COLORS[s] for s in rk["segment"]], f"{pick} by phone", 560),
                    width="stretch", config=PLOT_CONFIG)

# ------------------------------------------------------------------ brands
with t_brand:
    bs = data.brand_summary(b)
    metrics = {"Average price (USD)": "avg_price", "Average rating": "avg_rating", "Positive reviews (%)": "positive_pct",
               "Average helpful votes": "helpful_votes", "Number of reviews": "reviews", "Number of phones": "phones"}
    pick = st.radio("Compare brands by", list(metrics), horizontal=True)
    col = metrics[pick]
    srt = bs.sort_values(col)
    seg_colors = [SEGMENT_COLORS[s] for s in srt["segment"]]
    title = f"{pick} by brand (colour = the brand's segment)"
    if col in ("avg_rating", "helpful_votes"):          # tiny differences: dots when zoomed, full-scale bars otherwise
        bf = rank_chart(srt["brand"], srt[col], seg_colors, title, 420, fmt=".3f")
    else:                                                # other metrics: ordinary bars starting at zero
        bf = go.Figure(go.Bar(x=srt[col], y=srt["brand"], orientation="h", marker_color=seg_colors,
                              text=[f"{v:,.2f}" if v < 100 else f"{v:,.0f}" for v in srt[col]], textposition="outside",
                              hovertemplate="%{y}: %{x:,.2f}<extra></extra>"))
        bf.update_layout(title=title)
        bf = style_fig(bf, 420, legend=False)
    st.plotly_chart(bf, width="stretch", config=PLOT_CONFIG)
    show = bs.rename(columns={"brand": "Brand", "phones": "Phones", "reviews": "Reviews", "avg_price": "Avg price", "avg_rating": "Avg rating",
                              "helpful_votes": "Helpful votes", "positive_pct": "Positive %", "segment": "Segment"})
    st.dataframe(show, hide_index=True, width="stretch", column_config={
        "Avg price": st.column_config.NumberColumn(format="$%.0f"), "Avg rating": st.column_config.NumberColumn(format="%.3f"),
        "Helpful votes": st.column_config.NumberColumn(format="%.2f"), "Positive %": st.column_config.NumberColumn(format="%.1f%%")})

# ------------------------------------------------------------------ sentiment & markets
with t_sent:
    c1, c2 = st.columns(2)
    group = c1.radio("Sentiment by", ["segment", "brand", "country"], horizontal=True, format_func=str.capitalize)
    ct = pd.crosstab(rev[group], rev["sentiment"], normalize="index") * 100
    ct = ct[["Positive", "Neutral", "Negative"]]
    if group == "segment":
        ct = ct.reindex(order)
    sf = go.Figure()
    for s in ct.columns:
        sf.add_trace(go.Bar(x=ct.index, y=ct[s], name=s, marker_color=SENTIMENT_COLORS[s], text=[f"{v:.0f}%" for v in ct[s]], textposition="inside"))
    sf.update_layout(barmode="stack", title=f"Sentiment share by {group}", yaxis_title="% of reviews")
    c1.plotly_chart(style_fig(sf, 420), width="stretch", config=PLOT_CONFIG)

    mix = pd.crosstab(rev["country"], rev["segment"], normalize="index")[order] * 100
    mf = go.Figure()
    for s in order:
        mf.add_trace(go.Bar(x=mix.index, y=mix[s], name=s, marker_color=SEGMENT_COLORS[s], text=[f"{v:.0f}%" for v in mix[s]], textposition="inside"))
    mf.update_layout(barmode="stack", title="Segment share of reviews by country", yaxis_title="% of reviews")
    c2.plotly_chart(style_fig(mf, 420), width="stretch", config=PLOT_CONFIG)

    c3, c4 = st.columns(2)
    cr = rev.groupby("country")["rating"].mean().sort_values()
    c3.plotly_chart(rank_chart(cr.index, cr.values, ["#C084FC"] * len(cr), "Average rating by country", 380),
                    width="stretch", config=PLOT_CONFIG)

    q = rev.assign(q=rev["review_date"].dt.to_period("Q").dt.to_timestamp()).groupby(["q", "segment"])["rating"].mean().reset_index()
    tf = px.line(q, x="q", y="rating", color="segment", color_discrete_map=SEGMENT_COLORS, category_orders={"segment": order}, markers=True)
    tf.update_layout(title="Average rating per quarter, by segment", xaxis_title="", yaxis=dict(title="Average rating", range=y_range(q["rating"])))
    c4.plotly_chart(style_fig(tf, 380), width="stretch", config=PLOT_CONFIG)

    src = rev.groupby("source").size().sort_values()
    sf2 = go.Figure(go.Bar(x=src.values, y=src.index, orientation="h", marker_color="#A855F7", hovertemplate="%{y}: %{x:,}<extra></extra>"))
    sf2.update_layout(title="Reviews by source (Unknown = source missing in the raw data)")
    st.plotly_chart(style_fig(sf2, 320, legend=False), width="stretch", config=PLOT_CONFIG)

# ------------------------------------------------------------------ stats
with t_stats:
    st.markdown("Each test asks: *is there statistically significant evidence of a difference?* "
                "A p-value below 0.05 means yes. A p-value of 0.05 or more means **no significant evidence of a difference**, "
                "which is not the same as proving the groups are equal.")
    tests = data.stat_tests(sig).rename(columns={"test": "Test", "p_value": "p-value", "evidence": "Result"})
    st.dataframe(tests, hide_index=True, width="stretch", column_config={"p-value": st.column_config.NumberColumn(format="%.3f")})
    n_sig = int((tests["p-value"] < 0.05).sum())
    if n_sig == 0:
        st.success(f"All {len(tests)} tests show no significant evidence of a difference: the segments differ in price, not in rating, "
                   "aspect ratings, sentiment or review source.")
    else:
        st.info(f"{n_sig} of {len(tests)} tests show significant evidence of a difference. See the table for which ones.")

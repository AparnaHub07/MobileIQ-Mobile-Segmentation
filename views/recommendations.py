"""Page 4 - AI Recommendations: top similar phones from the SAVED cosine similarity matrix."""
import plotly.graph_objects as go
import streamlit as st

from utils import data, ui
from utils.theme import PLOT_CONFIG, PURPLE_SCALE, SEGMENT_COLORS, style_fig

b = data.load_bundle()
sig = data._signature()
cat = b.products
order = b.segment_order
by_model = cat.set_index("model")

ui.hero(
    "AI Recommendations",
    "Pick a phone, set a price limit and get the most similar phones. The ranking uses the cosine similarity matrix "
    "calculated in your notebook, with phones from the same K-Means segment ranked first.",
    "Cosine similarity recommender",
)

# ------------------------------------------------------------------ controls
models = list(cat.sort_values(["brand", "model"])["model"])
wanted = st.session_state.pop("rec_target", None) or st.session_state.get("rec_last")
start = models.index(wanted) if wanted in models else models.index("Pixel 7a") if "Pixel 7a" in models else 0

with st.container(border=True):
    c1, c2, c3 = st.columns([1.6, 1.4, 1])
    chosen = c1.selectbox(
        "Select a phone", models, index=start, key="rec_select_widget",
        format_func=lambda m: f"{m}  ·  {by_model.loc[m, 'brand']}  ·  ${by_model.loc[m, 'avg_price']:,.0f}",
    )
    p_lo, p_hi = int(cat["avg_price"].min()), int(cat["avg_price"].max()) + 1
    max_price = c2.slider("Price limit (USD)", p_lo, p_hi, p_hi, step=5, format="$%d",
                          help="Only phones at or below this price are recommended. Leave at the maximum for no limit.")
    top_n = c3.slider("Number of results", 3, 10, 5)
    t1, t2, _ = st.columns([1.2, 1.2, 1.6])
    seg_first = t1.toggle("Same segment first", value=True,
                          help="Phones from the same K-Means segment are ranked first, then everything is ranked by cosine similarity.")
    no_brand = t2.toggle("Hide same brand", value=False)
st.session_state["rec_last"] = chosen

own = by_model.loc[chosen]
limit = None if max_price >= p_hi else float(max_price)
recs = data.recommend(b, chosen, top_n=top_n, same_segment_first=seg_first, max_price=limit, exclude_same_brand=no_brand)

# ------------------------------------------------------------------ selected phone
color = SEGMENT_COLORS[own["segment"]]
ui.md(f'''<div class="card" style="border-color:{color}88"><div class="tagline">Selected phone</div>
    <h4 style="font-size:1.4rem">{own.name} <span style="color:#9AA3C7;font-weight:500;font-size:1rem">· {own["brand"]}</span></h4>
    <p>{ui.pill(own["segment"])} &nbsp; <b style="color:#fff">${own["avg_price"]:,.0f}</b> &nbsp;·&nbsp; ★ {own["avg_rating"]:.2f}
    &nbsp;·&nbsp; {own["positive_pct"]:.0f}% positive &nbsp;·&nbsp; {int(own["review_count"]):,} reviews</p></div>''')

if recs.empty:
    st.warning("No phones match this price limit. Raise the price limit or switch off 'Hide same brand'.")
    st.stop()

if len(recs) < top_n:
    st.info(f"Only {len(recs)} phone(s) match your filters, so fewer than {top_n} results are shown.")

# ------------------------------------------------------------------ results
ui.section(f"Top {len(recs)} recommendations", "Ranked by segment (if switched on) and cosine similarity")
left, right = st.columns([1.15, 1])

with left:
    for i, (_, row) in enumerate(recs.iterrows(), start=1):
        st.markdown(ui.rec_card(i, row), unsafe_allow_html=True)
    export = recs[["model", "brand", "segment", "avg_price", "avg_rating", "similarity"]].rename(columns={
        "model": "Recommended phone", "brand": "Brand", "segment": "Segment", "avg_price": "Avg price", "avg_rating": "Avg rating",
        "similarity": "Cosine similarity"})
    st.download_button("⬇️ Download recommendations (CSV)", export.to_csv(index=False).encode("utf-8"),
                       file_name=f"recommendations_{chosen.replace(' ', '_')}.csv", mime="text/csv")

with right:
    rev_recs = recs.iloc[::-1]
    bar = go.Figure(go.Bar(
        x=rev_recs["similarity"], y=rev_recs["model"], orientation="h",
        marker_color=[SEGMENT_COLORS[s] for s in rev_recs["segment"]],
        text=[f"${p:,.0f}" for p in rev_recs["avg_price"]], textposition="outside",
        hovertemplate="%{y}<br>similarity %{x:+.3f}<extra></extra>",
    ))
    bar.update_layout(title="Cosine similarity (label = price)", xaxis=dict(range=[-1, 1.15], title="similarity"))
    bar.add_vline(x=0, line_color="rgba(255,255,255,0.3)")
    st.plotly_chart(style_fig(bar, 60 * len(recs) + 120, legend=False), width="stretch", config=PLOT_CONFIG)

    pdf = b.pca_df
    others = pdf[~pdf["model"].isin(list(recs["model"]) + [chosen])]
    picks = pdf[pdf["model"].isin(recs["model"])]
    me = pdf[pdf["model"] == chosen]
    mp = go.Figure()
    mp.add_trace(go.Scatter(x=others["PC1"], y=others["PC2"], mode="markers", name="Other phones", hovertext=others["model"],
                            marker=dict(size=9, color="rgba(154,163,199,0.35)")))
    mp.add_trace(go.Scatter(x=picks["PC1"], y=picks["PC2"], mode="markers+text", name="Recommended", text=picks["model"],
                            textposition="top center", textfont=dict(size=9),
                            marker=dict(size=14, symbol="diamond", color="#A855F7", line=dict(color="#fff", width=1))))
    mp.add_trace(go.Scatter(x=me["PC1"], y=me["PC2"], mode="markers+text", name="Selected", text=me["model"], textposition="bottom center",
                            marker=dict(size=18, symbol="star", color="#FBBF24", line=dict(color="#fff", width=1))))
    mp.update_layout(title="Where they sit on the segment map", xaxis_title="PC1 (mostly price)", yaxis_title="PC2")
    st.plotly_chart(style_fig(mp, 380), width="stretch", config=PLOT_CONFIG)

# ------------------------------------------------------------------ method + validation + matrix
with st.expander("How the recommendations are made"):
    w = b.cfg["rec_weights"]
    feats = ", ".join(b.cfg["rec_features"])
    st.markdown(
        f"1. Each phone is described by **{len(b.cfg['rec_features'])} features** ({feats}), standardised with the saved scaler.\n"
        f"2. Price is given a weight of **×{w[0]:g}**, because the quality ratings are almost identical across phones.\n"
        "3. **Cosine similarity** between every pair of phones was calculated in the notebook and saved as the similarity matrix used here.\n"
        "4. With *Same segment first* on, phones from the selected phone's K-Means segment come first, then all phones are ranked by similarity.\n\n"
        "Cosine similarity can be negative because the features are standardised: it compares the *pattern* of a phone's features, "
        "not how close the values are. That is why the segment rule helps."
    )

with st.expander("How good are these recommendations? (validation on the real data)"):
    val = data.validation_table(sig).rename(columns={
        "method": "Method", "avg_price_gap_top3": "Avg price gap of top 3 ($)", "same_brand_top3": "Same brand in top 3"})
    st.dataframe(val, hide_index=True, width="stretch", column_config={
        "Avg price gap of top 3 ($)": st.column_config.NumberColumn(format="$%.0f"),
        "Same brand in top 3": st.column_config.NumberColumn(format="%.2f")})
    st.caption("Lower price gap means the recommended phones are closer in price to the selected phone. This measures price and brand "
               "closeness only. There is no user purchase data, so real user preference cannot be measured.")

with st.expander("Similarity matrix (all phones)"):
    names = list(cat["model"])                      # already sorted by segment and price
    mat = b.sim.loc[names, names]
    heat = go.Figure(go.Heatmap(z=mat.values, x=names, y=names, zmin=-1, zmax=1, colorscale=PURPLE_SCALE,
                                hovertemplate="%{y} vs %{x}: %{z:.2f}<extra></extra>"))
    heat.update_layout(title="Cosine similarity between phones (sorted by segment, then price)", yaxis=dict(autorange="reversed"))
    st.plotly_chart(style_fig(heat, 640, legend=False), width="stretch", config=PLOT_CONFIG)

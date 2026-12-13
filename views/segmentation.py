"""Page 2 - Product Segmentation: the real Budget / Mid-range / Premium assignments from the K-Means model."""
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils import data, ui
from utils.theme import PLOT_CONFIG, SEGMENT_COLORS, style_fig

b = data.load_bundle()
cat, rev, cfg = b.products, b.reviews, b.cfg
order = b.segment_order
seg_table = data.segment_summary(b)

ui.hero(
    "Product Segmentation",
    "These are the real segment assignments produced by your trained K-Means model. Filter a segment, compare phones, "
    "or test the saved model on a phone that is not in the dataset.",
    "K-Means segments",
)

selected = st.multiselect("Show segments", order, default=order, help="Filters every chart and table on this page.")
if not selected:
    st.info("Select at least one segment to see the results.")
    st.stop()

view = cat[cat["segment"].isin(selected)]
tab_map, tab_prof, tab_cmp, tab_try = st.tabs(["🗺️ Cluster map", "🧾 Segment profiles", "⚖️ Compare phones", "🧪 Try the model"])

# ------------------------------------------------------------------ cluster map
with tab_map:
    show_names = st.checkbox("Show phone names on the map", value=True)
    pts = b.pca_df[b.pca_df["segment"].isin(selected)]
    fig = px.scatter(
        pts, x="PC1", y="PC2", color="segment", color_discrete_map=SEGMENT_COLORS, category_orders={"segment": order},
        size="review_count", size_max=26, text="model" if show_names else None, opacity=0.92,
        hover_data={"brand": True, "avg_price": ":$,.0f", "avg_rating": ":.2f", "review_count": ":,", "PC1": False, "PC2": False},
        hover_name="model",
    )
    fig.update_traces(textposition="top center", textfont=dict(size=10, color="#D7DAF0"), marker=dict(line=dict(color="#0B1020", width=1.5)))
    cent = b.centroids_df[b.centroids_df["segment"].isin(selected)]
    fig.add_trace(go.Scatter(
        x=cent["PC1"], y=cent["PC2"], mode="markers", name="Segment centre", hovertext=cent["segment"] + " centre",
        marker=dict(symbol="x", size=14, color="#FFFFFF", line=dict(width=2, color="#FFFFFF")),
    ))
    fig.update_layout(title=f"K-Means segments in 2D (PCA) · {b.explained.sum() * 100:.0f}% of the variation shown",
                      xaxis_title=f"PC1 ({b.explained[0] * 100:.0f}%)", yaxis_title=f"PC2 ({b.explained[1] * 100:.0f}%)")
    st.plotly_chart(style_fig(fig, 560), width="stretch", config=PLOT_CONFIG)
    st.caption("Each dot is one phone (size = number of reviews). PC1 is almost entirely price, so the segments line up from left (cheap) "
               "to right (expensive). The small differences in quality ratings create the vertical spread.")

    sorted_view = view.sort_values("avg_price")
    bar = px.bar(sorted_view, x="model", y="avg_price", color="segment", color_discrete_map=SEGMENT_COLORS,
                 category_orders={"segment": order}, hover_data={"brand": True, "avg_price": ":$,.0f"})
    bar.update_layout(title="Average price of every phone, coloured by segment", xaxis_title="", yaxis_title="USD",
                      xaxis_tickangle=-40)
    st.plotly_chart(style_fig(bar, 420), width="stretch", config=PLOT_CONFIG)

# ------------------------------------------------------------------ profiles
with tab_prof:
    cols = st.columns(len(selected))
    for col, name in zip(cols, selected):
        col.markdown(ui.segment_card(name, seg_table.loc[name]), unsafe_allow_html=True)

    ui.section("Phones in the selected segments")
    show = view[["segment", "brand", "model", "avg_price", "avg_rating", "positive_pct", "review_count"]].rename(columns={
        "segment": "Segment", "brand": "Brand", "model": "Model", "avg_price": "Avg price", "avg_rating": "Avg rating",
        "positive_pct": "Positive %", "review_count": "Reviews"})
    st.dataframe(
        show, hide_index=True, width="stretch",
        column_config={
            "Avg price": st.column_config.NumberColumn(format="$%.0f"),
            "Avg rating": st.column_config.ProgressColumn(format="%.2f", min_value=0, max_value=5),
            "Positive %": st.column_config.ProgressColumn(format="%.1f%%", min_value=0, max_value=100),
            "Reviews": st.column_config.NumberColumn(format="%d"),
        },
    )

    rv = rev[rev["segment"].isin(selected)]
    box = px.box(rv, x="segment", y="price_usd", color="segment", color_discrete_map=SEGMENT_COLORS,
                 category_orders={"segment": order}, points=False)
    box.update_layout(title="Price spread of every review, by segment", xaxis_title="", yaxis_title="Price (USD)")
    st.plotly_chart(style_fig(box, 400, legend=False), width="stretch", config=PLOT_CONFIG)

# ------------------------------------------------------------------ compare
with tab_cmp:
    models = list(view["model"])
    default = [g["model"].iloc[0] for _, g in view.groupby("segment", sort=False)][:4]
    chosen = st.multiselect("Choose 2 to 4 phones to compare", models, default=default, max_selections=4)
    if len(chosen) < 2:
        st.info("Pick at least two phones.")
    else:
        comp = view.set_index("model").loc[chosen]
        axes = ["battery", "camera", "performance", "design", "display"]
        lo, hi = float(comp[axes].min().min()), float(comp[axes].max().max())
        radar = go.Figure()
        for m in chosen:
            vals = [comp.loc[m, a] for a in axes]
            radar.add_trace(go.Scatterpolar(
                r=vals + vals[:1], theta=[a.capitalize() for a in axes] + [axes[0].capitalize()], name=m, fill="toself", opacity=0.55,
                line=dict(color=SEGMENT_COLORS[comp.loc[m, "segment"]], width=2),
            ))
        radar.update_layout(polar=dict(bgcolor="rgba(0,0,0,0)", radialaxis=dict(range=[lo - 0.03, hi + 0.03], gridcolor="rgba(255,255,255,0.1)"),
                                       angularaxis=dict(gridcolor="rgba(255,255,255,0.1)")),
                            title="Aspect ratings (radial axis zoomed to the data range)")
        c1, c2 = st.columns([1.1, 1])
        c1.plotly_chart(style_fig(radar, 470), width="stretch", config=PLOT_CONFIG)
        table = comp.assign(**{
            "Brand": comp["brand"], "Segment": comp["segment"],
            "Avg price": comp["avg_price"].map("${:,.0f}".format), "Avg rating": comp["avg_rating"].map("{:.2f}".format),
            "Positive %": comp["positive_pct"].map("{:.1f}%".format), "Helpful votes": comp["avg_helpful_votes"].map("{:.2f}".format),
            "Reviews": comp["review_count"].map("{:,}".format),
        })[["Brand", "Segment", "Avg price", "Avg rating", "Positive %", "Helpful votes", "Reviews"]]
        c2.dataframe(table.T, width="stretch")   # every cell is text, so it displays cleanly
        c2.caption("The ratings differ only in the second decimal place. Price is the real difference between these phones.")

# ------------------------------------------------------------------ try the model
with tab_try:
    st.markdown("Use the **saved K-Means model and scaler** to place a phone that is not in the dataset into a segment.")
    means = cat[cfg["cluster_features"]].mean()
    c1, c2 = st.columns([1, 1.15])
    with c1:
        price = st.slider("Price (USD)", 100, 1800, 620, step=10)
        vals = {"avg_price": float(price)}
        names = {"avg_rating": "Overall rating", "battery": "Battery", "camera": "Camera", "performance": "Performance",
                 "design": "Design", "display": "Display"}
        for key, label in names.items():
            vals[key] = st.slider(label, 1.0, 5.0, round(float(means[key]), 2), step=0.05)
    res = data.predict_segment(b, vals)
    with c2:
        color = SEGMENT_COLORS[res["segment"]]
        ui.md(f'''<div class="segcard" style="--seg:{color}"><div class="t">Predicted segment</div>
            <div class="big">{res["segment"]}</div>
            <div class="row"><span>Price entered</span><b>${price:,}</b></div>
            <div class="brands">Made by the saved K-Means model after applying the saved scaler and the price ×{cfg["cluster_weights"][0]:g} weight.</div></div>''')
        d = res["distances"]
        dist_fig = go.Figure(go.Bar(x=d["distance"], y=d["segment"], orientation="h",
                                    marker_color=[SEGMENT_COLORS[s] for s in d["segment"]],
                                    text=[f"{v:.2f}" for v in d["distance"]], textposition="outside"))
        dist_fig.update_layout(title="Distance to each segment centre (smaller = closer)", yaxis=dict(autorange="reversed"))
        st.plotly_chart(style_fig(dist_fig, 230, legend=False), width="stretch", config=PLOT_CONFIG)
        nn = res["nearest"][["model", "brand", "segment", "avg_price"]].rename(columns={
            "model": "Closest phones", "brand": "Brand", "segment": "Segment", "avg_price": "Avg price"})
        st.dataframe(nn, hide_index=True, width="stretch", column_config={"Avg price": st.column_config.NumberColumn(format="$%.0f")})
    st.caption("Because price carries the largest weight in the model, the predicted segment is driven mainly by price.")

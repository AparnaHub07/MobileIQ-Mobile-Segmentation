"""Page 3 - Explore Mobiles: search, brand / segment / price / rating filters and product cards."""
import math

import streamlit as st

from utils import data, ui

b = data.load_bundle()
cat = b.products
order = b.segment_order

ui.hero(
    "Explore Mobiles",
    "Search every phone in the dataset and filter by brand, segment, price and rating. "
    "Each card shows real averages calculated from the reviews.",
    "Product explorer",
)

p_min, p_max = int(math.floor(cat["avg_price"].min())), int(math.ceil(cat["avg_price"].max()))
r_min, r_max = float(math.floor(cat["avg_rating"].min() * 100) / 100), float(math.ceil(cat["avg_rating"].max() * 100) / 100)

with st.container(border=True):
    f1, f2, f3 = st.columns([1.4, 1.3, 1.3])
    query = f1.text_input("🔍 Search", placeholder="Type a model or brand, e.g. Pixel, iPhone, Realme")
    brands = f2.multiselect("Brand", sorted(cat["brand"].unique()), placeholder="All brands")
    segs = f3.multiselect("Segment", order, placeholder="All segments")
    f4, f5, f6 = st.columns([1.6, 1.2, 1.2])
    price_range = f4.slider("Price range (USD)", p_min, p_max, (p_min, p_max), step=5)
    min_rating = f5.slider("Minimum average rating", r_min, r_max, r_min, step=0.01)
    sort_by = f6.selectbox("Sort by", ["Price: low to high", "Price: high to low", "Rating: high to low",
                                       "Positive reviews: high to low", "Most reviewed"])

res = cat.copy()
if query.strip():
    q = query.strip().lower()
    res = res[res["model"].str.lower().str.contains(q, regex=False) | res["brand"].str.lower().str.contains(q, regex=False)]
if brands:
    res = res[res["brand"].isin(brands)]
if segs:
    res = res[res["segment"].isin(segs)]
res = res[(res["avg_price"] >= price_range[0]) & (res["avg_price"] <= price_range[1]) & (res["avg_rating"] >= min_rating)]

sort_map = {
    "Price: low to high": ("avg_price", True), "Price: high to low": ("avg_price", False),
    "Rating: high to low": ("avg_rating", False), "Positive reviews: high to low": ("positive_pct", False),
    "Most reviewed": ("review_count", False),
}
col, asc = sort_map[sort_by]
res = res.sort_values(col, ascending=asc).reset_index(drop=True)

st.markdown(f"**{len(res)}** of {len(cat)} phones match your filters")

if res.empty:
    st.warning("No phones match these filters. Try widening the price range, lowering the minimum rating or clearing the search.")
    st.stop()

tab_cards, tab_table = st.tabs(["🃏 Cards", "📋 Table"])

with tab_cards:
    PER_ROW = 3
    for start in range(0, len(res), PER_ROW):
        cols = st.columns(PER_ROW)
        for c, (_, row) in zip(cols, res.iloc[start:start + PER_ROW].iterrows()):
            with c:
                st.markdown(ui.phone_card(row), unsafe_allow_html=True)
                if st.button("✨ Find similar phones", key=f"sim_{row['model']}", width="stretch"):
                    st.session_state["rec_target"] = row["model"]
                    st.switch_page("views/recommendations.py")

with tab_table:
    show = res[["brand", "model", "segment", "avg_price", "avg_rating", "positive_pct", "review_count",
                "battery", "camera", "performance", "design", "display"]].rename(columns={
        "brand": "Brand", "model": "Model", "segment": "Segment", "avg_price": "Avg price", "avg_rating": "Avg rating",
        "positive_pct": "Positive %", "review_count": "Reviews", "battery": "Battery", "camera": "Camera",
        "performance": "Performance", "design": "Design", "display": "Display"})
    st.dataframe(
        show, hide_index=True, width="stretch",
        column_config={
            "Avg price": st.column_config.NumberColumn(format="$%.0f"),
            "Avg rating": st.column_config.ProgressColumn(format="%.2f", min_value=0, max_value=5),
            "Positive %": st.column_config.ProgressColumn(format="%.1f%%", min_value=0, max_value=100),
        },
    )
    st.download_button("⬇️ Download these results (CSV)", show.to_csv(index=False).encode("utf-8"),
                       file_name="filtered_mobiles.csv", mime="text/csv")

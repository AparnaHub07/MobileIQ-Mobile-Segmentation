"""Page 1 - Overview: KPI cards, segment distribution and key insights (all from the real data)."""
import plotly.graph_objects as go
import streamlit as st

from utils import data, ui
from utils.theme import PLOT_CONFIG, SEGMENT_COLORS, style_fig

b = data.load_bundle()
sig = data._signature()
rev, cat = b.reviews, b.products
seg = data.segment_summary(b)
order = b.segment_order
cfg = b.cfg

ui.hero(
    "Mobile Product Segmentation & Recommendation",
    "Every chart on this page comes from the analysed review data and your trained K-Means model. "
    "Explore the segments, browse phones and get similar-phone recommendations.",
    "Overview",
)

# ------------------------------------------------------------------ KPI cards
kpis = [
    ("Reviews analysed", f"{len(rev):,}", "after cleaning", "🗂️"),
    ("Mobile phones", f"{cat['model'].nunique()}", f"{cat['brand'].nunique()} brands", "📱"),
    ("Countries", f"{rev['country'].nunique()}", f"{rev['review_date'].min():%b %Y} - {rev['review_date'].max():%b %Y}", "🌍"),
    ("Average price", f"${rev['price_usd'].mean():,.0f}", f"${rev['price_usd'].min():,.0f} - ${rev['price_usd'].max():,.0f}", "💵"),
    ("Average rating", f"{rev['rating'].mean():.2f} / 5", f"{(rev['sentiment'] == 'Positive').mean() * 100:.0f}% positive reviews", "⭐"),
    ("Segments found", f"{len(order)}", "K-Means clusters", "🧩"),
]
for col, k in zip(st.columns(6), kpis):
    col.markdown(ui.kpi(*k), unsafe_allow_html=True)

# ------------------------------------------------------------------ segment distribution
ui.section("Segment distribution", "How the phones and their prices are spread across the K-Means segments")
c1, c2, c3 = st.columns([1.1, 1, 1])
colors = [SEGMENT_COLORS[s] for s in order]

donut = go.Figure(go.Pie(
    labels=order, values=seg["phones"], hole=0.62, marker=dict(colors=colors, line=dict(color="#0B1020", width=3)),
    textinfo="label+value", hovertemplate="%{label}: %{value} phones (%{percent})<extra></extra>", sort=False,
))
donut.update_layout(title="Phones per segment", annotations=[dict(text=f"<b>{int(seg['phones'].sum())}</b><br>phones", showarrow=False, font=dict(size=16))])
c1.plotly_chart(style_fig(donut, 330, legend=False), width="stretch", config=PLOT_CONFIG)

price = go.Figure(go.Bar(x=order, y=seg["avg_price"], marker_color=colors, text=[f"${v:,.0f}" for v in seg["avg_price"]],
                         textposition="outside", hovertemplate="%{x}: $%{y:,.0f}<extra></extra>"))
price.update_layout(title="Average price (USD)", yaxis=dict(range=[0, seg["avg_price"].max() * 1.18]))
c2.plotly_chart(style_fig(price, 330, legend=False), width="stretch", config=PLOT_CONFIG)

rating = go.Figure(go.Bar(x=order, y=seg["avg_rating"], marker_color=colors, text=[f"{v:.2f}" for v in seg["avg_rating"]],
                          textposition="outside", hovertemplate="%{x}: %{y:.2f}<extra></extra>"))
rating.update_layout(title="Average rating (full 0 to 5 scale)", yaxis=dict(range=[0, 5.4]))
c3.plotly_chart(style_fig(rating, 330, legend=False), width="stretch", config=PLOT_CONFIG)

for col, name in zip(st.columns(len(order)), order):
    col.markdown(ui.segment_card(name, seg.loc[name]), unsafe_allow_html=True)

# ------------------------------------------------------------------ insights
ui.section("Key insights", "Written automatically from the real numbers in your data and model")
left, right = st.columns(2)
for i, item in enumerate(data.key_insights(sig)):
    (left if i % 2 == 0 else right).markdown(ui.insight(item["title"], item["body"]), unsafe_allow_html=True)

# ------------------------------------------------------------------ how it works
ui.section("How this app works")
w_c, w_r = cfg["cluster_weights"][0], cfg["rec_weights"][0]
ui.md(f'''
<span class="chip">Cleaning & EDA</span><span class="arrow">→</span>
<span class="chip">Scaling</span><span class="arrow">→</span>
<span class="chip">K-Means · k = {cfg.get("final_k", len(order))} · price ×{w_c:g}</span><span class="arrow">→</span>
<span class="chip">{" / ".join(order)}</span><span class="arrow">→</span>
<span class="chip">Cosine recommender · price ×{w_r:g}</span>''')

ui.section("Jump to")
n1, n2, n3, n4 = st.columns(4)
n1.page_link("views/segmentation.py", label="Product Segmentation", icon="🧩")
n2.page_link("views/explore.py", label="Explore Mobiles", icon="🔎")
n3.page_link("views/recommendations.py", label="AI Recommendations", icon="✨")
n4.page_link("views/analytics.py", label="Analytics & Insights", icon="📊")

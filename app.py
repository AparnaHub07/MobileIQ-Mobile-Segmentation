
"""MobileIQ - Mobile Product Segmentation & Recommendation System (Streamlit app).

Run with:   streamlit run app.py
"""
import streamlit as st

from utils import data, theme, ui

st.set_page_config(
    page_title="MobileIQ | Segmentation & Recommendations",
    page_icon="📱",
    layout="wide",
    initial_sidebar_state="expanded",
)
theme.inject_css()

# ---- make sure the files from Colab are in place
missing = data.missing_files()
if missing:
    ui.setup_screen(missing)
    st.stop()

try:
    bundle = data.load_bundle()
except Exception as err:  # noqa: BLE001 - show a friendly message instead of a traceback
    ui.error_screen(err)
    st.stop()

# ---- pages (navigation is drawn in the sidebar below)
PAGES = [
    st.Page("views/overview.py", title="Overview", icon="🏠", default=True),
    st.Page("views/segmentation.py", title="Product Segmentation", icon="🧩"),
    st.Page("views/explore.py", title="Explore Mobiles", icon="🔎"),
    st.Page("views/recommendations.py", title="AI Recommendations", icon="✨"),
    st.Page("views/analytics.py", title="Analytics & Insights", icon="📊"),
]
nav = st.navigation(PAGES, position="hidden")

with st.sidebar:
    ui.md('<div class="brand"><div class="logo">📱</div><div><div class="name">MobileIQ</div>'
          '<div class="tag">Segmentation · Recommendations</div></div></div>')
    for page in PAGES:
        st.page_link(page, label=page.title, icon=page.icon)
    cfg = bundle.cfg
    ui.md(f'''<div class="side-note"><b>Model in use</b><br>
        K-Means · k = {cfg.get("final_k", len(bundle.segment_order))} · price weight ×{cfg["cluster_weights"][0]:g}<br>
        Recommender · cosine similarity · price weight ×{cfg["rec_weights"][0]:g}<br>
        <b>{len(bundle.products)}</b> phones · <b>{len(bundle.reviews):,}</b> reviews</div>''')

nav.run()

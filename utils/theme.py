"""Visual theme: deep navy / charcoal background with electric purple and violet accents."""
import plotly.graph_objects as go
import streamlit as st

# ---------------------------------------------------------------- palette
BG = "#0B1020"
CARD = "#141A2E"
TEXT = "#E6E8F5"
MUTED = "#9AA3C7"
PURPLE = "#A855F7"      # electric purple
VIOLET = "#7C3AED"      # violet
LAVENDER = "#C4B5FD"

SEGMENT_ORDER = ["Budget", "Mid-range", "Premium"]
SEGMENT_COLORS = {"Budget": "#38BDF8", "Mid-range": "#A855F7", "Premium": "#F472B6"}
SEGMENT_ICONS = {"Budget": "🪙", "Mid-range": "⚡", "Premium": "👑"}
PURPLE_SCALE = [[0, "#1E1B4B"], [0.5, "#6D28D9"], [1, "#C084FC"]]   # for heatmaps on the dark background
SENTIMENT_COLORS = {"Positive": "#34D399", "Neutral": "#94A3B8", "Negative": "#FB7185"}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Sora:wght@600;700;800&display=swap');

.stApp {
    font-family: 'Inter', sans-serif;
    background:
        radial-gradient(1100px 560px at 8% -8%, rgba(124,58,237,0.20), transparent 60%),
        radial-gradient(900px 480px at 100% 0%, rgba(168,85,247,0.13), transparent 55%),
        linear-gradient(180deg, #0A0F1F 0%, #0D1224 55%, #11111B 100%);
    background-attachment: fixed;
}
header[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }
.block-container { padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1280px; }

h1, h2, h3 { font-family: 'Sora', 'Inter', sans-serif !important; letter-spacing: -0.01em; }

/* ---------- sidebar ---------- */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0B1020 0%, #10132A 100%);
    border-right: 1px solid rgba(168,85,247,0.18);
}
.brand { display:flex; align-items:center; gap:12px; padding: 6px 4px 16px 4px; }
.brand .logo {
    width:42px; height:42px; border-radius:12px; display:flex; align-items:center; justify-content:center;
    background: linear-gradient(135deg,#7C3AED,#C084FC); font-size:1.3rem;
    box-shadow: 0 6px 20px rgba(124,58,237,0.45);
}
.brand .name { font-family:'Sora',sans-serif; font-weight:800; font-size:1.25rem; color:#fff; line-height:1.1; }
.brand .tag { font-size:0.7rem; color:#A78BFA; letter-spacing:.12em; text-transform:uppercase; }
a[data-testid="stPageLink-NavLink"] {
    border-radius: 12px; padding: 0.55rem 0.8rem; margin-bottom: 4px; border: 1px solid transparent;
    transition: all .18s ease;
}
a[data-testid="stPageLink-NavLink"]:hover {
    background: rgba(168,85,247,0.14); border-color: rgba(168,85,247,0.35); transform: translateX(3px);
}
a[data-testid="stPageLink-NavLink"][aria-current="page"] {
    background: linear-gradient(135deg, rgba(124,58,237,0.38), rgba(168,85,247,0.18));
    border-color: rgba(168,85,247,0.6);
}
.side-note {
    margin-top: 14px; padding: 12px 14px; border-radius: 14px; font-size: .78rem; color: #AEB5D6;
    background: rgba(20,26,46,0.8); border: 1px solid rgba(168,85,247,0.18); line-height: 1.55;
}
.side-note b { color:#E9D5FF; }

/* ---------- hero ---------- */
.hero {
    padding: 28px 32px; border-radius: 22px; margin-bottom: 22px; position: relative; overflow: hidden;
    background: linear-gradient(135deg, rgba(124,58,237,0.38), rgba(168,85,247,0.12) 55%, rgba(56,189,248,0.07));
    border: 1px solid rgba(168,85,247,0.38); box-shadow: 0 12px 44px rgba(124,58,237,0.20);
}
.hero::after {
    content:""; position:absolute; right:-60px; top:-60px; width:240px; height:240px; border-radius:50%;
    background: radial-gradient(circle, rgba(192,132,252,0.35), transparent 70%);
}
.hero .eyebrow { letter-spacing:.16em; text-transform:uppercase; font-size:.72rem; color:#C4B5FD; font-weight:600; }
.hero h1 {
    font-size: 2.15rem; margin: 6px 0 8px 0; padding: 0; line-height: 1.15;
    background: linear-gradient(90deg,#FFFFFF,#E9D5FF 45%,#C084FC); -webkit-background-clip: text;
    background-clip: text; color: transparent;
}
.hero p { color:#B8BEDC; max-width: 800px; margin: 0; font-size: 1rem; line-height: 1.6; }

/* ---------- section titles ---------- */
.sec { margin: 26px 0 12px 0; }
.sec h3 { margin:0; font-size:1.25rem; color:#fff; padding:0; }
.sec p { margin: 3px 0 0 0; color:#9AA3C7; font-size:.88rem; }
.sec .bar { width:42px; height:3px; border-radius:3px; margin-top:8px; background:linear-gradient(90deg,#A855F7,#7C3AED); }

/* ---------- KPI cards ---------- */
.kpi {
    background: rgba(20,26,46,0.78); border: 1px solid rgba(168,85,247,0.22); border-radius: 18px;
    padding: 16px 18px; transition: all .2s ease; height: 100%; min-height: 132px;
}
.kpi:hover { transform: translateY(-4px); border-color: rgba(168,85,247,0.65); box-shadow: 0 10px 30px rgba(124,58,237,0.28); }
.kpi .icon { float:right; font-size:1.35rem; opacity:.95; }
.kpi .label { font-size:.7rem; color:#9AA3C7; text-transform:uppercase; letter-spacing:.09em; font-weight:600; }
.kpi .value { font-family:'Sora',sans-serif; font-size:1.75rem; font-weight:700; color:#fff; margin-top:6px; }
.kpi .sub { font-size:.76rem; color:#A78BFA; margin-top:2px; }

/* ---------- generic card ---------- */
.card {
    background: rgba(20,26,46,0.78); border: 1px solid rgba(168,85,247,0.2); border-radius: 18px;
    padding: 18px 20px; height: 100%; transition: all .2s ease;
}
.card:hover { border-color: rgba(168,85,247,0.55); box-shadow: 0 8px 26px rgba(124,58,237,0.2); }
.card h4 { margin: 0 0 6px 0; font-family:'Sora',sans-serif; font-size: 1.02rem; color:#fff; }
.card p { margin: 0; color:#B8BEDC; font-size:.9rem; line-height:1.6; }
.card .tagline { font-size:.7rem; letter-spacing:.12em; text-transform:uppercase; color:#A78BFA; font-weight:700; margin-bottom:8px; }

/* ---------- segment card ---------- */
.segcard {
    border-radius: 18px; padding: 18px 20px; background: rgba(20,26,46,0.8);
    border: 1px solid color-mix(in srgb, var(--seg) 45%, transparent); position: relative; overflow:hidden; height: 100%;
}
.segcard::before { content:""; position:absolute; left:0; top:0; bottom:0; width:4px; background: var(--seg); }
.segcard .t { font-family:'Sora',sans-serif; font-size:1.1rem; font-weight:700; color:#fff; }
.segcard .big { font-family:'Sora',sans-serif; font-size:1.6rem; font-weight:700; color: var(--seg); margin: 6px 0 2px 0; }
.segcard .row { display:flex; justify-content:space-between; font-size:.84rem; color:#AEB5D6; padding: 3px 0; }
.segcard .row b { color:#fff; font-weight:600; }
.segcard .brands { margin-top:8px; font-size:.8rem; color:#9AA3C7; }

/* ---------- pills ---------- */
.pill {
    display:inline-block; padding: 3px 11px; border-radius: 999px; font-size:.7rem; font-weight:700; letter-spacing:.04em;
    color: var(--seg); background: color-mix(in srgb, var(--seg) 16%, transparent);
    border: 1px solid color-mix(in srgb, var(--seg) 55%, transparent);
}
.chip {
    display:inline-block; padding: 6px 14px; border-radius: 999px; font-size:.8rem; font-weight:600; color:#E9D5FF;
    background: rgba(124,58,237,0.2); border: 1px solid rgba(168,85,247,0.4); margin: 3px 4px 3px 0;
}
.arrow { color:#A78BFA; margin: 0 2px; }

/* ---------- phone card ---------- */
.pcard {
    border-radius: 18px; padding: 16px 18px 14px 18px; background: rgba(20,26,46,0.85); margin-bottom: 8px;
    border: 1px solid rgba(168,85,247,0.2); transition: all .2s ease; position: relative; overflow:hidden;
}
.pcard::before { content:""; position:absolute; left:0; right:0; top:0; height:3px; background: var(--seg); }
.pcard:hover { transform: translateY(-4px); border-color: color-mix(in srgb, var(--seg) 70%, transparent); box-shadow: 0 12px 32px rgba(124,58,237,0.26); }
.pcard .top { display:flex; justify-content:space-between; align-items:center; }
.pcard .brand-name { font-size:.72rem; color:#9AA3C7; text-transform:uppercase; letter-spacing:.1em; font-weight:600; }
.pcard .pname { font-family:'Sora',sans-serif; font-size:1.18rem; font-weight:700; color:#fff; margin: 8px 0 2px 0; }
.pcard .pprice { font-family:'Sora',sans-serif; font-size:1.55rem; font-weight:700; color:var(--seg); }
.pcard .prate { font-size:.84rem; color:#C7CCE6; margin: 4px 0 10px 0; }
.pcard .prate .star { color:#FBBF24; }
.pcard .muted { color:#8E97BD; }
.arow { display:flex; align-items:center; gap:8px; font-size:.72rem; color:#9AA3C7; margin: 3px 0; }
.arow span { width:74px; }
.arow b { width:34px; text-align:right; color:#E6E8F5; font-weight:600; }
.atrack { flex:1; height:6px; border-radius:6px; background: rgba(255,255,255,0.07); overflow:hidden; }
.afill { height:100%; border-radius:6px; background: linear-gradient(90deg,#7C3AED,#C084FC); }

/* ---------- recommendation cards ---------- */
.rec {
    display:flex; gap:16px; align-items:center; padding: 14px 18px; margin-bottom: 10px; border-radius: 16px;
    background: rgba(20,26,46,0.85); border: 1px solid rgba(168,85,247,0.2); transition: all .2s ease;
}
.rec:hover { border-color: color-mix(in srgb, var(--seg) 70%, transparent); transform: translateX(4px); box-shadow: 0 8px 26px rgba(124,58,237,0.22); }
.rec .rank {
    min-width: 40px; height: 40px; border-radius: 12px; display:flex; align-items:center; justify-content:center;
    font-family:'Sora',sans-serif; font-weight:800; color:#fff; background: linear-gradient(135deg,#7C3AED,#A855F7);
}
.rec .mid { flex:1; min-width:0; }
.rec .nm { font-family:'Sora',sans-serif; font-weight:700; color:#fff; font-size:1.05rem; }
.rec .meta { font-size:.8rem; color:#9AA3C7; margin-top:2px; }
.rec .right { text-align:right; min-width: 130px; }
.rec .price { font-family:'Sora',sans-serif; font-weight:700; color: var(--seg); font-size:1.15rem; }
.rec .delta { font-size:.75rem; color:#9AA3C7; }
.simbar { height:7px; border-radius:7px; background: rgba(255,255,255,0.07); margin-top:8px; overflow:hidden; }
.simfill { height:100%; border-radius:7px; background: linear-gradient(90deg,#7C3AED,#E879F9); }
.simtxt { font-size:.74rem; color:#C4B5FD; margin-top:4px; }

/* ---------- insight ---------- */
.insight { border-left: 3px solid #A855F7; padding: 4px 0 4px 14px; margin-bottom: 14px; }
.insight .it { font-family:'Sora',sans-serif; font-weight:700; color:#fff; font-size:.98rem; }
.insight .ib { color:#B8BEDC; font-size:.88rem; line-height:1.55; margin-top:2px; }

/* ---------- streamlit widgets ---------- */
.stButton > button, .stDownloadButton > button {
    border-radius: 12px; border: 1px solid rgba(168,85,247,0.55); color:#fff; font-weight:600;
    background: linear-gradient(135deg,#6D28D9,#A855F7); transition: all .18s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover {
    border-color:#E9D5FF; transform: translateY(-2px); box-shadow: 0 8px 22px rgba(168,85,247,0.4); color:#fff;
}
button[data-baseweb="tab"] { font-weight:600; }
button[data-baseweb="tab"][aria-selected="true"] { color:#D8B4FE; }
[data-baseweb="tab-highlight"] { background-color:#A855F7 !important; }
[data-baseweb="select"] > div, .stTextInput input, .stNumberInput input {
    background-color: rgba(20,26,46,0.9) !important; border-radius: 12px !important;
}
[data-testid="stExpander"] { border: 1px solid rgba(168,85,247,0.22) !important; border-radius: 14px !important; background: rgba(20,26,46,0.55); }
div[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 18px; }
[data-testid="stDataFrame"] { border-radius: 14px; overflow: hidden; }
::-webkit-scrollbar { width: 9px; height: 9px; }
::-webkit-scrollbar-thumb { background: rgba(168,85,247,0.4); border-radius: 8px; }
::-webkit-scrollbar-track { background: transparent; }
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def style_fig(fig: go.Figure, height: int = 420, legend: bool = True) -> go.Figure:
    """Apply the dark purple look to any Plotly figure."""
    fig.update_layout(
        template="plotly_dark",
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color=TEXT, size=12),
        margin=dict(l=10, r=10, t=48, b=10),
        showlegend=legend,
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=11)),
        hoverlabel=dict(bgcolor="#1B2140", bordercolor=PURPLE, font=dict(color="#FFFFFF")),
        title=dict(font=dict(family="Sora, Inter, sans-serif", size=15, color="#FFFFFF"), x=0.01),
    )
    fig.update_xaxes(gridcolor="rgba(255,255,255,0.06)", zerolinecolor="rgba(255,255,255,0.10)", linecolor="rgba(255,255,255,0.12)")
    fig.update_yaxes(gridcolor="rgba(255,255,255,0.06)", zerolinecolor="rgba(255,255,255,0.10)", linecolor="rgba(255,255,255,0.12)")
    return fig


PLOT_CONFIG = {"displayModeBar": False}

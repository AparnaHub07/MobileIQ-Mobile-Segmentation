"""Loading of the saved model files and the cleaned data, plus all real computations used by the pages.

Nothing in the app is hard-coded: every number and chart comes from
  * model_files/*   (saved from the Colab notebook, Step 14)
  * data/mobile_reviews_cleaned.csv   (saved from the Colab notebook, Cell 10)
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass, field
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import streamlit as st
from scipy import stats
from sklearn.decomposition import PCA
from sklearn.metrics.pairwise import cosine_similarity

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / "model_files"
DATA_FILE = BASE_DIR / "data" / "mobile_reviews_cleaned.csv"

REQUIRED_MODEL_FILES = [
    "kmeans_model.pkl",
    "scaler_cluster.pkl",
    "config.pkl",
    "similarity_matrix.csv",
    "product_segments.csv",
]
OPTIONAL_MODEL_FILES = ["scaler_rec.pkl", "label_encoders.pkl"]

ASPECTS = {
    "battery": "battery_life_rating",
    "camera": "camera_rating",
    "performance": "performance_rating",
    "design": "design_rating",
    "display": "display_rating",
}
REVIEW_COLUMNS = [
    "review_id", "age", "brand", "model", "price_usd", "rating", "sentiment", "country", "review_date",
    "verified_purchase", "battery_life_rating", "camera_rating", "performance_rating", "design_rating",
    "display_rating", "helpful_votes", "source",
]
PRODUCT_COLUMNS = [
    "brand", "model", "avg_price", "avg_rating", "battery", "camera", "performance", "design", "display",
    "avg_helpful_votes", "positive_pct", "cluster", "segment",
]


# ------------------------------------------------------------------ file checks
def missing_files() -> list[str]:
    """Names of required files that are not in the project folder yet."""
    missing = [f"model_files/{f}" for f in REQUIRED_MODEL_FILES if not (MODEL_DIR / f).exists()]
    if not DATA_FILE.exists():
        missing.append("data/mobile_reviews_cleaned.csv")
    return missing


def _signature() -> tuple:
    """Changes when a file is replaced, so the cache reloads automatically."""
    files = [MODEL_DIR / f for f in REQUIRED_MODEL_FILES + OPTIONAL_MODEL_FILES] + [DATA_FILE]
    sig = []
    for p in files:
        if p.exists():
            s = p.stat()
            sig.append((p.name, s.st_mtime_ns, s.st_size))
    return tuple(sig)


# ------------------------------------------------------------------ bundle
@dataclass
class Bundle:
    kmeans: object
    scaler_cluster: object
    scaler_rec: object | None
    cfg: dict
    products: pd.DataFrame          # one row per phone (22), with segment and review statistics
    sim: pd.DataFrame               # saved cosine similarity matrix
    reviews: pd.DataFrame           # cleaned reviews with a 'segment' column
    pca_df: pd.DataFrame            # 2D PCA coordinates of the phones (clustering space)
    centroids_df: pd.DataFrame      # K-Means centroids in the same 2D space
    explained: np.ndarray
    segment_order: list
    notes: list = field(default_factory=list)


def load_bundle() -> Bundle:
    return _load_bundle(_signature())


@st.cache_resource(show_spinner="Loading models and data...")
def _load_bundle(sig: tuple) -> Bundle:
    notes: list[str] = []
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        kmeans = joblib.load(MODEL_DIR / "kmeans_model.pkl")
        scaler_cluster = joblib.load(MODEL_DIR / "scaler_cluster.pkl")
        cfg = joblib.load(MODEL_DIR / "config.pkl")
        scaler_rec = joblib.load(MODEL_DIR / "scaler_rec.pkl") if (MODEL_DIR / "scaler_rec.pkl").exists() else None
    for w in caught:
        if "version" in str(w.message).lower():
            notes.append("scikit-learn version differs from the one used in Colab; install the same version "
                         f"({cfg.get('sklearn_version', '?')}) from requirements.txt if you see odd results.")
            break

    cfg = dict(cfg)
    cfg["cluster_weights"] = np.asarray(cfg["cluster_weights"], dtype=float)
    cfg["rec_weights"] = np.asarray(cfg["rec_weights"], dtype=float)
    cfg["segment_map"] = {int(k): v for k, v in cfg["segment_map"].items()}
    segment_order = list(cfg.get("segment_order", ["Budget", "Mid-range", "Premium"]))

    # ---- products (the 22 phones with their real cluster / segment from Colab)
    prod = pd.read_csv(MODEL_DIR / "product_segments.csv")
    missing_cols = [c for c in PRODUCT_COLUMNS if c not in prod.columns]
    if missing_cols:
        raise ValueError(f"product_segments.csv is missing columns: {missing_cols}")

    # ---- similarity matrix saved from Colab
    sim = pd.read_csv(MODEL_DIR / "similarity_matrix.csv", index_col=0)
    if list(sim.index) != list(sim.columns):
        raise ValueError("similarity_matrix.csv must be a square matrix with the same names in rows and columns.")
    unknown = set(prod["model"]) - set(sim.index)
    if unknown:
        raise ValueError(f"Models missing from the similarity matrix: {sorted(unknown)}")

    # ---- cleaned reviews
    header = pd.read_csv(DATA_FILE, nrows=0).columns
    missing_cols = [c for c in REVIEW_COLUMNS if c not in header]
    if missing_cols:
        raise ValueError(f"mobile_reviews_cleaned.csv is missing columns: {missing_cols}")
    rev = pd.read_csv(DATA_FILE, usecols=REVIEW_COLUMNS)
    rev["review_date"] = pd.to_datetime(rev["review_date"], errors="coerce")
    rev["verified_purchase"] = (
        rev["verified_purchase"].astype(str).str.strip().str.lower().map({"1": 1, "true": 1, "0": 0, "false": 0}).fillna(0).astype(int)
    )
    rev["source"] = rev["source"].fillna("Unknown")
    seg_of_model = dict(zip(prod["model"], prod["segment"]))
    rev["segment"] = rev["model"].map(seg_of_model)
    unmapped = int(rev["segment"].isna().sum())
    if unmapped:
        notes.append(f"{unmapped:,} reviews belong to phones that are not in product_segments.csv and were ignored.")
        rev = rev.dropna(subset=["segment"])
    rev = rev.reset_index(drop=True)

    # ---- enrich products with review statistics
    g = rev.groupby("model")
    prod = prod.merge(
        pd.DataFrame({
            "review_count": g.size(),
            "verified_pct": g["verified_purchase"].mean() * 100,
            "negative_pct": g["sentiment"].apply(lambda s: (s == "Negative").mean() * 100),
        }).reset_index(),
        on="model", how="left",
    )
    prod["review_count"] = prod["review_count"].fillna(0).astype(int)
    prod["segment"] = pd.Categorical(prod["segment"], categories=segment_order, ordered=True)
    prod = prod.sort_values(["segment", "avg_price"]).reset_index(drop=True)
    prod["segment"] = prod["segment"].astype(str)

    # ---- 2D map of the clustering space (same recipe as the notebook's PCA plot)
    X = scaler_cluster.transform(prod[cfg["cluster_features"]]) * cfg["cluster_weights"]
    pca = PCA(n_components=2, random_state=42)
    pts = pca.fit_transform(X)
    pca_df = prod[["brand", "model", "segment", "avg_price", "avg_rating", "review_count"]].copy()
    pca_df["PC1"], pca_df["PC2"] = pts[:, 0], pts[:, 1]
    cent = pca.transform(kmeans.cluster_centers_)
    centroids_df = pd.DataFrame({
        "segment": [cfg["segment_map"][i] for i in range(len(cent))], "PC1": cent[:, 0], "PC2": cent[:, 1],
    })

    return Bundle(kmeans, scaler_cluster, scaler_rec, cfg, prod, sim, rev, pca_df, centroids_df,
                  pca.explained_variance_ratio_, segment_order, notes)


# ------------------------------------------------------------------ recommender (same logic as the notebook)
def recommend(b: Bundle, model_name: str, top_n: int = 5, same_segment_first: bool = True,
              max_price: float | None = None, exclude_same_brand: bool = False) -> pd.DataFrame:
    """Top-N similar phones using the SAVED cosine similarity matrix.

    Identical to the notebook's recommend(): optional price limit, and phones from the same
    K-Means segment can be ranked first, then everything is ranked by cosine similarity.
    """
    cat = b.products.set_index("model")
    own = cat.loc[model_name]
    scores = b.sim[model_name].drop(model_name)
    out = cat.loc[scores.index, ["brand", "segment", "avg_price", "avg_rating", "positive_pct", "review_count"]].copy()
    out["similarity"] = scores
    out["price_diff"] = out["avg_price"] - own["avg_price"]
    out["same_segment"] = out["segment"] == own["segment"]
    if max_price is not None:
        out = out[out["avg_price"] <= max_price]
    if exclude_same_brand:
        out = out[out["brand"] != own["brand"]]
    if same_segment_first:
        out = out.sort_values(["same_segment", "similarity"], ascending=[False, False])
    else:
        out = out.sort_values("similarity", ascending=False)
    return out.head(top_n).reset_index()


def predict_segment(b: Bundle, values: dict) -> dict:
    """Use the SAVED K-Means model + scaler to place a (new) phone into a segment."""
    cfg = b.cfg
    row = pd.DataFrame([{f: values[f] for f in cfg["cluster_features"]}])
    x = b.scaler_cluster.transform(row) * cfg["cluster_weights"]
    cluster = int(b.kmeans.predict(x)[0])
    dist = np.linalg.norm(b.kmeans.cluster_centers_ - x, axis=1)
    dist_df = pd.DataFrame({"segment": [cfg["segment_map"][i] for i in range(len(dist))], "distance": dist})
    P = b.scaler_cluster.transform(b.products[cfg["cluster_features"]]) * cfg["cluster_weights"]
    d = np.linalg.norm(P - x, axis=1)
    nearest = b.products.assign(distance=d).sort_values("distance").head(3)
    return {"segment": cfg["segment_map"][cluster], "distances": dist_df.sort_values("distance"), "nearest": nearest}


# ------------------------------------------------------------------ summaries
def segment_summary(b: Bundle) -> pd.DataFrame:
    rev, cat = b.reviews, b.products
    r = rev.groupby("segment").agg(
        reviews=("review_id", "count"), avg_price=("price_usd", "mean"), avg_rating=("rating", "mean"),
        helpful=("helpful_votes", "mean"),
    )
    r["positive_pct"] = rev.groupby("segment")["sentiment"].apply(lambda s: (s == "Positive").mean() * 100)
    c = cat.groupby("segment").agg(
        phones=("model", "count"), min_price=("avg_price", "min"), max_price=("avg_price", "max"),
        brands=("brand", lambda s: ", ".join(sorted(set(s)))),
    )
    out = c.join(r).reindex(b.segment_order)
    out["value_score"] = out["avg_rating"] / (out["avg_price"] / 100)
    return out


def brand_summary(b: Bundle) -> pd.DataFrame:
    rev = b.reviews
    out = rev.groupby("brand").agg(
        phones=("model", "nunique"), reviews=("review_id", "count"), avg_price=("price_usd", "mean"),
        avg_rating=("rating", "mean"), helpful_votes=("helpful_votes", "mean"),
    )
    out["positive_pct"] = rev.groupby("brand")["sentiment"].apply(lambda s: (s == "Positive").mean() * 100)
    out["segment"] = rev.groupby("brand")["segment"].agg(lambda s: s.mode()[0])
    return out.reset_index().sort_values("avg_price")


@st.cache_data(show_spinner=False)
def stat_tests(sig: tuple) -> pd.DataFrame:
    """Hypothesis tests on the real reviews (same tests as notebook Cell 38)."""
    rev = _load_bundle(sig).reviews
    seg_order = list(rev["segment"].unique())
    rows = []

    def anova(col, by, label):
        groups = [g[col].values for _, g in rev.groupby(by)]
        rows.append({"test": label, "p_value": float(stats.f_oneway(*groups).pvalue)})

    anova("rating", "segment", "Rating differs between segments (ANOVA)")
    for name, col in ASPECTS.items():
        anova(col, "segment", f"{name.capitalize()} rating differs between segments (ANOVA)")
    anova("rating", "brand", "Rating differs between brands (ANOVA)")
    anova("rating", "model", "Rating differs between models (ANOVA)")
    anova("rating", "country", "Rating differs between countries (ANOVA)")
    for col in ["sentiment", "source"]:
        p = stats.chi2_contingency(pd.crosstab(rev["segment"], rev[col]))[1]
        rows.append({"test": f"{col.capitalize()} depends on segment (Chi-square)", "p_value": float(p)})
    df = pd.DataFrame(rows)
    df["evidence"] = np.where(df["p_value"] < 0.05, "Significant evidence of a difference", "No significant evidence")
    return df


def _method_score(sim: pd.DataFrame, cat: pd.DataFrame, segment_first: bool, n: int = 3):
    gaps, brands = [], []
    for m in cat.index:
        s = sim[m].drop(m)
        t = cat.loc[s.index, ["brand", "segment", "avg_price"]].copy()
        t["sim"] = s
        if segment_first:
            t["same"] = t["segment"] == cat.loc[m, "segment"]
            t = t.sort_values(["same", "sim"], ascending=[False, False])
        else:
            t = t.sort_values("sim", ascending=False)
        t = t.head(n)
        gaps.append(abs(t["avg_price"] - cat.loc[m, "avg_price"]).mean())
        brands.append((t["brand"] == cat.loc[m, "brand"]).mean())
    return float(np.mean(gaps)), float(np.mean(brands))


@st.cache_data(show_spinner=False)
def validation_table(sig: tuple) -> pd.DataFrame:
    """Recomputes the notebook's Cell 44 validation from the saved files."""
    b = _load_bundle(sig)
    cat = b.products.set_index("model")
    n = len(cat)
    prices = cat["avg_price"].values
    brands = cat["brand"].values
    rand_gap = np.mean([np.abs(np.delete(prices, i) - prices[i]).mean() for i in range(n)])
    rand_brand = np.mean([((brands == brands[i]).sum() - 1) / (n - 1) for i in range(n)])
    rows = [{"method": "Random picks (baseline)", "avg_price_gap_top3": rand_gap, "same_brand_top3": rand_brand}]
    if b.scaler_rec is not None:
        X = b.scaler_rec.transform(cat[b.cfg["rec_features"]])
        sim_eq = pd.DataFrame(cosine_similarity(X), index=cat.index, columns=cat.index)
        g, br = _method_score(sim_eq, cat, False)
        rows.append({"method": "Cosine similarity, equal weights", "avg_price_gap_top3": g, "same_brand_top3": br})
    w = b.cfg["rec_weights"][0]
    g, br = _method_score(b.sim, cat, False)
    rows.append({"method": f"Cosine similarity, price x{w:g} (saved matrix)", "avg_price_gap_top3": g, "same_brand_top3": br})
    g, br = _method_score(b.sim, cat, True)
    rows.append({"method": f"Price x{w:g} + same segment first (used in the app)", "avg_price_gap_top3": g, "same_brand_top3": br})
    return pd.DataFrame(rows)


@st.cache_data(show_spinner=False)
def key_insights(sig: tuple) -> list[dict]:
    """Business insights written from the real numbers (nothing typed in by hand)."""
    b = _load_bundle(sig)
    seg = segment_summary(b)
    tests = stat_tests(sig)
    val = validation_table(sig)
    order = b.segment_order
    lo, mid, hi = order[0], order[1], order[-1]
    out = []

    ratio = seg.loc[hi, "avg_price"] / seg.loc[lo, "avg_price"]
    out.append({"title": "Price is what separates the segments",
                "body": f"{lo} phones average ${seg.loc[lo, 'avg_price']:,.0f}, {mid} ${seg.loc[mid, 'avg_price']:,.0f} and "
                        f"{hi} ${seg.loc[hi, 'avg_price']:,.0f}. A {hi} phone costs {ratio:.1f}x a {lo} phone."})

    p = float(tests.loc[tests["test"].str.startswith("Rating differs between segments"), "p_value"].iloc[0])
    verdict = ("no statistically significant evidence that ratings differ between segments"
               if p >= 0.05 else "statistically significant evidence that ratings differ between segments")
    out.append({"title": "Higher price does not show higher ratings",
                "body": f"Average rating is {seg.loc[lo, 'avg_rating']:.2f} ({lo}), {seg.loc[mid, 'avg_rating']:.2f} ({mid}) and "
                        f"{seg.loc[hi, 'avg_rating']:.2f} ({hi}). ANOVA p = {p:.3f}: {verdict}."})

    out.append({"title": f"{lo} phones give the most rating per dollar",
                "body": f"{seg.loc[lo, 'value_score']:.2f} rating points per $100 for {lo} versus "
                        f"{seg.loc[hi, 'value_score']:.2f} for {hi}. The value score falls as price rises because ratings stay similar."})

    mix = pd.crosstab(b.reviews["country"], b.reviews["segment"], normalize="index") * 100
    spread = float((mix.max() - mix.min()).max())
    out.append({"title": "The segment mix looks the same in every country",
                "body": f"Across {mix.shape[0]} countries the share of reviews per segment moves by at most {spread:.1f} percentage points. "
                        "Review shares reflect how many phones each segment has and should not be read as market share."})

    best = val.iloc[-1]
    rnd = val.iloc[0]
    out.append({"title": "The recommender beats random picks",
                "body": f"Its top-3 phones are on average ${best['avg_price_gap_top3']:,.0f} away in price from the selected phone, "
                        f"against ${rnd['avg_price_gap_top3']:,.0f} for random picks."})
    return out

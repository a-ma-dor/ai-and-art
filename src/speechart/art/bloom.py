import argparse
import io
from pathlib import Path
import time
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Polygon, PathPatch
from matplotlib.path import Path as MplPath

# Deep obsidian night canvas and typography
BG_COLOR = "#070709"
INK_COLOR = "#EAE6DF"
MUTED_INK = "#9A948A"
ECHO_THREAD_COLOR = "#9E9990"

# Bioluminescent firefly palette (warm amber halo -> incandescent pale-gold core)
FIREFLY_HALO = "#E5B232"
FIREFLY_MID = "#F7CE52"
FIREFLY_BRIGHT = "#FFE680"
FIREFLY_CORE = "#FFFCEB"

POPULIST_SPEECHES = [
    "trump_2017_inauguration",
    "meloni_2022_cpac",
    "wilders_2024_cpac",
]

EMOTION_ORDER = [
    "anger",
    "defiance",
    "resolve",
    "fear",
    "grief",
    "disbelief",
    "irony",
    "hope",
    "neutral",
]

# High-brilliance, saturated palette calibrated for dark obsidian background
EMOTION_COLORS = {
    "anger": "#FF2E22",
    "defiance": "#FF7F0A",
    "resolve": "#FFE600",
    "fear": "#1FA6FF",
    "grief": "#A155E8",
    "disbelief": "#FF3399",
    "irony": "#F5A030",
    "hope": "#22F06B",
    "neutral": "#C7C3BB",
}

# Fallback high-brilliance palette when grouping directly by rhetorical_device
DEVICE_FALLBACK_PALETTE = [
    "#FF2E22",
    "#FF7F0A",
    "#FFE600",
    "#22F06B",
    "#1FA6FF",
    "#A155E8",
    "#FF3399",
    "#F5A030",
    "#38E8D0",
    "#C7C3BB",
]

SPEECH_TITLES = {
    "trump_2017_inauguration": "Donald J. Trump\nInaugural Address, 2017",
    "meloni_2022_cpac": "Giorgia Meloni\nCPAC 2022 Address, 2022",
    "meloni_2022_camera": "Giorgia Meloni\nCamera dei Deputati, 2022",
    "wilders_2024_cpac": "Geert Wilders\nCPAC Hungary, 2024",
    "malala_2013_un": "Malala Yousafzai\nUN Youth Assembly, 2013",
    "mlk_1963_dream": "Martin Luther King Jr.\nI Have a Dream, 1963",
    "thunberg_2018_cop24": "Greta Thunberg\nCOP24 Plenary, 2018",
    "thunberg_2019_un": "Greta Thunberg\nUN Climate Action Summit, 2019",
}


def save_figure_safe(fig, out_path: Path, dpi: int = 300, facecolor: str = BG_COLOR) -> Path:
    """Render figure to an in-memory buffer first to avoid Windows/OneDrive Errno 22 file-lock errors."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, facecolor=facecolor)
    data = buf.getvalue()

    for attempt in range(5):
        try:
            with open(out_path, "wb") as f:
                f.write(data)
            return out_path
        except OSError:
            time.sleep(0.35 * (attempt + 1))

    fallback_path = out_path.with_name(f"{out_path.stem}_{int(time.time())}{out_path.suffix}")
    with open(fallback_path, "wb") as f:
        f.write(data)
    return fallback_path


def to_bool(series: pd.Series) -> pd.Series:
    return series.astype(str).str.strip().str.lower().isin(["true", "1", "yes"])


def shade_color(hex_color: str, factor: float) -> tuple:
    """Adjust brightness/highlights: factor < 1 darkens, factor > 1 blends toward white."""
    rgb = np.array(mcolors.to_rgb(hex_color))
    if factor <= 1.0:
        return tuple(np.clip(rgb * factor, 0.0, 1.0))
    blend = min(factor - 1.0, 1.0)
    return tuple(np.clip(rgb + (1.0 - rgb) * blend, 0.0, 1.0))


def extract_pitch_semitones(df: pd.DataFrame) -> pd.Series:
    """Extract speaker-relative pitch in semitones from available acoustic columns."""
    st_candidates = [
        "mean_pitch_rel_st",
        "pitch_rel_st",
        "mean_pitch_st",
        "pitch_mean_st",
        "f0_mean_st",
        "pitch_st",
    ]
    for col in st_candidates:
        if col in df.columns:
            vals = pd.to_numeric(df[col], errors="coerce")
            if vals.notna().any():
                med = float(vals.median())
                return vals.fillna(med) - med

    hz_candidates = [
        "mean_pitch_hz",
        "pitch_mean_hz",
        "f0_mean_hz",
        "f0_mean",
        "pitch_hz",
    ]
    for col in hz_candidates:
        if col in df.columns:
            vals = pd.to_numeric(df[col], errors="coerce")
            valid = vals[vals > 0]
            if len(valid) > 0:
                med_hz = float(valid.median())
                st = 12.0 * np.log2(vals.where(vals > 0, med_hz) / med_hz)
                return st.fillna(0.0)

    for fallback_col in ["pitch_range_st", "pitch_fall_st"]:
        if fallback_col in df.columns:
            vals = pd.to_numeric(df[fallback_col], errors="coerce")
            if vals.notna().any():
                med = float(vals.median())
                return vals.fillna(med) - med

    return pd.Series(0.0, index=df.index)


def resolve_group_column(df: pd.DataFrame, group_by: str) -> str:
    if group_by == "rhetorical_device":
        for candidate in ["rhetorical_device", "rhetorical_figure", "devices", "device", "figure"]:
            if candidate in df.columns:
                return candidate
    return "emotion"


def resolve_device_column(df: pd.DataFrame) -> str | None:
    for candidate in ["rhetorical_device", "rhetorical_figure", "devices", "device", "figure"]:
        if candidate in df.columns:
            return candidate
    return None


def normalize_primary_device(val: object) -> str:
    """Normalize a rhetorical device cell into a single lowercase token, ignoring 'none'."""
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return ""
    raw = str(val).strip().lower()
    if not raw or raw in {"none", "nan"}:
        return ""
    for sep in ["|", ",", ";"]:
        if sep in raw:
            parts = [p.strip() for p in raw.split(sep) if p.strip() and p.strip() not in {"none", "nan"}]
            return parts[0] if parts else ""
    return raw


def stretch_axis_spread(values: np.ndarray, min_span: float = 0.08) -> np.ndarray:
    """Center around the speech median and stretch deviations so horizontal spread is pronounced."""
    if len(values) <= 1:
        return np.zeros_like(values, dtype=float)
    center = float(np.median(values))
    devs = values - center
    max_dev = max(float(np.max(np.abs(devs))), min_span)
    return np.clip(devs / max_dev, -1.0, 1.0)


def prepare_speech_data(df: pd.DataFrame, group_by: str = "emotion") -> pd.DataFrame:
    df = df.copy()
    group_col = resolve_group_column(df, group_by)
    if group_col == "emotion":
        df["group_label"] = df["emotion"].fillna("neutral").astype(str).str.strip().str.lower()
    else:
        df["group_label"] = df[group_col].apply(normalize_primary_device)
        df = df[~df["group_label"].isin(["", "none", "nan", "neutral"])].copy()

    df["intensity"] = pd.to_numeric(df.get("intensity", 1.0), errors="coerce").fillna(1.0)
    df["duration_s"] = pd.to_numeric(df.get("duration_s", 1.0), errors="coerce").fillna(1.0).clip(lower=0.2)
    df["got_applause_b"] = to_bool(df["got_applause"]) if "got_applause" in df else False
    df["pitch_rel_st"] = extract_pitch_semitones(df)

    # Normalized timeline position [0, 1] across the speech
    start_col = "start_s" if "start_s" in df.columns else ("start" if "start" in df.columns else None)
    end_col = "end_s" if "end_s" in df.columns else ("end" if "end" in df.columns else None)
    if start_col is not None and pd.to_numeric(df[start_col], errors="coerce").notna().any():
        starts = pd.to_numeric(df[start_col], errors="coerce").fillna(0.0)
        fallback_end = starts + df["duration_s"]
        ends = pd.to_numeric(df[end_col], errors="coerce").fillna(fallback_end) if end_col is not None else fallback_end
        mids = 0.5 * (starts + ends)
        t_min, t_max = float(mids.min()), float(mids.max())
        df["time_norm"] = (mids - t_min) / max(t_max - t_min, 1e-6)
    else:
        n_rows = max(len(df) - 1, 1)
        df["time_norm"] = np.arange(len(df), dtype=float) / n_rows

    # Cumulative weight: duration * (1 + intensity)
    df["weight"] = df["duration_s"] * (1.0 + df["intensity"])
    total_weight = float(df["weight"].sum()) or 1.0

    dev_col = resolve_device_column(df)
    if dev_col is not None:
        df["_dev_clean"] = df[dev_col].apply(normalize_primary_device)
        dev_pitch_map = df.groupby("_dev_clean")["pitch_rel_st"].mean().to_dict()
        df["device_mean_pitch_st"] = df["_dev_clean"].map(dev_pitch_map).fillna(df["pitch_rel_st"])
    else:
        df["_dev_clean"] = ""
        df["device_mean_pitch_st"] = df["pitch_rel_st"]

    has_seg_id = "seg_id" in df.columns
    if has_seg_id:
        df["_seg_clean"] = df["seg_id"].fillna("").astype(str).str.strip()
    else:
        df["_seg_clean"] = ""

    labels = EMOTION_ORDER if group_col == "emotion" else sorted(df["group_label"].unique())

    rows = []
    for idx, lbl in enumerate(labels):
        sub = df[df["group_label"] == lbl]
        if len(sub) == 0:
            continue

        w_sum = float(sub["weight"].sum())
        share = w_sum / total_weight
        applause_count = int(sub["got_applause_b"].sum())
        applause_ratio = float(sub["got_applause_b"].mean())

        mean_time = float(np.average(sub["time_norm"], weights=sub["weight"]))
        mean_pitch_st = float(np.average(0.5 * sub["pitch_rel_st"] + 0.5 * sub["device_mean_pitch_st"], weights=sub["weight"]))

        if group_col != "emotion":
            dominant_device = lbl
        else:
            valid_devs = sub[~sub["_dev_clean"].isin(["", "none", "nan"])]
            if len(valid_devs) > 0:
                dev_weights = valid_devs.groupby("_dev_clean")["weight"].sum()
                dominant_device = str(dev_weights.idxmax())
            else:
                dominant_device = ""

        seg_ids_set = {s for s in sub["_seg_clean"].unique() if s} if has_seg_id else set()

        color = (
            EMOTION_COLORS.get(lbl)
            if group_col == "emotion"
            else DEVICE_FALLBACK_PALETTE[idx % len(DEVICE_FALLBACK_PALETTE)]
        )

        rows.append(
            {
                "label": lbl,
                "color": color,
                "weight": w_sum,
                "share": share,
                "applause_count": applause_count,
                "applause_ratio": applause_ratio,
                "mean_time": mean_time,
                "mean_pitch_st": mean_pitch_st,
                "dominant_device": dominant_device,
                "seg_ids": seg_ids_set,
                "n_utterances": len(sub),
            }
        )

    stats = pd.DataFrame(rows)
    if not stats.empty:
        stats["x_temporal"] = stretch_axis_spread(stats["mean_time"].to_numpy(dtype=float), min_span=0.08)

        p_vals = stats["mean_pitch_st"].to_numpy(dtype=float)
        p_span = max(float(np.max(np.abs(p_vals))), 0.65)
        stats["pitch_norm"] = np.clip(p_vals / p_span, -1.0, 1.0)
        stats = stats.sort_values("weight", ascending=False).reset_index(drop=True)
    return stats


def plump_petal_polygon(
    anchor_x: float,
    anchor_y: float,
    theta0: float,
    length: float,
    half_width: float,
    scale_l: float = 1.0,
    scale_w: float = 1.0,
    n_pts: int = 320,
) -> np.ndarray:
    """Smooth, dome-tipped detached botanical petal silhouette (no stroke)."""
    phi = np.linspace(0.0, 2.0 * np.pi, n_pts, endpoint=False)
    s = 0.5 * (1.0 - np.cos(phi))
    s_centered = 0.48 + (s - 0.48) * scale_l
    u = (s_centered - 0.5) * length

    half_phi = np.where(phi <= np.pi, phi, 2.0 * np.pi - phi)
    sign = np.where(phi <= np.pi, 1.0, -1.0)
    belly = np.sin(half_phi) * (0.46 + 0.66 * (np.sin(half_phi * 0.5) ** 0.72))
    v = sign * (half_width * scale_w) * belly

    cos_t, sin_t = np.cos(theta0), np.sin(theta0)
    x = anchor_x + u * cos_t - v * sin_t
    y = anchor_y + u * sin_t + v * cos_t
    return np.column_stack([x, y])


def petal_attachment_point(cx: float, cy: float, theta0: float, length: float) -> tuple[float, float]:
    """Return the attachment coordinate anchored directly on the solid rear base of the petal."""
    u_base = -0.34 * length
    ax = cx + u_base * np.cos(theta0)
    ay = cy + u_base * np.sin(theta0)
    return float(ax), float(ay)


def draw_detached_petal(
    ax,
    cx: float,
    cy: float,
    theta0: float,
    length: float,
    half_width: float,
    color: str,
    z_order: int,
):
    """Render a detached petal with a uniform, data-independent rich colored center and softly feathered outer edges."""
    n_rim_shells = 14
    for r_i in range(n_rim_shells):
        frac = r_i / (n_rim_shells - 1)
        scale_rim = 1.14 - 0.30 * frac
        pts_rim = plump_petal_polygon(cx, cy, theta0, length, half_width, scale_l=scale_rim, scale_w=scale_rim)

        rim_shade = 0.22 + 0.22 * frac
        rim_alpha = 0.014 + 0.032 * (frac ** 1.35)
        ax.add_patch(
            Polygon(
                pts_rim,
                closed=True,
                facecolor=shade_color(color, rim_shade),
                edgecolor="none",
                alpha=rim_alpha,
                zorder=z_order + 1,
            )
        )

    n_mid_shells = 6
    for m_i in range(n_mid_shells):
        frac = m_i / (n_mid_shells - 1)
        sl = 0.84 - 0.26 * frac
        sw = 0.84 - 0.26 * frac
        pts_mid = plump_petal_polygon(cx, cy, theta0, length, half_width, scale_l=sl, scale_w=sw)

        shade_factor = 0.48 + 0.58 * frac
        ax.add_patch(
            Polygon(
                pts_mid,
                closed=True,
                facecolor=shade_color(color, shade_factor),
                edgecolor="none",
                alpha=0.056,
                zorder=z_order + 2,
            )
        )

    n_core_shells = 8
    peak_brightness = 1.32
    for c_i in range(n_core_shells):
        frac = c_i / (n_core_shells - 1)
        sl = 0.58 - 0.38 * (frac ** 1.05)
        sw = 0.56 - 0.38 * (frac ** 1.05)
        pts_core = plump_petal_polygon(cx, cy, theta0, length, half_width, scale_l=sl, scale_w=sw)

        shade_factor = 1.06 + (peak_brightness - 1.06) * (frac ** 1.10)
        ax.add_patch(
            Polygon(
                pts_core,
                closed=True,
                facecolor=shade_color(color, shade_factor),
                edgecolor="none",
                alpha=0.068 + 0.030 * frac,
                zorder=z_order + 3,
            )
        )


def draw_firefly(ax, x: float, y: float, size: float, rng: np.random.Generator, z_order: int):
    """Render a crisp bioluminescent firefly with subtle drift wake (no stroke)."""
    if size > 7.5:
        drift_ang = rng.uniform(0, 2 * np.pi)
        curve = rng.uniform(-0.8, 0.8)
        for step_i, (dist, a_frac, s_frac) in enumerate([(0.012, 0.28, 0.45), (0.024, 0.14, 0.30), (0.036, 0.06, 0.18)]):
            ang_step = drift_ang + curve * (step_i + 1) * 0.25
            tx = x - dist * np.cos(ang_step)
            ty = y - dist * np.sin(ang_step)
            ax.scatter([tx], [ty], s=size * 2.2 * s_frac, color=FIREFLY_MID, alpha=a_frac, edgecolors="none", zorder=z_order)

    ax.scatter([x], [y], s=size * 8.0, color=FIREFLY_HALO, alpha=0.08, edgecolors="none", zorder=z_order)
    ax.scatter([x], [y], s=size * 3.6, color=FIREFLY_MID, alpha=0.22, edgecolors="none", zorder=z_order + 1)
    ax.scatter([x], [y], s=size * 1.5, color=FIREFLY_BRIGHT, alpha=0.55, edgecolors="none", zorder=z_order + 2)
    ax.scatter([x], [y], s=size * 0.44, color=FIREFLY_CORE, alpha=0.98, edgecolors="none", zorder=z_order + 3)


def draw_broken_bloom(
    ax,
    col_x: float,
    y_top: float,
    stats: pd.DataFrame,
    title: str,
    speech_id: str = "",
    x_spread: float = 1.45,
    target_y_span: float | None = 5.0,
    seed: int = 42,
    title_fontsize: float = 9.8,
    petal_anchors_out: list[dict] | None = None,
) -> float:
    """
    Draw a deconstructed flower cascade for a single speech:
    - Petals are stacked top-to-bottom in descending order of size (largest at top, smallest at bottom).
    - Horizontal X position encodes mean temporal position (left = opening, right = closing).
    - Petal orientation angle (theta0) is driven by the mean relative pitch in that group/rhetorical figure.
    - When `target_y_span` is set and there are >= 2 petals, the vertical distance between
      the first and last petal center is normalized to `target_y_span` across all speeches.
    - Petal color shading is uniform and data-independent.
    Returns the bottom-most Y coordinate reached by the cascade.
    """
    rng = np.random.default_rng(seed)

    ax.text(
        col_x,
        y_top,
        title,
        ha="center",
        va="bottom",
        fontsize=title_fontsize,
        fontfamily="serif",
        color=MUTED_INK,
        linespacing=1.22,
        zorder=50,
    )

    if stats.empty:
        return y_top - 0.5

    max_share = max(float(stats["share"].max()), 0.22)

    petals_layout = []
    y_cursor = y_top - 0.14

    for rank, row in stats.iterrows():
        rel = np.sqrt(row["share"] / max_share)
        length = 0.38 + 0.86 * rel
        half_width = 0.185 + 0.345 * rel

        x_norm = float(row["x_temporal"])
        px = col_x + x_norm * x_spread

        pitch_norm = float(row["pitch_norm"])
        theta0 = np.pi / 2.0 - pitch_norm * 1.22

        v_extent = 0.80 * (0.5 * length * abs(np.sin(theta0)) + half_width * abs(np.cos(theta0)))
        py = y_cursor - v_extent

        petals_layout.append(
            {
                "rank": rank,
                "row": row,
                "px": px,
                "py": py,
                "theta0": theta0,
                "length": length,
                "half_width": half_width,
                "v_extent": v_extent,
            }
        )

        gap = 0.005 + 0.010 * rel
        y_cursor = py - v_extent - gap

    # Normalize Y distance between first and last petal center to a constant span
    if target_y_span is not None and len(petals_layout) >= 2:
        y_first = petals_layout[0]["py"]
        y_last_raw = petals_layout[-1]["py"]
        raw_span = y_first - y_last_raw
        if abs(raw_span) > 1e-6:
            scale_y = float(target_y_span) / raw_span
            for item in petals_layout:
                item["py"] = y_first - (y_first - item["py"]) * scale_y

    for item in petals_layout:
        attach_x, attach_y = petal_attachment_point(item["px"], item["py"], item["theta0"], item["length"])
        item["attach_x"] = attach_x
        item["attach_y"] = attach_y

        if petal_anchors_out is not None:
            row = item["row"]
            petal_anchors_out.append(
                {
                    "speech_id": speech_id,
                    "label": row["label"],
                    "rhetorical_device": str(row.get("dominant_device", "")).strip().lower(),
                    "seg_ids": set(row.get("seg_ids", set())),
                    "attach_x": attach_x,
                    "attach_y": attach_y,
                    "weight": float(row["weight"]),
                }
            )

    last_item = petals_layout[-1]
    y_bottom = last_item["py"] - last_item["v_extent"] + 0.02

    stem_top = petals_layout[0]["py"] + petals_layout[0]["v_extent"] * 0.4
    stem_bot = petals_layout[-1]["py"] - petals_layout[-1]["v_extent"] * 0.4
    ax.plot([col_x, col_x], [stem_bot, stem_top], color=MUTED_INK, lw=0.65, alpha=0.18, zorder=1)
    ax.scatter([col_x], [stem_top + 0.03], s=14, color=INK_COLOR, alpha=0.35, edgecolors="none", zorder=2)

    for item in reversed(petals_layout):
        row = item["row"]
        z_petal = 4 + (len(petals_layout) - item["rank"]) * 5
        draw_detached_petal(
            ax=ax,
            cx=item["px"],
            cy=item["py"],
            theta0=item["theta0"],
            length=item["length"],
            half_width=item["half_width"],
            color=row["color"],
            z_order=z_petal,
        )

    z_firefly = 4 + len(petals_layout) * 5 + 4
    for item in petals_layout:
        row = item["row"]
        if row["applause_count"] <= 0:
            continue

        length = item["length"]
        half_width = item["half_width"]
        theta0 = item["theta0"]
        cos_t, sin_t = np.cos(theta0), np.sin(theta0)

        n_fireflies = min(24, max(3, int(row["applause_count"]) * 3 + int(round(row["applause_ratio"] * 10))))
        scale_rel = length / 1.24

        for _ in range(n_fireflies):
            u_local = rng.uniform(-0.10, 0.58) * length
            v_local = half_width * rng.normal(0.0, 0.78)
            fx = item["px"] + u_local * cos_t - v_local * sin_t
            fy = item["py"] + u_local * sin_t + v_local * cos_t
            f_size = rng.uniform(3.8, 11.5) * (0.65 + 0.35 * scale_rel)
            draw_firefly(ax, fx, fy, size=f_size, rng=rng, z_order=z_firefly)

    return y_bottom


def load_across_echo_edges(output_root: Path, min_similarity: float = 0.45) -> pd.DataFrame:
    """Load cross-speech ('across') similarity edges from output/compare/structure/echo_edges.csv."""
    edges_path = output_root / "compare" / "structure" / "echo_edges.csv"
    if not edges_path.exists():
        return pd.DataFrame()

    e = pd.read_csv(edges_path)
    if e.empty or "similarity" not in e.columns:
        return pd.DataFrame()

    e = e.copy()
    if "kind" in e.columns:
        e = e[e["kind"].astype(str).str.strip().str.lower() == "across"]

    e["similarity"] = pd.to_numeric(e["similarity"], errors="coerce")
    e = e[e["similarity"].notna() & (e["similarity"] >= min_similarity)].copy()
    if "speech_a" in e.columns and "speech_b" in e.columns:
        e["speech_a"] = e["speech_a"].astype(str).str.strip()
        e["speech_b"] = e["speech_b"].astype(str).str.strip()
    if "seg_a" in e.columns and "seg_b" in e.columns:
        e["seg_a"] = e["seg_a"].fillna("").astype(str).str.strip()
        e["seg_b"] = e["seg_b"].fillna("").astype(str).str.strip()
    return e


def _smooth_upward_bowl_curve(
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    span_x: float,
    strength: float,
    n_samples: int = 120,
) -> np.ndarray:
    """
    Smooth cubic Bezier arc with upward-facing concavity:
    the arch sags downward below the endpoints so the opening faces upward.
    """
    sag = 0.32 + 0.14 * min(span_x / 4.5, 2.0) + 0.10 * strength
    base_y = min(y0, y1) - sag
    p0 = np.array([x0, y0], dtype=float)
    p3 = np.array([x1, y1], dtype=float)
    c1 = np.array([x0 + 0.25 * (x1 - x0), min(y0 - 0.12, base_y)], dtype=float)
    c2 = np.array([x0 + 0.75 * (x1 - x0), min(y1 - 0.12, base_y)], dtype=float)

    t = np.linspace(0.0, 1.0, n_samples)[:, None]
    omt = 1.0 - t
    pts = (omt ** 3) * p0 + 3 * (omt ** 2) * t * c1 + 3 * omt * (t ** 2) * c2 + (t ** 3) * p3
    return pts


def draw_echo_threads(
    ax,
    anchors: list[dict],
    across_edges: pd.DataFrame,
    min_similarity: float = 0.45,
    z_order: int = 2,
):
    """
    Draw delicate, semi-transparent grey upward-concave arches from petal attachment bases
    connecting petals across different speeches that have cross-speech semantic echo similarity.
    """
    if across_edges.empty or len(anchors) < 2:
        return

    seen_pairs: set[tuple[int, int]] = set()
    active_anchors: dict[int, tuple[float, float]] = {}

    for i in range(len(anchors)):
        a = anchors[i]
        if not a["seg_ids"]:
            continue

        for j in range(i + 1, len(anchors)):
            b = anchors[j]
            if a["speech_id"] == b["speech_id"] or not b["seg_ids"]:
                continue

            pair_key = (i, j)
            if pair_key in seen_pairs:
                continue

            mask_ab = (
                (across_edges["speech_a"] == a["speech_id"])
                & (across_edges["speech_b"] == b["speech_id"])
                & (across_edges["seg_a"].isin(a["seg_ids"]))
                & (across_edges["seg_b"].isin(b["seg_ids"]))
            )
            mask_ba = (
                (across_edges["speech_a"] == b["speech_id"])
                & (across_edges["speech_b"] == a["speech_id"])
                & (across_edges["seg_a"].isin(b["seg_ids"]))
                & (across_edges["seg_b"].isin(a["seg_ids"]))
            )
            matched = across_edges[mask_ab | mask_ba]
            if matched.empty:
                continue

            seen_pairs.add(pair_key)
            max_sim = float(matched["similarity"].max())
            denom = max(1e-6, 0.90 - min_similarity)
            strength = float(np.clip((max_sim - min_similarity) / denom, 0.12, 1.0))

            x0, y0 = a["attach_x"], a["attach_y"]
            x1, y1 = b["attach_x"], b["attach_y"]
            active_anchors[i] = (x0, y0)
            active_anchors[j] = (x1, y1)
            span_x = abs(x1 - x0)

            pts = _smooth_upward_bowl_curve(x0, y0, x1, y1, span_x=span_x, strength=strength, n_samples=120)
            codes = np.full(len(pts), MplPath.LINETO, dtype=int)
            codes[0] = MplPath.MOVETO
            patch = PathPatch(
                MplPath(pts, codes),
                facecolor="none",
                edgecolor=ECHO_THREAD_COLOR,
                linewidth=0.55 + 0.85 * strength,
                alpha=0.11 + 0.20 * strength,
                zorder=z_order,
            )
            ax.add_patch(patch)

    if active_anchors:
        xs = [pt[0] for pt in active_anchors.values()]
        ys = [pt[1] for pt in active_anchors.values()]
        ax.scatter(
            xs,
            ys,
            s=7.0,
            color=ECHO_THREAD_COLOR,
            alpha=0.26,
            edgecolors="none",
            zorder=z_order + 1,
        )


def add_shared_legend(
    fig,
    group_by: str,
    legend_items: list[tuple[str, str]],
    caption_fontsize: float = 7.6,
    legend_fontsize: float = 8.8,
):
    """Editorial footer with explicit encoding key above color legend dots."""
    unit_label = "emotion" if group_by == "emotion" else "rhetorical figure"
    fig.text(
        0.5,
        0.052,
        f"Petals ordered top-to-bottom by cumulative {unit_label} prominence (size = duration × intensity). "
        "X-offset: mean temporal position (left = opening, right = closing); petal tilt = mean pitch; "
        "fireflies = applause; grey threads = cross-speech semantic echo.",
        ha="center",
        va="bottom",
        fontsize=caption_fontsize,
        fontfamily="serif",
        color=MUTED_INK,
    )
    handles = [
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=col, markersize=7.5, label=lbl)
        for lbl, col in legend_items
    ]
    fig.legend(
        handles=handles,
        loc="lower center",
        bbox_to_anchor=(0.5, 0.012),
        ncol=min(9, max(1, len(handles))),
        frameon=False,
        handletextpad=0.30,
        columnspacing=1.35,
        prop={"family": "serif", "size": legend_fontsize},
        labelcolor=MUTED_INK,
    )


def parse_args():
    parser = argparse.ArgumentParser(description="Generate Emotional Bloom plates.")
    parser.add_argument(
        "--speeches",
        nargs="+",
        default=POPULIST_SPEECHES,
        help="Speech folder names to include (default: the three populist speeches).",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Process all available speeches in output/ instead of only the default populist subset.",
    )
    parser.add_argument(
        "--group-by",
        choices=["emotion", "rhetorical_device"],
        default="emotion",
        help="Whether each petal represents an 'emotion' (default) or a 'rhetorical_device'.",
    )
    parser.add_argument(
        "--min-similarity",
        type=float,
        default=0.45,
        help="Minimum similarity threshold for cross-speech echo threads (default: 0.45).",
    )
    parser.add_argument(
        "--y-span",
        type=float,
        default=3.35,
        help="Normalized vertical distance between first and last petal centers (default: 3.35).",
    )
    parser.add_argument(
        "--out-name",
        default="populists_bloom.png",
        help="Filename for the comparative figure inside output/compare/art/.",
    )
    parser.add_argument(
        "--cols",
        type=int,
        default=None,
        help="Number of columns in the comparative layout (auto-calculated if omitted).",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    output_root = Path("output")
    available_csvs = {
        p.parent.parent.name: p for p in sorted(output_root.glob("*/structure/sentence_features.csv"))
    }

    if not available_csvs:
        print("No sentence_features.csv files found in output/*/structure/")
        return

    selected_ids = list(available_csvs.keys()) if args.all else args.speeches
    across_edges = load_across_echo_edges(output_root, min_similarity=args.min_similarity)

    all_speeches = []
    seen_legend: dict[str, str] = {}

    for idx, speech_id in enumerate(selected_ids):
        csv_path = available_csvs.get(speech_id)
        if csv_path is None:
            print(f"Warning: '{speech_id}' not found. Available speeches: {', '.join(available_csvs.keys())}")
            continue

        df = pd.read_csv(csv_path)
        stats = prepare_speech_data(df, group_by=args.group_by)
        for _, r in stats.iterrows():
            seen_legend.setdefault(r["label"], r["color"])

        title = SPEECH_TITLES.get(speech_id, speech_id.replace("_", " ").title())
        all_speeches.append((speech_id, title, stats, 100 + idx))

    if not all_speeches:
        print("No valid speeches selected; skipping plate generation.")
        return

    if args.group_by == "emotion":
        legend_items = [(e, EMOTION_COLORS[e]) for e in EMOTION_ORDER]
    else:
        legend_items = list(seen_legend.items())

    # 1) Individual plate for each selected speech
    for speech_id, title, stats, seed in all_speeches:
        csv_path = available_csvs[speech_id]
        fig, ax = plt.subplots(figsize=(6.8, 8.8), dpi=300)
        fig.patch.set_facecolor(BG_COLOR)
        ax.set_facecolor(BG_COLOR)
        ax.set_aspect("equal")
        ax.axis("off")

        fig.text(0.05, 0.955, "Emotional Bloom", fontsize=14.0, fontfamily="serif", color=INK_COLOR)
        y_bot = draw_broken_bloom(
            ax=ax,
            col_x=0.0,
            y_top=0.0,
            stats=stats,
            title=title,
            speech_id=speech_id,
            x_spread=1.45,
            target_y_span=args.y_span,
            seed=seed,
            title_fontsize=10.4,
        )

        ax.set_xlim(-2.15, 2.15)
        ax.set_ylim(y_bot - 0.14, 0.42)
        add_shared_legend(
            fig,
            args.group_by,
            legend_items,
            caption_fontsize=6.2,
            legend_fontsize=7.2,
        )
        plt.subplots_adjust(left=0.05, right=0.95, top=0.90, bottom=0.10)

        out_single = save_figure_safe(fig, csv_path.parent.parent / "art" / "emotional_bloom.png")
        plt.close(fig)
        print(f"wrote {out_single}")

    # 2) Comparative plate saved under output/compare/art/
    n = len(all_speeches)
    cols = args.cols if args.cols else (4 if n > 4 else n)
    rows = int(np.ceil(n / cols))
    col_spacing = 4.45
    intra_x_spread = 1.45

    fig_w = max(9.6, 5.1 * cols)
    fig_h = 6.9 * rows + 1.45
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=300)
    fig.patch.set_facecolor(BG_COLOR)

    fig.text(
        0.025,
        1.0 - 0.38 / fig_h,
        "Emotional Bloom",
        fontsize=16.0,
        fontfamily="serif",
        color=INK_COLOR,
        va="top",
    )

    ax = fig.add_axes([0.02, 0.96 / fig_h, 0.96, 1.0 - 1.52 / fig_h])
    ax.set_facecolor(BG_COLOR)
    ax.set_aspect("equal")
    ax.axis("off")

    x_centers = [(c - (cols - 1) / 2.0) * col_spacing for c in range(cols)]
    y_row_top = 0.0
    global_min_y = 0.0
    all_anchors: list[dict] = []

    for r in range(rows):
        row_items = all_speeches[r * cols : (r + 1) * cols]
        row_bottoms = []
        for c_idx, (speech_id, title, stats, seed) in enumerate(row_items):
            cx = x_centers[c_idx]
            y_bot = draw_broken_bloom(
                ax=ax,
                col_x=cx,
                y_top=y_row_top,
                stats=stats,
                title=title,
                speech_id=speech_id,
                x_spread=intra_x_spread,
                target_y_span=args.y_span,
                seed=seed,
                title_fontsize=9.8,
                petal_anchors_out=all_anchors,
            )
            row_bottoms.append(y_bot)

        lowest_in_row = min(row_bottoms) - 0.12
        global_min_y = min(global_min_y, lowest_in_row)
        y_row_top = lowest_in_row - 0.42

    draw_echo_threads(
        ax,
        all_anchors,
        across_edges=across_edges,
        min_similarity=args.min_similarity,
        z_order=2,
    )

    x_half_span = (cols * col_spacing) / 2.0 + 0.32
    ax.set_xlim(-x_half_span, x_half_span)
    ax.set_ylim(global_min_y - 0.08, 0.42)

    add_shared_legend(
        fig,
        args.group_by,
        legend_items,
        caption_fontsize=7.6,
        legend_fontsize=8.8,
    )

    out_grid = save_figure_safe(fig, output_root / "compare" / "art" / args.out_name)
    plt.close(fig)
    print(f"wrote {out_grid}")


if __name__ == "__main__":
    main()
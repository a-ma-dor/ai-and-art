"""Overlaid rhetorical contours with line-aligned prosodic glyphs and concentric shape ripples.

Usage:
    uv run python scripts/rhetorical_polygons.py malala_2013_un mlk_1963_dream thunberg_2018_cop24 thunberg_2019_un trump_2017_inauguration
"""

from __future__ import annotations

import argparse
import io
import re
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection
from matplotlib.colors import to_rgb

from speechart import compare
from speechart.art import wiring

ROOT = Path(__file__).resolve().parents[1]

BG = getattr(wiring, "BG", "#07070b")
INK = getattr(wiring, "INK", "#f0ece1")
INK_2 = getattr(wiring, "INK_2", "#9c9689")

SPEAKER_PALETTE = [
    "#63b3ed",  # celestial blue
    "#f6ad55",  # warm amber / gold
    "#4fd1c5",  # seafoam teal
    "#f687b3",  # rose quartz
    "#b794f4",  # soft violet
    "#68d391",  # sage green
    "#fc8181",  # coral
]

_DEFAULT_EMOTION_COLORS = {
    "anger": "#e05a47",
    "defiance": "#e8883c",
    "resolve": "#ecc94b",
    "fear": "#4299e1",
    "grief": "#805ad5",
    "disbelief": "#d53f8c",
    "irony": "#38b2ac",
    "hope": "#48bb78",
    "neutral": "#a0aec0",
}


def _get_emotion_palette() -> dict[str, str]:
    for attr in ("EMOTION_COLORS", "EMOTIONS", "EMOTION_PALETTE", "PALETTE"):
        val = getattr(wiring, attr, None)
        if isinstance(val, dict) and val:
            merged = dict(_DEFAULT_EMOTION_COLORS)
            merged.update({str(k).lower(): str(v) for k, v in val.items()})
            return merged
    return dict(_DEFAULT_EMOTION_COLORS)


EMOTION_COLORS = _get_emotion_palette()

RHETORICAL_ORDER = [
    "ANAPHORA",
    "LIST_OF_THREE",
    "CONTRAST",
    "RHETORICAL_QUESTION",
    "DIRECT_ADDRESS",
    "STATISTIC",
    "PERSONAL_TESTIMONY",
    "ACCUSATION",
    "WARNING",
    "PUNCHLINE",
]

SHORT_LABELS = {
    "ANAPHORA": "anaphora",
    "LIST_OF_THREE": "list of three",
    "CONTRAST": "contrast",
    "RHETORICAL_QUESTION": "rhetorical question",
    "DIRECT_ADDRESS": "direct address",
    "STATISTIC": "statistic",
    "PERSONAL_TESTIMONY": "personal testimony",
    "ACCUSATION": "accusation",
    "WARNING": "warning",
    "PUNCHLINE": "punchline",
}


def _ordered_devices() -> list[str]:
    extra = [d for d in compare.DEVICES if d not in RHETORICAL_ORDER]
    return list(RHETORICAL_ORDER) + extra


def _lerp_color(c1: str, c2: str, t: float) -> tuple[float, float, float]:
    rgb1 = np.array(to_rgb(c1), dtype=float)
    rgb2 = np.array(to_rgb(c2), dtype=float)
    t_clamped = float(np.clip(t, 0.0, 1.0))
    rgb = (1.0 - t_clamped) * rgb1 + t_clamped * rgb2
    return (float(rgb[0]), float(rgb[1]), float(rgb[2]))


def _draw_gradient_segment(
    ax: plt.Axes,
    seg: np.ndarray,
    c_start: str,
    c_mid: str,
    c_end: str,
    lw: float,
    alpha: float,
    zorder: int,
    blend_dist: float = 0.19,
) -> None:
    """Draw a smooth spline segment where emotion colors blend quickly into `c_mid` near each glyph."""
    sub_segs = np.stack([seg[:-1], seg[1:]], axis=1)
    n_sub = len(sub_segs)
    if n_sub == 0:
        return

    # Cumulative arc-length along the spline so the gradient hugs the glyph regardless of segment length
    step_lens = np.linalg.norm(seg[1:] - seg[:-1], axis=1)
    cum_s = np.concatenate([[0.0], np.cumsum(step_lens)])
    total_len = float(cum_s[-1])
    if total_len < 1e-8:
        return
    mid_s = 0.5 * (cum_s[:-1] + cum_s[1:])

    # Cap transition zone to at most 28% of the segment from each end
    eff_blend = min(blend_dist, 0.40 * total_len)
    if eff_blend < 1e-8:
        eff_blend = 1e-8

    rgb_start = np.array(to_rgb(c_start), dtype=float)
    rgb_mid = np.array(to_rgb(c_mid), dtype=float)
    rgb_end = np.array(to_rgb(c_end), dtype=float)

    # Smoothstep blend weights near start (d_start) and end (d_end)
    t_start = np.clip(mid_s / eff_blend, 0.0, 1.0)
    w_start = 1.0 - (t_start * t_start * (3.0 - 2.0 * t_start))

    t_end = np.clip((total_len - mid_s) / eff_blend, 0.0, 1.0)
    w_end = 1.0 - (t_end * t_end * (3.0 - 2.0 * t_end))

    colors = (
        w_start[:, None] * rgb_start
        + w_end[:, None] * rgb_end
        + (1.0 - w_start - w_end)[:, None] * rgb_mid
    )
    colors = np.clip(colors, 0.0, 1.0)

    lc = LineCollection(
        sub_segs,
        colors=colors,
        linewidths=lw,
        alpha=float(np.clip(alpha, 0.01, 1.0)),
        capstyle="butt",
        joinstyle="round",
        antialiased=True,
        zorder=zorder,
    )
    ax.add_collection(lc)


def _polar_to_xy(angles: np.ndarray, radii: np.ndarray) -> np.ndarray:
    x = radii * np.sin(angles)
    y = radii * np.cos(angles)
    return np.column_stack([x, y])


def _closed_spline_segments(
    points: np.ndarray,
    is_bridge: list[bool],
    samples_per_seg: int = 96,
    tension: float = 0.42,
) -> tuple[list[tuple[np.ndarray, bool]], np.ndarray]:
    """Return (spline_segments, unit_tangents_at_vertices) so glyphs align to the curve."""
    n = len(points)
    if n < 2:
        return [], np.array([[1.0, 0.0]])

    t = np.linspace(0, 1, samples_per_seg, endpoint=True)[:, None]
    t2 = t * t
    t3 = t2 * t
    bell = np.sin(np.pi * t)

    segments: list[tuple[np.ndarray, bool]] = []
    tangents = np.zeros_like(points)

    for i in range(n):
        p0 = points[(i - 1) % n]
        p1 = points[i]
        p2 = points[(i + 1) % n]
        p3 = points[(i + 2) % n]

        bridge = is_bridge[i]
        seg_tension = tension * (0.65 if bridge else 1.0)
        m1 = seg_tension * (p2 - p0)
        m2 = seg_tension * (p3 - p1)

        # Tangent at vertex i (t = 0)
        tang = m1.copy()
        norm = float(np.linalg.norm(tang))
        if norm < 1e-8:
            tang = p2 - p0
            norm = float(np.linalg.norm(tang))
        tangents[i] = tang / norm if norm > 1e-8 else np.array([1.0, 0.0])

        seg = (
            (2 * t3 - 3 * t2 + 1) * p1
            + (t3 - 2 * t2 + t) * m1
            + (-2 * t3 + 3 * t2) * p2
            + (t3 - t2) * m2
        )
        if bridge:
            seg = seg * (1.0 - 0.16 * bell)

        segments.append((seg, bridge))

    return segments, tangents


def _device_stats(
    speech_id: str,
    devices: list[str],
    window: float = 4.5,
) -> tuple[dict[str, float], dict[str, tuple[float, float, str]]]:
    """Return (applause_hit_rates, (pitch_bend, loudness_norm, dominant_emotion)) per device."""
    out_dir = ROOT / "output" / speech_id
    sent_path = out_dir / "sentences.csv"
    rx_path = out_dir / "reaction_events.csv"

    default_meta = {d: (0.0, 0.5, "neutral") for d in devices}
    if not sent_path.exists():
        return {d: 0.0 for d in devices}, default_meta

    sents = pd.read_csv(sent_path)
    if sents.empty or "devices" not in sents.columns:
        return {d: 0.0 for d in devices}, default_meta

    has_rx_after = pd.Series(False, index=sents.index)
    if "reaction_after" in sents.columns:
        rx_str = sents["reaction_after"].fillna("").astype(str).str.lower()
        has_rx_after = rx_str.str.contains("applause|cheering", regex=True)

    has_rx_time = pd.Series(False, index=sents.index)
    if rx_path.exists() and "end" in sents.columns:
        rx = pd.read_csv(rx_path)
        if not rx.empty and "label" in rx.columns and "start" in rx.columns:
            rx_labels = rx["label"].astype(str).str.lower()
            applause_starts = rx.loc[rx_labels.isin(["applause", "cheering"]), "start"].to_numpy(dtype=float)
            if len(applause_starts) > 0:
                end_times = sents["end"].to_numpy(dtype=float)
                has_rx_time = pd.Series(
                    [bool(np.any((applause_starts >= t_end - 0.8) & (applause_starts <= t_end + window))) for t_end in end_times],
                    index=sents.index,
                )

    triggered = has_rx_after | has_rx_time

    end_pitch_all = pd.to_numeric(sents.get("end_pitch_rel_st", pd.Series(0.0, index=sents.index)), errors="coerce").fillna(0.0)
    loudness_all = pd.to_numeric(sents.get("peak_loudness_rel_db", pd.Series(0.0, index=sents.index)), errors="coerce").fillna(0.0)
    emotions_all = sents.get("emotion", pd.Series("neutral", index=sents.index)).fillna("neutral").astype(str).str.strip().str.lower()

    mean_pitch = float(end_pitch_all.mean())
    mean_loud = float(loudness_all.mean())

    rates: dict[str, float] = {}
    meta: dict[str, tuple[float, float, str]] = {}
    dev_series = sents["devices"].fillna("").astype(str)

    for dev in devices:
        pattern = re.compile(rf"(?:^|[|,;\s]){re.escape(dev)}(?:$|[|,;\s])", re.IGNORECASE)
        mask = dev_series.apply(lambda s: bool(pattern.search(s)))
        total = int(mask.sum())
        if total == 0:
            rates[dev] = 0.0
            meta[dev] = (0.0, 0.5, "neutral")
            continue

        hits = int((mask & triggered).sum())
        rates[dev] = hits / total

        pitch_bend = float(np.tanh((end_pitch_all[mask].mean() - mean_pitch) / 1.8))
        loud_norm = float(np.clip(0.5 + 0.5 * np.tanh((loudness_all[mask].mean() - mean_loud) / 2.6), 0.0, 1.0))

        em_counts = emotions_all[mask].value_counts()
        non_neutral = em_counts.drop(labels=["neutral"], errors="ignore")
        if not non_neutral.empty and (non_neutral.iloc[0] / total) >= 0.30:
            dom_emotion = str(non_neutral.index[0])
        elif not em_counts.empty:
            dom_emotion = str(em_counts.index[0])
        else:
            dom_emotion = "neutral"

        meta[dev] = (pitch_bend, loud_norm, dom_emotion)

    return rates, meta



def plot_rhetorical_overlay(
    ids: list[str],
    out_path: Path,
    max_val: float | None = None,
    threshold: float = 0.05,
    applause_window: float = 4.5,
) -> Path:
    """Render side-by-side rhetorical contours with contour-wide applause echo ripples."""
    from matplotlib.patches import Circle

    table = compare.metrics_table(ids)
    ordered_devs = [d for d in _ordered_devices() if f"dev_{d.lower()}" in table.columns]
    dev_cols = [f"dev_{d.lower()}" for d in ordered_devs]
    if not dev_cols:
        raise ValueError("No dev_* columns found in metrics table; run sentence tagging first.")

    n_axes = len(dev_cols)
    angles = np.linspace(0, 2 * np.pi, n_axes, endpoint=False)
    labels = [SHORT_LABELS.get(d, d.lower().replace("_", " ")) for d in ordered_devs]

    raw_vals = table[dev_cols].to_numpy(dtype=float)
    if max_val is None:
        observed_max = float(np.nanmax(raw_vals)) if np.isfinite(np.nanmax(raw_vals)) else 0.1
        rmax = max(0.20, np.ceil(observed_max * 10) / 10)
    else:
        rmax = max_val

    n_speeches = len(table)
    ncols = min(3, max(1, n_speeches))
    nrows = int(np.ceil(n_speeches / ncols))

    fig_w = 5.4 * ncols
    fig_h = 5.2 * nrows + 1.55
    fig, axes = plt.subplots(nrows, ncols, figsize=(fig_w, fig_h), dpi=180, facecolor=BG)
    axes_flat = np.atleast_1d(axes).ravel()

    ring_steps = np.arange(0.10, rmax + 1e-6, 0.10)
    theta_circle = np.linspace(0, 2 * np.pi, 360)
    used_emotions: set[str] = set()

    for idx, (_, row) in enumerate(table.iterrows()):
        ax = axes_flat[idx]
        ax.set_facecolor(BG)
        ax.set_aspect("equal")
        ax.axis("off")

        for r in ring_steps:
            rn = r / rmax
            ax.plot(rn * np.sin(theta_circle), rn * np.cos(theta_circle), color=INK, lw=0.5, alpha=0.11, zorder=1)
            if r in (ring_steps[0], ring_steps[-1]):
                ax.text(0.025, rn + 0.015, f"{r:.0%}", color=INK_2, fontsize=6.5, family="serif", alpha=0.70, zorder=2)

        for ang, lbl in zip(angles, labels):
            sx, sy = np.sin(ang), np.cos(ang)
            ax.plot([0, sx], [0, sy], color=INK, lw=0.55, alpha=0.14, zorder=1)
            ax.scatter([sx], [sy], s=7, color=INK, alpha=0.24, linewidths=0, zorder=2)

            lx, ly = 1.09 * sx, 1.09 * sy
            ha = "center" if abs(sx) < 0.12 else ("left" if sx > 0 else "right")
            va = "center" if abs(sy) < 0.12 else ("bottom" if sy > 0 else "top")
            ax.text(lx, ly, lbl, color=INK, fontsize=7.6, family="serif", ha=ha, va=va, alpha=0.88, zorder=8)

        ax.scatter([0], [0], s=10, color=INK, alpha=0.32, linewidths=0, zorder=2)

        folder_id = ids[idx] if idx < len(ids) else str(row.speech)
        speech_label = str(row.speech)
        speaker_color = SPEAKER_PALETTE[idx % len(SPEAKER_PALETTE)]
        vals = np.nan_to_num(row[dev_cols].to_numpy(dtype=float), nan=0.0)
        radii = np.clip(vals / rmax, 0.0, 1.05)
        pts = _polar_to_xy(angles, radii)

        hit_map, meta_map = _device_stats(folder_id, ordered_devs, window=applause_window)
        hit_rates = np.array([hit_map.get(d, 0.0) for d in ordered_devs], dtype=float)
        active_hits_log = {SHORT_LABELS.get(k, k.lower()): f"{v:.0%}" for k, v in hit_map.items() if v > 0}
        print(f"{folder_id}: applause hit rates = {active_hits_log or 'none'}")

        active_idx = np.where(vals >= threshold)[0]
        if len(active_idx) == 0:
            active_idx = np.array([int(np.argmax(vals))])

        active_pts = pts[active_idx]
        active_hits = hit_rates[active_idx]
        active_angles = angles[active_idx]
        m = len(active_idx)

        for global_i in active_idx:
            dev = ordered_devs[int(global_i)]
            _, _, dom_emotion = meta_map.get(dev, (0.0, 0.5, "neutral"))
            used_emotions.add(dom_emotion if dom_emotion in EMOTION_COLORS else "neutral")

        # Normalize applause relative to this speaker's strongest device so within-speech peaks stand out
        max_speech_hit = float(np.max(active_hits)) if len(active_hits) > 0 else 0.0
        rel_hits = (active_hits / max_speech_hit) if max_speech_hit >= 0.05 else np.zeros_like(active_hits)

        if m >= 2:
            uniform_flags = [False] * m
            segments, _ = _closed_spline_segments(active_pts, uniform_flags, samples_per_seg=64, tension=0.40)

            full_loop = np.vstack([seg for seg, _ in segments])
            for scale, a_fill in [(1.0, 0.045), (0.72, 0.025)]:
                ax.fill(full_loop[:, 0] * scale, full_loop[:, 1] * scale, color=speaker_color, alpha=a_fill, lw=0, zorder=3)

            # Whole-polygon echo waves expanding outward where within-speech applause is strongest
            if max_speech_hit >= 0.05:
                n_waves = 5
                for w_idx in range(1, n_waves + 1):
                    t_out = w_idx / n_waves
                    # Progressive radial expansion along each active spoke proportional to relative applause
                    radial_push = (0.24 * t_out) * (rel_hits ** 0.72)
                    wave_pts = active_pts + radial_push[:, None] * np.column_stack([np.sin(active_angles), np.cos(active_angles)])
                    wave_segs, _ = _closed_spline_segments(wave_pts, uniform_flags, samples_per_seg=64, tension=0.40)

                    attenuation = (1.0 - 0.65 * (t_out ** 1.10)) * (0.58 + 0.42 * min(1.0, max_speech_hit / 0.30))
                    thin_factor = 1.0 - 0.52 * t_out

                    for k, (w_seg, _) in enumerate(wave_segs):
                        # Suppress echo drawing along edges where neither endpoint draws applause
                        edge_strength = max(float(rel_hits[k]), float(rel_hits[(k + 1) % m]))
                        if edge_strength < 0.06:
                            continue

                        dev_start = ordered_devs[int(active_idx[k])]
                        dev_end = ordered_devs[int(active_idx[(k + 1) % m])]
                        em_start = meta_map.get(dev_start, (0.0, 0.5, "neutral"))[2]
                        em_end = meta_map.get(dev_end, (0.0, 0.5, "neutral"))[2]
                        c_start = _lerp_color(EMOTION_COLORS.get(em_start, EMOTION_COLORS["neutral"]), speaker_color, t_out)
                        c_end = _lerp_color(EMOTION_COLORS.get(em_end, EMOTION_COLORS["neutral"]), speaker_color, t_out)

                        edge_alpha = attenuation * (0.36 + 0.64 * edge_strength)
                        _draw_gradient_segment(ax, w_seg, c_start, speaker_color, c_end, lw=5.2 * thin_factor, alpha=0.13 * edge_alpha, zorder=4)
                        _draw_gradient_segment(ax, w_seg, c_start, speaker_color, c_end, lw=1.35 * thin_factor, alpha=0.82 * edge_alpha, zorder=5)

            # Primary rhetorical contour shifting into each vertex's dominant emotion color
            for k, (seg, _) in enumerate(segments):
                dev_start = ordered_devs[int(active_idx[k])]
                dev_end = ordered_devs[int(active_idx[(k + 1) % m])]
                em_start = meta_map.get(dev_start, (0.0, 0.5, "neutral"))[2]
                em_end = meta_map.get(dev_end, (0.0, 0.5, "neutral"))[2]
                c_start = EMOTION_COLORS.get(em_start, EMOTION_COLORS["neutral"])
                c_end = EMOTION_COLORS.get(em_end, EMOTION_COLORS["neutral"])

                _draw_gradient_segment(ax, seg, c_start, speaker_color, c_end, lw=8.0, alpha=0.075, zorder=6)
                _draw_gradient_segment(ax, seg, c_start, speaker_color, c_end, lw=3.6, alpha=0.20, zorder=7)
                _draw_gradient_segment(ax, seg, c_start, speaker_color, c_end, lw=1.85, alpha=0.96, zorder=8)

        top_idx = int(np.argmax(vals))
        active_hit_vals = hit_rates[active_idx]
        if np.max(active_hit_vals) >= 0.05:
            best_spark_local = int(np.argmax(active_hit_vals))
            best_spark_global = int(active_idx[best_spark_local])
            spark_note = f"  |  applause: {labels[best_spark_global]} ({hit_rates[best_spark_global]:.0%})"
        else:
            spark_note = ""

        lim = 1.44
        ax.set_xlim(-lim, lim)
        ax.set_ylim(-lim + 0.06, lim + 0.16)

        # Panel header with speaker accent bar and summary stats
        ax.plot([-0.92, -0.76], [1.47, 1.47], color=speaker_color, lw=2.6, solid_capstyle="round", zorder=12)
        ax.text(-0.71, 1.47, speech_label, color=INK, fontsize=10.5, fontweight="bold", family="serif", va="center", zorder=12)
        ax.text(
            -0.92,
            1.35,
            f"peak: {labels[top_idx]} ({vals[top_idx]:.0%}){spark_note}",
            color=INK_2,
            fontsize=7.6,
            family="serif",
            va="center",
            zorder=12,
        )

    for empty_idx in range(n_speeches, len(axes_flat)):
        axes_flat[empty_idx].axis("off")

    fig.text(0.03, 0.978, "Rhetorical contours", color=INK, fontsize=19, family="serif", va="top")
    fig.text(
        0.03,
        0.054,
        f"Contours link active rhetorical devices (>={threshold:.0%} of sentences, 0%-{rmax:.0%}), shifting into each device's dominant emotion color; outward contour waves amplify within-speech applause peaks (within {applause_window:.1f}s).",
        color=INK_2,
        fontsize=7.9,
        family="serif",
        va="bottom",
    )

    ordered_em = [e for e in _DEFAULT_EMOTION_COLORS if e in used_emotions] + [e for e in sorted(used_emotions) if e not in _DEFAULT_EMOTION_COLORS]
    if ordered_em:
        fig.text(0.03, 0.024, "Emotion:", color=INK_2, fontsize=8.2, family="serif", va="center")
        ex = 0.092
        aspect = fig_w / fig_h
        r_y = 0.0052
        r_x = r_y / aspect
        for em in ordered_em:
            ecol = EMOTION_COLORS.get(em, "#a0aec0")
            dot = Circle((ex, 0.024), radius=r_y, transform=fig.transFigure, facecolor=ecol, edgecolor="none", zorder=20)
            fig.add_artist(dot)
            fig.text(ex + r_x + 0.005, 0.024, em, color=INK, fontsize=8.0, family="serif", va="center")
            ex += 0.026 + 0.0058 * len(em)

    fig.subplots_adjust(left=0.025, right=0.975, top=0.925, bottom=0.088, wspace=0.14, hspace=0.16)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=BG)
    data = buf.getvalue()
    saved_path = out_path
    try:
        out_path.write_bytes(data)
    except OSError:
        saved_path = out_path.with_stem(f"{out_path.stem}_new")
        saved_path.write_bytes(data)
    plt.close(fig)
    return saved_path

def main() -> None:
    parser = argparse.ArgumentParser(description="Plot overlaid rhetorical contours with line-aligned glyphs.")
    parser.add_argument("speech_ids", nargs="+", help="Speech IDs processed by the pipeline.")
    parser.add_argument(
        "-o",
        "--out",
        type=Path,
        default=ROOT / "output" / "compare" / "rhetorical_contours.png",
        help="Output PNG path.",
    )
    parser.add_argument(
        "--max-val",
        type=float,
        default=None,
        help="Optional fixed radial maximum as a fraction (e.g. 0.5 for 50%%).",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.05,
        help="Minimum sentence share to activate a spoke (default: 0.05 = 5%%).",
    )
    parser.add_argument(
        "--applause-window",
        type=float,
        default=4.5,
        help="Seconds after sentence end within which an applause counts as triggered (default: 4.5).",
    )
    args = parser.parse_args()
    saved = plot_rhetorical_overlay(
        args.speech_ids,
        args.out,
        max_val=args.max_val,
        threshold=args.threshold,
        applause_window=args.applause_window,
    )
    print(f"wrote {saved.relative_to(ROOT) if saved.is_relative_to(ROOT) else saved}")


if __name__ == "__main__":
    main()




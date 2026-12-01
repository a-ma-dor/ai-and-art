"""Applause Landscape: the speech as a painted mountain panorama.

Read left to right like a hand scroll. Data sets the geography; the only
randomness is fine ridge texture from a fixed seed:
- front range height = how the room responded (applause probability):
                       peaks stand exactly where the audience reacted
- back range height  = how loudly she spoke (smoothed loudness)
- ridge colour       = emotional tone of the sentence (blind LLM tags)
- water at the base  = pauses: the longer the silence, the wider the water

It also writes a 16-bit depth map (near = bright), so a diffusion model with
depth conditioning (e.g. ControlNet depth) can paint texture onto exactly
this geography later without moving anything.
"""

from __future__ import annotations

import argparse
import io
import json
from pathlib import Path
import time

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import to_rgb
from PIL import Image

BG = "#000000"
INK = "#e9e4d8"
INK_2 = "#8f8a80"
GOLD = "#f2c14e"

EMOTION_COLOURS = {  # matched to bodies.py and wiring.py on dark ground
    "ANGER": "#ff5b3d",
    "DEFIANCE": "#ff9d3a",
    "RESOLVE": "#e9d36b",
    "FEAR": "#5db7e3",
    "GRIEF": "#8c7ff0",
    "DISBELIEF": "#d08ee0",
    "IRONY": "#d9b48a",
    "HOPE": "#78e39a",
    "NEUTRAL": "#a9a59a",
}

SKY_TOP = np.array(to_rgb(BG))
SKY_LOW = np.array(to_rgb(BG))
MIST = np.array(to_rgb("#e9e1cc"))
BACK_HAZE = np.array(to_rgb("#141414"))
WATER = np.array(to_rgb("#2c586e"))


def _save_figure_safe(fig, out_path: str | Path, dpi: int = 170, facecolor: str = BG) -> Path:
    """Render to an in-memory buffer first to avoid Windows/OneDrive Errno 22 file locks."""
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, facecolor=facecolor)
    data = buf.getvalue()

    for attempt in range(5):
        try:
            with open(p, "wb") as f:
                f.write(data)
            return p
        except OSError:
            time.sleep(0.35 * (attempt + 1))

    fallback = p.with_name(f"{p.stem}_{int(time.time())}{p.suffix}")
    with open(fallback, "wb") as f:
        f.write(data)
    return fallback


def _smooth(x: np.ndarray, n: int) -> np.ndarray:
    k = np.hanning(max(n, 3))
    k /= k.sum()
    pad = len(k)
    xp = np.pad(np.nan_to_num(x), pad, mode="edge")
    return np.convolve(xp, k, mode="same")[pad:-pad]


def _norm(x):
    lo, hi = np.nanpercentile(x, [3, 99.5])
    return np.clip((x - lo) / (hi - lo), 0, 1)


def emotion_strip(xs: np.ndarray, words: pd.DataFrame) -> np.ndarray:
    rgb = np.tile(np.array(to_rgb(EMOTION_COLOURS["NEUTRAL"])), (len(xs), 1))
    for _, s in words.groupby("seg_id"):
        emo = s.emotion.iloc[0] if "emotion" in s and isinstance(s.emotion.iloc[0], str) else "NEUTRAL"
        m = (xs >= s.start.min() - 0.3) & (xs <= s.end.max() + 0.3)
        rgb[m] = to_rgb(EMOTION_COLOURS.get(emo, EMOTION_COLOURS["NEUTRAL"]))
    for c in range(3):
        rgb[:, c] = _smooth(rgb[:, c], 21)
    return rgb


def build(grid: pd.DataFrame, words: pd.DataFrame, width: int, height: int, seed: int = 7):
    rng = np.random.default_rng(seed)
    t = grid.time.to_numpy()
    xs = np.linspace(t[0], t[-1], width)
    loud = _norm(np.interp(xs, t, grid.loudness_db.fillna(grid.loudness_db.min())))
    applause = np.interp(xs, t, grid.applause_prob.fillna(0))
    pause = np.interp(xs, t, grid.pause.fillna(0))

    detail = _smooth(rng.standard_normal(width), 5) * 0.012 + _smooth(rng.standard_normal(width), 31) * 0.03
    back = 0.30 + 0.22 * _smooth(loud, 61) + detail * 0.6                    # fraction of height
    front = 0.12 + 0.62 * _smooth(applause, 45) + 0.10 * _smooth(loud, 25) + detail
    water = 0.02 + 0.06 * _smooth(pause, 61)

    # ridge colour: the emotion being spoken, turning to gold where the room responds
    gold_mix = np.clip(_smooth(applause, 45) * 1.6, 0, 1)[:, None]
    colour = emotion_strip(xs, words) * (1 - gold_mix) + np.array(to_rgb(GOLD)) * gold_mix
    y = np.linspace(1, 0, height)[:, None]  # 1 = top of image
    img = SKY_LOW + (SKY_TOP - SKY_LOW) * y[..., None] ** 0.6
    img = np.broadcast_to(img, (height, width, 3)).copy()
    depth = np.zeros((height, width))

    # back range: muted atmospheric silhouette against the dark sky
    below_b = y < back[None, :]
    fade_b = np.clip((back[None, :] - y) / 0.25, 0, 1)[..., None]
    back_col = (colour * 0.35 + BACK_HAZE * 0.65)[None, :, :]
    img = np.where(below_b[..., None], back_col * (1 - 0.35 * fade_b) + BACK_HAZE * 0.35 * fade_b, img)
    depth[below_b] = 0.35

    # front range: full colour at the ridge, sinking into warm luminous mist toward the base
    below_f = y < front[None, :]
    fade_f = np.clip((front[None, :] - y) / 0.35, 0, 1)[..., None]
    ridge_col = colour[None, :, :]
    shade = 1.0 - 0.18 * np.clip((front[None, :] - y) / 0.05, 0, 1)[..., None]
    front_rgb = ridge_col * shade * (1 - 0.58 * fade_f) + MIST * 0.58 * fade_f
    img = np.where(below_f[..., None], front_rgb, img)
    depth[below_f] = 0.7 + 0.3 * (1 - y[np.newaxis].repeat(1, 0)[0] * np.ones((1, width)))[below_f]

    # water at the base where she paused
    in_water = y < water[None, :]
    ripple = 0.08 * np.sin(np.linspace(0, 900, width))[None, :] * np.sin(np.linspace(0, 60, height))[:, None]
    img = np.where(in_water[..., None], WATER * (0.92 + ripple[..., None]) + 0.08 * MIST, img)
    depth[in_water] = 1.0

    # dark ink line along the front ridge (same painterly definition as original)
    ridge_px = ((1 - front) * (height - 1)).astype(int)
    for dx in range(width):
        r = ridge_px[dx]
        img[max(r - 1, 0):r + 1, dx] *= 0.55
    return np.clip(img, 0, 1), depth, xs


def _draw_minute_ticks(ax, xs: np.ndarray, width: int, height: int) -> None:
    """Draw non-overlapping minute markers measured from the start of the speech."""
    t_start, t_end = float(xs[0]), float(xs[-1])
    span_s = max(t_end - t_start, 1e-6)
    total_mins = int(np.floor(span_s / 60.0))
    if total_mins < 1:
        return

    max_labels = max(1, int(width / 115))
    step_min = max(1, int(np.ceil(total_mins / max_labels)))

    last_x_px = -1e9
    for m in range(step_min, total_mins + 1, step_min):
        x_px = (m * 60.0) / span_s * width
        if x_px < 36 or x_px > width - 36 or (x_px - last_x_px) < 110:
            continue
        last_x_px = x_px
        ax.plot([x_px, x_px], [height * 0.068, height * 0.095], color=INK, lw=0.9, alpha=0.75)
        ax.text(
            x_px,
            height * 0.055,
            f"{m}:00",
            ha="center",
            va="bottom",
            fontsize=10,
            family="serif",
            color=INK,
        )


def render(grid: pd.DataFrame, words: pd.DataFrame, events: pd.DataFrame, path: str, depth_path: str,
           width: int = 3000, height: int = 900, title: str | None = None) -> None:
    img, depth, xs = build(grid, words, width, height)

    fig = plt.figure(figsize=(width / 170, height / 170 + 1.05), dpi=170, facecolor=BG)
    ax = fig.add_axes([0.015, 0.13, 0.97, 0.77])
    ax.imshow(img, aspect="auto", interpolation="bilinear")
    ax.axis("off")

    _draw_minute_ticks(ax, xs, width, height)
    fig.text(0.015, 0.95, title or "Applause Landscape", fontsize=13.5, family="serif", color=INK)

    present = set(words["emotion"].dropna()) if "emotion" in words else set()
    keys = [k for k in EMOTION_COLOURS if k in present]
    handles = [
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=EMOTION_COLOURS[name], markersize=6.5, label=name.lower())
        for name in keys
    ]
    if handles:
        fig.legend(
            handles=handles,
            loc="lower left",
            bbox_to_anchor=(0.012, 0.032),
            ncol=len(handles),
            frameon=False,
            borderpad=0.0,
            borderaxespad=0.0,
            handletextpad=0.30,
            columnspacing=1.25,
            prop={"family": "serif", "size": 8.0},
            labelcolor=INK_2,
        )

    fig.text(
        0.985,
        0.032,
        "peaks (gold): audience response   far hills: loudness   water: pauses   color: emotion",
        ha="right",
        va="bottom",
        fontsize=8.0,
        family="serif",
        color=INK_2,
    )
    _save_figure_safe(fig, path, dpi=170, facecolor=BG)
    plt.close(fig)

    Path(depth_path).parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray((np.clip(depth, 0, 1) * 65535).astype(np.uint16)).save(depth_path)


def _load_inputs(sid: str):
    root = Path(__file__).resolve().parents[3]
    out = root / "output" / sid
    meta = json.loads((root / "data" / "speeches" / sid / "meta.json").read_text(encoding="utf-8"))

    frames = pd.read_csv(out / "frames.csv")
    scores = pd.read_csv(out / "reaction_scores.csv")
    words = pd.read_csv(out / "words_timeline.csv")
    sentences = pd.read_csv(out / "sentences.csv")
    events = pd.read_csv(out / "reaction_events.csv")

    if "emotion" not in words.columns and "emotion" in sentences.columns:
        words = words.merge(sentences[["seg_id", "emotion"]], on="seg_id", how="left")

    # Trim to actual speech start (excluding pre-speech opening applause, matching wiring.py & bodies.py)
    t0 = float(words["start"].min())
    app_after = events[(events["label"] == "applause") & (events["end"] > t0)]
    t1 = max(float(words["end"].max()), float(app_after["end"].max()) if len(app_after) else 0.0)
    frames = frames[(frames["time"] >= t0) & (frames["time"] <= t1)].reset_index(drop=True)

    t = frames["time"].to_numpy()
    speaking = np.zeros(len(t), dtype=float)
    for r in words.itertuples():
        speaking[(t >= r.start) & (t <= r.end)] = 1.0

    grid = pd.DataFrame({
        "time": t,
        "loudness_db": frames["loudness_db"],
        "applause_prob": np.interp(t, scores["time"], scores["applause"]),
        "pause": 1.0 - speaking,
    })
    excerpt = " (excerpt)" if meta.get("excerpt") else ""
    title = f"Applause Landscape: {meta['speaker']}, {meta['title']} ({str(meta['date'])[:4]}){excerpt}"
    return grid, words, events, title


def render_stacked(ids: list[str], out_path: Path, width: int = 3000, height: int = 900) -> None:
    """Stack multiple landscape plates vertically with unified black styling."""
    items = [_load_inputs(sid) for sid in ids]
    n = len(items)
    row_h = height / 170 + 0.95
    fig = plt.figure(figsize=(width / 170, row_h * n + 0.55), dpi=170, facecolor=BG)

    all_emotions: set[str] = set()
    for idx, (grid, words, events, title) in enumerate(items):
        img, _, xs = build(grid, words, width, height)
        if "emotion" in words:
            all_emotions.update(words["emotion"].dropna())

        top = 1.0 - (idx * row_h + 0.15) / (row_h * n + 0.55)
        h_frac = (height / 170) / (row_h * n + 0.55)
        ax = fig.add_axes([0.015, top - h_frac - 0.035, 0.97, h_frac])
        ax.imshow(img, aspect="auto", interpolation="bilinear")
        ax.axis("off")

        fig.text(0.015, top - 0.012, title, fontsize=18.0, family="serif", color=INK, va="top")
        _draw_minute_ticks(ax, xs, width, height)

    keys = [k for k in EMOTION_COLOURS if k in all_emotions]
    handles = [
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=EMOTION_COLOURS[k], markersize=8.5, label=k.lower())
        for k in keys
    ]
    if handles:
        fig.legend(
            handles=handles,
            loc="lower left",
            bbox_to_anchor=(0.015, 0.008),
            ncol=len(handles),
            frameon=False,
            borderpad=0.0,
            borderaxespad=0.0,
            handletextpad=0.35,
            columnspacing=1.25,
            prop={"family": "serif", "size": 12.0},
            labelcolor=INK,
        )
    fig.text(
        0.985,
        0.008,
        "peaks (gold): audience response   far hills: loudness   water: pauses   color: emotion",
        ha="right",
        va="bottom",
        fontsize=12.0,
        family="serif",
        color=INK,
    )
    _save_figure_safe(fig, out_path, dpi=170, facecolor=BG)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate Applause Landscape plates.")
    parser.add_argument(
        "--speeches",
        nargs="+",
        default=["trump_2017_inauguration", "meloni_2022_cpac", "wilders_2024_cpac"],
    )
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--out-name", default="populists_landscapes.png")
    args = parser.parse_args()

    out_root = Path(__file__).resolve().parents[3] / "output"
    ids = [p.parent.name for p in sorted(out_root.glob("*/frames.csv"))] if args.all else args.speeches

    for sid in ids:
        grid, words, events, title = _load_inputs(sid)
        out_png = out_root / sid / "art" / "applause_landscape.png"
        out_depth = out_root / sid / "art" / "applause_landscape_depth.png"
        render(grid, words, events, str(out_png), str(out_depth), title=title)
        print(f"wrote {out_png}")

    if ids:
        out_cmp = out_root / "compare" / "art" / args.out_name
        render_stacked(ids, out_cmp)
        print(f"wrote {out_cmp}")
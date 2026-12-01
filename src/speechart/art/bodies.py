"""Speech Bodies: each speech as a solid made of stacked discs (the "anatomy of a speech").

Every mark is data:

- time            runs left to right
- disc radius     loudness at that moment (relative to the speaker's own level),
                  so the body swells and narrows with the voice
- spine           the body's centre bends with the melodic gesture of each
                  breath group (pitch, smoothed to the line's shape)
- pauses          no discs: the body pinches to a thin thread
- disc colour     the emotion the AI hears in the sentence (consensus of 5 runs)
- gold body       the room: applause probability drawn as a second, ghostly
                  body behind the speaker's
"""

from __future__ import annotations

import argparse
import io
from pathlib import Path
import time

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import EllipseCollection
from matplotlib.colors import to_rgb

from speechart.art.wiring import BG, EMOTION, GOLD, INK, INK_2, _contours, _gesture, load

POPULIST_SPEECHES = [
    "trump_2017_inauguration",
    "meloni_2022_cpac",
    "wilders_2024_cpac",
]


def save_figure_safe(fig, out_path: Path, facecolor: str = BG) -> Path:
    """Render to an in-memory buffer first to avoid Windows/OneDrive Errno 22 file locks."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=facecolor)
    data = buf.getvalue()

    for attempt in range(5):
        try:
            with open(out_path, "wb") as f:
                f.write(data)
            return out_path
        except OSError:
            time.sleep(0.35 * (attempt + 1))

    fallback = p = out_path.with_name(f"{out_path.stem}_{int(time.time())}{out_path.suffix}")
    with open(fallback, "wb") as f:
        f.write(data)
    return fallback


def _add_footer(
    fig,
    emotions_present: set[str],
    caption: str,
    caption_y: float,
    legend_y: float,
    font_size: float = 12.0,
    color: str = INK,
    marker_size: float = 8.5,
) -> None:
    """Place the explanatory caption above a centered row of emotion legend markers."""
    fig.text(
        0.5,
        caption_y,
        caption,
        color=color,
        fontsize=font_size,
        family="serif",
        ha="center",
        va="bottom",
    )
    keys = [k for k in EMOTION if k in emotions_present]
    handles = [
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=EMOTION[k], markersize=marker_size, label=k.lower())
        for k in keys
    ]
    fig.legend(
        handles=handles,
        loc="lower center",
        bbox_to_anchor=(0.5, legend_y),
        ncol=max(1, len(handles)),
        frameon=False,
        borderpad=0.0,
        borderaxespad=0.0,
        handletextpad=0.35,
        columnspacing=1.4,
        prop={"family": "serif", "size": font_size},
        labelcolor=color,
    )


def _body(d: dict, step_s: float = 0.06):
    """Discs along the speech: (t, radius 0..1, spine offset in semitones, rgb) per step."""
    f = _contours(d, hop=1)
    w = d["words"]
    t0 = w.start.min()
    app = d["events"][d["events"].label == "applause"]
    t1 = max(w.end.max(), app.end.max() if len(app) else 0)
    # about 4500 discs per speech whatever its length, so long speeches don't turn solid
    step_s = max(step_s, (t1 - t0) / 4500)
    grid = np.arange(t0, t1, step_s)

    loud = np.interp(grid, f.time, f.loud_rel.fillna(-40))
    # scale to this speaker's own range while speaking, so quiet and loud moments differ
    speaking = (grid >= w.start.min()) & (grid <= w.end.max())
    lo, hi = np.percentile(loud[speaking], [15, 99])
    radius = np.clip((loud - lo) / (hi - lo), 0, 1) ** 1.6

    spine = np.zeros_like(grid)
    in_speech = np.zeros(len(grid), bool)
    for g in d["groups"].itertuples():
        m = (grid >= g.start) & (grid <= g.end)
        if m.sum() < 2:
            continue
        fm = (f.time >= g.start) & (f.time <= g.end)
        gest = _gesture(f.time[fm].to_numpy(), f.pitch_st[fm].to_numpy())
        spine[m] = np.interp(grid[m], f.time[fm], gest) if fm.sum() >= 2 else 0
        in_speech[m] = True
    radius = np.where(in_speech, np.maximum(radius, 0.04), 0.0)
    spine = pd.Series(np.where(in_speech, spine, np.nan)).interpolate(limit_direction="both").fillna(0)
    spine = spine.rolling(5, center=True, min_periods=1).mean().to_numpy()

    seg = np.interp(grid, f.time, f.seg_id).round().astype(int)
    emo = dict(zip(d["sentences"].seg_id, d["sentences"].emotion.fillna("NEUTRAL")))
    rgb = np.array([to_rgb(EMOTION.get(emo.get(s, "NEUTRAL"), EMOTION["NEUTRAL"])) for s in seg])

    scores_path = d.get("scores_path")
    room = np.zeros_like(grid)
    if scores_path is not None and Path(scores_path).exists():
        sc = pd.read_csv(scores_path)
        room = np.interp(grid, sc.time, sc.applause)
    return grid, radius, spine, rgb, room


def draw_body(ax, d: dict, y0: float = 0.0, length: float = 10.0, height: float = 1.0, aspect: float = 0.07):
    """Draw one speech body along x in [0, length], centered on y0, max radius `height`."""
    d = {**d, "scores_path": Path(__file__).resolve().parents[3] / "output" / d["sid"] / "reaction_scores.csv"}
    grid, radius, spine, rgb, room = _body(d)
    x = (grid - grid[0]) / (grid[-1] - grid[0]) * length
    y = y0 + spine * height * 0.05  # ±9 st bends the spine by ±0.45 of the max radius

    # the room: a ghostly gold body behind the speaker
    rr = room * height * 1.1
    keep = rr > 0.02
    if keep.any():
        ax.add_collection(
            EllipseCollection(
                widths=(rr[keep] * aspect * 2),
                heights=rr[keep] * 2,
                angles=0,
                units="xy",
                offsets=np.column_stack([x[keep], np.full(keep.sum(), y0)]),
                transOffset=ax.transData,
                facecolors=(*to_rgb(GOLD), 0.022),
                edgecolors=(*to_rgb(GOLD), 0.24),
                linewidths=0.40,
                zorder=1,
            )
        )

    # the voice: luminous ribbed discs on dark obsidian ground
    r = radius * height
    keep = r > 0
    face = np.c_[np.clip(rgb[keep] * 0.65, 0.0, 1.0), np.full(keep.sum(), 0.085)]
    edge = np.c_[np.clip(rgb[keep] * 1.05, 0.0, 1.0), np.full(keep.sum(), 0.78)]
    ax.add_collection(
        EllipseCollection(
            widths=r[keep] * aspect * 2,
            heights=r[keep] * 2,
            angles=0,
            units="xy",
            offsets=np.column_stack([x[keep], y[keep]]),
            transOffset=ax.transData,
            facecolors=face,
            edgecolors=edge,
            linewidths=0.48,
            zorder=2,
        )
    )

    # the thread that runs through pauses
    ax.plot(x, y, color=INK, lw=0.42, alpha=0.32, zorder=3)
    return x, y


def render_body(sid: str, path: Path) -> None:
    d = load(sid)
    fig = plt.figure(figsize=(18, 5.6), dpi=200, facecolor=BG)
    ax = fig.add_axes([0.02, 0.14, 0.96, 0.71])
    ax.set_facecolor(BG)
    ax.axis("off")
    draw_body(ax, d, length=10, height=1.0)
    ax.set_xlim(-0.3, 10.3)
    ax.set_ylim(-1.35, 1.35)
    ax.set_aspect("equal")
    m = d["meta"]
    fig.text(0.02, 0.935, m["speaker"], color=INK, fontsize=14, family="serif")
    fig.text(
        0.02,
        0.898,
        f"{m['title']}, {m['date'][:4]}" + (" (excerpt)" if m.get("excerpt") else ""),
        color=INK_2,
        fontsize=9,
        family="serif",
    )
    _add_footer(
        fig,
        set(d["sentences"].emotion.dropna()),
        caption="Time runs left to right. Width: loudness. Spine: melody of each breath. Color: emotion the AI hears. Gold: the room applauding.",
        caption_y=0.062,
        legend_y=0.014,
        font_size=7.8,
        color=INK_2,
        marker_size=6.5,
    )
    save_figure_safe(fig, path, facecolor=BG)
    plt.close(fig)


def render_bodies(ids: list[str], path: Path, title: str = "Speech Bodies") -> None:
    """All speeches stacked, each stretched to the same length so their shapes compare."""
    ds = sorted([load(s) for s in ids], key=lambda d: d["meta"]["date"])
    n = len(ds)
    fig_h = 3.6 * n + 1.8
    fig = plt.figure(figsize=(18, fig_h), dpi=200, facecolor=BG)
    ax = fig.add_axes([0.02, 0.095, 0.96, 0.825])
    ax.set_facecolor(BG)
    ax.axis("off")
    gap = 3.2
    for i, d in enumerate(ds):
        y0 = -i * gap
        draw_body(ax, d, y0=y0, length=10, height=1.0)
        m = d["meta"]
        ax.text(
            -0.3,
            y0 + 1.45,
            f"{m['speaker']}  ·  {m['title']}, {m['date'][:4]}"
            + (" (excerpt)" if m.get("excerpt") else ""),
            color=INK,
            fontsize=15.0,
            family="serif",
            va="bottom",
        )
    ax.set_xlim(-0.3, 10.3)
    ax.set_ylim(-(n - 1) * gap - 1.5, 1.95)
    ax.set_aspect("equal")
    fig.text(0.02, 0.968, title, color=INK, fontsize=22.0, family="serif", va="top")
    _add_footer(
        fig,
        set().union(*[set(d["sentences"].emotion.dropna()) for d in ds]),
        caption="Each speech stretched to the same length. Width: loudness. Spine: melody of each breath. Color: emotion the AI hears. Gold: the room applauding.",
        caption_y=0.044,
        legend_y=0.012,
        font_size=12.5,
        color=INK,
        marker_size=8.5,
    )
    save_figure_safe(fig, path, facecolor=BG)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Speech Bodies plates.")
    parser.add_argument("--speeches", nargs="+", default=POPULIST_SPEECHES, help="Speech IDs to render.")
    parser.add_argument("--all", action="store_true", help="Render all speeches available in output/.")
    parser.add_argument("--out-name", default="populists_bodies.png", help="Comparative output filename.")
    args = parser.parse_args()

    out_root = Path(__file__).resolve().parents[3] / "output"
    ids = [p.parent.name for p in sorted(out_root.glob("*/frames.csv"))] if args.all else args.speeches

    for sid in ids:
        out_single = out_root / sid / "art" / "speech_body.png"
        render_body(sid, out_single)
        print(f"wrote {out_single}")

    if ids:
        out_cmp = out_root / "compare" / "art" / args.out_name
        render_bodies(ids, out_cmp)
        print(f"wrote {out_cmp}")


if __name__ == "__main__":
    main()
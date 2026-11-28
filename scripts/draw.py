"""Render the artwork sketches for one speech.

Usage:
    uv run python scripts/draw.py thunberg_2019_un
    uv run python scripts/draw.py thunberg_2019_un --first-3m

Needs build_timeline.py to have run. Writes to output/<id>/art/.
First run downloads a small sentence-embedding model (~90 MB).
meta.json `tracked_phrase` sets the repeated phrase to follow (skipped if null).
"""

import argparse
import json
from pathlib import Path

import pandas as pd

from speechart.art import bodies, breath_scroll, charts, fingerprint, landscape, ripples, wiring

ROOT = Path(__file__).resolve().parents[1]


def main(speech_id: str, max_duration: float | None = None) -> None:
    import certifi, os
    os.environ.setdefault("SSL_CERT_FILE", certifi.where())  # model download on python.org macOS builds

    meta = json.loads((ROOT / "data" / "speeches" / speech_id / "meta.json").read_text())
    out = ROOT / "output" / speech_id
    art = out / "art"
    art.mkdir(exist_ok=True)

    frames = pd.read_csv(out / "frames.csv")
    words = pd.read_csv(out / "words_timeline.csv")
    events = pd.read_csv(out / "reaction_events.csv")
    events = events[events.end > meta.get("speaker_start_s", 0)]
    grid = pd.read_csv(out / "timeline_100ms.csv")

    suffix = f"_{int(max_duration)}s" if max_duration is not None else ""
    long_path = art / f"breath_scroll{suffix}.png"
    preview_path = art / f"breath_scroll_preview{suffix}.png"
    breath_scroll.render(frames, words, events, long_path, preview_path, max_duration=max_duration)
    print(f"wrote art/{long_path.name}, art/{preview_path.name}")

    fingerprint.render(grid, words, art / "speech_fingerprint.png",
                       title=f"{meta['speaker']}, {meta['title']} ({meta['date'][:4]})")
    print("wrote art/speech_fingerprint.png")

    name = f"{meta['speaker']}, {meta['title']} ({meta['date'][:4]})"
    phrase = meta.get("tracked_phrase")
    scores = pd.read_csv(out / "reaction_scores.csv")
    if phrase and charts.find_phrase(words, phrase):
        charts.how_dare_you(frames, words, scores, events, art / "phrase_repetitions.png", phrase=phrase)
        print("wrote art/phrase_repetitions.png, art/anatomy_of_applause.png")
    else:
        print(f"no tracked phrase found ({phrase!r}): skipping phrase_repetitions.png")
        print("wrote art/anatomy_of_applause.png")
    charts.anatomy(frames, words, art / "anatomy_of_applause.png")

    landscape.render(grid, words, events, art / "applause_landscape.png", art / "applause_landscape_depth.png",
                     title=f"Applause Landscape: {name}")
    print("wrote art/applause_landscape.png (+ _depth.png for depth-conditioned painting)")

    if (out / "structure" / "breath_groups.csv").exists():
        wiring.render_portrait(speech_id, art / "wiring.png")
        wiring.render_portrait(speech_id, art / "wiring_annotated.png", annotated=True)
        bodies.render_body(speech_id, art / "speech_body.png")
        print("wrote art/wiring.png, art/wiring_annotated.png, art/speech_body.png")
    else:
        print("no structure yet: run find_structure.py for the wiring portrait")

    wiki_path, gdelt_path = out / "aftermath_wikipedia.csv", out / "aftermath_gdelt.csv"
    if wiki_path.exists() and "aftermath" in meta:
        gdelt = pd.read_csv(gdelt_path) if gdelt_path.exists() else None
        if gdelt is not None:
            gdelt = gdelt[gdelt["query"] == meta["aftermath"]["gdelt_queries"][0]]
        starts = [words.start[i] for i in charts.find_phrase(words, phrase)] if phrase else []
        ripples.render(frames, words, events, pd.read_csv(wiki_path), gdelt, meta["date"], art / "ripples.png",
                       meta["aftermath"]["wikipedia"][0], starts, (phrase or "").capitalize(), title=f"Ripples: {name}")
        print("wrote art/ripples.png")
    else:
        print("no aftermath data yet: run fetch_aftermath.py for ripples.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Render the artwork sketches for one speech.")
    parser.add_argument("speech_id", nargs="?", default="thunberg_2019_un", help="Speech ID to render")
    parser.add_argument("--first-3m", action="store_true", help="Limit breath_scroll to the first 3 minutes (180 s)")
    parser.add_argument("--max-seconds", type=float, default=None, help="Limit breath_scroll to the first N seconds")
    args = parser.parse_args()

    limit = 180.0 if args.first_3m else args.max_seconds
    main(args.speech_id, max_duration=limit)
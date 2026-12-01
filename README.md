# Hidden Structures in Speech - The Shape of Populism

We treat a speech as a set of signals running in parallel — how it is spoken,
what is said, and how people respond — put them all on one shared timeline,
and turn the patterns where they line up into generative artworks.

## Case Studies & Corpus

The pipeline processes both individual benchmark speeches and a comparative corpus of contemporary populist rhetoric:

* **Comparative Populist Corpus:**
  * **Donald J. Trump** — *Inaugural Address* (`trump_2017_inauguration`, 2017)
  * **Giorgia Meloni** — *CPAC Address* (`meloni_2022_cpac`, 2022)
  * **Geert Wilders** — *CPAC Hungary Address* (`wilders_2024_cpac`, 2024)
* **Additional Benchmark Speeches:**
  * **Greta Thunberg** — *UN Climate Action Summit* (`thunberg_2019_un`, 2019) & *COP24* (`thunberg_2018_cop24`, 2018)
  * **Malala Yousafzai** — *UN Youth Assembly* (`malala_2013_un`, 2013)
  * **Martin Luther King Jr.** — *I Have a Dream* (`king_1963_dream`, 1963, excerpt)

## Layout

```text
data/speeches/<id>/       meta.json, annotations.json (sentence tags), recording (gitignored: size + copyright)
prompts/                  LLM annotation prompts
src/speechart/
  delivery.py             audio -> loudness, pitch, pauses (10 ms grid)
  transcribe.py           audio -> word-level transcript (WhisperX)
  reactions.py            audio -> applause / laughter / cheering (PANNs)
  tagging.py              sentences -> rhetorical devices, emotion (Gemini / Claude API)
  timeline.py             shared timeline: frame grid, word table, lead/lag
  process.py              per-item process tables (sentence endings, run-up curves, reactions)
  structure.py            structure finding: lead/lag, correlations, arc, sections, breath
                          groups, rhythm, meaning echoes, gesture vocabulary
  aftermath.py            Wikipedia pageviews, GDELT news volume
  art/breath_scroll.py    ink scroll: strokes = loudness/pitch, gold = applause
  art/fingerprint.py      self-similarity matrix (what is said / how it is said)
  art/landscape.py        Applause Landscape: mountain panorama (peaks = applause, far hills = loudness,
                          water = pauses, color = emotion) + 16-bit depth map + stacked comparison
  art/ripples.py          speech at the centre, daily echo rings (Wikipedia, GDELT)
  art/charts.py           analysis charts: phrase repetitions, anatomy of applause
  art/wiring.py           The Hidden Wiring of Speech: spiral portraits built from structures
                          (breath gestures, semantic echoes, applause halos) + comparative Constellation
  art/bodies.py           Speech Bodies: each speech as a solid of stacked discs (width = loudness,
                          spine = pitch gesture, gold halo = applause) + stacked comparison
gallery/                  numbered copies of every image + README.md describing each one
scripts/                  one runnable script per pipeline step
tests/                    synthetic checks (no models, no network)
output/<id>/              generated tables and individual art plates
output/compare/art/       final comparative visual plates (Constellation, Applause Landscapes, Speech Bodies)
```

## Setup

```bash
uv sync
uv run pytest
```

## Running

### 1. Full Pipeline & Gallery

```bash
uv run python scripts/import_audio.py <speech_id> path/to/video.mp4   # once: video -> audio.wav
uv run python scripts/run_pipeline.py <speech_id>                     # every step below, in order
uv run python scripts/compare.py <id> <id> ...                         # cross-speech tables and charts
uv run python scripts/find_structure.py <id> <id> ...                  # hidden structures (docs/structures.md)
uv run python scripts/build_gallery.py                                 # gallery/ folder + running document
```

**Gallery:** [`gallery/README.md`](gallery/README.md) lists every image as "Image NN", with what it
shows, the data it is drawn from, and how it is made (including which AI models). Rerun `build_gallery.py` after any art updates.

### 2. Generating Comparative Art Plates (`output/compare/art/`)

Each generative artwork module can be run directly to produce both individual plates and high-contrast comparative plates across the populist corpus (`trump_2017_inauguration`, `meloni_2022_cpac`, `wilders_2024_cpac`):

```bash
# 1. Constellation (spiral portraits, breath groups, semantic echoes & applause halos)
python -m src.speechart.art.wiring

# 2. Applause Landscapes (stacked mountain panoramas with unified black background & minute markers)
python -m src.speechart.art.landscape

# 3. Speech Bodies (stacked disc solids normalized to equal length)
python -m src.speechart.art.bodies
```

### 3. Step-by-Step Speech Processing

```bash
uv run python scripts/import_audio.py <speech_id> path/to/video.mp4   # once: video -> audio.wav
uv run python scripts/extract_delivery.py <speech_id>                 # ~1 min
uv run python scripts/transcribe.py <speech_id>                       # ~6 min on an M2 CPU
uv run python scripts/detect_reactions.py <speech_id>                 # ~1 min
uv run python scripts/tag_sentences.py <speech_id> --provider gemini --force
uv run python scripts/build_timeline.py <speech_id>                   # joins everything
uv run python scripts/fetch_aftermath.py <speech_id>                  # network
uv run python scripts/draw.py <speech_id>                             # art -> output/<id>/art/
```

First runs download models (~2.5 GB in total: WhisperX, alignment model,
PANNs, sentence-embedding model).

`tag_sentences.py` needs `GEMINI_API_KEY` or `ANTHROPIC_API_KEY` (in the environment or a gitignored `.env`). `annotations.json` is the
blind consensus of 5 independent runs (`gemini-2.5-flash`, transcript only, same
model for every speech): each tag is decided by vote, and each sentence keeps
an agreement record (`applause_vote`, `emotion_agreement`, `device_votes`,
`device_agreement`).

## Summary vs. Process

Every result is kept at two levels: the summary (charts, `metrics.csv`, art plates) and
the process behind it, one row per item, so any claim can be traced back to
the sentences and moments it came from.

| Process record | Where | What it shows |
|---|---|---|
| Sentence table | `output/<id>/sentences.csv` | each sentence: text, AI tags, reaction, and how its ending was delivered |
| Run-up curves | `output/<id>/runup_curves.csv` | loudness / pitch around every sentence ending |
| Reaction moments | `output/<id>/reaction_moments.csv` | each reaction with the word and sentence before it, prediction, delivery |
| Speaker reference | `output/<id>/speaker_levels.json` | the typical loudness / pitch everything is measured against |
| LLM call log | `data/speeches/<id>/tagging_runs/*.json` | each tagging call: prompt hash, exact message sent, and raw replies for all 5 runs |
| Tag agreement | `sentences.csv` columns `applause_vote` … `device_agreement` | inter-run agreement on each sentence's tags |
| Pipeline log | `output/<id>/pipeline_log.jsonl` | each run: git commit, settings, every step's duration and status |
| Cross-speech rows | `output/compare/*_all.csv` | per-item tables of every speech stacked behind cross-speech comparisons |

## Outputs per speech

| File | One row per | What |
|---|---|---|
| `frames.csv` | 10 ms | loudness, pitch, voicing, silence |
| `pauses.csv` | pause | start, end, duration |
| `segments.csv`, `words.csv` | sentence / word | transcript with aligned times |
| `reaction_scores.csv` | 250 ms | probability of speech, applause, laughter, cheering, crowd |
| `reaction_events.csv` | reaction | label, start, end, peak |
| `sentences.csv` | sentence (main speaker) | text, rhetorical devices, emotion, intensity, addressee, topic, applause prediction, reaction that followed, ending delivery |
| `runup_curves.csv` | sentence × 50 ms | loudness / pitch from 6 s before to 2 s after each sentence ending |
| `reaction_moments.csv` | reaction | word and sentence before each reaction, tags, prediction, delivery |
| `speaker_levels.json` | — | typical loudness and pitch of the main speaker |
| `pipeline_log.jsonl` | pipeline run / step | commit, settings, timings, status |
| `words_timeline.csv` | word (main speaker) | delivery + reaction that followed + sentence tags |
| `timeline_100ms.csv` | 100 ms | every continuous signal on one grid, for lead/lag |
| `aftermath_*.csv` | day | Wikipedia pageviews, GDELT news volume, echo summary |
| `art/*.png` | — | Breath Scroll, Speech Fingerprint, Applause Landscape (+ depth map), Ripples, Wiring Portrait, Speech Body |

## Pipeline Status

| Step | Status |
|---|---|
| Delivery: loudness, pitch, pauses | Done |
| Word-level transcript | Done |
| Applause / laughter detection | Done |
| Shared timeline & process records | Done |
| Rhetorical devices + emotion | Done (blind Gemini 2.5 Flash, consensus of 5 runs with agreement scores) |
| Aftermath | Wikipedia + GDELT done |
| Breath Scroll, Fingerprint, Ripples | Done |
| The Hidden Wiring of Speech (portraits + comparative Constellation) | Done (`output/compare/art/constellation.png`) |
| Applause Landscapes (per speech + stacked comparison) | Done (`output/compare/art/populists_landscapes.png`) |
| Speech Bodies (per speech + stacked comparison) | Done (`output/compare/art/populists_bodies.png`) |
| Gallery folder + running document | Done (`gallery/`, rebuilt by `scripts/build_gallery.py`) |
| Populist corpus & cross-comparison | Done (`trump_2017_inauguration`, `meloni_2022_cpac`, `wilders_2024_cpac`) |
| Hidden structures (sections, arcs, echoes, gestures, correlations) | Done (see `docs/structures.md`) |
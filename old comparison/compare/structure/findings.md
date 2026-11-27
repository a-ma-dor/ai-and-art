# Structures found (auto-generated)

Numbers to check, not conclusions. Small samples: read p-values and n.

## Strongest sentence-level correlations (all speeches pooled, p < 0.05)

- end_loudness_rel_db ~ end_pitch_rel_st: rho +0.62 (p 0.000, n 196)
- intensity ~ applause_vote: rho +0.55 (p 0.000, n 210)
- peak_loudness_rel_db ~ end_pitch_rel_st: rho +0.55 (p 0.000, n 196)
- applause_vote ~ has_punchline: rho +0.51 (p 0.000, n 210)
- intensity ~ has_accusation: rho +0.44 (p 0.000, n 210)
- intensity ~ device_count: rho +0.38 (p 0.000, n 210)
- duration_s ~ end_loudness_rel_db: rho -0.38 (p 0.000, n 210)
- applause_vote ~ device_count: rho +0.35 (p 0.000, n 210)
- end_loudness_rel_db ~ pace_wps_last5s: rho +0.35 (p 0.000, n 210)
- n_words ~ end_loudness_rel_db: rho -0.33 (p 0.000, n 210)
- pitch_fall_st ~ emotion_agreement: rho -0.31 (p 0.000, n 195)
- got_applause ~ has_punchline: rho +0.30 (p 0.000, n 210)
- words_per_s ~ end_loudness_rel_db: rho +0.30 (p 0.000, n 210)
- position ~ applause_vote: rho +0.29 (p 0.000, n 210)
- intensity ~ has_punchline: rho +0.28 (p 0.000, n 210)
- has_accusation ~ has_punchline: rho -0.28 (p 0.000, n 210)
- position ~ end_pitch_rel_st: rho +0.27 (p 0.000, n 196)
- end_pitch_rel_st ~ pace_wps_last5s: rho +0.26 (p 0.000, n 196)
- pace_wps_last5s ~ pause_after_s: rho -0.26 (p 0.000, n 208)
- words_per_s ~ got_applause: rho -0.26 (p 0.000, n 210)

## Lead/lag peaks (positive lag = first signal comes before the second)

- Meloni 2022: applause_vote -> applause_prob: r +0.19 at +4.8 s
- Trump 2017: applause_vote -> applause_prob: r +0.27 at +6.0 s  (edge of window: a trend, not a lead/lag)
- Meloni 2022: intensity -> applause_prob: r -0.13 at -1.8 s
- Trump 2017: intensity -> applause_prob: r -0.09 at -4.9 s
- Meloni 2022: intensity -> loudness_db: r +0.11 at -5.1 s
- Trump 2017: intensity -> loudness_db: r +0.09 at +3.5 s
- Meloni 2022: loudness_db -> applause_prob: r +0.14 at +6.0 s  (edge of window: a trend, not a lead/lag)
- Trump 2017: loudness_db -> applause_prob: r -0.20 at +0.2 s
- Meloni 2022: loudness_db -> pause: r -0.82 at +0.0 s
- Trump 2017: loudness_db -> pause: r -0.80 at +0.0 s
- Meloni 2022: pause -> applause_prob: r -0.17 at -1.4 s
- Trump 2017: pause -> applause_prob: r -0.17 at -1.3 s
- Meloni 2022: pitch_hz -> applause_prob: r +0.32 at -0.6 s
- Trump 2017: pitch_hz -> applause_prob: r +0.38 at -0.4 s

## Sections per speech

- Trump 2017: 8 sections; boundaries at 150s, 309s, 425s, 521s, 776s, 897s, 1013s
- Meloni 2022: 7 sections; boundaries at 91s, 143s, 217s, 306s, 374s, 531s

## Strongest meaning echoes across speeches

- 0.71: [trump_2017_inauguration] "We will face challenges." <-> [meloni_2022_cpac] "is all we need to face this challenge."
- 0.63: [trump_2017_inauguration] "But we will get the job done." <-> [meloni_2022_cpac] "No, we will not."
- 0.62: [trump_2017_inauguration] "We will make America proud again." <-> [meloni_2022_cpac] "And indeed, we are on the side of a proud nation"
- 0.59: [trump_2017_inauguration] "of our nation, an education system flush with cash but which leaves our young and beautiful students deprived of all knowledge, and the crime, and the gangs, and the drugs that have stolen too many lives and robbed our country of so much unrealized potential." <-> [meloni_2022_cpac] "The education of our children is under attack."
- 0.58: [trump_2017_inauguration] "We will not fail." <-> [meloni_2022_cpac] "No, we will not."
- 0.58: [trump_2017_inauguration] "We've defended other nations' borders while refusing to defend our own." <-> [meloni_2022_cpac] "The sovereignty of our nation is under attack."
- 0.58: [trump_2017_inauguration] "America will start winning again, winning like never before." <-> [meloni_2022_cpac] "The true America will not give up."
- 0.57: [trump_2017_inauguration] "No challenge can match the heart and fight and spirit of America." <-> [meloni_2022_cpac] "is all we need to face this challenge."
- 0.57: [trump_2017_inauguration] "When America is united, America is totally unstoppable." <-> [meloni_2022_cpac] "The true America will not give up."
- 0.56: [trump_2017_inauguration] "We will make America proud again." <-> [meloni_2022_cpac] "I say this not because I am proud of what we achieved."

## Strongest echoes within a speech (far apart in time)

- 1.00, 87s apart [meloni_2022_cpac]: "Will we surrender in front of this?" <-> "Will we surrender in front of this?"
- 0.98, 91s apart [meloni_2022_cpac]: "We will fight it, standing tall." <-> "We will fight it standing tall."
- 0.81, 373s apart [trump_2017_inauguration]: "We will bring back our wealth." <-> "We will make America wealthy again."
- 0.80, 242s apart [meloni_2022_cpac]: "But you know what?" <-> "And you know what?"
- 0.74, 172s apart [meloni_2022_cpac]: "We are on the side of freedom." <-> "Our individual freedom is under attack."
- 0.73, 89s apart [meloni_2022_cpac]: "We will fight it, standing tall." <-> "We will fight it."
- 0.69, 304s apart [meloni_2022_cpac]: "We on the right know exactly who we are and what we stand for." <-> "Cherishing who we are, knowing what we stand for,"
- 0.68, 349s apart [trump_2017_inauguration]: "We will get our people off of welfare and back to work, rebuilding our country with American hands and American labor." <-> "We will make America wealthy again."
- 0.68, 525s apart [trump_2017_inauguration]: "But we will get the job done." <-> "We will bring back our jobs."
- 0.67, 130s apart [trump_2017_inauguration]: "Our country will thrive and prosper again." <-> "We will make America wealthy again."

## Per-speech correlations (p < 0.05, non-trivial)

- **Trump 2017**: end_loudness_rel_db ~ end_pitch_rel_st +0.57; intensity ~ device_count +0.51; intensity ~ applause_vote +0.50; intensity ~ has_accusation +0.49; applause_vote ~ has_punchline +0.48; applause_vote ~ device_count +0.47; peak_loudness_rel_db ~ end_pitch_rel_st +0.46; got_applause ~ has_punchline +0.43
- **Meloni 2022**: end_loudness_rel_db ~ end_pitch_rel_st +0.64; intensity ~ applause_vote +0.62; peak_loudness_rel_db ~ end_pitch_rel_st +0.62; applause_vote ~ has_punchline +0.54; duration_s ~ end_loudness_rel_db -0.47; n_words ~ end_loudness_rel_db -0.46; end_loudness_rel_db ~ pace_wps_last5s +0.45; applause_vote ~ has_personal_testimony -0.39

## Gesture vocabulary share per speaker

Gesture 0 is the flat shape (pitch moves < 1 semitone). Old or noisy recordings (King) read as flat
more often because the pitch tracker loses the voice.

```
             gesture_0  gesture_1  gesture_2  gesture_3  gesture_4  gesture_5
Trump 2017        0.32       0.16       0.15       0.21       0.11       0.04
Meloni 2022       0.44       0.24       0.15       0.02       0.06       0.08
```


# Structures found (auto-generated)

Numbers to check, not conclusions. Small samples: read p-values and n.

## Strongest sentence-level correlations (all speeches pooled, p < 0.05)

- applause_vote ~ has_punchline: rho +0.52 (p 0.000, n 325)
- end_loudness_rel_db ~ end_pitch_rel_st: rho +0.50 (p 0.000, n 306)
- intensity ~ applause_vote: rho +0.50 (p 0.000, n 325)
- peak_loudness_rel_db ~ end_pitch_rel_st: rho +0.46 (p 0.000, n 306)
- intensity ~ has_accusation: rho +0.43 (p 0.000, n 325)
- intensity ~ device_count: rho +0.39 (p 0.000, n 325)
- applause_vote ~ device_count: rho +0.35 (p 0.000, n 325)
- position ~ applause_vote: rho +0.32 (p 0.000, n 325)
- has_accusation ~ has_punchline: rho -0.28 (p 0.000, n 326)
- position ~ has_punchline: rho +0.27 (p 0.000, n 326)
- got_applause ~ has_punchline: rho +0.25 (p 0.000, n 326)
- pace_wps_last5s ~ has_accusation: rho -0.24 (p 0.000, n 326)
- end_pitch_rel_st ~ pace_wps_last5s: rho +0.24 (p 0.000, n 306)
- n_words ~ end_pitch_rel_st: rho -0.24 (p 0.000, n 306)
- duration_s ~ end_pitch_rel_st: rho -0.24 (p 0.000, n 306)
- pitch_fall_st ~ emotion_agreement: rho -0.23 (p 0.000, n 304)
- words_per_s ~ has_accusation: rho -0.23 (p 0.000, n 326)
- words_per_s ~ end_loudness_rel_db: rho +0.22 (p 0.000, n 326)
- end_pitch_rel_st ~ pause_after_s: rho -0.22 (p 0.000, n 304)
- duration_s ~ has_accusation: rho +0.22 (p 0.000, n 326)

## Lead/lag peaks (positive lag = first signal comes before the second)

- Meloni 2022: applause_vote -> applause_prob: r +0.19 at +4.8 s
- Trump 2017: applause_vote -> applause_prob: r +0.27 at +6.0 s  (edge of window: a trend, not a lead/lag)
- Wilders 2024: applause_vote -> applause_prob: r +0.11 at +6.0 s  (edge of window: a trend, not a lead/lag)
- Meloni 2022: intensity -> applause_prob: r -0.13 at -1.8 s
- Trump 2017: intensity -> applause_prob: r -0.09 at -4.9 s
- Wilders 2024: intensity -> applause_prob: r -0.09 at -4.6 s
- Meloni 2022: intensity -> loudness_db: r +0.11 at -5.1 s
- Trump 2017: intensity -> loudness_db: r +0.09 at +3.5 s
- Wilders 2024: intensity -> loudness_db: r -0.02 at -0.1 s
- Meloni 2022: loudness_db -> applause_prob: r +0.14 at +6.0 s  (edge of window: a trend, not a lead/lag)
- Trump 2017: loudness_db -> applause_prob: r -0.20 at +0.2 s
- Wilders 2024: loudness_db -> applause_prob: r -0.03 at -0.8 s
- Meloni 2022: loudness_db -> pause: r -0.82 at +0.0 s
- Trump 2017: loudness_db -> pause: r -0.80 at +0.0 s
- Wilders 2024: loudness_db -> pause: r -0.80 at +0.0 s
- Meloni 2022: pause -> applause_prob: r -0.17 at -1.4 s
- Trump 2017: pause -> applause_prob: r -0.17 at -1.3 s
- Wilders 2024: pause -> applause_prob: r -0.12 at +0.8 s
- Meloni 2022: pitch_hz -> applause_prob: r +0.32 at -0.6 s
- Trump 2017: pitch_hz -> applause_prob: r +0.38 at -0.4 s
- Wilders 2024: pitch_hz -> applause_prob: r +0.22 at +1.1 s

## Sections per speech

- Trump 2017: 8 sections; boundaries at 150s, 309s, 425s, 521s, 776s, 897s, 1013s
- Meloni 2022: 7 sections; boundaries at 91s, 143s, 217s, 306s, 374s, 531s
- Wilders 2024: 7 sections; boundaries at 150s, 318s, 449s, 558s, 669s, 813s

## Strongest meaning echoes across speeches

- 0.71: [trump_2017_inauguration] "We will face challenges." <-> [meloni_2022_cpac] "is all we need to face this challenge."
- 0.69: [trump_2017_inauguration] "We will bring back our borders." <-> [wilders_2024_cpac] "And we will continue to force to stop illegal immigration"
- 0.63: [trump_2017_inauguration] "The United States of America is your country." <-> [wilders_2024_cpac] "And the responsibility I have is to my country and to my people."
- 0.63: [trump_2017_inauguration] "But we will get the job done." <-> [meloni_2022_cpac] "No, we will not."
- 0.63: [meloni_2022_cpac] "The sovereignty of our nation is under attack." <-> [wilders_2024_cpac] "They have eliminated their national sovereignty."
- 0.62: [trump_2017_inauguration] "We will make America proud again." <-> [meloni_2022_cpac] "And indeed, we are on the side of a proud nation"
- 0.62: [trump_2017_inauguration] "The wealth of our middle class has been ripped from their homes" <-> [wilders_2024_cpac] "They ruined its middle class."
- 0.61: [trump_2017_inauguration] "We are protected, and we will always be protected." <-> [wilders_2024_cpac] "always defended our people."
- 0.59: [trump_2017_inauguration] "We will get our people off of welfare and back to work, rebuilding our country with American hands and American labor." <-> [wilders_2024_cpac] "And we will continue to force to stop illegal immigration"
- 0.59: [trump_2017_inauguration] "of our nation, an education system flush with cash but which leaves our young and beautiful students deprived of all knowledge, and the crime, and the gangs, and the drugs that have stolen too many lives and robbed our country of so much unrealized potential." <-> [meloni_2022_cpac] "The education of our children is under attack."

## Strongest echoes within a speech (far apart in time)

- 1.00, 87s apart [meloni_2022_cpac]: "Will we surrender in front of this?" <-> "Will we surrender in front of this?"
- 0.98, 91s apart [meloni_2022_cpac]: "We will fight it, standing tall." <-> "We will fight it standing tall."
- 0.81, 373s apart [trump_2017_inauguration]: "We will bring back our wealth." <-> "We will make America wealthy again."
- 0.80, 242s apart [meloni_2022_cpac]: "But you know what?" <-> "And you know what?"
- 0.74, 172s apart [meloni_2022_cpac]: "We are on the side of freedom." <-> "Our individual freedom is under attack."
- 0.73, 89s apart [meloni_2022_cpac]: "We will fight it, standing tall." <-> "We will fight it."
- 0.72, 622s apart [wilders_2024_cpac]: "My party, the Party for Freedom, more than doubled its seats in Parliament and we became by far the biggest party in the Netherlands." <-> "the party for freedom in the netherlands unlike other parties in the netherlands we had the courage to stand a throat history and yell stop we dare to yell stop we have always said the truth never stayed silent we have stood by our people and we always will"
- 0.71, 168s apart [wilders_2024_cpac]: "Europe indeed today is facing an enormous immigration and asylum crisis." <-> "And the truth is that many European nations today are overrun with more and more illegal immigrants and asylum seekers."
- 0.69, 304s apart [meloni_2022_cpac]: "We on the right know exactly who we are and what we stand for." <-> "Cherishing who we are, knowing what we stand for,"
- 0.68, 349s apart [trump_2017_inauguration]: "We will get our people off of welfare and back to work, rebuilding our country with American hands and American labor." <-> "We will make America wealthy again."

## Per-speech correlations (p < 0.05, non-trivial)

- **Trump 2017**: end_loudness_rel_db ~ end_pitch_rel_st +0.57; intensity ~ device_count +0.51; intensity ~ applause_vote +0.50; intensity ~ has_accusation +0.49; applause_vote ~ has_punchline +0.48; applause_vote ~ device_count +0.47; peak_loudness_rel_db ~ end_pitch_rel_st +0.46; got_applause ~ has_punchline +0.43
- **Meloni 2022**: end_loudness_rel_db ~ end_pitch_rel_st +0.64; intensity ~ applause_vote +0.62; peak_loudness_rel_db ~ end_pitch_rel_st +0.62; applause_vote ~ has_punchline +0.54; duration_s ~ end_loudness_rel_db -0.47; n_words ~ end_loudness_rel_db -0.46; end_loudness_rel_db ~ pace_wps_last5s +0.45; applause_vote ~ has_personal_testimony -0.39
- **Wilders 2024**: applause_vote ~ has_punchline +0.54; position ~ has_punchline +0.53; duration_s ~ device_count +0.45; intensity ~ applause_vote +0.43; n_words ~ device_count +0.43; position ~ applause_vote +0.40; intensity ~ device_count +0.40; intensity ~ has_accusation +0.39

## Gesture vocabulary share per speaker

Gesture 0 is the flat shape (pitch moves < 1 semitone). Old or noisy recordings (King) read as flat
more often because the pitch tracker loses the voice.

```
              gesture_0  gesture_1  gesture_2  gesture_3  gesture_4  gesture_5
Trump 2017         0.27       0.16       0.12       0.11       0.21       0.13
Meloni 2022        0.41       0.26       0.11       0.12       0.02       0.07
Wilders 2024       0.45       0.14       0.20       0.16       0.05       0.00
```


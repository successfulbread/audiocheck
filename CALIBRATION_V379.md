# AudioCheQ 3.7.9 BETA — radio, cassette and digital calibration

Install over 3.7.8 using all update files, or use the full release. Restart Streamlit and reanalyse recordings. No dependency changes. The new evidence appears in the existing Origins/Why? explanation. No changes to RPM, groove pre-echo, experimental disc material rules, decoding, sample selection or UI.

## Measurement and rule changes

- **Tape:** weak, varying micro-alignment lead. Same-direction delays of 0.028–0.065 ms, measurable within-section variation of 0.006–0.035 ms, at least 12 agreeing frames and 70% agreement in two separate accepted excerpts. Medians must agree within 0.025 ms, and diffuse noise must corroborate at least one section. Fixed electronic skew alone is not evidence. Shares the existing weak tape budget.
- **FM:** persistent rising stereo-difference versus sum noise across the 8–14 kHz bands, at least 6 dB increase and final ratio at least 8 dB, diffuse noise and strong frame persistence, at least two accepted sections and 80% agreement. Useful for low-rate audio without a recoverable pilot; no strong competing analogue evidence or independent confirmed pilot. Weak and tentative, since stereo processing can imitate the shape.
- **AM:** repeated inner programme edge 2.5–6.25 kHz with at least 18 dB drop, at least 2 kHz below the outer reach, measured in at least two and two-thirds of eligible excerpts. Restricted to mono/near-mono with no competing confirmed FM evidence. Earlier filtering can imitate this; tentative only.
- **Digital:** corroborated programme-like high-frequency content above the usual FM band, retained below a steep 17.25–18 kHz cutoff, across multiple excerpts alongside stable musical spectral lines. The codec cutoff itself is not evidence. Suppressed by competing analogue/receiver evidence. Weak tentative support, not proof of a digital original.
- **Specificity:** do not award disc origin points for isolated weak low-frequency vibration without independent corroboration; do not treat unverified video-band tone modulation as tape transport; do not award digital source credit solely for stereo plus isolated musical lines. These checks reuse existing measurements; no additional whole-file transform.

## Calibration accounting

| Group | N | Correct before | Wrong before | Undetermined before | Correct after | Wrong after | Undetermined after |
|---|---:|---:|---:|---:|---:|---:|---:|
| AM | 14 | 6 | 2 | 6 | 7 | 1 | 6 |
| FM | 27 | 15 | 4 | 8 | 17 | 3 | 7 |
| tape | 34 | 15 | 8 | 11 | 16 | 8 | 10 |
| digital | 31 | 14 | 6 | 11 | 16 | 5 | 10 |
| disc | 43 | 40 | 0 | 3 | 40 | 0 | 3 |
| Total | 149 | 90 | 20 | 39 | 96 | 17 | 36 |

| Group | N | Correct before | Wrong before | Undetermined before | Correct after | Wrong after | Undetermined after |
|---|---:|---:|---:|---:|---:|---:|---:|
| new | 16 | 5 | 7 | 4 | 5 | 5 | 6 |
| retest | 23 | 7 | 6 | 10 | 7 | 6 | 10 |
| prior | 110 | 78 | 7 | 25 | 84 | 6 | 20 |
| Total | 149 | 90 | 20 | 39 | 96 | 17 | 36 |

New reference subset only:

| Group | N | Correct before | Wrong before | Undetermined before | Correct after | Wrong after | Undetermined after |
|---|---:|---:|---:|---:|---:|---:|---:|
| AM | 3 | 0 | 2 | 1 | 0 | 1 | 2 |
| FM | 4 | 2 | 1 | 1 | 2 | 1 | 1 |
| tape | 3 | 1 | 1 | 1 | 1 | 1 | 1 |
| digital | 6 | 2 | 3 | 1 | 2 | 2 | 2 |
| Total | 16 | 5 | 7 | 4 | 5 | 5 | 6 |

Each row counts one analysed profile, not necessarily a distinct artist, master, or independent transfer. Correct means the displayed leading source matches at least one documented expected stage, including tentative grades. Wrong means a different leading source, undetermined means no leading source. The status columns are mutually exclusive. The earlier reference cohort uses stored measured features from prior calibration; 23 older references were measured again on 55-second excerpts, and 16 new public archive references were measured on excerpts starting around 4 s. The CSV identifies collection group, expected stages, filenames, source pages, duration, outcome, evidence and scores. Explicit FM/AM-to-tape chains allow either expected stage as a correct leading source; this is not a claim that both stages were detected. Library/Archive labels are provisional unless transfer descriptions establish lineage. The same measured inputs were replayed through 3.7.9 origin fusion (rather than re-decoding every file with the new release). There is no independent held-out validation set, and retested excerpts may overlap earlier material.

Three new candidates excluded: a non-receiver ham news stream, shortwave rather than mediumwave, and a duplicated FM transfer session/uploader. One older cassette excerpt was not usable and omitted. The unknown STQ recording was not scored against assumed origin.

## Changes in leading classification

- Remember me dedication type beat (dig_beat): Origin undetermined → Tentative Digital source.
- Green Day - 2000-09-15 - Tutu's, London, England [FM] [SBD#1a] (fm_green): Origin undetermined → Tentative FM radio.
- lib_dab (lib_dab): Tentative Digital source → Tentative FM radio.
- Radio Ukraine In Russian 8 November 2017 2000 GMT 1431k Hz (am_ukraine): Origin undetermined → Tentative AM radio.
- Flaming Lips - Hit to Death in the Future Head [Advance Cassette] (cass_hit): Origin undetermined → Tentative Cassette / Tape.
- Dusting the clouds (daw_dust): Origin undetermined → Tentative Digital source.
- Music on AM Radio: 93.1 the Wave Ripon, WI May 2024 (am22): Tentative Vinyl / Record → Origin undetermined.
- mind prob 202 (daw4): Tentative Cassette / Tape → Origin undetermined.

Five undetermined profiles became correct tentative findings, one wrong profile became a correct tentative finding, and two wrong profiles became undetermined. No previously correct leading classification changed to wrong or undetermined. The fresh-reference subset alone did not increase correct findings; it reduced wrong findings from seven to five, at the cost of two extra undetermined. Difficult unresolved cases include filtered radio, heavily processed cassette transfers and synthesized music that resembles tape. A wrong leading stage may occasionally reflect an undocumented historical stage, but is counted wrong rather than assumed correct. Do not treat the apparent in-sample improvement as a population accuracy estimate. Disc material calibration has not been repeated here and should still be considered experimental.

## Regression tests

38 automated tests passed (one unrelated pytest deprecation warning). New tests cover gates and false-positive controls. Full and update archives include the version bump, origin-fusion changes, README and sample-level calibration.


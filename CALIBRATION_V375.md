# AudioCheQ 3.7.5 BETA — origin calibration, 20 December 2026

Install the complete update over v3.7.4, or use the full package. Restart Streamlit. No extra dependencies, additional audio decoding or new signal-analysis passes. Existing reports retain their original results. This is a development calibration, not a blinded, independent validation or a probability estimate.

## Corpus

73 analyzed audio files: 62 newly sourced reference transfers (39 disc transfers, 6 cassette transfers, 8 FM receiver examples, 3 AM recordings, 6 digitally produced or digitally captured recordings) plus 11 project references including STQ (unknown provenance, excluded from accuracy calculations). The 39 discs comprise 15 labelled lacquer/acetate, 13 shellac/historical 78 candidates and 11 vinyl/pressing candidates. Some material and historical speeds are collector descriptions/inferences, not physical inspection. Multiple transfers and same performances are not independent. All grooved discs are evaluated as Vinyl / Record; no claim to distinguish materials. Tape/digital/FM/AM truth is based on documented recording lineage, not filename alone; upstream source media and processing may be unknown. One older AM recording has no explicit recorder lineage. The FM SDR examples may have been resampled or encoded. The three engineer-published receiver WAVs are real reception examples (not raw RF I/Q), and may include comparison processing.

New non-disc sources were selected by documented cassette deck/tape, actual receiver/SDR or DAW/direct digital provenance. Samples longer than 120 s were generally analyzed from 10–120 s without lossy re-encoding. FLAC excerpts were re-encoded losslessly to ensure valid duration headers. Some historical recordings were bounded to the engine maximum. Some archive items were inaccessible or lacked eligible audio; not counted. CSV includes sample filenames, item URLs, direct download URLs, excerpt details, original and revised results, RPM outputs and scores.

## Main results

Counts refer to the highest-weight origin, including tentative findings. A wrong leading origin means it differs from the labelled known stage; a real but undocumented upstream source is not excluded. Undetermined is separately counted, not treated as correct. Additional lower-ranking findings can also be erroneous. The before and after scoring used identical captured detector outputs; baseline scores were reproduced exactly for all 73 files. The calibration does not measure sensitivity to raw RF or carrier material.

| New references | N | v3.7.4 correct / wrong / undetermined | v3.7.5 correct / wrong / undetermined |
|---|---:|---:|---:|
| New disc transfers | 39 | 27 / 11 / 1 | 30 / 2 / 7 |
| Cassette | 6 | 5 / 1 / 0 | 5 / 0 / 1 |
| FM | 8 | 4 / 3 / 1 | 5 / 2 / 1 |
| AM | 3 | 2 / 1 / 0 | 2 / 0 / 1 |
| Digital | 6 | 5 / 1 / 0 | 3 / 0 / 3 |
| **Total** | **62** | **43 / 17 / 2** | **45 / 4 / 13** |

Incorrect leading origins fell 17 → 4 (13 fewer); correct leaders rose 43 → 45; unresolved rose 2 → 13. There are no wrong Likely/Clear leading origins in the new set after this change (the four remaining incorrect leading origins are Tentative), compared with two before. This tradeoff favours fewer incorrect claims, not more confident guesses. The subset receiving a result is narrower; do not use its conditional accuracy as overall accuracy.

### Disc subgroup (provenance labels, not material predictions)

| Label | N | Correct record result before | After |
|---|---:|---:|---:|
| Lacquer / acetate | 15 | 8 | 10 |
| Shellac / historic | 13 | 13 | 13 |
| Vinyl / pressed | 11 | 6 | 7 |

The original v3.7.4 groove-echo/swishing checks remain informational. They have not demonstrated material discrimination. A real record may have been heavily filtered, de-clicked, or digitally restored, and an LP/45/78 speed does not identify the compound. The earlier material study's three-way classification was not reliable.

## Changes

- Remove ambiguous codec-shaped FM edge-only credit (including an earlier codec-band-matched edge at about 16 kHz), or weak nonqualifying edge-only credit. Retain a repeated, non-codec-shaped FM-band edge as a tentative lead and retain independent reception evidence, real pilots, RDS, or qualifying composite clues. Filters/notches are still measured.
- Stable musical notes alone no longer identify a digital-only carrier. They appear explicitly as a tentative digital-production clue; other supported digital clues (wide programme highs, rhythmic precision, repeated waveforms etc.) retain credit. Clean CD and digitally generated files may now be undetermined when there is no second independent clue. This is preferable to treating every clean analogue transfer as digital.
- Ordinary bass/rumble, uncorroborated nonstandard mechanical periods and dull spectra have reduced or zero medium weight. A single weak loss or wow observation without corroboration no longer identifies tape. Low-fidelity noise/treble attenuation without transport or alignment evidence is reported as a tentative low-fidelity clue, not a cassette assignment. Digital-like stable notes plus isolated weak high-band losses with no noise/transport corroboration are interpreted as potentially programme changes. Actual repeated tape-compatible behaviour remains eligible. A tape result must satisfy the explicit Likely gate rather than being promoted by the heuristic display index alone.
- Do not award historical-speed or near-standard noise-only credit when the candidate is harmonically related to the musical tempo. When a precise musical beat grid explains the recurrence and independently qualifying groove evidence is absent, cap crackle and bass points, and do not deduct digital evidence for that crackle. Preserve independently validated clicks, stereo subsonic motion and distributed granular quiet-passage evidence; a real disc of sequenced music is possible. Weak historical timing cannot be promoted on a rumble score that has itself failed independent screening.
- The score winner remains the highest net score. Scoring adjustments are visible in Origins → Why? (including low-weight/zero-point measurements). RPM diagnostics, click chance, physical speed estimation, saved report metadata and UI layout are unchanged.

## Representative findings

- FL Studio track 01154226: the old historical 88 RPM noise fit was exactly half its 176 BPM beat. Before: Clear Vinyl / Record (5.60 points); after: Tentative Digital source (1.65 points). The mechanical repetition measurement remains visible, not an established RPM. This is a concrete false-positive correction.
- Two known lacquer examples (ac_unknown and ac_obscure) formerly led with codec-edge-only FM, now show tentative record-compatible noise recurrence. The latter archive says 78 RPM while the measured 45-equivalent pattern disagrees: the speed is explicitly unconfirmed and was not calibrated to match the label.
- Cat Power's 2006 stereo FM receiver transfer retains Clear FM (23 points), and all three engineering receiver WAV examples retain Clear FM (12 points each). The Lily Allen direct tuner/CD recorder transfer changes from tentative record to tentative FM. Green Day's 32 kHz DAT transfer has no surviving independent FM marker and is mistaken for tape; the Manchester SDR example also incorrectly leads with tentative tape. This shows why channel delays and diffuse noise are not proof.
- Five of six new cassette transfers remain correctly tentative/likely tape; the cleaner Interscope advance cassette is undetermined rather than falsely digital. The digital controls trade fewer false disc classifications for lower tentative digital recall. A DAW capture still has an incorrect secondary tentative tape lead; this metric only counts the headline.
- AM sensitivity is still limited. The 12 kHz SDR copy of WRPN cannot establish AM reception from its sample-rate ceiling; its former tentative digital result is now undetermined. A filtered historic acetate can mimic AM audio. No unsupported new AM or material-classification detector was added.

## Earlier project references

- lib_stq: Likely Vinyl / Record → Likely Vinyl / Record; Likely 33⅓ RPM (32.15 RPM measured).
- lib_45_fr: Likely Vinyl / Record → Likely Vinyl / Record; Likely 45 RPM (45.21 RPM measured).
- lib_today: Clear finding: Vinyl / Record → Clear finding: Vinyl / Record; Likely 33⅓ RPM.
- lib_cia: Tentative FM radio → Tentative FM radio; No reliable RPM clue.
- lib_ckfm: Likely Vinyl / Record → Likely Vinyl / Record; Tentative repetition at 75.72 RPM equivalent · possible musical rhythm.
- lib_dab: Tentative Digital source → Tentative Digital source; No reliable RPM clue.
- lib_love: Tentative FM radio → Tentative FM radio; No reliable RPM clue.
- lib_33: Likely Vinyl / Record → Likely Vinyl / Record; Likely 33⅓ RPM (33.33 RPM measured).
- lib_45: Likely Vinyl / Record → Likely Vinyl / Record; Likely 45 RPM (45.01 RPM measured).
- lib_cass: Tentative Cassette / Tape → Tentative Cassette / Tape; No reliable RPM clue.
- lib_cd: Tentative Digital source → Origin undetermined; No reliable RPM clue.

STQ 32.15 RPM remains a likely 33⅓-class result, not a verified original speed. CIA continues to give tentative FM but does not establish the known cassette layer; no regression from v3.7.4. DAB/FM remains ambiguous and its digital lead is not an FM verification. Calibro CD is now undetermined, with its musical-precision clue still available in Why. Matched cassette, 33⅓ and 45 copies retain their original findings.

## Source index — new non-disc controls

The particular source and file links for each of the 73 files, including the 39 discs and prior references, are in the companion CSV. This release does not redistribute the archival audio.

| Group | Reference sample | Archive / source |
|---|---|---|
| AM | UNID (RU) 1651.5v AM 1551 UTC 3 FEB 2023 | [Source](https://archive.org/details/unid-ru-1651.5v-am-1550.56-utc-3-feb-2023) |
| AM | Music on AM Radio: 93.1 the Wave Ripon, WI May 2024 | [Source](https://archive.org/details/music-on-am-radio-93-1-the-wave-ripon-wi-may-2024) |
| AM | WKOK 1070 Sunbury PA April 15 1996 | [Source](https://archive.org/details/wkok-sunbury-pa) |
| FM | Cat Power Live at La Route Du Rock on 2006-08-12 | [Source](https://archive.org/details/catpower2006-08-12.flac16) |
| FM | Green Day - 2000-09-15 - Tutu's, London, England [FM] [SBD#1a] | [Source](https://archive.org/details/greenday-2000-sep-15-fm-t12) |
| FM | Lily Allen - 2007-01-25 Sydney (FM) | [Source](https://archive.org/details/lily-allen-2007-01-25-sydney-fm) |
| FM | Hits Radio Manchester Airchecks February 2024 | [Source](https://archive.org/details/hits-radio-manchester-airchecks-february-2024) |
| FM | Pop FM 97.5 Lapua, South Ostrobothnia Airchecks March 2026 | [Source](https://archive.org/details/pop-fm-97.5-lapua-south-ostrobothnia-3-2026) |
| FM | ACI_01 | [Source](https://www.fm-stereo.com/audio-examples/) |
| FM | multipath01 | [Source](https://www.fm-stereo.com/audio-examples/) |
| FM | noise_01 | [Source](https://www.fm-stereo.com/audio-examples/) |
| Cassette | Isang Pamilya | [Source](https://archive.org/details/ISANGPAMILYA_2b793d33622237a3079d677f8a4876c8) |
| Cassette | KoЯn 11-10-95 - Cleveland, OH - XLII 100 | [Source](https://archive.org/details/kon-11-10-95-cleveland-oh-has-clipping-xlii-100) |
| Cassette | 8444! Mobile Fidelity Sound Lab C2-8444 Cassette + Answering Machine [ Dolby B, BASF Chrome] | [Source](https://archive.org/details/8444-mobile-fidelity-sound-lab-c-2-4444-cassette-dolby-b-basf-chrome) |
| Cassette | mocco | [Source](https://archive.org/details/kustota_mocco) |
| Cassette | Interscope Records MOM Sampler [Promotional Cassette] | [Source](https://archive.org/details/interscope-records-mom-sampler-7-d-b) |
| Cassette | Phish - 1992-05-05 - Bogart's - Cincinnati, OH | [Source](https://archive.org/details/phish1992-05-05.118903.cincinnati.aud.set2.flac1644) |
| Digital | British Intelligence - Buddhist Monk (Gloomer Rmx) | [Source](https://archive.org/details/acidplanet-audio-01476816) |
| Digital | 81708 | [Source](https://archive.org/details/acidplanet-audio-01154226) |
| Digital | Remember me dedication type beat | [Source](https://archive.org/details/acidplanet-audio-01472435) |
| Digital | Jah Fyah | [Source](https://archive.org/details/jah-fyah) |
| Digital | Minimal Bips | [Source](https://archive.org/details/MinimalBips) |
| Digital | Wilco 2019-06-29 Two Source MTX [AUD only] photoLeon t-flac16 | [Source](https://archive.org/details/wilco-2019-06-29-two-source-mtx-aud-only-photoleon) |

## Validation and next steps

99 selected regression tests passed, including 4 new scoring regressions. The unchanged baseline fusion reproduced all 73 recorded scores using captured inputs. Revised fusion rescored the same inputs. Four full v3.7.5 integration reruns (FL Studio 01154226, receiver noise_01, Unknown Acetate and STQ) exactly matched the revised scores and headlines. This calibration dataset includes samples that informed the changes; no out-of-sample performance guarantee. Many recordings share source material, equipment and/or uploaders. No live deployment. Next investigation: separate AM and FM receiver-noise fingerprints from mastering filters, and a held-out cassette vs low-fidelity disc/radio comparison using source-matched unprocessed transfers before any additional reweighting. More clean direct digital piano/voice recordings and CD-to-tape/LP paired transfers are especially valuable. The new results do not justify changing the physical RPM detector or adding a material classifier.

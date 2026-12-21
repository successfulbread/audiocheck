# AudioCheQ v3.7.7 BETA — tape, radio and digital specificity (20 December 2026)

Install the complete update over v3.7.6 BETA or use the full package. No deployment was performed.

## Calibration method and counts

31 additional archive-described sources were downloaded and analyzed with the v3.7.6 engine. Most long files were screened over a 90-second clip, starting 8 seconds into the track (2 seconds where needed); FLAC was losslessly re-encoded, other streams copied. Short files were analyzed in full. Two Ogg microcassette files were rerun directly from their original streams (111 and 177 seconds) after seek timestamps in clipped streams were not clean. Both versions use identical final audio-detector inputs for all comparisons; actual measured source features are used, not metadata history labels or filenames. The exact files, lineage descriptions, direct audio URLs, excerpts, scores and grades are recorded in the CSV. Archive provenance is based on uploader documentation; an earlier source stage may be undocumented. The new set has 20 development and 11 check recordings; the check results were inspected in selecting rules, so they are **not independent blind validation**. Earlier project references and development data were also inspected, not independent.

Outcome counts use the highest-ranked result (including Tentative). Correct means the highest-ranked source matches at least one documented stage. Incorrect means it differs; unknown is classified separately. A detected interference line can be real even when its TV label is not the known medium; secondary tape findings are reported separately. Records of all materials use the Vinyl / Record label. No material subtype or tape subtype was scored as a prediction.

| Reference group | Count | v3.7.6 Correct / Incorrect / Undetermined | v3.7.7 Correct / Incorrect / Undetermined |
|---|---:|---:|---:|
| Compact cassette (excluding layered FM) | 6 | 3 / 0 / 3 | 3 / 0 / 3 |
| Open reel | 4 | 1 / 2 / 1 | 2 / 1 / 1 |
| Microcassette | 3 | 0 / 2 / 1 | 0 / 1 / 2 |
| 8-track (includes FM-to-cartridge) | 3 | 1 / 2 / 0 | 1 / 2 / 0 |
| DAT (digital tape) | 2 | 0 / 0 / 2 | 0 / 0 / 2 |
| DAW digital music | 5 | 3 / 0 / 2 | 4 / 0 / 1 |
| FM (includes FM-to-cassette / DAT) | 4 | 3 / 1 / 0 | 3 / 1 / 0 |
| AM | 4 | 0 / 2 / 2 | 1 / 0 / 3 |
| All 31 new files | 31 | 11 / 9 / 11 | 14 / 5 / 12 |
| Earlier 62 development files | 62 | 53 / 2 / 7 | 53 / 1 / 8 |
| Earlier 7 non-disc checks | 7 | 3 / 1 / 3 | 3 / 0 / 4 |
| Earlier 10 known project references | 10 | 8 / 1 / 1 | 8 / 1 / 1 |
| All known recordings | 110 | 75 / 13 / 22 | 78 / 7 / 25 |

STQ has unknown true provenance and remains excluded from the accuracy totals. Its headline and RPM evidence are unchanged. The 111-row CSV contains 110 scored files plus STQ. Across all known references, the correct-leading count improves from 75 to 78, wrong-leading count falls from 13 to 7, and undetermined rises from 22 to 25. The more challenging new set has 14 correct, 5 wrong and 12 undetermined after calibration (11/9/11 before). Results should not be read as population-level accuracy. Two more new files, a microcassette and FM-to-cassette copy, retain a secondary legitimate tape finding despite TV-related interference leading their scores (8 of 17 new documented analogue tape paths have tape among displayed stages; 6 have it as the lead).

### Changed leading results
| Key | Documented reference | v3.7.6 | v3.7.7 |
|---|---|---|---|
| am_mwarchive | AM | Tentative FM radio | Tentative AM radio |
| am_waky | AM | Tentative Vinyl / Record | Origin undetermined |
| daw_ableton | Digital | Origin undetermined | Tentative Digital source |
| fm_green | FM | Tentative Cassette / Tape | Origin undetermined |
| hold_am_ru | AM | Likely Vinyl / Record | Origin undetermined |
| micro_zeal | Cassette / Tape | Tentative FM radio | Origin undetermined |
| reel_mozzer | Cassette / Tape | Tentative Digital source | Tentative Cassette / Tape |

## Changes

- Nearly invariant sub-sample stereo timing: at least two accepted sections with 0.012–0.10 ms absolute offset, each spanning at most 0.0015 ms of within-section variation and at most 0.0015 ms between medians, are compatible with fixed electronic delay. Do not reclassify an otherwise weak timing cluster as tape. Corroborated physical transport clues are preserved.
- Native sampling rate at or below 16 kHz, mono/near-mono: withhold surface-only disc weight without independent groove motion/resonance or strong disc support; unsupported short level interruptions also cannot establish tape in this circumstance. Preserve raw click and dropout observations. This may miss a real record or tape that survives only as severely bandwidth-restricted audio.
- Extremely weak unverified pilot-like line (at or below −90 dB relative level) in programme restricted below 10.5 kHz, without a qualifying FM edge or strong pilot section: cap the pilot contribution at 0.25. Verified FM, shifted supported pilot and RDS remain intact. Restricted mono programme and mono codec-shaped stationary noise cannot alone identify FM; narrow low-bitrate audio with only one qualifying edge receives no AM bandwidth credit. Raw filter and pilot measurements remain available.
- Quiet floor alone receives no digital carrier weight. Very low noise may be a clean or restored analogue transfer. Preserve corroborated floor and precision pathways.
- New tentative digital-compatible clue: stable musical lines plus repeatable varying, nonstationary upper-band programme in at least two and two-thirds of excerpts, with at least 9 dB level variation, mid-band level correlation at least .55, and measured flatness at most .60. Use a single 0.85 point upper-band clue, not a second vote for an existing high-band test. A good analogue transfer can meet this condition; no promotion to Likely solely on this clue.
- Clarify that Cassette / Tape is a broad analogue magnetic-tape finding, not identification of compact cassette. Cassette mechanism illustrations assume standard compact cassette geometry and speed, not other media. No change to RPM fitting or RPM confidence calculation. No additional audio passes or dependencies.

## What tape formats tell us

| Format | Typical tape speed | Possible audio traces and caveats |
|---|---|---|
| Compact cassette | 1⅞ ips (4.76 cm/s) | Treble loss from head misalignment, variable flutter, narrow-track hiss, channel delay and level changes. High-quality tapes, well-aligned machines and Dolby noise reduction can greatly lessen these. |
| Open reel | Often 3¾, 7½, 15 or 30 ips | Often more treble and less hiss for wider tracks/faster speed. Low-speed or worn reels can overlap cassette. Print-through (faint adjacent-layer sound) can occur. |
| 8-track cartridge | Normally 3¾ ips (9.53 cm/s) | Endless loop, pressure-pad/head contact problems, channel bleed, speed irregularity, periodic splice or programme-change interruption if the relevant portion was captured. Some recordings are indistinguishable from ordinary tape in short transfer excerpts. |
| Microcassette | 2.4 or 1.2 cm/s | Generally voice-band and worse treble/flutter; commonly mono. May be mistaken for AM, telephony, worn cassette or codec-limited audio. |
| DAT / DCC | Digital recording on tape | Digital payload is clocked during playback; mechanical speed fluctuations do not directly pitch-modulate valid PCM. Read errors can lead to clicks, concealment or dropouts. An analogue recording copied onto DAT retains upstream analogue signatures; clean microphone-to-DAT recordings may have no source-specific digital fingerprints. |

Tape speed and azimuth are well documented in the [Canadian Conservation Institute Technical Bulletin 30](https://www.canada.ca/en/conservation-institute/services/conservation-preservation-publications/technical-bulletins/digitization-audio-tapes.html), [Illinois Preservation Self-Assessment Program](https://psap.library.illinois.edu/collection-id-guide/audiotape), [Duke University Libraries microcassette overview](https://blogs.library.duke.edu/bitstreams/2017/03/17/lets-get-small-tribute-mighty-microcassette/) and [US National Archives audio format guidance](https://www.archives.gov/preservation/formats/audio-important-characteristics.html).

Type I ferric versus Type II high-bias and Type IV metal compact cassettes also differ in magnetic characteristics and recommended playback equalization (120 µs versus 70 µs for Type II/IV), but correct playback, Dolby/dbx, source mastering and later equalization obscure those differences. The [IASA noise-reduction guidance](https://www.iasa-web.org/tc04/magnetic-tapes-noise-reduction) notes that identifying noise-reduction encoding without documentation is difficult. The [IASA playback EQ table](https://www.iasa-web.org/book/export/html/3388) lists the time constants. The present controls do not establish a tape chemistry classifier.

Measured examples show the overlap directly: four reel transfers exhibit apparent reach from 11.25 to 20 kHz, three cartridge transfers from approximately 16 to 20 kHz, and the compact cassette references can reach the top of the measured 20 kHz band. Microcassette results may contain much narrower programme or high broadband noise; one slow microcassette has a codec-shaped 16.5 kHz edge despite a stationary noise shelf. The latter does not indicate high fidelity. No reliable tape subtype classifier or fixed frequency ranges are supported by this sample set.

The experimental unilateral brief treble-loss probe checked 88 stereo recordings (native sampling at least 16 kHz), requiring sustained same-channel attenuation in two upper bands with retained midrange, intact other channel, and coherent pre/post stereo programme. Zero qualified events were detected. A hard digital silence probe completed on 100 reference recordings and detected no qualifying interior gaps at the chosen gate (one additional output failed serialization and was excluded). These experiments were not incorporated. A silence gap can also come from editing a digitized tape, so cannot prove original digital provenance.

The most useful next experiments are matched same-program transfers on known cassette and reel machines with the highest available native sample rate, capture of 8-track programme boundaries, independent pitch variation on a stable nonmusical reference, and real AM receiver captures with preserved channel whistle/fading evidence. The reference set does not yet justify a magnetic tape type prediction or identification of Type I/II/IV cassette chemistry.

## Validation

All five new specificity tests passed. Selected current regression and startup tests: 126 passed and one failed. The same weak tape/digital tie test already fails on v3.7.6. A broader selected group including old v2.7-era tests returned 168 passed and 30 failed; comparison against the unmodified v3.7.6 distribution reproduced exactly the same 30 failing test IDs (no new failures in that group). These unresolved old assertions should be reviewed separately, not silently changed. Three full engine re-analyses (am_mwarchive, reel_mozzer, daw_ableton) reproduced the revised headlines and complete net score tables. Both packages were verified for archive integrity and identical analyzer/legacy-engine mirror. No raw audio is redistributed. No deployment or browser layout check.

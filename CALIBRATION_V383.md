# AudioCheQ 3.8.3 BETA — tape phase weighting and recording provenance fingerprint

Overlay every update file on v3.8.2, or use the complete package. Restart Streamlit and reanalyse files. Existing published reports remain frozen. The new section is **Stereo & recording provenance**, including copy/compare controls and a technical fingerprint code in new saved reports. Digital file history now precedes Other findings.

## Phase weighting

FM reception and magnetic tape are not mutually exclusive. Tape can enter before transmission or after reception, and the order cannot be inferred solely from phase delay. A qualified two-band cross-spectral phase fit now raises the target applied tape alignment contribution (before the existing common stereo-family budget):
- Repeated stable nonzero offset: 1.6 points.
- Repeated varying offset: 2.2 points.
- One qualifying excerpt: 0.85 / 1.0 respectively.
- Near-invariant delay (central span ≤0.0015 ms): only 0.15 points, as electronic skew is plausible.
- Aligned, uncertain, polarity-inverted, unmeasurable, or mono: zero.

Only the *increment* needed to reach the target after existing scaled alignment points is added. It uses the existing alignment test and family cap, not an independent second vote. Existing origin grade and corroboration rules remain; no new RPM or speed score. A weak phase finding cannot alone establish likely or clear tape. Exceptions elsewhere in the origin fusion are unchanged. Spaced microphones and digital stereo processing can introduce real delay; a record may carry a delayed mix or have playback/transfer imperfections. References: Canadian Conservation Institute Technical Bulletin 30, https://www.canada.ca/en/conservation-institute/services/conservation-preservation-publications/technical-bulletins/digitization-audio-tapes.html ; Sound On Sound, https://www.soundonsound.com/techniques/stereo-microphone-techniques-explained-part-2 ; Institute of Acoustics, https://www.ioa.org.uk/system/files/publications/MA%20GERZON%20STEREO%20RECORDING%20OF%20LIVE%20AMPLIFIED%20MUSIC.pdf .

Matched 64 of the v382 stored phase-reference profiles to prior stored origin inputs; replay uses those measured inputs rather than redecoding full original tracks. Six had nonzero qualifying phase shift; five alignment contributions increased, one already had stronger alignment credit. Only one displayed origin result changed: the Black/Note 1994 FM master cassette recording (fm41) changed from Likely Vinyl / Record to Likely Cassette / Tape; Likely Vinyl / Record. Cassette now matches the archive description, but the vinyl finding remains unsupported by the description, and FM reception was not recovered on this example. The other five phase-positive samples retained their displayed origins; no claim that their disclosed chains are exhaustive. The phase weight table is included in the package.

## Recording provenance fingerprint (ACF1)

A regular cryptographic hash changes unpredictably when a measurement changes. Instead ACF1 encodes a deterministic, compact, versioned array of quantized measured values with a checksum for typos. It is not a distance-preserving number: do not compare the characters or treat it as one numerical magnitude. The app decodes two codes and calculates a 0–100 *technical resemblance* score, comparable feature coverage, number of evidence families, individual measurements and similarity, plus missing features. The code includes no song titles, audio, metadata text, or inferred origin points. A CRC is not authentication; values can be fabricated. Copy a code from one report, analyse the other file, paste into the compare field. New public reports contain the code and offer the same comparator.

### Measurements and group caps
- Phase (24): signed shared-channel delay, span, polarity, local/repeated quality. Near-zero shared alignment is common and weak.
- Power (18): 50/60 Hz family, measured fundamental when available, strong harmonic mask, confidence. Same nominal power frequency alone is not strong evidence.
- Broadcast (20): qualified observed FM pilot frequency, TV scan line, validated decoded RDS PI. Standard frequencies alone are common; matching PI is station compatibility, not a common tape.
- Filtering (10): bandwidth/repeated edge and recurrent 10 kHz notch. Common codec cutoffs and estimated reach receive limited weight.
- Mechanical (14): qualified rotation/repetition and technical wow/flutter frequency and magnitude. No display-only RPM or music-based pitch/tuning guesses.
- Quiet noise (4): measured spectral flatness in a comparable hiss band. Absolute amplitude is excluded because gain can change.
- Unidentified persistent tones (10): at most four sufficiently persistent, narrow, prominent candidate lines, with obvious mains multiples/standard pilots excluded; even persistent tones can be musical. Match counts are exploratory, not distinctive anchors.

Total group caps are 100. Within each group weights are capped, then distance tolerances compare common usable values; unequal availability does not become a difference or match. Values and weights are explicit in provenance.py. Coverage equals the sum of actual shared effective weights out of the maximum 100; similarity is their weighted average and not a calibrated probability. No shared evidence means no score. Coverage below 20 or fewer than two groups is labelled limited, even if similarity is 100. The stronger experimental resemblance label requires ≥85 similarity, ≥40 coverage and ≥2 distinctive matching groups; generic stereo, common frequency and cutoff matches do not qualify as distinctive groups. Contradictory timing or mains can help distinguish transfer conditions but do not exclude a shared original at an earlier point in a copy chain. Some same-cassette songs may have different audio source mixes, transfer speeds or capture settings. This fingerprint is unsuitable for establishing exact date or equipment identity, and is not electric-network-frequency authentication.

## Calibration and validation

1. Extracted and round-tripped 64 stored actual measured profiles (with v382 phase profiles where available). Largest code 121 characters in this sample. Some fields rarely qualified; there were no decoded RDS or qualifying unidentified-tone lists in this subset.
2. Independently decoded 26 existing reference files (selected eligible examples from v382 plus unmeasurable controls) and compared two **non-overlapping 24-second sections** of each, within the first 53 actual decoded seconds. Both sections included two 12-second phase measurements; recalculated production mains-comb and bandwidth measurements. Other ACF1 fields were not freshly measured in this partial repeatability test. The first sections of different files formed 325 additional comparison pairs. Distinct filenames are not necessarily different original recording chains; their actual common-origin status is not known. These are repeatability/specificity-screening results, not an accuracy or probability validation on documented same-tape different-song pairs.

| Comparison | Pairs | Median similarity | Median shared coverage | Similarity ≥85 | Limited evidence | Strong technical resemblance |
|---|---:|---:|---:|---:|---:|---:|
| Same file, non-overlapping excerpts | 26 | 100 | 11% | 24 | 17 | 0 |
| Different files, chain relationship unknown | 325 | 33 | 6% | 66 | 277 | 0 |

The 26 same-file pairs yielded 17 limited, 8 compatible and 1 mixed. Different-file pairs yielded 277 limited, 22 substantial measured differences, 17 mixed and 9 compatible. Common filters can cause perfect similarity with only a few percent coverage. One same-file FM master-cassette example had a raw 50 similarity because the phase delay varied considerably between portions. This is why low similarity does not categorically exclude common origin and why the user sees both similarity and coverage. True same-tape/different-song chain calibration is a next step; do not turn similarity into a likelihood percentage without it.

3. 35 focused standard-library tests passed (new provenance, phase, material and speed/UI tests). Stored-feature scoring tests invoked the real pure FM helper functions via AST extraction because the unrelated MP3 metadata dependency mutagen is unavailable. Synthetic tests cover nearby/distant profiles, missing evidence, corrupted codes, score symmetry, high similarity with low coverage, stage coexistence, shared weighting, mono, and saved-report round-trip. Python compilation and archive overlay checks passed. Full analyzer/Streamlit/browser and full pytest execution unavailable due to missing dependencies. No deployment.

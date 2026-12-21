# AudioCheQ 3.8.1 BETA — disc wear patterns without RPM

Install the complete update over 3.8.0, or use the full package. Restart Streamlit and reanalyse. Previously saved public reports are frozen snapshots.

## Change

The disc material section no longer suppresses a clear acoustic resemblance solely because a usable 33⅓ or 45 RPM estimate is absent. Supported likely/clear disc evidence (score ≥4), adequate usable signal and absence of a suspected cassette/tape, AM, FM or TV stage remain required. A measured speed ≥65 RPM still blocks this material comparison. For other speeds outside the eligible range, including absent, conflicting or discarded rotations, the result explicitly describes a pattern and leaves the material unconfirmed.

- Acetate-like wear pattern, or strong acetate-like wear pattern when both treble bands and every usable section show at least 10 dB less variation than the midrange.
- Vinyl-like treble response, where the existing pressed-vinyl pattern gates are met.
- Disc material unresolved, when neither acoustic pattern is supported or a safeguard blocks it.

The strong descriptor indicates magnitude and consistency of the acoustic contrast, not the probability of acetate. It is an exploratory display threshold, not an additional origin test. The previously calibrated acoustic thresholds for a named tentative material with eligible RPM are unchanged. No changes to origin scoring, RPM detection, speed correction, dependencies or signal processing.

## Howard example

The retained 294-second source from Acetate Acquisition Assembled 2023 was decoded again at mono 16 kHz. Its profile exactly matches the stored measurements and the user's report after rounding: midrange variation 18.8495 dB; treble variation 0.1789 dB; relative variation −18.6706 dB; 4–6 kHz relative variation −18.2066 dB; sections −19.93, −18.49, −18.85 dB; quiet treble flatness 0.5403; correlation 0.2362. Passing this profile with supported disc evidence and absent RPM now yields **Strong acetate-like wear pattern — material unconfirmed**. A live full analyzer run was blocked by unavailable mutagen; the actual disc origin and missing RPM gates are taken from the user's pasted result.

## Calibration replay

All 124 stored profiles from AudioCheQ_v378_calibration_results.csv were replayed under a hypothetical supported disc origin with no RPM, solely to measure acoustic resemblance and limitations. These are not end-to-end identification or accuracy counts.

| Reference | Acetate-like (strong included) | Of which strong | Vinyl-like | Unresolved | Total |
|---|---:|---:|---:|---:|---:|
| Acetate | 21 | 3 | 3 | 20 | 44 |
| Vinyl | 3 | 0 | 14 | 28 | 45 |
| Shellac | 3 | 1 | 2 | 6 | 11 |
| AM | 2 | 0 | 0 | 1 | 3 |
| FM | 3 | 1 | 0 | 4 | 7 |
| Cassette | 0 | 0 | 0 | 5 | 5 |
| Digital production | 2 | 0 | 0 | 7 | 9 |
| Total | 34 | 5 | 19 | 71 | 124 |

Strong patterns appeared in three acetate, one shellac and one FM transfer. The latter two explain why an acoustic pattern must not become a material identification when rotation is unknown. Neither a high contrast nor a known nominal speed proves physical composition. Noise, filtering, restoration and encoding can mimic wear.

Replaying the 24 radio/tape/digital controls with their stored v3.7.7 short-excerpt stage lists and absent RPM yielded no material-pattern result, because the independent disc/mixed-stage safeguards remained in place. This uses stored, not freshly v3.8.1 measured, stages. With artificially eligible 33⅓ or 45 RPM, or known 78 RPM, all 372 (124 × 3) status comparisons matched v3.8.0. No new independent archive examples were collected.

## Validation

20 focused unittest checks and four directly invoked existing material tests passed, including the Howard profile, ambiguous cases, mixed sources, 78 RPM, unchanged eligible-speed outcomes, HTML and frozen-report round trips. The Howard audio was re-decoded and measured directly. Python compilation and full/update ZIP overlay verification passed. Full Streamlit/pytest execution unavailable (missing dependencies); no deployment or live-browser test was performed.

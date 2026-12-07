# AudioCheQ v3.3.5 BETA — measured analogue clues and efficiency

## Installation
Extract the update ZIP and replace the files in the GitHub repository at their matching paths. Commit the changes together, then reboot Streamlit. The full ZIP is a complete source package. Both engine copies match. No source audio is included. The mobile picker, publishing, dependencies and upload limits are unchanged.

## Changes
- Vinyl: two or more qualifying excerpts (at least half the measurable excerpts) with 5–15 Hz side/mid >=0 dB, side level >=-65 dBFS and side-to-80–300 Hz bass >=-35 dB earn 1.5–2 provisional rumble points (median qualifying value >=-30 dB earns 2). One qualifying excerpt earns at most 0.5. Shared rumble weight replaces overlapping points; no deduction for missing subsonics. Subsonic evidence alone is a tentative vinyl lead, not confirmed RPM. Existing evidence-family budgets and digital-bass safeguards still apply.
- Tape: repeated, coherent 0.065–0.10 ms two-band delay with independently measured broadband noise can earn alignment support. Stronger existing alignment scoring remains. Fixed studio processing is a confounder.
- AM: cap bandwidth-only points at one and require a qualifying independent reception signature for the AM headline. A credible FM signature excludes the AM headline. AM-compatible filtering remains visible. This is deliberately conservative and reduces sensitivity on genuine AM recordings with no surviving reception signatures.
- Rhythm: for an unvalidated click fit, reject harmonic timing when a very steady independent beat grid, onset association and lack of sharp/quiet clicks indicate a musical confounder. Rejected musical fits cannot promote generic rumble/crackle as vinyl without independent disc evidence. Other noise timing remains visible, not an established physical RPM.
- Digital production: show measured digital-compatible musical precision in a separate production-characteristics group even where an analogue carrier is plausible. The direct-digital origin scoring rules and carrier penalties are retained; this is not a full replacement of the source hierarchy.
- Experimental, unweighted diagnostics: one/two-turn correlation of the 5–15 Hz stereo-difference envelope (with bass comparison); forward-copy groove interval candidates, including 78 RPM (search now 0.65–7 s); simultaneous stereo narrowing and treble reduction; programme-dependent upper-band noise. These are not validated classifiers. The latter two reuse spectral data already calculated. No new FFT pipeline, dependencies or model.
- Efficiency: reuse filtered treble signals for both dropout window lengths, and the filtered stereo bands for both channel alignment window lengths. Same statistics and event thresholds. Full cross-detector FFT consolidation, reuse of separately submitted Standard results and general Standard/Deep source reconciliation remain future work. Existing standard-excerpt retention and conflict safeguards are preserved.

## Verification
40 targeted tests passed, including six new controls; one old AM test was updated to reflect the intentionally different AM policy. An additional 15 older FM/codec tests had 7 passes and 8 failures; the same eight failed on the unchanged v3.3.4 baseline. Full historical suite, chart-enabled performance, independent holdout accuracy and live Streamlit deployment not verified.

Actual recordings, local Standard mode, charts off, one BLAS thread, revised scoring run before the last unweighted diagnostic and musical-rejection refinements:

| Recording | v3.3.4 result | v3.3.5 revised result | Vinyl points before/after | Seconds before/after |
|---|---|---|---|---|
| Tin Man vinyl | Tentative vinyl | Possible vinyl | 1.54 / 4.00 | 6.70 / 6.66 |
| Monkey Paw vinyl | Undetermined | Tentative vinyl | 0 / 1.50 | 6.13 / 6.32 |
| Disconnection vinyl | Tentative vinyl | Possible vinyl | 1.55 / 4.00 | 5.94 / 5.81 |
| Disconnection cassette | Tentative tape | Tentative tape | 1.60 / 1.60 | 5.69 / 6.04 |
| Monkey Paw cassette | Possible tape | Possible tape | 1.56 / 1.56 | 6.06 / 6.16 |
| WKTU FM | Incorrect AM (prior run) | Undetermined | 0 / 0 | -- / 4.68 |
| CKFH AM | Tentative AM (prior run) | Undetermined | 0 / 0 | -- / 2.85 |
| KFDI AM | AM (prior run) | Undetermined | 0 / 0 | -- / 1.82 |

Final revised scoring and diagnostic run, Deep mode: You've Got the Music (known digital production), previously incorrect vinyl, now origin undetermined; 79.934 RPM click fit rejected. A different 47.9 RPM noise recurrence remains a diagnostic candidate; vinyl points 1.65, no vinyl headline. 13.22 s, no optional analysis errors. This corrects a false positive, not a positive digital identification.

The five matched local timing measurements do not establish a total speedup; mean runtime was about 6.10 s before and 6.20 s after, with 0.63–0.67 s measured analogue processing after versus 0.67–0.80 s before. Timing varies with machine load. All examples are development controls, not an independent validation set. Broader paired-source, clean tape, radio and digital testing is needed before removing BETA. No universal classification thresholds are claimed. The whole 17-track batch was not rerun.

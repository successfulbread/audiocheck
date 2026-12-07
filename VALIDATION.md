# v3.3.4 BETA validation

See CALIBRATION_V334.md for revised validation, policy changes, unresolved cases and next test priorities.

# v3.3.2 BETA validation

See CALIBRATION_V332.md for current test results, including known historical test failures and unresolved real-recording cases.

# v3.3.1 BETA calibration

27 targeted tests passed (five new calibration tests plus existing shellac, digital precision, balanced weighting, pilot sensitivity and harmonic RPM tests). Both engine files are byte-identical and changed Python modules compile. Nine supplied/reference recordings were reanalyzed in Standard mode, charts disabled, one BLAS thread; no nonfatal analyzer issues. CFNY is 302.4 seconds; the length limit was relaxed locally for that benchmark only. The application upload policy remains unchanged.

| Reference | Result | FM | AM | Disc | Tape | TV | Seconds |
|---|---|---:|---:|---:|---:|---:|---:|
| 2007 _TMS_Check_It_Out | Tentative FM radio | 3.75 | 0.00 | 0.00 | 1.00 | 0.00 | 5.49 |
| CKLG-1970-08-Rick-Honey | Possible AM radio | 0.00 | 5.00 | 0.00 | 0.85 | 0.00 | 5.18 |
| KFDI-1974 | Possible AM radio | 0.00 | 5.00 | 0.00 | 0.00 | 0.00 | 1.73 |
| Ommie Wise by G B Grayson | Tentative combined origin: Vinyl / Record + FM radio | 1.75 | -6.00 | 2.65 | 0.00 | 0.00 | 5.58 |
| Sugar Baby by Dock Boggs | Origin undetermined | -4.00 | -6.00 | 0.25 | 0.00 | 0.00 | 5.03 |
| WGR get down | Possible AM radio | 0.00 | 5.00 | 0.00 | 0.00 | 0.25 | 4.25 |
| cfny-marsden-80 | Tentative combined origin: Vinyl / Record + FM radio | 1.75 | 0.00 | 0.72 | 1.06 | 0.00 | 4.58 |
| chfi-grimster-apr13-79 | Tentative combined origin: Vinyl / Record + FM radio | 1.75 | 0.00 | 0.72 | 0.00 | 0.00 | 4.31 |
| ckfm-banas-aug7-79 | Tentative Cassette / Tape | 0.00 | 0.75 | 0.42 | 1.60 | 0.00 | 3.94 |

All three known AM files show AM without extra media in the headline. Three of four known FM files show tentative FM; CFNY and CHFI retain unverified disc leads. CKFM remains a missed FM detection, but its 5.75 kHz archival-filter ambiguity prevents an AM headline. Ommie Wise now identifies disc-like granular noise, but also receives an ambiguous FM-compatible cutoff lead. Sugar Baby is undetermined rather than incorrectly digital. The extremely weak WGR scan line receives only 0.25 points. Neither historical disc has a confirmed rotation speed. Distinguishing codec-only filtering from FM in mono recordings remains unresolved; no independent mono reception-specific detector was established. These development samples are not a held-out validation set. Full historical regression suite, prior digital reference audio, live Streamlit and graph-enabled timings were not rerun. No reference audio is included in either ZIP.

# v3.3.0 BETA validation

Actual user-provided recordings, local Standard mode, charts disabled, one BLAS thread. Ten new uploads (one extracted track per ZIP) plus six previously provided controls. Both engine files match; app and engine compile. 35 targeted tests passed, including six new tests. Full historical suite, live Streamlit and graph-enabled timings were not rerun. Shorter sampling can miss source fingerprints; these are heuristic evidence weights, not probabilities. The controls were used for development, not a blind held-out validation set. No source audio is bundled.

| Recording | v3.2.9 result | v3.3.0 result | Digital | Vinyl | Tape | TV | Seconds |
|---|---|---|---:|---:|---:|---:|---:|
| Digital piano MP3 | Tentative Digital source | Tentative Digital source | 1.65 | 0.00 | 0.00 | 0.00 | 3.18 |
| Digital piano FLAC | Tentative combined origin: Digital source + TV-related interference | Tentative Digital source | 1.65 | 0.00 | 0.00 | 0.00 | 3.00 |
| Digital chiptune | Tentative Vinyl / Record | Tentative Digital source | 2.40 | 0.25 | 0.32 | 0.00 | 5.38 |
| TV MASH | Origin undetermined | Origin undetermined | 0.00 | 0.00 | 0.00 | 0.00 | 2.73 |
| TV Star Trek | Tentative combined origin: Cassette / Tape + TV-related interference | Tentative combined origin: Cassette / Tape + TV-related interference | 0.00 | 0.00 | 0.77 | 9.00 | 2.86 |
| Cassette concertina | Tentative Cassette / Tape | Tentative Cassette / Tape | 0.00 | 1.20 | 0.87 | 0.00 | 3.87 |
| Shellac One Dime Blues | Tentative Vinyl / Record | Tentative Vinyl / Record | 0.00 | 0.72 | 0.00 | 0.00 | 4.80 |
| Cassette NATO | Tentative Cassette / Tape | Tentative Cassette / Tape | 0.00 | 0.00 | 1.75 | 0.00 | 4.93 |
| Vinyl Tin Man | Origin undetermined | Origin undetermined | 0.00 | 0.25 | 0.00 | 0.00 | 5.43 |
| Cassette Aural Sect | Tentative combined origin: Vinyl / Record + FM radio | Tentative Vinyl / Record | 0.00 | 0.72 | 0.00 | 0.00 | 5.14 |

Expected source present in 7/10 versus 6/10 previously, counting tentative/mixed findings. Two piano encodings are the same performance. Tin Man and MASH remain undetermined; Aural Sect still incorrectly identifies vinyl but no longer identifies FM. Star Trek retains +9 TV and tentative tape; reel-to-reel vs cassette is not distinguished by that weak tape clue. All ten completed without nonfatal issues.

Additional real recordings:

| Recording | Result | Digital | Vinyl | Tape | Seconds |
|---|---|---:|---:|---:|---:|
| 01 Oliver Geer - Air.mp3 | Possible Digital source | 6.00 | 0.72 | 0.17 | 5.49 |
| 03 Oliver Geer - Canopy.mp3 | Possible Digital source | 5.65 | 0.25 | 0.64 | 6.61 |
| 04 Oliver Geer - Descent.mp3 | Tentative Digital source | 2.40 | 0.97 | 0.35 | 5.45 |
| 05 Oliver Geer - Waves.mp3 | Tentative Digital source | 1.00 | 0.00 | 0.52 | 7.27 |
| 58 - Ninon Vallin - Batti, batti (Don Giovanni) Pathe 1928.mp3 | Possible Vinyl / Record | 0.00 | 3.60 | 0.87 | 4.66 |
| CIA.mp3 | Tentative Cassette / Tape | 0.00 | 0.24 | 1.15 | 5.54 |

All six completed without nonfatal issues. All four Oliver Geer digital tracks now identify digital; the 1928 Pathé and CIA retain record and tape findings respectively. CIA FM is still undetected. No recovery of exact vinyl speed is claimed. New waveform and pitch-motion detectors passed controlled tests; real-world source specificity is not calibrated. Changes to measurement descriptions after benchmark do not alter scoring.

# v3.2.9 BETA validation

15 selected tests passed (new digital precision checks, musical features, harmonic RPM, fast shellac). Synthetic stable tones passed, modulated tones and a single mains harmonic did not qualify. Random clicks and quiet-passage evidence are protected from the beat exclusion.

Local Standard, graphs disabled: Your Eyes 5.73 s, no optional errors; digital +1.20, vinyl 0, FM +1.50 (tentative combined Digital + FM); 23/24 clicks on the half-beat grid, 140.3 BPM with 6.7 ms jitter in one excerpt. The stable-line test did not qualify on this recording; its digital points came from rhythm. Ninon Vallin Pathé 1928 4.73 s, no optional errors; Possible Vinyl / Record +3.60, digital 0. These times exclude graph generation and upload. Live deployment, full historical suite and broad accuracy calibration not tested. Weak FM false positive remains unresolved.

# v3.2.8 BETA validation

Four local Standard runs with evidence graphs enabled, one BLAS thread, one run per recording. Timings include plotting but not uploading or browser rendering. The initial benchmark preceded the final narrow historical-band correction preserving the existing 85 RPM tape gate; later changes were UI labels and documentation. These are indicative local results, not Streamlit guarantees.

| Recording | Standard detailed / fingerprint seconds | Elapsed | Finding |
|---|---:|---:|---|
| Ninon Vallin, Pathé 1928 | 42 / 24 | 9.71 s | Possible Vinyl / Record; 81.82 RPM measured |
| CIA | 42 / 24 | 8.88 s | Tentative Cassette / Tape; 33.78 RPM primary, alternative cassette candidate |
| Jon Anderson, Too Much | 42 / 24 | 7.74 s | Tentative Vinyl / Record; RPM undetermined |
| Agents of Darkness | 42 / 24 | 6.97 s | Tentative Vinyl / Record; RPM undetermined |

Pathé Deep: 100 s detailed / 222.3 s fingerprint coverage; 13.29 s elapsed with graphs; Tentative Vinyl / Record; 81.82 RPM measured. All five runs reported no nonfatal analyzer issues. Standard selection can lose corroboration (CIA no longer prefers 67.57 RPM in this sampled run; Too Much has weaker vinyl confidence). Neither establishes true historical nominal speed. 90/100 RPM are contextual candidates, not automatically identified discs. The adaptive detector was validated on synthetic 6.5 kHz-bandlimited impulses with a clean control. Raw RDS remains a separate check and may take longer. Broad FFT sharing was not implemented; the main speed improvement comes from limiting detailed coverage and eliminating redundant click scans.

Targeted regression run: 19 passed, 1 failed. The one failure (`test_bandwidth_alone_and_encoder`) also fails in unchanged v3.2.7, because it expects an undetermined origin rather than tentative FM. The initial 85 RPM tape-scoring regression was corrected and the relevant test passes. New tests cover disjoint quiet excerpt selection, narrow-band crackle, historic rate interpretation, suppression of the cassette harmonic, and exclusion from automatic speed correction. Full historical suite not rerun. Streamlit package not installed locally, live deployment not tested. Both engine files compile and match byte-for-byte. No user audio is included.

# v3.2.7 BETA validation

- 22 selected tests passed: v3.2.4 review, v3.2.5 tentative leads, v3.2.6 visibility (expectations updated for new preference), and v3.2.7 harmonic preference. Covers single-method and missing-alternative controls, musical rhythm, disc evidence, near-78 suppression, score cap, and public report rendering.
- Fresh CIA.mp3 analysis: preferred 67.569 RPM (texture, 2/4 excerpts); corroborating 66.951 RPM (bursts, 1/4); related 33.88 RPM (texture, 3/4). Tentative Cassette / Tape, 1.15 points; no qualifying FM evidence; no nonfatal issues. Local analysis time 14.81 s. No record speed reference from the harmonic group.
- The preference is a heuristic, not proof of mechanical shaft speed; the standard-like rate could still be the underlying cycle. Full historical suite and live Streamlit deployment not retested. Previously documented historical failures remain unresolved.

# v3.2.6 BETA validation

- Fresh v3.2.5 analysis of supplied CIA.mp3: 33.88 RPM primary texture, 67.569 RPM texture harmonic (2/4 excerpts), 66.951 RPM burst harmonic (1/4); tentative cassette, no nonfatal issues. No scoring changes in v3.2.6.
- 10 selected tests passed, including visible alternatives in saved-report markup, shared candidate selection, 78 RPM suppression and PNG round-trip. Full historical suite and live deployment not verified.

# v3.2.5 BETA validation

- 37 selected tests passed, including four new tests and revised assertions reflecting the intended tentative-lead policy. Both engine files compile and are byte-identical.
- Reconstructed supplied 76.20 RPM report (76.36 RPM surface pattern, measured 38.18 RPM harmonic, seven observed click times): headline Tentative 78 RPM (76.2 measured); cassette diagram suppressed even if a stale candidate is present; no playback-speed reference from the unvalidated fit. The audio for this report was not attached, so this is a measurement-level regression test, not a fresh audio analysis.
- Nonstandard 71.81 RPM and the measured CIA-type 33.88/67.3 RPM alternative still produce a tentative cassette illustration. Codec-only FM and rhythm-only cassette controls remain unselected.
- Fresh file runs: Nancy Sinatra (known vinyl) now Tentative Cassette / Tape, 0.80 tape points and 0.25 FM points; formerly undetermined. The tape lead is incorrect for the known source and shows the intended sensitivity/specificity trade-off. CIA remains Tentative Cassette / Tape (1.15 points), no FM evidence. Both runs had no nonfatal issues.
- The entire historical test suite was not rerun for this release; v3.2.4 had 97 documented historical failures. Live Streamlit deployment was not verified.

## Previous release validation (historical)

# v3.2.4 BETA validation

## End-to-end comparison

All 11 available recordings completed without reported nonfatal analyzer issues in both versions. File names below are shortened; user-provided audio is not included. The duration limit was temporarily overridden locally for Relativity; shipped policy is unchanged. Charts disabled in this timing comparison.

| Recording | v3.2.3 finding | v3.2.4 finding | v3.2.4 timing | v3.2.3 / v3.2.4 seconds |
|---|---|---|---|---:|
| CIA | Origin undetermined | Tentative Cassette / Tape | About 33.9 RPM (surface noise) | 15.89 / 14.18 |
| Hawaiian Sunset | Possible TV / video-related signal | Tentative combined origin: Vinyl / Record + TV-related interference | No reliable RPM clue | 11.60 / 10.27 |
| Relativity | Possible Vinyl / Record | Possible Vinyl / Record | Tentative timing candidate: 45 RPM | 18.72 / 16.82 |
| Summer Girl | Likely Vinyl / Record | Possible Vinyl / Record | Tentative timing candidate: 45 RPM | 10.19 / 8.75 |
| Too Much | Possible Vinyl / Record | Possible Vinyl / Record | No reliable RPM clue | 10.10 / 8.86 |
| These Boots Are Made for Walkin' | Origin undetermined | Origin undetermined | About 85.0 RPM (surface noise) | 10.60 / 9.40 |
| Albert Ayler - Free at Last | Tentative Vinyl / Record | Tentative Vinyl / Record | About 60.8 RPM (surface noise) | 11.34 / 10.03 |
| Agents of Darkness | Tentative Vinyl / Record | Tentative Vinyl / Record | No reliable RPM clue | 8.61 / 7.57 |
| Orchestral sample 1 | Likely Vinyl / Record | Possible Vinyl / Record | Tentative timing candidate: 33⅓ RPM | 16.49 / 14.80 |
| Orchestral sample 2 | Likely Vinyl / Record | Likely Vinyl / Record | Likely 33⅓ RPM | 13.39 / 12.61 |
| Ninon Vallin - Batti, batti | Tentative Vinyl / Record | Tentative Vinyl / Record | About 81.8 RPM (surface noise) | 10.12 / 9.88 |

CIA has 1.15 tape points, including a measured 67.57 RPM texture alternative in 2/4 excerpts. No FM pilot/RDS evidence qualifies; broadcast history remains undetermined. Hawaiian Sunset has 2.02 vinyl points and 9 TV-equipment points. Neither confirms the physical record speed. Relativity and Summer Girl retain measured near-45 RPM patterns as tentative candidates; they cannot supply a speed reference. The orchestral examples are not verified non-vinyl controls.

Elapsed time for the 11 files was 137.05 s before and 123.17 s after (about 10% faster in this local comparison). Both final and baseline used one BLAS thread; other local workloads were not identical. These are indicative timings, not a controlled repeated benchmark or a guarantee for Streamlit.

## Tests

The v3.2.3 full-suite baseline was 387 passed, 97 failed and 6 skipped. The initial v3.2.4 full-suite run was 396 passed, 100 failed and 6 skipped. Three new failures were intentional policy changes: non-scoring hum displayed in its own category; no digital penalty for FM reception; and a single weak digital clue no longer identifies an origin. Those three assertions have been updated and retested with the new policy tests and existing score-budget tests: 26 passed. Final full-suite run: **399 passed, 97 failed, 6 skipped**. The 97 failing test IDs are exactly the same as in the unchanged baseline; no additional failures remain.

Full-suite failures from the baseline have not been silently removed or all diagnosed. Earlier test versions assert different score thresholds, engine versions and UI text, but some may indicate genuine defects. The remaining historical failures are listed in `LEGACY_TEST_FAILURES.txt`.

All runtime Python modules compile; the two engine files are byte-identical. No new dependencies. No live Streamlit or mobile-browser deployment verified. The results are small-corpus checks, not a measured accuracy rate or forensic validation.


## v3.3.3 BETA
# v3.3.3 BETA — tape calibration

## Changes
- Apply the same 0.6 scale to shared hiss evidence for tape and vinyl. Move one point of the tape mechanical budget to surface/quiet noise (3 and 2 respectively); retain the 12-point ordinary budget.
- Screen lower spectral envelopes under changing programme audio in separate one-second blocks. Report percentile-envelope levels, not isolated hiss RMS. A candidate receives limited shared weight (0.65 tape / 0.5 vinyl before scaling) and does not identify tape by itself.
- Keep sparse coherent two-band delayed frames; allow separate excerpts to corroborate a strong broadband delay. Broadband noise can reinforce weak alignment. Fixed delay is not unique to tape.
- Track short 4-second musical passages with independent nonharmonically related partials, measuring 3.3 seconds after trimming. Require matching modulation rates, amplitude agreement and correlated pitch tracks. A musical candidate remains tentative, is not an absolute speed reference, and needs separate analog evidence for a small tape contribution. The long tracker remains a fallback.
- Reduce stable musical-line weighting, retaining the independent digital evidence requirement. No source-specific labels or file names enter the detector.
- Display lower-envelope measurements, sparse alignment status and musical partials in the detailed report.

## Validation
32 targeted tests passed (v3.3.3, v3.3.2, v3.3.1, v3.3.0, v3.2.9, v3.2.8 and the v2.9.0 musical modulation control). All runtime modules compile; both engine files are identical. The rendered origin/analog HTML was checked using Mother of Sue; live Streamlit/mobile deployment was not tested. The full historical suite was not rerun. The runtime duration limit is unchanged; local checks temporarily allowed 600 seconds. Why (608 seconds) exceeded even that temporary limit and was not included in the final comparison. The final report-only extension retains additional measured lines that agree with the selected musical pair; no score changes. The shorter tracker passed controlled mono wobble tests, but no qualifying musical wobble appeared on the four latest tape controls. The lower-envelope screen is not source separation. Further calibration is needed for clean mono and restored tapes. These are heuristics, not empirical likelihood ratios.

## Standard-mode sample runs
| File | Result | Seconds |
|---|---|---:|
| OriginalReadersATrack01(1).mp3 | Tentative Cassette / Tape | 5.02 |
| sue-justnr.mp3 | Tentative Cassette / Tape | 6.09 |
| Cassette-Tape-Before.mp3 | Tentative Cassette / Tape | 1.84 |
| interview-hum.mp3 | Origin undetermined | 2.51 |
| local-before.mp3 | Likely Vinyl / Record | 3.23 |
| test-audio-mp3-128kbps(1).mp3 | Tentative Digital source | 3.94 |
| JOPC - Freak City Rappin Part 1.mp3 | Tentative Cassette / Tape | 6.63 |
| CrucifiedByLove.mp3 | Tentative FM radio | 8.81 |
| 78-raw.mp3 | Tentative Vinyl / Record | 4.89 |
| WGR get down.m4a | Possible AM radio | 4.95 |
| 2007 _TMS_Check_It_Out.mp3 | Tentative FM radio | 6.14 |
| day-raw.mp3 | Tentative Cassette / Tape | 6.49 |
| OriginalReadersATrack02.mp3 | Origin undetermined | 6.28 |
| Cassette-Tape-After.mp3 | Tentative Cassette / Tape | 1.66 |
| Vinyl-Before.mp3 | Likely Vinyl / Record | 3.67 |
| test-audio-flac-16bit-44khz(1).flac | Tentative Digital source | 4.30 |
| trick-fake-flac-24bit-from-128kbps-mp3.flac | Tentative Digital source | 4.03 |
| original-clip.mp3 | Origin undetermined | 1.96 |
| KFDI-1974.mp3 | Possible AM radio | 1.82 |
| CKLG-1970-08-Rick-Honey.m4a | Possible AM radio | 6.20 |

Mother of Sue: 1.09 tape, 0.30 vinyl; lower-envelope readings −62.9, −62.8, −62.7 dBFS. Nonesuch and Wedding Music: 1.56 tape, 1.20 vinyl. Pavan: stable-line digital score 1.28, origin undetermined.

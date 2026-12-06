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

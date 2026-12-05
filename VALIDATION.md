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

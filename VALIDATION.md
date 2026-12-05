# v3.2.3 BETA validation

49 selected tests passed, including granular surface noise and clean synthetic controls, a repeating 33 1/3 RPM synthetic texture, programmed and jittered timing, an actual synthetic pulse waveform, consistent local pitch, report layout and codec/FM regressions. All runtime Python modules compile and both engine files are identical. Historical full-suite assertions were not rerun.

The Jon Anderson 7-inch vinyl recording changes from tentative vinyl (0.8 points) in v3.2.2 to possible vinyl (3.2 points), with 21 short broadband impulses in quiet passages across two excerpts. FM remains 0.25 points. No reliable record RPM was measured. The initial end-to-end run took about 10 seconds, including about 2 seconds for the new granular detector. The musical pitch candidate is -8.5 cents in both panels, explicitly a local estimate. Prior known-vinyl examples were also inspected during development; no confident actual RPM was recovered for these four recordings.

The exceptionally regular rhythm threshold is heuristic. Synthetic tests do not establish broad real-world sensitivity/specificity. The orchestral comparison recordings are not verified non-vinyl controls. Live Streamlit deployment has not been tested. The user-provided audio is not included in either ZIP.

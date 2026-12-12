# AudioCheQ v3.5.9 BETA

## Changes
- Restored the Origins outcome buttons/indicators above Why; headline and scores remain visible, all explanatory material remains below Why.
- A bounded weak crackle contribution is now available for a measured cluster of at least four broadband impulses in a quiet stereo-difference passage, with at least one qualifying quiet frame, two seconds of quieter material, impulse median at least -78 dBFS, near-mono correlation >=0.95, and a measured hiss contribution. Strong tape alignment/transport and beat-dominated impulses prevent this extra contribution. Only 0.5 raw points (0.30 applied points) in the existing surface/noise family, not a separate independent family. The fallback is tentative only and requires vinyl to lead other media by at least 0.25 points. Hiss alone remains ineligible. No filename or source tag is used in classification.
- No change to RPM or FM or power-hum algorithms.

## Actual Standard mode retests (charts disabled)
- Roy Orbison, Pretty Woman: v3.5.8 Origin undetermined, vinyl 1.20 (hiss alone); v3.5.9 Tentative Vinyl / Record, vinyl 1.50 (1.20 hiss + 0.30 quiet impulse texture). Five quiet stereo-difference impulses in the excerpt starting at 166 s, median -70.7 dBFS, 4.2 s quiet material. Stereo correlation .9894. Tape 0.30, digital 0.50, FM 0.75. RPM unconfirmed. The file's embedded comment links to https://archive.org/details/roy-orbison-london-dl-20767, documented 17 cm 45 rpm record from 1964; source link not used for scoring.
- Old Memories: Tentative Digital source, 0.65 points; vinyl 0.
- Philco LP: Clear Vinyl / Record, 10.45 points.
- VF single: Clear Vinyl / Record, 9.20 points.
- No nonfatal issues on these four completed retests. Further real-audio retests were interrupted by tool timeout.

36 targeted tests passed (three new tests, updated layout and startup assertions, existing recent FM, hum-independent confidence and rotation tests). Full legacy suite, Deep mode and live Streamlit not tested. The quiet stereo-difference rule is a narrowly calibrated weak clue, not proof of vinyl; broader clean vinyl and non-vinyl controls would improve calibration.

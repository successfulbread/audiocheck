# AudioCheQ 3.7.3 BETA | Stereo rumble and transport checks

Install all files from the update over v3.7.2, or use the full package. Restart Streamlit. No new packages. Earlier saved reports keep their original results.

## Calibration on earlier uploads

The same music on different media helps check for confusion with the beat. These files were used for development. They do not provide a blind accuracy estimate. The two identical STQ uploads count once. STQ is a research lead, not a verified speed standard.

| File | Origin | Main RPM result | Stereo rumble RPM | Later period (s) |
|---|---|---|---:|---:|
| 'Superstudio - Calibro 35 CD.mp3 | Tentative Digital source | No reliable RPM clue | — | — |
| 01-Homme Tout Petit.mp3 | Likely Vinyl / Record | Likely 45 RPM (45.21 RPM measured) | 45.21 | 1.328 |
| 02.04. Today.mp3 | Clear finding: Vinyl / Record | Likely 33⅓ RPM | 33.33 | 1.8 |
| CIA.mp3.mpeg | Tentative FM radio | No reliable RPM clue | — | — |
| DAB-FM-capture-4SC(2).mp3 | Tentative Digital source | No reliable RPM clue | — | — |
| STQWCOWSnippet.mp3.mpeg | Likely Vinyl / Record | Likely 33⅓ RPM (32.15 RPM measured) | 32.15 | 1.866 |
| Superstudio - Calibro 35 Cassette Tape.mp3 | Tentative Cassette / Tape | No reliable RPM clue | — | — |
| Superstudio - Calibro 35 Vinyl 33rpm.mp3 | Likely Vinyl / Record | Likely 33⅓ RPM (33.33 RPM measured) | 33.33 | 1.8 |
| Superstudio - Calibro 35 Vinyl 45rpm.mp3 | Likely Vinyl / Record | Likely 45 RPM (45.01 RPM measured) | 45.01 | 1.333 |
| The_Love_Of_Life.mp3.mpeg | Tentative FM radio | No reliable RPM clue | — | — |
| ckfm-banas-aug7-79(1).mp3 | Likely Vinyl / Record | Tentative repetition at 75.72 RPM equivalent · possible musical rhythm | — | — |
| test-audio-flac-16bit-44khz(1).flac | Tentative Digital source | No reliable RPM clue | — | — |

The standalone scan also returned no stereo rotation on Philco mono and CFNY. The full engine was not run on these two in the final batch. The stereo test cannot rule out mono discs or transfers filtered below 20 Hz.

## Interpretation

The first half supplies a candidate between 25 and 100 RPM from 5–18 Hz signed stereo-difference waveform correlation at one, two and three turns. The second half must independently reproduce it. Envelope comparisons use both 5–18 and 32–75 Hz after mains filtering, with a separate musical bass check. Strong waveform recurrence can compensate for weak envelope prediction. Ambiguous rivals, suspected reversed polarity, mono, short clips under 24 seconds and weak signals are screened out. A standard label requires proximity within 6.5%. This is a heuristic and may miss larger shifts. A 1 kHz stereo decode keeps the extra scan small.

Existing stronger RPM readings remain preferred. A strong conflicting rumble fit can replace a tentative tempo-related click reading. The earlier reading remains in the evidence. On STQ v3.7.2 originally displayed tentative 78 RPM (76.134 measured). Both halves now give 1.866 s, or 32.15 RPM. The apparent deviation assumes a 33⅓ pressing and cannot be assigned to a particular playback stage. A conflicting tuning-only estimate no longer produces a single correction. The existing click probability gauge is withheld for a rumble headline because its statistical model does not apply.

Strong near-standard motion can raise the shared rumble contribution to 1.5 points, without stacking it on existing stronger vertical-motion evidence. Weaker qualified clues are informational. A periodic stereo effect or machinery can mimic a disc.

Tentative diagnostics compare changing low-frequency periods across six sections, monotonic echo delay across four or more matches, and co-movement of qualified hum and broadcast references across five or more excerpts. These checks award no points. They cannot prove tape, identify equipment or reconstruct recording order. No confirmed positive real-world calibration for these exploratory tests. MP3 coefficient history and scrape flutter remain deferred.

## Validation

Selected startup and v3.6.0 through v3.7.3 tests, including simulated 78-class motion, changed-period rejection, noise, mono, echo and speed conflicts. Updated older tests for release version and the existing spectrogram-first layout. No live deployment, browser test or full historical suite.

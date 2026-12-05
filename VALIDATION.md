# v3.2.2 BETA validation

56 selected tests passed; one legacy UI wording assertion failed identically in v3.2.1 (test_v260_layout_origin_spectrogram.py::test_source_card_has_percent_and_short_explanation_without_false_precision). Full historical suite and live Streamlit deployment not run. Both engine files are identical; changed Python modules compile. A JSON serialization check of the actual Nancy Sinatra codec fingerprint passed.

42 local synthetic encoder profiles built, including 22 detected FM-range edges. Reference profiles cover only the installed FFmpeg encoder implementations and two synthetic input signals, not all encoder versions, settings, source material or transcoding histories. Fixed-filter and strong-pilot tests passed. The adaptive codec candidate is a heuristic, not independently validated on a real-world corpus.

| Recording | FM points v3.2.1 | FM points v3.2.2 BETA | Vinyl | Cassette | Result |
|---|---:|---:|---:|---:|---|
| Nancy Sinatra | 1.5 | 0.25 | 0 | 0.8 | Undetermined |
| Albert Ayler | 1.0 | 0.25 | 2.1 | 1.5 | Tentative vinyl |
| Agents of Darkness | 1.5 | 0.25 | 0.8 | 0 | Tentative vinyl |

All three ran without optional detector issues; analysis times approximately 7–10 seconds. Nancy Sinatra was rerun after adding the tempo-related weak cassette guard. The guard does not affect the other two results. None has a reliably established actual record speed. Previous broader historical failures are not resolved by this update.

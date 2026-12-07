# AudioCheQ v3.4.0 BETA — sensitive tentative origins and unified light theme

Built on v3.3.9. No source labels, filenames or user-provided provenance are classifier inputs. No additional dependencies or upload changes.

## Changes

- Separate low-fidelity tentative tier. Compare measured pre-edge treble attenuation, restricted programme range, recurrent diffuse interpartial noise, small coherent channel delays and recurring high-frequency stereo-correlation loss. Require combinations rather than muddiness alone. One capped composite tape point, applied only after ordinary origin selection; cannot raise the result to Possible or Likely. No extra points for missing measurements.
- Allow a tentative FM lead for a persistent FM-compatible edge with an additional spectral clue. Weak notches additionally require tape-compatible evidence; a prior codec or other filter remains plausible. Separate digital-compatible musical precision may qualify for a tentative digital finding when no stronger carrier/broadcast evidence conflicts. No digital-origin inference from file format alone.
- Add at most one extra disjoint 12-second excerpt in Standard mode for sufficiently degraded, pilot-free material. Reuse the ordinary analysis pipeline and pre-existing adaptive hiss bands. This is not a full second pass or a general adaptive Deep rerun.
- Replace accumulated dark and light colour declarations with one coherent light palette. White cards, pale grey page, dark ink, teal/blue/amber/grey status accents and explicit controls, tables, dropdowns, selected and disabled states, mobile uploader and saved report presentation. Preserve flat Origins card and other features.

## Recording tests

Local Standard, charts disabled, one BLAS thread. Development samples, not blind validation. Six affected recordings were rerun after the final FM safeguard; remaining controls were tested before that final, narrower gate and the digital conflict guard. The rows below use the most recent available result for each file.

| File | Finding | Seconds | Extra excerpt |
|---|---|---:|---|
| Triptoriosnippet.mp3.mpeg | Tentative combined origin: Cassette / Tape + FM radio | 4.48 | No |
| Poorchristmassong.mp3(1).mpeg | Tentative combined origin: Cassette / Tape + FM radio | 6.53 | No |
| LightTheLanterns.mp3.mpeg | Tentative combined origin: Cassette / Tape + FM radio | 8.09 | Yes |
| Thefallofthekingsong.mp3.mpeg | Tentative Cassette / Tape | 6.61 | No |
| CIA.mp3 | Tentative Cassette / Tape | 8.32 | Yes |
| 2007 _TMS_Check_It_Out.mp3 | Tentative combined origin: Cassette / Tape + FM radio | 6.53 | No |
| Model1-capture-4SC.mp3 | Likely FM radio | 6.28 | No |
| DAB-FM-capture-4SC.mp3 | Tentative FM radio | 8.52 | Yes |
| Old Memories.wav | Tentative Digital source | 4.09 | No |
| Always Together.mp3 | Tentative Digital source | 8.08 | Yes |
| nma2006-07-06_bbc_bdcast_t10.flac | Likely FM radio | 6.77 | No |
| nma2006-07-06_bbc_bdcast_t10.mp3 | Tentative FM radio | 6.23 | No |
| 03_Baton_Rouge.mp3 | Tentative combined origin: Cassette / Tape + FM radio | 6.83 | No |
| 10_Steppin_Out.mp3 | Tentative combined origin: Cassette / Tape + FM radio | 6.58 | No |
| TinMan.mp3 | Possible Vinyl / Record | 8.94 | Yes |
| DisconnectionVinyl.mp3 | Possible Vinyl / Record | 5.77 | No |
| DisconnectionCassette.mp3 | Tentative Cassette / Tape | 5.82 | No |
| DigitalMusic.mp3 | Origin undetermined | 5.66 | No |
| wktu-ingram-85.mp3 | Tentative Cassette / Tape | 6.34 | Yes |
| ckfh-cowan-aug79.mp3 | Origin undetermined | 3.91 | Yes |

Mean elapsed time across 20 distinct files: 6.52s. All listed analyses completed; 0 reported nonfatal issues. All six recent FM/cassette examples now have a tape lead; four additionally have tentative FM leads. Those are provisional, not confirmed diagnoses. WKTU remains a miss for FM, and its tentative tape result is unverified because the recording chain is not established. CKFH AM and a digital production control remain undetermined. An intermediate false FM result on the digital control was eliminated by tightening the weak-notch gate and rerunning the affected controls.

## Validation and limitations

- 27 targeted detector tests plus one flat Origins/saved snapshot test passed. Both engines match and Python modules compile.
- Chromium static preview rendered representative real-result markup, tables, control states, and actual mobile uploader HTML with a dark browser preference. Tested text/background contrast ratios were approximately 7.25:1 to 16.29:1. This is not an end-to-end live Streamlit or physical phone test; chart artwork was not recoloured or audited pixel by pixel.
- No calibrated acoustic re-recording detector or new flutter algorithm in this build; phone/room filtering cannot establish the original medium. CIA is tentative tape, FM is unconfirmed. AM remains outstanding. Full historical suite, Deep, graph-enabled and production deployment have not been rerun. No audio bundled.
- Replace the corresponding files including the new low_fidelity.py, both engine files, mobile_uploader/index.html and hidden .streamlit/config.toml. Reboot Streamlit. Use the full ZIP if uncertain which files are current.

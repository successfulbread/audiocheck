# AudioCheQ 3.8.4 BETA — AM false-lead screening and extended provenance

Single narrow edges in wider recordings no longer establish an AM lead. Conditional shifted-disc hypotheses are tentative only; independent physical references have priority. Other findings houses ACF1/ACF2 comparison; electrical hum warnings are explicit. See CALIBRATION_V384.md. Install all update files over 3.8.3, restart and reanalyse.

# AudioCheQ 3.8.3 BETA — recording provenance fingerprint and phase weight

Qualified phase delays contribute modest tape-compatible weight within the existing shared alignment budget. FM and tape may coexist. The ACF1 fingerprint and comparator appear in Stereo & recording provenance; Other findings follows Digital file history. See CALIBRATION_V383.md and two calibration CSVs. Install complete update over 3.8.2, restart and reanalyse.

# AudioCheQ 3.8.2 BETA — coherent interchannel phase delay

New two-band cross-spectral phase-fit diagnostic under Stereo characteristics, with delay direction, variation, polarity and measurement qualification. Existing origin scoring is unchanged. See CALIBRATION_V382.md and sample-level CSV. Install complete update over 3.8.1 and reanalyse.

# AudioCheQ 3.8.1 BETA — disc wear patterns without RPM

Report acetate-like wear or vinyl-like treble resemblance even without eligible RPM, explicitly leaving the material unconfirmed. Independent disc evidence and other safeguards remain required. See CALIBRATION_V381.md. Install all update files over 3.8.0, restart and reanalyse.

# AudioCheQ 3.8.0 BETA — physical-first playback speed and clearer results

Physical references take precedence over musical tuning (fallback only). A conditional Vinyl / acetate tests BETA section follows Origins, Mechanical repetition precedes Electrical and Broadcast fingerprints, and Other findings combines descriptive measurements and spectral features. See CALIBRATION_V380.md. Install all update files over 3.7.9 and reanalyse.

# AudioCheQ 3.7.9 BETA — radio, cassette and digital calibration

Adds tentative varying tape alignment, FM stereo-difference noise shape, inner AM filter and corroborated digital upper programme clues. Suppresses several isolated false clues. No dependency or RPM/decoding changes; install all update files over 3.7.8, restart and reanalyse. See CALIBRATION_V379.md and the sample-level CSV for results and limitations.

# AudioCheQ 3.7.8 BETA — experimental disc material comparison

Install the full package or overlay the update on 3.7.7, retaining the directory structure. Restart Streamlit. No dependency changes. For supported record findings, expand Origins → Why? for a tentative material comparison or the reason for abstaining. Read CALIBRATION_V378.md for the limitations. Reanalyse saved recordings to obtain the new comparison.

# v3.7.7 BETA — tape, radio and digital specificity

Reweights fixed electronic channel skew, sample-rate-limited impulses, narrow mono and codec-shaped radio clues, and clean-floor-only digital clues. Adds a measured, tentative upper-band programme route for digital-compatible audio. Clarifies analogue tape versus DAT and cassette mechanism assumptions. See CALIBRATION_V377.md and CSV. No new decoding or RPM algorithms. Install the complete update over v3.7.6.

# v3.7.6 BETA — tentative origin recovery

Recovers evidence of sparse, off-onset disc-surface impulses and corroborated clean/wideband digital-compatible recordings. New marginal findings remain tentative. No new decoding, RPM tests, or broadened radio filters. See CALIBRATION_V376.md and the sample-level CSV. Install the complete update over v3.7.5.

# v3.7.5 BETA — calibrated origin specificity

Reweights ambiguous codec filters, musical precision, isolated transport-like defects and tempo-locked noise after a 73-recording calibration. No changes to RPM or groove diagnostic algorithms. See CALIBRATION_V375.md for results, limitations, and source manifest. Install all update files over v3.7.4.

# v3.7.4 BETA — groove diagnostics

Adds tentative groove pre-echo and phase-validated rotational noise, plus descriptive surface-noise distribution using existing measurements. See CALIBRATION_V374.md for calibration and limitations. No source scoring or RPM correction changes. Install the complete update including groove_evidence.py.

# v3.7.3 BETA — stereo rumble and transport checks

Install the complete update including low_rotation.py. See CALIBRATION_V373.md for measured examples and limitations.

# v3.7.2 BETA - streamlined Origins evidence

The Origins result and scores remain visible. Open Why? for the spectrogram, measured frequency interpretation and guide, followed by nested positive, contrary and zero-point evidence and the full score breakdown. New public snapshots retain this layout and all file details. Removed two introductory upload captions; upload limits and warnings are unchanged. No detection or RDS changes. See CALIBRATION_V372.md.

# v3.7.1 BETA - complete saved reports and clearer controls

New public snapshots preserve the same visible cards, readable embedded text tags, digital file history, decoded station text, detailed screening tables, timing and optional-check diagnostics as live results. Publication requires explicit consent to share these details; audio is not stored. Older snapshots cannot recover previously omitted information. Origins spectrograms appear above Why. Save/share controls have explicit contrasting text and backgrounds; invalid uploads show a prominent warning. The adaptive analysis and scoring are unchanged apart from the version identifier. See CALIBRATION_V371.md.

# v3.7.0 BETA - single adaptive analysis

The website now has one automatic analysis. The initial excerpts and whole-file screens are retained. If the initial click fit is not strong, the engine screens additional disjoint 12–25-second rotation excerpts within the existing 100-second window budget. Pilot-free degraded recordings can receive an additional detailed excerpt, retaining its complete planned length rather than fragmenting it. Initial texture candidates not reproduced in the extended screen remain in the diagnostic cross-check rather than the RPM headline. Noise-only results require independent disc support for a standard record-speed label. The experimental two-scale noise timing gauge is separate from click chance and never changes origin scores. See CALIBRATION_V370.md. Install the new adaptive_noise.py and all matching update files. The legacy mode arguments are retained for offline regression comparisons only.

# v3.6.9 BETA - click timing evidence gauge

RPM results show one circular timing evidence percentage (100 minus the existing search-adjusted random-match upper bound). It is not a probability of physical RPM. Inconclusive or unavailable tests show no numeric percentage; warnings for rhythm and differences between the tested click fit and the headline remain visible. No detector or scoring changes. Update all matching files together.

# v3.6.8 BETA - specific evidence and efficient rotation screening

Origin scoring now discounts shared hiss and ambiguous filtering, preserves corroborated disc and broadcast evidence, and supports repeated high-band loss as weak tape evidence. Click chance screening includes search-adjusted local windows, exploratory later-click predictions and music comparisons. Two exact calculation optimizations reduce redundant rotation and crackle work. No reduction in audio coverage. Install all matching update files. See CALIBRATION_V368.md for measured tests, limitations and outstanding cases.

# v3.6.7 BETA - score-first origins and click chance screen

The highest positive net score leads; source-specific confidence gates still apply, and weaker conflicting media remain alternatives. Click timing now has a conservative random-match upper bound and its complement (timing significance), not a physical-RPM probability. See CALIBRATION_V367.md. Install all matching update files, including click_chance.py and local_rotation.py.

# v3.6.6 BETA - persistent spectral clues

Adds a bounded full-recording 10 kHz dip and stationary 13–15 kHz noise screen. Weak broadcast-compatible combinations remain tentative, with existing codec, disc, RPM and strong FM safeguards. See CALIBRATION_V366.md. Install all matching files including extended_spectral.py.

# v3.6.5 BETA - corroborated weak tape evidence

Repeated very small two-band channel delays can support Tentative Cassette / Tape when recurring diffuse noise corroborates them. Author credit is beside the version line. Existing hum, RPM and chart features retained. See CALIBRATION_V365.md.

# v3.6.4 BETA - whole-recording harmonic comb and readable evidence

AudioCheQ by Successful-Bread. Electrical hum now compares harmonics through 600 Hz across the full recording in both modes, with confidence safeguards and a whole-file spectrogram. Why cards start with a concise reason; detailed origin measurements remain available. Install all matching update files, including mains_comb.py. See CALIBRATION_V364.md.

# v3.6.3 BETA - stronger shifted FM confidence

Corroborated shifted pilots can support Likely FM; deep persistent notch weighting and guarded digital-only deduction. See CALIBRATION_V363.md. Install all matching update files.

# v3.6.2 BETA - full-recording surface evidence and corroborated tape

Graded quiet-passage crackle, single-count surface scoring, stronger tape confidence, and broadcast-aware safeguards. See CALIBRATION_V362.md. Install all matching update files.

# v3.6.1 BETA - corroborated tape, dual origins and score chart

Improved small channel-delay/noise/timing corroboration, dual tentative FM leads, bounded digital-only deductions and an Origins diverging score chart. See CALIBRATION_V361.md. Install all matching update files.

# v3.6.0 BETA — balanced counter-evidence

Measured quiet-tail checks, capped cross-medium deductions, bounded digital-only conflicts, moderated AM stereo scoring and additional tentative routes. See CALIBRATION_V360.md. Install all matching update files including counter_evidence.py.

# v3.5.9 BETA — quiet disc texture and Origins layout

Tentative vinyl lead from bounded quiet stereo-difference impulse texture and measured hiss; outcome indicators restored above Why. See CALIBRATION_V359.md. Install all matching update files.

# v3.5.8 BETA — FM screening and cleaner result cards

Full-duration bounded faint-pilot scan, wider search with competing-peak checks, tentative FM classification for pronounced cutoff plus qualified notch, Origins discussion moved under Why, and electrical mains-frequency country table restored. See CALIBRATION_V358.md. Install all matching update files.

# v3.5.7 BETA — origin confidence and competing hypotheses

Individual stage confidence, near-tied alternative media, and more decisive corroborated origin findings. See CALIBRATION_V357.md. Install all matching update files, including `origin_fusion.py` and `evidence_ui.py`.

# v3.5.6 BETA — localized rotation recovery

Fallback local click-train scan with waveform comparison, missing-turn handling, musical screening, measured timestamps and RPM evidence. Install all matching update files, including new `local_rotation.py`. See CALIBRATION_V356.md.

# v3.5.5 BETA — origin confidence calibration

Likely threshold 36; Clear threshold 65. Qualified quiet-passage crackle can support Likely vinyl without validated RPM. Distinctive rotation, varying alignment, groove-compatible vertical resonance and verified FM pilot receive greater weight. Weak FM and nonspecific noise safeguards retained. See CALIBRATION_V355.md.

# v3.5.4 BETA — disc and tape origin balance

Repeated irregular quiet-passage crackle can qualify for a tentative disc lead without RPM. Generic interruptions carry limited tape weight without separate transport corroboration. Close scores and higher unselected candidates are explained. See CALIBRATION_V354.md. Upload-only, with the v3.5.3 hum changes retained.

# v3.5.3 BETA — electrical hum refinement

Upload-only release. Revised 50/60 Hz confidence and 40–310 Hz spectrogram; tentative regional preferences are not speed references. See CALIBRATION_V353.md.

# v3.5.2 BETA - upload-only rollback

Restores the v3.4.6 upload interface and removes the WatZatSong download assistant and all live external audio import experiments. The analysis engine remains v3.4.6 BETA, byte-for-byte unchanged from v3.5.1. Existing local/mobile uploads and optional public report source links remain available; links are report references, not audio imports. See ROLLBACK_V352.md for deployment and cleanup.

# v3.4.6 BETA — stricter 10 kHz notch and clearer confidence tiers

Require deeper, two-sided persistent dips and agreement of centre frequencies across excerpts. Rejected notches no longer earn fallback broadcast points. The middle visible confidence tier is Likely, with the qualifying origin threshold lowered from 48 to 44 heuristic index units; Clear remains 70 with corroboration. Internal certainty enums remain compatible. See CALIBRATION_V346.md.

# v3.4.5 BETA — faint pilots, measured timing families and polarity

Extended native-rate trace scan with limited FM credit, adaptive click-only screening, waveform cycle and stereo contrast, separate localized burst candidates, local tempo checks, and polarity-aware scoring. Install matching files including new `refinement345.py`, then reboot Streamlit. See CALIBRATION_V345.md for actual tests, remaining limitations and the preliminary WatZatSong feasibility review. No URL importer enabled.

# v3.4.4 BETA — periodic click families

Recognize dense, millisecond-accurate local click trains, group measured related noise rates and report phase changes and waveform/onset screening. A clock-like pattern remains a tentative origin clue, not a verified physical RPM or cassette roller. Related ambiguous timing is withheld from origin and playback-speed scoring; unrelated validated RPM fits remain eligible. See CALIBRATION_V344.md. Install the matching update files, including the new periodic_clicks.py, and reboot Streamlit.

# v3.4.3 BETA — dark theme and tentative pilot display

Stable near-19 kHz pilot-like observations are shown as tentative when they pass the revised residual screen. Unverified residuals still earn no FM origin points. Dark navy surfaces, light text, amber tentative cards and neutral slate NIL cards are used throughout the app and mobile uploader. Install the hidden `.streamlit/config.toml` as well. Fourteen targeted tests passed; live Streamlit and real recording retests were not performed.

# v3.4.2 BETA — interface refinements

Origins display Vinyl / Record consistently, analysis depth has no help popup, and unconfirmed / NIL findings use neutral light gray. Detection and scoring are unchanged.

# v3.4.1 BETA — brighter interface and discoverability

Presentation-only update. Brighter accessible palette, explicit light completion status, consistent native light/dark theme configuration, and a descriptive page title and visible introduction. All v3.4.0 analysis and scoring algorithms are unchanged (engine version identifier updated). Deploy `.streamlit/config.toml` as well as the Python files and mobile uploader. Search-engine indexing is not guaranteed for a JavaScript-rendered Streamlit app.

# AudioCheQ v3.4.0 BETA

More sensitive tentative origins, bounded additional sampling, and unified high-contrast light theme. See [CALIBRATION_V340.md](CALIBRATION_V340.md) for current changes, results and limitations. Replace all matching files including the new low_fidelity.py, mobile uploader and .streamlit/config.toml; reboot Streamlit. The following sections document historical builds.

# v3.3.1 BETA — AM/FM and historical-disc calibration

- Reweight a very steep persistent FM-compatible cutoff to 1.5–2 points even at a plausible MP3 boundary; an independently declared wider low-pass permits up to 3.5 points for a likely earlier filtering stage. A matching declared encoder filter receives only 0.5 points. Without a reliable pilot/RDS, FM remains tentative.
- Strong repeated mono edges at 3–5 kHz support AM (up to 5 points); wider edges receive less. Multiple distinct filtering stages and very steep wider mono edges reduce AM confidence. Mono alone does not distinguish AM and FM.
- Very faint TV scan lines remain measured observations but receive at most 0.25–0.5 points, and are excluded as strong speed references. Robust technical signatures retain their weight.
- Reduce isolated nonstandard rotation-noise scoring to 0.5–1 point without independent transport support. Suppress weak tape-only headline leads where a broadcast stage is supported; independent tape signatures remain eligible. Shared hiss and generic interruptions remain in the measurements.
- Improve historical-disc noise screening with adaptive bandwidth, more sensitive quiet-passage impulse measurements, and endpoint-aware standard excerpt selection. Do not infer a digital original from wide bandwidth alone. A weak historical rotation/noise candidate plus independently measured rumble may support a tentative disc lead, never a confirmed speed.
- No new dependencies or uploader changes. Replace the matching files at the repository root and reboot Streamlit. See VALIDATION.md for the supplied-recording tests and remaining ambiguities.

# v3.3.0 BETA — balanced medium ranking and digital precision

- Rank eligible and tentative medium candidates together by net evidence; stronger certainty gates remain separate. No storage-format-only points. Preserve independent broadcast/equipment findings and require distinct evidence for additional media.
- Strengthen repeated precise spectral lines and add a shorter-note fallback. Compare observed broadband attacks for near-identical waveforms (at least four matching attacks, bounded lag search); share the existing 2-point rhythm family. Detect common pitch changes across overlapping, non-simple-harmonic ridges; give limited transport credit only with repeated shared motion and corroborating physical evidence. Neither musical precision nor shared modulation proves recording medium.
- Discount nonspecific rumble, dropouts and mechanical repetition when musical precision offers a plausible explanation and physical corroboration is absent. Measure residual dropout level and allow a very stable two-second quiet hiss floor as a weak candidate, not a high-confidence tape signature.
- Reduce shallow or codec-compatible 10 kHz dips without independent pilot/RDS evidence. Raise the weak TV-line gate; retain strong scan-line evidence. No changes to speed-reference validation or ordinary 12-point evidence budgets.
- Replace matching update files at the repository root and reboot Streamlit. No new runtime files or dependencies. See VALIDATION.md for results and limitations.

# v3.2.9 BETA — digital precision and rhythmic crackle screening

- Measure sustained spectral-line stability with sub-bin interpolation, rejecting obvious mains harmonics. Multiple independent-looking lines across excerpts support digital-compatible production, not proof of an exclusively digital path.
- Give bounded credit to precise musical beat grids; a single strong excerpt earns tentative credit. Screen suspected clicks against musical onset-derived grids at a locally measured or cross-excerpt tempo, and suppress only weak crackle evidence dominated by musical timing without quiet-passage corroboration.
- Keep the 12-point digital budget, allocating 3 spectral, 3 quiet-noise, 3 pitch stability, 1 stereo and 2 rhythmic precision points.
- Upload new `digital_precision.py` alongside the other updated runtime files; no new dependencies.

# v3.2.8 BETA — fast sampling and historical discs

- Default Standard mode uses a cheap 2 kHz stereo loudness preview, selects disjoint continuous excerpts (up to 25, 30 or 42 seconds according to file duration), prioritizes non-silent quiet passages in alternate zones and representative musical sections in the others. Native-rate fingerprint screening covers up to eight seconds per selected excerpt; no redundant full-file click scan. Deep uses the existing 25-second distributed windows plus the whole-file native-rate fingerprint and click scan. Absolute event times remain tied to their source excerpts, never stitched together.
- Adaptive granular crackle bands use actual spectral reach and native sample rate, allowing historical narrow-band transfers to be tested. Recognize 76–84 RPM as historical disc-compatible timing (78 or near 80 nominal); 90 and 100 RPM are additional granular timing candidates and earn limited historical-disc points only with separately supported crackle or subsonic resonance. This does not prove material or playback speed. Suppress a cassette diagram based on a harmonic of the primary 78/80-compatible finding. Internal origin keys stay unchanged for compatibility; display labels include shellac.
- Analysis mode and sampled durations are shown in results and newly saved public reports. No new runtime files or dependencies. Standard prioritizes throughput and can miss localized clues; select Deep and re-upload when needed. No guaranteed server latency.
- Replace matching files in the repository root. Reboot Streamlit. See VALIDATION.md for local benchmarks and test results.

# v3.2.7 BETA - harmonic RPM preference

- Compare measured nonstandard candidates harmonically related to near-33 or near-45 RPM noise patterns. Prefer the nonstandard rate tentatively if noise texture and burst fits agree within 2%, at least one repeats in two excerpts, and the standard rate lacks equivalent cross-method or clear physical disc support. No automatic doubling or halving; rates must actually be measured. Near-78 RPM and rhythm-screen protections remain.
- Preferred rate, related standard-like rate and supporting methods appear together in live and newly saved results, with the cassette diagram using the preferred measured rate. A shared disturbance is counted once; existing weak harmonic scoring remains capped at 0.65, and the alternative does not independently earn vinyl timing points or become a playback-speed reference.
- No new runtime files or dependencies. Upload matching update files and reboot Streamlit.

# v3.2.6 BETA - visible mechanical timing alternatives

The mechanical card shows the primary measured RPM and any separate cassette illustration candidate. A visible table lists measured cassette alternatives, methods, excerpt support and harmonic relationships, before the diagram. The same candidate selects the graphic and displayed rate. Near-78 RPM precedence remains unchanged. No detection or scoring changes.

# v3.2.5 BETA - tentative findings and standard record speeds

- Retain measured weak leads as Tentative when the stricter origin gate is not met. Each recording-path category can present its best such lead independently. Existing evidence scores, family budgets, contradiction deductions and stronger classification gates are unchanged, except for suppressing near-78 harmonic-only cassette alternatives. Codec-compatible cutoff alone, file format alone and music-related rotation alone do not establish a stage.
- Primary near-78 RPM findings use a standard-speed label (for example, Tentative 78 RPM (76.2 measured)) and suppress cassette diagrams. Other standard speeds with agreeing click and noise measurements also suppress the diagram. A measured half-rate alternative to 78 RPM stays in the raw trials, not as cassette support. Nonstandard and appropriate CIA-type harmonic alternatives remain eligible for illustrations.
- The strict speed-reference quality gate is unchanged. A tentative record RPM does not automatically correct playback speed. New public reports use the same rendering; older snapshots need reanalysis.
- Update by replacing matching files in the repository root. No new runtime files or dependencies. Reboot Streamlit after uploading.

# v3.2.4 BETA - recording-path and scoring review

- The recording-path assessment separates recording medium, broadcast history, electrical/equipment interference, and subsequent processing. Compatible findings can coexist without a single winner suppressing them; their chronological order is unknown. A TV scan line is evidence of equipment, not proof of a TV recording. Storage codec alone cannot establish a digital original.
- Ordinary evidence budgets remain 12 positive points per hypothesis; overlapping positives are capped by family and genuine deductions are preserved. A strong FM pilot/RDS retains its specificity exception. Weak bandwidth-only FM, generic interruptions, and shared hiss cannot independently establish a second origin. Abrupt restricted bandwidth contributes at most 0.5 applied tape points, and only with other tape-compatible measurements. Unqualified pilots and 10 kHz dips above the measured programme band remain unscored.
- Actual measured harmonic alternatives remain visible, including tape-mechanism illustrations; the analyzer does not manufacture doubled RPM. A weak harmonic alternative receives at most 0.65 points, without an additional vote for the same noise pattern. Timing candidates must pass a separate click-quality gate before influencing record-origin or speed correction. Dense/ambiguous or music-dominated fits remain visible as tentative.
- Hiss measurements adapt to a restricted audio band while respecting native Nyquist; the measured band is shown. Adaptive-band levels do not qualify as fixed-band digital-cleanliness measurements. Quiet, repeatable broadband noise is required, so an excerpt with no quiet passage can remain unmeasurable. Strong granular crackle corroboration is no longer hidden by an earlier weak detector result.
- Shared exact rolling-median primitive reduces duplicate filtering work; bandwidth and tempo measurements are reused and the redundant speed re-evaluation is removed. The canonical scoring policy is `origin_fusion.py`, with path and timing gates in `evidence_policy.py`. `analyzer.py` and `audiocheq_engine_v270.py` must remain identical for deployment compatibility.
- For an update from v3.2.3, extract the update ZIP into the existing repository root, preserving directories and replacing matching files. New runtime modules `evidence_policy.py` and `signal_primitives.py` are required. Keep `codec_reference.json` and all earlier runtime modules. The complete ZIP is recommended when the repository version is uncertain. The `tests` and `tools` folders are optional for Streamlit deployment. No new dependencies. Reboot Streamlit and reanalyze older saved snapshots.
- See `CODE_REVIEW.md` and `VALIDATION.md` for limitations, comparison measurements and tests. This remains a BETA, not a validated forensic classifier.

# v3.2.3 BETA - granular vinyl crackle and musical timing

- New `granular_crackle.py` measures very short broadband impulses in three disjoint frequency bands from 1 kHz, compares against local noise, screens musical onsets, and considers left, right and stereo difference. Quiet passages use low-band programme level; corroborated quiet impulses can contribute to the existing surface-noise evidence budget. These are not calibrated probabilities. Lower bandwidth material still relies on the earlier surface-noise tests.
- Granular event-envelope repetition is checked near 33 1/3, 45 and 78 RPM, with first/second-turn agreement, competing-lag checks, rhythm screening and cross-excerpt support. Noise alone does not prove record speed.
- The frequency guide now immediately follows the frequency response plots; additional signal measurements are nested within the origin evidence disclosure, with no extra points. Both apply to new published reports.
- Playback speed and musical pitch share the same tuning candidate, including the explicitly marked strongest local estimate when tuning differs across excerpts. Technical speed references remain distinct from musical tuning.
- Refined onset timing uses approximately 1 ms resolution. Exceptionally regular timing across excerpts (at least 40 matched attacks, at most 3.5 ms RMS jitter per qualifying fit, 0.15% tempo spread and sufficient grid coverage) strongly suggests programmed, quantized or mechanically timed rhythm; it does not identify the actual drum instrument or audio medium.
- Upload the new runtime file `granular_crackle.py` along with the changed files. Existing codec reference files are still required. Tools and tests remain optional for deployment.

# v3.2.2 BETA — codec versus FM cutoff differentiation

- BETA displayed in the page title, header, engine version and new shared report metadata. Future releases should retain BETA until explicitly removed.
- MP3 upper scalefactor band alignment (MPEG-1 long-block boundary, 16.002 kHz at 44.1 kHz and 16 kHz at 48 kHz); matching repeated edges cap unverified FM bandwidth at 0.25 points even when the declared low-pass is higher. This is compatibility, not proof of the cause.
- Short-window cutoff span, coarse transition width, spectral holes and intermittent broad upper-band recovery. Repeated moving edges plus gaps in lossy audio cap standalone bandwidth at 0.5 points. No extra digital-origin points. Additional 8–14 kHz stereo-difference measurement is descriptive only.
- Includes 42 offline synthetic codec profiles (MP3, AAC, Opus, Vorbis; 2 signals, local FFmpeg encoders) and the reproducible `tools/build_codec_reference.py` generator. Runtime comparison uses same codec/native rate, measured edge and approximate bitrate, with coarse shape similarity for ranking. Matches are descriptive only; lack of a match is not FM evidence. No runtime re-encoding or new dependencies.
- Very weak cassette leaders with tempo-related repetition remain undetermined unless an independent meaningful tape clue exists; scores and graphics remain visible.
- New runtime files `codec_fingerprints.py` and `codec_reference.json` must be uploaded alongside the changed engine, app and supporting modules. Older saved reports remain unchanged.
- Reference basis: LAME 3.99.5 `quantize_pvt.c` sfBandIndex (https://sources.debian.org/src/lame/3.99.5%2Brepack1-3%2Bdeb7u1/libmp3lame/quantize_pvt.c), Hydrogenaudio LAME Y switch (https://wiki.hydrogenaudio.org/index.php?title=LAME_Y_Switch).

# v3.2.1 — conservative FM and improved disc evidence

- Unverified FM bandwidth alone now earns at most 0.25 points for an encoder match, 1 for ambiguous lossy encoding, 1.5 for an edge below a declared filter, or 2 without an identified lossy filter. A bandwidth-only FM leader is displayed as undetermined, not identified as FM; the measured scores remain visible. Strong pilot and RDS evidence remain decisive. Declared AM encoder matches also receive at most 0.25 bandwidth points.
- More sensitive local impulse detection when the existing detector returns fewer than five clicks; slightly relaxed crackle thresholds and more credit for corroborated quiet texture. Lower standard-speed texture thresholds still require cross-excerpt support and rhythm screening.
- Reliable musical BPM subdivisions reduce noise-only cassette rotation scoring by 75% unless independent pitch, drift or periodic treble-loss support exists. The tentative cassette illustration remains available.
- New 5–15 Hz subsonic resonance measurement shares the existing rumble budget (maximum 0.8 raw points); stable vibration is not unique to vinyl.

# v3.2.0 — musical characteristics and lightweight signal measurements

- New Musical characteristics group: estimated BPM, local tempo stability and measured beat-grid timing scatter; tentative interpretation of steady timing, not a drum-machine identification.
- BPM is compared with measured RPM candidates at common beat ratios. No timing relationship alone changes origin points.
- Musical key estimated from tonal pitch classes, with alternative key and cross-excerpt support. Tuning uses the existing semitone-grid estimate and displays the equivalent A reference in Hz.
- Additional signal checks show near-full-scale sample percentage, exact decoded silence in 20 ms frames, and bass side/mid ratio (40–150 Hz) when stereo is available.
- All additions are descriptive, appear in new shared reports, use existing sampled audio, and add no package dependencies. Sparse attacks or unclear tonal content can remain unmeasurable. Update from v3.1.9 by replacing the four runtime files, including the new musical_features.py module.

# v3.1.9 — sensitive FM pilot detection

Matching strong and weaker 19 kHz detections now corroborate one another. Persistent near-standard lines no longer face an extra -90 dB relative-level cutoff for high certainty. Isolated low-level residuals can earn limited points, including a sufficiently persistent single excerpt; ultra-faint traces remain visible but unscored. The pilot plot selects a matching excerpt and targets the measured frequency, and the main card shows residual level and stable-frame counts when available. Existing saved reports are snapshots; reanalyze and republish.

# v3.1.1 — tentative cassette mechanism graphic

This update adds a small **fun, clearly tentative cassette graphic** to the Mechanical repetition section when a non-standard RPM result is treated as possible cassette transport noise.

## What changed
- For **non-standard RPM** results that qualify as **possible cassette mechanism** evidence, the report now shows a small cassette illustration.
- **Roller-like** rates (for example roughly 60–110 RPM) highlight the **pinch-roller / capstan area** and show an approximate equivalent diameter.
- **Spool-like** rates (for example roughly 18–45 RPM) highlight the **reel / spool area** and show an approximate effective spool diameter.
- The wording is explicitly **tentative** and states that the graphic is a **fun visual aid only**.
- For spool-like rates, the report now states that **tape position cannot be determined reliably from a single RPM reading**.

## Notes
- This is a **presentation-layer feature** only. It does **not** change the underlying scoring or origin logic.
- Saved/public report compatibility is preserved because the illustration uses the existing safe HTML/CSS reporting path.

# v3.1.2
Main RPM card now shows the tentative cassette diagram, scaled candidate tape-pack diameter, roller/capstan highlight, and available drift, pitch and treble-loss evidence. No scoring change.

# v3.1.3
Concise actual-figure diameter calculation beneath the cassette diagram; verified public report serialization. No scoring changes.

# v3.1.4
Cassette diagrams now use embedded PNG images in live and shared reports, avoiding reliance on SVG rendering. Publish a new report after updating. No scoring changes.

# v3.1.5 — balanced origin evidence
- Conventional AM requires mono or near-mono channels; distinct stereo with AM-like bandwidth earns a -3 point channel conflict. An isolated low-frequency ID-like tone is insufficient to establish AM stereo.
- Weak persistent near-19 kHz lines now have a more sensitive detection tier. Qualified weak pilot evidence earns 1.5–2.5 FM points; strong pilot and validated RDS remain higher weight. No pilot is required for the existing steep FM-compatible bandwidth points.
- Qualifying nonstandard cassette-compatible noise receives 1.5 points (texture) or 2.5 (matched bursts). Competing measurements earn 0.5–1 when otherwise qualified; simple ratios reduce credit. Mechanical tape evidence is capped at 5 points. Known rhythm and clear disc crackle still restrict scoring.
- Cassette diagrams are independent of scoring and depict a plausible nonstandard noise candidate even with a competing RPM fit or weak evidence, using an embedded PNG in main and saved results. Existing saved reports do not change automatically.
- All weights are heuristic; actual accuracy needs a labeled reference corpus.

# v3.1.6 — evidence-family budgets
- Rank from seven explicitly classified evidence families, not the sum of unconstrained individual tests. Six positive evidence families plus consistency adjustments. Each origin has 12 ordinary positive points allocated according to relevance. These are ceilings, not expected scores, and unused capacity is never reassigned. Strong verified FM technical signals can use a larger broadcast fingerprint budget (20 in that family); a strong TV scan tone is limited to 9 points because equipment interference is also possible.
- Individual raw detector weights are retained for explanation; selected raw ranges are rescaled to maintain certainty distinctions and related positives are capped per source/family. Existing limited corroboration bonuses remain within the corresponding family cap. Negative evidence is not normalized away. Evidence totals and confidence use the applied family weights. No points for missing tests or storage codec alone.
- Digital has a 12-point budget: frequency response 4, measured quiet noise 4, pitch stability 2, channel behaviour 2. A single qualifying clue earns quarter credit; full weights require independent corroboration including programme-like high frequencies or measured low quiet-band noise. Digital findings are retained in the presence of other source evidence; explicit deductions account for strong conflicting disc, tape or broadcast signatures. Digital origin is not established by digital storage.
- Main origin card lists all six signed totals; Why includes each family’s applied points / budget, raw versus applied weights and negative deductions. Public snapshots use the same rendering path. Cassette graphics, RPM detection and weak-pilot detection remain unchanged. Previously saved reports are not recalculated.
- These are heuristic weights, not calibrated probabilities. Equal ceilings address detector-count imbalance but do not guarantee equal accuracy or equal positive evidence on every recording.

# v3.1.7 - fractional clues and concise results
- Retain weak measured evidence at fractional weights across record, tape, broadcast and digital families. Examples: weak nonstandard RPM 0.3-0.5 points; weak FM-compatible edge 0.25-0.75; weak stable pilot 0.75; digital near-misses 0.35-0.65. Family scaling and caps still apply. Strong results are unchanged by the weak tier; quality failures, absent measurements, random rhythm and unvalidated RDS are not rewarded. An isolated very small clue may leave origin undetermined.
- Preserve near-miss notch measurements and weak 8-12 dB treble-loss events separately from confirmed events. Weak evidence is not promoted to a playback-speed reference. The ordinary 12-point family budgets and strong FM exception are unchanged.
- Origin test sections show measurements first, then a short interpretation, finding and applied score. Remove long generic test introductions and the frequency guide. Individual cards use concise interpretations and actual associated scores. Live and newly shared reports use the same rendering path.
- Existing tests that intentionally expected zero for qualifying weak evidence have revised expectations. Scoring remains heuristic; increased sensitivity can increase false positives. Previously saved snapshots are not recalculated.

# v3.1.8 — consolidated frequency results and compatible origins
- Restored the frequency interpretation guide. All measured bandwidth, excerpt, filter-step, temporal, upper-band and speed-adjusted readings are in one results table.
- Compatible secondary recording/broadcast stages can appear tentatively at 1.5 net points (previously 2.5), with meaningful supporting evidence. Digital-compatible and broadcast stages can coexist; digital storage alone does not qualify, and digital requires measured clues from at least two families.
- Detected encoder/software is displayed in the main digital file history card; public reports retain the existing metadata privacy policy.
- Evidence weights, family budgets, cassette images and report storage are unchanged.

### v3.3.3 BETA
Tape hiss family balancing, short musical wobble screening, continuous-programme noise-envelope measurements, sparse delay corroboration and reduced digital pitch weighting. See CALIBRATION_V333.md.

### v3.3.4 BETA
Separate bandwidth-only FM leads from headline broadcast findings; require corroboration for disc crackle and nonstandard tape timing; use short clocked rhythm and pitch evidence; retain standard excerpts in deep mode; report subsonic stereo difference as an experimental measurement. See CALIBRATION_V334.md.

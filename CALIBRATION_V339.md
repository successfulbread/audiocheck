# AudioCheQ v3.3.9 BETA - degraded FM/cassette calibration

Built on v3.3.8. No changes to mobile upload or flat Origins layout. Both engine files synchronized.

## Changes

- Reuse existing stereo FFT for three diffuse side-noise bands at 8-10, 10-12 and 12-14 kHz. Require rising side excess, flatness, correlated lower-band programme and repeated frames. A repeated candidate adds at most 0.5 FM points; does not establish independent reception. Do not measure this candidate above known programme bandwidth.
- Measure small coherent channel delays across excerpts; changing delay can add 0.75 raw tape points (family balancing may reduce it). A fixed small delay does not itself earn points.
- Add inter-partial lower-envelope noise measurement from existing STFT, with repeated stable floor and varying programme level; only limited corroboration alongside alignment.
- Preserve shared pitch pairs from the shorter existing STFT, without a new audio pass. This improves availability of candidate data, not a new validated technical flutter detector.
- Suppress noise-only tempo-related RPM headlines, retaining raw measurements and preserving independent click fits.
- Expose new upper-band and inter-partial measurements in the explanations.
- Existing secondary filtering and notch safeguards retained; no new calibrated notch or AM threshold.

## Standard recording checks

| Recording | v3.3.8 | v3.3.9 | Seconds |
|---|---|---|---:|
| Triptoriosnippet.mp3.mpeg | Possible Cassette / Tape | Possible Cassette / Tape | 4.62 |
| Poorchristmassong.mp3(1).mpeg | Origin undetermined | Origin undetermined | 6.44 |
| LightTheLanterns.mp3.mpeg | Origin undetermined | Tentative Cassette / Tape | 6.75 |
| Thefallofthekingsong.mp3.mpeg | Origin undetermined | Origin undetermined | 6.58 |
| CIA.mp3 | Origin undetermined | Origin undetermined | 6.74 |
| 2007 _TMS_Check_It_Out.mp3 | Origin undetermined | Origin undetermined | 6.35 |
| Model1-capture-4SC.mp3 | Previous control | Likely FM radio | 5.76 |
| DAB-FM-capture-4SC.mp3 | Previous control | Tentative FM radio | 6.13 |
| Old Memories.wav | Previous control | Origin undetermined | 3.79 |

Six supplied FM/cassette samples: FM headline 0/6 both versions; tape 1/6 to 2/6. Light the Lanterns is tentative, not proof of cassette. Poor Christmas Song noise RPM 69.93 suppressed because of measured 69.9 BPM grid. None of the six new upper-band candidates met the threshold. The two tuner controls retained FM; Old Memories remained undetermined. No reported nonfatal issues in completed tests.

21 targeted automated tests passed. Local Standard mode with graphs disabled and one BLAS thread. Some recordings were analyzed before the final small-delay span adjustment or programme-band guard; the affected Light and Check It Out were retested after the delay adjustment. The guard was unit/compile checked, not audio-retested. No full historical suite, Deep, graph-enabled or live Streamlit test. Thresholds are development-set provisional, not independent validation. No audio bundled.

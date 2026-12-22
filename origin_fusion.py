"""Rank possible origins using independent, observable clues.

These scores are explanatory heuristics, not calibrated probabilities of the
original master. A cassette recording of FM can contain *both* signatures.
A consistent direct pilot can support FM without a detected edge. Weak spectral features require corroboration.
"""
from __future__ import annotations
import math
import re
from math import isfinite
from periodic_clicks import timing_for_origin, blocks_physical_timing
from refinement345 import polarity_suspected
from evidence_policy import MEDIUM, BROADCAST, TV, stage_groups, harmonic_ratio, measured_harmonic_candidates

LABELS = ('Vinyl / Record', 'Cassette / Tape', 'FM radio', 'AM radio',
          'TV / Video signal', 'Digital source')
LIKELY_INDEX = 36
CLEAR_INDEX = 65
TIE_MARGIN = .25
LIKELY_POINTS = 1.8
CONFIRMED = ('Strong', 'High')
USABLE = CONFIRMED + ('Possible', 'Tentative')


def _number(value, default=None):
    try:
        n = float(value)
        return n if isfinite(n) else default
    except (ValueError, TypeError, OverflowError):
        return default


# A fitted period is not a medium identification. Use a deliberately narrow
# nominal-speed gate for scoring and speed references, not for measuring RPM.
RECORD_SPEED_TOLERANCE = .03
RECORD_SPEEDS = (100/3, 45., 78.)


def record_speed_nominal(rpm):
    rpm=_number(rpm)
    if rpm is None or rpm<=0:return None
    # Prefer conventional 78 where it fits; older discs may run near 80.
    if 76<=rpm<=84:return 78. if abs(rpm/78.-1)<=RECORD_SPEED_TOLERANCE else 80.
    nearest=min(RECORD_SPEEDS[:3],key=lambda n:abs(rpm/n-1))
    return nearest if abs(rpm/nearest-1)<=RECORD_SPEED_TOLERANCE+1e-9 else None


def record_speed_reference(rotation):
    """Only a measured click fit near a standard can imply record speed."""
    r=rotation or {}; m=r.get('metrics') or {}
    if blocks_physical_timing(r):return False
    nominal=_number(r.get('nominal_rpm'),_number(m.get('nominal_rpm')))
    measured=_number(m.get('measured_rpm'))
    standard=record_speed_nominal(measured)
    if nominal is None or standard is None or abs(standard-nominal)>.2:return False
    if (r.get('rotation_validation') or {}).get('status')=='tentative':return False
    return any(not f.get('rhythm_like') and abs(_number(f.get('rpm'),-999)-nominal)<.2 and _number(f.get('measured_rpm'),0)>0
               for f in r.get('click_matches',[]))


def cassette_noise_candidates(rotation):
    """Preserve each physically plausible nonstandard noise fit, even if another fit disagrees."""
    if blocks_physical_timing(rotation):return []
    candidates=[]
    for kind,key in (('bursts','event_rotation'),('texture','surface_rotation')):
        fit=rotation.get(key) or {}; rpm=_number(fit.get('measured_rpm'))
        n=_number(fit.get('matched_sections'),0); total=_number(fit.get('tested_sections'),0)
        if not rpm or rpm<=0 or record_speed_nominal(rpm) is not None or fit.get('rhythm_like'):continue
        if not (18<=rpm<=45 or 60<=rpm<=110 or 300<=rpm<=450):continue
        if fit.get('certainty') not in USABLE or n<1 or total<n:continue
        repeated=n>=2 and n>=math.ceil(total/2)
        far=min(abs(rpm/x-1) for x in RECORD_SPEEDS)>.075
        candidates.append({'rpm':rpm,'kind':kind,'matched':n,'tested':total,'repeated':repeated,
                           'qualified':bool(repeated and far and not fit.get('ambiguous'))})
    for candidate in measured_harmonic_candidates(rotation):
        # A half/double-rate alternative to near-78 record timing is not a
        # separate cassette signature. Keep raw trials available for inspection.
        if record_speed_nominal(candidate.get('related_to_rpm')) in (78.,80.):continue
        if not any(abs(v['rpm']/candidate['rpm']-1)<=.018 and v['kind']==candidate['kind'] for v in candidates):
            candidates.append(candidate)
    return sorted(candidates,key=lambda v:(v['qualified'],v['repeated'],v['matched'],v['kind']=='bursts'),reverse=True)


def harmonic_rotation_preference(rotation, candidates=None, *, disc_supported=False):
    """Prefer a measured nonstandard harmonic only with cross-method support.

    Excerpt counts are not added across methods: both may measure the same
    disturbance. Preserve raw rates; never synthesize a doubled/halved RPM.
    """
    r=rotation or {}
    candidates=list(cassette_noise_candidates(r) if candidates is None else candidates)
    if disc_supported or record_speed_reference(r):return None
    anchors=[]
    for kind,key in (('texture','surface_rotation'),('bursts','event_rotation')):
        f=r.get(key) or {}; rpm=_number(f.get('measured_rpm'))
        if not rpm or f.get('ambiguous') or f.get('rhythm_like') or f.get('certainty') not in USABLE:continue
        n=_number(f.get('matched_sections'),0); total=_number(f.get('tested_sections'),0)
        if n>=1 and total>=n:anchors.append({'rpm':rpm,'kind':kind,'matched':int(n),'tested':int(total)})
    # Preserve the existing near-78 and corroborated standard-click precedence.
    click_rates=[_number(f.get('measured_rpm')) for f in r.get('click_matches',[]) if not f.get('rhythm_like')]
    if any(record_speed_nominal(v) in (78.,80.) for v in click_rates+[a['rpm'] for a in anchors]):return None
    if any(v and record_speed_nominal(v) and any(abs(a['rpm']/v-1)<=.02 for a in anchors) for v in click_rates):return None
    all_rates=anchors+candidates
    bpm=_number(((r.get('musical_tempo') or {}).get('metrics') or {}).get('bpm'))
    def rhythm(rate):
        return bool(bpm and (r.get('musical_tempo') or {}).get('certainty')=='Possible' and any(abs(rate/(bpm*q)-1)<=.025 for q in (.25,1/3,.5,2/3,.75,1.,4/3,1.5,2.)))
    choices=[]
    for c in candidates:
        rpm=_number(c.get('rpm'))
        if not rpm or record_speed_nominal(rpm) is not None or rhythm(rpm):continue
        related=[a for a in anchors if record_speed_nominal(a['rpm']) in (100/3,45.) and harmonic_ratio(rpm,a['rpm']) and a['matched']>=2]
        if not related:continue
        cluster=[v for v in all_rates if _number(v.get('rpm'),0)>0 and abs(v['rpm']/rpm-1)<=.02 and _number(v.get('matched'),0)>=1 and _number(v.get('tested'),0)>=_number(v.get('matched'),0)]
        methods={}
        for v in cluster:
            k=v.get('kind')
            if k not in ('texture','bursts'):continue
            if k not in methods or v['matched']>methods[k]['matched']:methods[k]=v
        if len(methods)<2 or max(v['matched'] for v in methods.values())<2:continue
        # A standard-rate group with both methods is not weaker merely for
        # having a standard speed. Leave the preference unresolved in that case.
        anchor=max(related,key=lambda a:a['matched'])
        if len({a['kind'] for a in anchors if abs(a['rpm']/anchor['rpm']-1)<=.02})>=2:continue
        preferred=max(methods.values(),key=lambda v:(v['matched'],v['kind']=='bursts'))
        choices.append({'rpm':preferred['rpm'],'candidate':preferred,'anchor':anchor,'support':list(methods.values()),'ratio':harmonic_ratio(preferred['rpm'],anchor['rpm']), 'certainty':'Tentative'})
    if not choices:return None
    choices.sort(key=lambda v:max(x['matched'] for x in v['support']),reverse=True)
    if any(abs(v['rpm']/choices[0]['rpm']-1)>.02 for v in choices[1:]):return None
    return choices[0]


def mechanical_rotation_evidence(rotation, surface=None, analog=None, wow=None):
    """Reuse measured event times, treble losses and tracked pitch; no new audio pass.

    Noise repetition alone cannot identify a record or a cassette component.
    """
    r=timing_for_origin(rotation or {}); surface=surface or {}; analog=analog or {}; wow=wow or {}
    event=r.get('event_rotation') or {}; texture=r.get('surface_rotation') or {}
    m=r.get('metrics') or {}; agreement=r.get('rotation_agreement') or {}
    nominal=record_speed_nominal(m.get('measured_rpm'))
    click_ok=bool(record_speed_reference(r) and not r.get('display_only_guess') and
                  r.get('certainty') in ('High','Strong','Possible') and not agreement.get('conflicting_pairs') and
                  any(not any(f.get(k) for k in ('rhythm_like','ambiguous','tentative_fit')) for f in r.get('click_matches',[]) if abs(_number(f.get('rpm'),-999)-_number(r.get('nominal_rpm'),-998))<.2))
    ep=_number(event.get('measured_rpm')); tp=_number(texture.get('measured_rpm'))
    event_ok=bool(ep and event.get('certainty') in ('High','Strong','Possible') and not event.get('ambiguous') and not event.get('rhythm_like'))
    texture_ok=bool(tp and texture.get('certainty') in ('High','Strong','Possible') and not texture.get('ambiguous') and not texture.get('rhythm_like'))
    crackle=bool(surface.get('certainty') in ('High','Strong','Possible') and 'crackle' in str(surface.get('result','')).lower() and not str(surface.get('result','')).lower().startswith('no '))
    event_standard=record_speed_nominal(ep) if event_ok else None
    texture_standard=record_speed_nominal(tp) if texture_ok else None
    # Noise-only fits get smaller weight and require a separate disc-like
    # characteristic. Matching timing methods are not independent sources.
    event_disc=bool(event_standard and crackle and not (agreement.get('conflicting_pairs') or agreement.get('harmonic_pairs')))
    texture_disc=bool(texture_standard and crackle and not (agreement.get('conflicting_pairs') or agreement.get('harmonic_pairs')))
    if click_ok:
        event_disc=bool(event_standard==nominal and abs(ep/m['measured_rpm']-1)<=.02) if event_ok else False
        texture_disc=bool(texture_standard==nominal and abs(tp/m['measured_rpm']-1)<=.02) if texture_ok else False
    rpm=(_number(m.get('measured_rpm')) if click_ok else ep if event_ok else tp if texture_ok else None)
    tape_candidates=cassette_noise_candidates(r)
    tape_fit=next((v for v in tape_candidates if v['qualified']),None)
    harmonic_preference=harmonic_rotation_preference(r,tape_candidates,disc_supported=click_ok or crackle)
    if harmonic_preference:
        rpm=harmonic_preference['rpm']
        tape_fit=next((v for v in tape_candidates if v['qualified'] and abs(v['rpm']/rpm-1)<=.02),None)
        event_disc=texture_disc=False
    # A competing standard-speed fit must not erase the nonstandard candidate.
    if tape_fit and not click_ok and not harmonic_preference: rpm=tape_fit['rpm']
    nonstandard=bool(rpm and record_speed_nominal(rpm) is None)
    # A moderately off-speed record remains plausible; don't award tape
    # points just because an old disc was transferred a few percent fast.
    far_from_standard=bool(rpm and min(abs(rpm/n-1) for n in RECORD_SPEEDS)>.075)
    # Detect a regular sequence of existing treble-only losses independently
    # of noise-event fitting. Require at least four consecutive-ish losses;
    # a single coincident dropout is not a periodic transport signature.
    losses=sorted(set(round((_number(v.get('start'),0)+_number(v.get('end'),0))/2,3)
                      for v in (analog.get('treble') or {}).get('events',[])
                      if _number(v.get('loss_db'),0)>=3))
    loss_matches=0
    if rpm and rpm>0 and len(losses)>=4:
        period=60/rpm; tol=min(.06,period*.06)
        # Long gaps between excerpts cannot establish phase continuity.
        for i,t in enumerate(losses):
            n=1; last=t
            for q in losses[i+1:]:
                gap=q-last
                if gap>2*period+tol:break
                turns=round(gap/period)
                if 1<=turns<=2 and abs(gap-turns*period)<=tol:n+=1;last=q
            loss_matches=max(loss_matches,n)
    loss_periodic=loss_matches>=4
    wm=wow.get('metrics') or {}; rate=_number(wm.get('rate_hz')); cents=_number(wm.get('rms_cents')); prom=_number(wm.get('prominence_db'),0)
    pitch_match=bool(rpm and rate and cents and .1<=cents<=12 and prom>=6 and wow.get('certainty') in ('High','Strong','Possible') and wm.get('reference_type')!='musical_harmonics' and wow.get('reference_type')!='musical_harmonics' and abs(rate*60/rpm-1)<=.045)
    # A modest monotonic change in at least three independently fitted excerpt
    # speeds is a possible reel clue; don't use it for a fixed record reference.
    drift=None
    for fit in (event if event_ok else {},texture if texture_ok else {}):
        if harmonic_preference and abs(_number(fit.get('measured_rpm'),0)/rpm-1)>.02:continue
        rows=sorted((v for v in fit.get('excerpts',[]) if _number(v.get('rpm')) and _number(v.get('start_seconds')) is not None),key=lambda v:v['start_seconds'])
        if len(rows)<3 or rows[-1]['start_seconds']-rows[0]['start_seconds']<30:continue
        values=[float(v['rpm']) for v in rows]
        diffs=[b-a for a,b in zip(values,values[1:])]
        change=(values[-1]/values[0]-1)*100
        if all(18<=v<=45 for v in values) and abs(change)>=2 and (all(d>0 for d in diffs) or all(d<0 for d in diffs)):
            drift={'start_rpm':values[0],'end_rpm':values[-1],'change_percent':round(change,2),'excerpts':len(rows)};break
    if drift and not click_ok:event_disc=texture_disc=False
    # Nonstandard timing is not intrinsically tape-specific. Multiple matching
    # excerpts qualify; conflicts reduce credit and clear crackle blocks it.
    def repeated(fit):
        n=_number(fit.get('matched_sections'),0); tested=_number(fit.get('tested_sections'),0)
        return n>=2 and tested>=n and n>=math.ceil(tested/2)
    qualified_noise=bool((event_ok and repeated(event)) or (texture_ok and repeated(texture)))
    qualified_noise=bool(tape_fit) if harmonic_preference else bool(qualified_noise or tape_fit)
    competing=bool(agreement.get('conflicting_pairs') or agreement.get('harmonic_pairs') or event.get('ambiguous') or texture.get('ambiguous')
                   or (ep and tp and abs(ep/tp-1)>.02))
    # Simple ratios are compatible with a shared periodic source or rhythm.
    related=bool(harmonic_preference or (ep and tp and harmonic_ratio(ep,tp)))
    tape_noise=bool(tape_fit and not click_ok and not crackle)
    weak_tape=bool(tape_noise and competing)
    tempo=r.get('musical_tempo') or {}; bpm=_number((tempo.get('metrics') or {}).get('bpm'))
    tempo_related=bool(rpm and bpm and tempo.get('certainty')=='Possible' and any(abs(rpm/(bpm*q)-1)<=.025 for q in (.25,1/3,.5,2/3,.75,1.,4/3,1.5,2.)))
    # Width is an envelope feature, not the physical duration of a click.
    widths=[_number(v.get('median_burst_width_ms')) for v in event.get('excerpts',[])]
    widths=sorted(v for v in widths if v is not None and v>=0)
    return {'click_record':click_ok,'event_record':event_disc,'texture_record':texture_disc,
            'measured_rpm':rpm,'standard_rpm':record_speed_nominal(rpm),'nonstandard':nonstandard,'far_from_standard':far_from_standard,
            'periodic_treble_losses':loss_matches if loss_periodic else 0,'pitch_match':pitch_match,
            'drift':drift,'median_envelope_burst_width_ms':widths[len(widths)//2] if widths else None,
            'qualified_noise_repetition':qualified_noise,'tape_noise_candidate':tape_noise,
            'tempo_related':tempo_related,
            'harmonic_preference':harmonic_preference, 'harmonic_evaluated':True,
            'cassette_visual_candidates':tape_candidates, 'tape_noise_conflict':weak_tape, 'related_rpm_ratio':related,
            'roller_candidate':bool(tape_noise and 60<=rpm<=110 and not drift),
            'roller_diameter_mm':round(60*47.625/(math.pi*rpm),2) if tape_noise and 60<=rpm<=110 and not drift else None,
            'event_noise_qualified':bool(tape_fit and tape_fit['kind']=='bursts'),
            'cassette_candidate':bool(tape_noise or (drift and not click_ok) or (loss_periodic and not click_ok and qualified_noise) or (pitch_match and nonstandard and not click_ok and qualified_noise))}


def _fm_cutoff(bandwidth, metadata):
    """Adaptive FM-compatible edge, excluding broad surviving high-band audio."""
    m=bandwidth.get('metrics') or {}
    cutoff=_number(m.get('speed_adjusted_fm_edge_khz'),_number(m.get('fm_edge_khz'),_number(m.get('estimated_cutoff_khz'))))
    drop=_number(m.get('fm_edge_drop_db'),_number(m.get('median_15khz_drop_db')))
    sharp=_number(m.get('sharp_sections'),0); count=_number(m.get('tested_sections'),0)
    nyquist=_number(m.get('nyquist_khz'),_number(metadata.get('input_rate'),0)/2000)
    high=_number(m.get('broad_high_sections'),0)
    is_sharp=bool(count>=1 and sharp>=max(1,math.ceil(count*.5)) and drop is not None and drop>=18)
    return bool(cutoff is not None and 13<=cutoff<=17.5 and nyquist>=cutoff+1.5 and is_sharp and high<max(1,math.ceil(count*.5))),cutoff,drop


def _fm_codec_weight(cutoff, response, metadata):
    """Do not confuse the last encoding with an earlier bandwidth limit."""
    base=5.0 if 14.5<=cutoff<=17 else 2.0 if cutoff<14.5 else 1.5
    codec=str(metadata.get('codec') or response.get('stored_codec') or '').lower()
    if codec not in ('mp3','aac','opus','vorbis','wmav1','wmav2'):
        return base,'FM-compatible edge; no identified lossy-encoder cutoff','not_applicable'
    declared=_number(response.get('encoder_lowpass_khz'),_number((metadata.get('encoder_filter') or {}).get('encoder_lowpass_khz')))
    observed=_number(response.get('fm_edge_khz'),cutoff)
    fingerprint=response.get('codec_fingerprint') or {}
    if declared is not None and abs(declared-observed)<=1.25:
        return min(base,.5),f'FM-compatible bandwidth closely matches the declared {declared:.2f} kHz encoder low-pass','encoder_match'
    if codec=='mp3' and fingerprint.get('sfb21_aligned'):
        if declared is not None and declared>=observed+1.75 and not fingerprint.get('adaptive_codec_candidate'):
            return min(base,3.5), f'Edge lies {declared-observed:.2f} kHz below the declared low-pass; earlier filtering is plausible, although the MP3 scalefactor boundary also matches', 'earlier_filter_band_match'
        return min(base,1.5), 'Edge matches an MP3 upper scalefactor boundary; an earlier FM filter or encoding could explain it', 'codec_band_match'
    if fingerprint.get('adaptive_codec_candidate'):
        return min(base,.5), 'Moving cutoff and repeated spectral gaps are compatible with adaptive lossy encoding', 'codec_adaptive'
    if declared is not None and declared>=observed+1.75:
        return base,f'FM-compatible edge lies {declared-observed:.2f} kHz below the declared encoder low-pass ({declared:.2f} kHz); an earlier filter is plausible, not necessarily FM','earlier_filter'
    if declared is not None and abs(declared-observed)<=1.25:
        return min(base,.25),f'FM-compatible bandwidth, but the measured edge is close to the declared {declared:.2f} kHz encoder low-pass','encoder_match'
    return min(base,1.0),'FM-compatible bandwidth, but potentially attributable to lossy encoding; no decisive encoder-filter distinction','ambiguous'


def digital_origin_evidence(response, metadata, stereo, phase, wow, hiss, analog):
    """Reuse measured evidence; cleanliness is not proof of a digital master.

    A spectral family shares one budget (wide content and filtering overlap). Missing measurements and the storage codec never earn points.
    """
    checks=[]
    def check(test, points, reason, qualified, measured):
        checks.append(dict(test=test, available_points=points, qualified=bool(qualified),
                           reason=reason, measurement=measured))
    features=response.get('excerpt_measurements') or []
    high=[v for v in features if v.get('broad_high_content') and not v.get('upper_noise_like')
          and _number(v.get('upper_mid_correlation'),0)>=.35
          and _number(v.get('upper_variation_db'),0)>=4.]
    check('digital_highs',2.,'Substantial, varying 18–20 kHz energy tracks the programme in multiple excerpts; this supports a wideband digital-compatible path, but vinyl can also carry it.',
          len(high)>=2 and len(high)>=math.ceil(len(features)/2),
          f'{len(high)} of {len(features)} measured excerpts contain qualifying programme-like upper-band energy.')
    # A very low *measured* upper-band level in quiet passages is evidence of
    # cleanliness, not an estimate of the full-band noise floor. Exclude exact
    # or near-digital silence (which could be inserted during editing).
    quiet_sections=0; quiet_total=0; quiet_low=0
    for section in (analog.get('hiss') or {}).get('sections',[]):
        if not section.get('usable') or section.get('adaptive_band'):continue
        vals=[_number(v.get('noise_dbfs')) for v in section.get('quiet_readings',[])]
        vals=[v for v in vals if v is not None and v>-120]
        low=sum(v<=-75 for v in vals)
        quiet_total+=len(vals); quiet_low+=low
        if len(vals)>=3 and low>=math.ceil(.8*len(vals)):quiet_sections+=1
    check('digital_floor',2.,'Repeated quiet passages have very low measured 4.8–7.4 kHz energy; a clean or noise-reduced analog transfer can also do this.',
          quiet_sections>=2 and quiet_total>=6 and quiet_low>=.8*quiet_total and hiss.get('certainty') not in USABLE,
          f'{quiet_low} of {quiet_total} non-silent quiet one-second readings at or below −75 dBFS; {quiet_sections} qualifying excerpts.')
    wm=wow.get('metrics') or {}
    stable=[v for v in (analog.get('wow') or {}).get('sections',[]) if v.get('result')=='No clear wobble'
            and _number(v.get('rms_cents'),999)<=.35 and _number(v.get('nominal_hz'),0)>0]
    rms=_number(wm.get('rms_cents'))
    check('digital_stability',1.,'Tracked reference pitch is exceptionally stable in multiple excerpts; the reference may have been added during a later transfer.',
          wow.get('result')=='No clear wobble' and rms is not None and rms<=.35 and len(stable)>=2 and wm.get('reference_type')!='musical_harmonics',
          f'{len(stable)} stable reference excerpts; reported RMS pitch variation {rms if rms is not None else "unavailable"} cents.')
    pm=phase.get('metrics') or {}; sm=stereo.get('metrics') or {}
    corr=_number(sm.get('median_correlation')); aligned=_number(pm.get('aligned_corr')); balance=_number(pm.get('level_difference_db'))
    bands=[_number(v) for v in (pm.get('band_corr') or {}).values()]
    alignment=analog.get('alignment') or {}
    check('digital_stereo',1.,'Low interchannel correlation across measured bands with balanced channel levels is compatible with a clean stereo mix; it does not measure physical crosstalk or prove digital origin.',
          metadata.get('channels')==2 and stereo.get('result')=='Stereo' and phase.get('result')=='Distinct stereo channels' and _number(pm.get('sampled_sections'),0)>=2 and corr is not None and abs(corr)<=.15 and aligned is not None and abs(aligned)<=.2 and balance is not None and abs(balance)<=6 and len(bands)>=3 and all(v is not None and abs(v)<=.25 for v in bands) and not alignment.get('fixed_sections') and not alignment.get('variable_sections'),
          f'Median L/R correlation {corr if corr is not None else "unavailable"}; strongest short-lag correlation {aligned if aligned is not None else "unavailable"}.')
    # A persistent sharp upper edge in a lossless file can reflect deliberate
    # filtering, but not a codec setting or the imposed sampling ceiling.
    edges=[v for v in features if _number(v.get('extended_edge_khz'),0)>=18 and _number(v.get('extended_edge_khz'),0)<=19.5 and _number(v.get('extended_edge_drop_db'),0)>=30]
    centers=[v['extended_edge_khz'] for v in edges]
    codec=str(metadata.get('codec','')).lower()
    lossless=codec.startswith('pcm_') or codec in ('flac','alac','wavpack','ape')
    check('digital_filter',1.,'A repeatable steep upper-band filter in a lossless file is compatible with digital filtering or earlier processing; the original recording medium remains uncertain.',
          lossless and not response.get('sample_rate_limited') and not response.get('encoder_lowpass_khz') and _number(response.get('nyquist_khz'),0)>=21 and len(edges)>=2 and len(edges)>=math.ceil(len(features)/2) and max(centers,default=0)-min(centers,default=0)<=.25,
          f'{len(edges)} qualifying sharp 18–19.5 kHz edges in {len(features)} excerpts; stored codec {codec or "unknown"}.')
    precision=analog.get('digital_precision') or {}
    line_count=precision.get('qualifying_line_excerpts',0)
    check('digital_lines',.8,'Multiple sustained musical spectral lines show exceptionally small pitch variation; stable synthesizers and digital production are compatible, but clean analogue transfers may preserve them.',line_count>=2,
          f"{line_count}/{precision.get('tested_excerpts',0)} excerpts have multiple distinct precise lines; {precision.get('short_line_excerpts',0)} additional shorter-note excerpt(s); threshold 0.45 cents RMS and 1.6 cents peak-to-peak. Shared pitch motion in {precision.get('shared_pitch_excerpts',0)} excerpt(s), not inherently analogue. " + '; '.join(f"{v['hz']} Hz: {v['rms_cents']} cents RMS" for row in precision.get('lines',[]) for v in row.get('examples',[])[:2]))
    tm=precision.get('tempo_metrics') or {}
    check('digital_rhythm',1.5,'Exceptionally consistent musical timing supports sequenced or clocked production; a later analogue transfer remains possible.',precision.get('precise_rhythm'),
          f"Tempo spread {tm.get('tempo_spread_percent','unavailable')}%; grid jitter {tm.get('grid_jitter_ms','unavailable')} ms; {tm.get('matched_attacks',0)} matched attacks.")
    check('digital_repeats',1.0,'Near-identical repeated broadband attacks support sampled or repeated production; an analogue transfer may retain them.',precision.get('waveform_excerpts',0)>=2, f"{precision.get('waveform_excerpts',0)}/{precision.get('tested_excerpts',0)} excerpts contain a repeated waveform template; {sum(v.get('matched_attacks',0) for v in precision.get('repeated_waveforms',[]) if v.get('qualified'))} matching attacks across qualifying excerpts.")
    return checks


# Fixed evidence budgets, independent of the number of detector outputs.
# A point is a heuristic support weight, not a likelihood ratio. Direct
# decoded/technical signatures retain a larger ceiling for their specificity.
FAMILIES = {
    'Mechanical rotation': ('rotation','mechanical_rotation'),
    'Tape transport / pitch stability': ('wow','dropouts','treble','tape_corroboration','digital_stability','digital_lines'),
    'Surface / quiet noise': ('crackle','hiss','rumble','digital_floor'),
    'Frequency response': ('bandwidth','digital_highs','digital_filter','stationary_upper'),
    'Tentative composite': ('low_fidelity_composite',),
    'Broadcast fingerprints': ('pilot','rds','notch','pilot_notch','tv','am_whistle','am_stereo'),
    'Stereo / channel behaviour': ('alignment','phase','digital_stereo','fm_reception'),
    'Rhythm / timing precision': ('digital_rhythm','digital_repeats'),
    'Consistency adjustments': ('conflict','digital_conflict'),
}
TEST_FAMILY={test:family for family,tests in FAMILIES.items() for test in tests}
# Twelve ordinary positive points per hypothesis. Unused capacity is NOT
# redistributed: a single weak clue cannot inherit the weight of missing tests.
FAMILY_BUDGETS={
    'Vinyl / Record': {'Mechanical rotation':7,'Surface / quiet noise':4,'Tape transport / pitch stability':1},
    'Cassette / Tape': {'Tentative composite':1.0,'Mechanical rotation':3,'Tape transport / pitch stability':3,'Surface / quiet noise':2,'Frequency response':1,'Stereo / channel behaviour':3},
    'FM radio': {'Frequency response':4,'Broadcast fingerprints':7,'Stereo / channel behaviour':1},
    'AM radio': {'Frequency response':8,'Broadcast fingerprints':4},
    'TV / Video signal': {'Broadcast fingerprints':12},
    'Digital source': {'Frequency response':3,'Surface / quiet noise':3,'Tape transport / pitch stability':3,'Stereo / channel behaviour':1,'Rhythm / timing precision':2},
}

# Rescale detector ranges where a single raw test could saturate its family
# at medium certainty. Preserve stronger-vs-weaker ordering within a test.
TEST_SCALE={
    ('Vinyl / Record','rotation'):.8,
    ('Vinyl / Record','crackle'):.6,
    ('Vinyl / Record','hiss'):.6,
    ('Vinyl / Record','wow'):.28,
    ('Cassette / Tape','hiss'):.6,
    ('Cassette / Tape','alignment'):.5,
    ('Cassette / Tape','bandwidth'):.5,
    ('Cassette / Tape','wow'):.7,
    ('Cassette / Tape','treble'):.7,
    ('Cassette / Tape','dropouts'):.7,
    ('Cassette / Tape','tape_corroboration'):.5,
}

def balance_evidence(contributions):
    """Return auditable family budgets and applied contributions.

    Cap overlapping positives, preserve deductions, and never reward missing
    tests. A verified technical FM signature may use a 20-point fingerprint
    ceiling instead of the ordinary 7; this is a specificity exception, not a
    bonus for having more tests. All original detector reasons remain visible.
    """
    report={}
    for source, entries in contributions.items():
        budgets=dict(FAMILY_BUDGETS[source])
        if source=='FM radio' and any(e['test'] in ('pilot','rds') and e['strength']=='specific' and e['points']>0 for e in entries):
            budgets['Broadcast fingerprints']=20
        report[source]={}
        for family in FAMILIES:
            group=[e for e in entries if TEST_FAMILY.get(e['test'])==family]
            positive=[e for e in group if e['points']>0]
            raw=round(sum(e['points'] for e in positive),2)
            cap=budgets.get(family,0)
            scaled=[e['points']*TEST_SCALE.get((source,e['test']),1.) for e in positive]
            scaled_total=sum(scaled)
            used=round(min(scaled_total,cap),2)
            # Allocate cents proportionally with largest remainders. This
            # reconciles every displayed test with the family total exactly.
            if raw>0:
                target=round(used*100)
                parts=[target*v/scaled_total for v in scaled]
                cents=[math.floor(x) for x in parts]
                for i in sorted(range(len(parts)),key=lambda i:parts[i]-cents[i],reverse=True)[:target-sum(cents)]:
                    cents[i]+=1
                for e,n in zip(positive,cents):
                    e['raw_points']=e['points'];e['points']=n/100;e['family']=family
            for e in group:
                e.setdefault('raw_points',e['points']);e['family']=family
            neg=round(sum(e['points'] for e in group if e['points']<0),2)
            report[source][family]={'budget':cap,'raw_positive':raw,'positive':round(used,2),'negative':neg,'net':round(used+neg,2)}
        unknown=[e for e in entries if e['test'] not in TEST_FAMILY]
        if unknown:raise ValueError('Unclassified origin evidence: '+str([e['test'] for e in unknown]))
    return report


def shifted_pilot_support(pilot, speed, tape_compatible):
    """A shifted line may support Likely FM with corroboration, never verified multiplex evidence.

    Do not use the consensus speed ratio itself: it includes the candidate
    pilot. Require a separate agreeing electrical reference or a physical
    tape-compatible measurement. Musical tuning is not a technical standard.
    """
    pm=pilot.get('metrics') or {}
    hz=_number(pm.get('measured_hz')); prom=_number(pm.get('prominence_db'),0)
    if (hz is None or not 4<abs(hz-19000)<=180 or prom<18
        or _number(pm.get('strong_sections'),0)<2
        or _number(pm.get('relative_db'),-999)<-85
        or pm.get('pilot_tier') in ('residual','unqualified_trace','persistent_faint_trace','full_scan','corroborated_shifted')
        or pilot.get('certainty') not in USABLE or 'pilot' not in str(pilot.get('result','')).lower()):
        return {}
    offset=100*(hz/19000-1)
    refs=(speed or {}).get('speed_tests') or []
    # A shifted hum must be non-nominal and agree much more closely than the
    # generic pitch-consensus tolerance. A single excerpt needs tape support.
    matches=[]
    for r in refs:
        e=_number(r.get('speed_error_percent'))
        if (r.get('family')=='hum' and r.get('basis')=='technical_reference'
            and r.get('used') and not r.get('conditional') and e is not None
            and abs(e)>=.10 and e*offset>0 and abs(e-offset)<=.06
            and (_number(r.get('sections'),0)>=2 or (tape_compatible and _number(r.get('sections'),0)>=1))):
            matches.append(r)
    if not (matches or tape_compatible):return {}
    return {'measured_hz':hz,'offset_percent':round(offset,3),'tape_compatible':bool(tape_compatible),
            'hum_reference':matches[0]['kind'] if matches else None,
            'hum_offset_percent':matches[0]['speed_error_percent'] if matches else None,
            'hum_sections':matches[0]['sections'] if matches else 0,
            'weight':6.0 if matches else 4.5}


def score_origin(*, rotation, surface, broadcast, pilot, ndr, dropout,
                 bandwidth, metadata, stereo, phase, wow, power, speed,
                 rds=None, hiss=None, analog=None, fingerprints=None):
    """Give a ranked best guess with measured supporting evidence and caveats."""
    context = []
    contributions = {name: [] for name in LABELS}

    def add(which, weight, reason, strength='support', *, test):
        weight = round(float(weight), 2)
        contributions[which].append({"points":round(float(weight),2),"reason":reason,"strength":strength,"test":test})

    if blocks_physical_timing(rotation or {}):
        context.append("Clock-like click timing is not attributed to a physical recording medium; related timing is excluded from origin and playback-speed scoring.")
    rotation = timing_for_origin(rotation or {})
    surface = surface or {}
    broadcast = broadcast or {}
    pilot = pilot or {}
    ndr = ndr or {}
    dropout = dropout or {}
    bandwidth = bandwidth or {}
    metadata = metadata or {}
    stereo = stereo or {}
    phase = phase or {}
    wow = wow or {}
    # Absolute speed alone does not identify a medium. Only a separate
    # matching electrical reference can corroborate a shifted pilot candidate.
    rds = rds or {}
    hiss = hiss or {}
    power = power or {}

    rpm = str(rotation.get('result', ''))
    transport=mechanical_rotation_evidence(rotation,surface,analog,wow)
    valid_rotation=transport['click_record']
    nominal_rpm=_number(rotation.get('nominal_rpm'))
    fitted_rpm=_number((rotation.get('metrics') or {}).get('measured_rpm'))
    # A record's random surface crackle AND recurring RPM-related clicks are
    # strong, complementary clues; do not count percussion as conclusive.
    analog = analog or {}
    precision=analog.get('digital_precision') or {}
    s = str(surface.get('result', '')).lower()
    quiet_disc_lead=False
    if surface.get('certainty') in USABLE and 'crackle' in s and not s.startswith('no '):
        w = 7.0 if surface['certainty'] in CONFIRMED else 4.0 if surface['certainty']=='Possible' else 1.2
        sections=(analog.get('surface') or {}).get('sections') or []
        quiet=sum(_number(v.get('quiet_frames'),0) for v in sections)
        crackly=sum(_number(v.get('crackly_frames'),0) for v in sections)
        quiet_sections=sum(_number(v.get('quiet_frames'),0)>=2 for v in sections)
        quiet_clicks=sum(_number(v.get('quiet_clicks'),0) for v in sections)
        corroborated=quiet>=3 and crackly>=14 and (quiet_sections>=2 or quiet_clicks>=2)
        # Confirmed irregular quiet-passage crackle can support a tentative
        # disc lead without a stereo groove measurement or valid RPM.
        quiet_disc_lead=bool(surface['certainty'] in CONFIRMED and quiet>=5 and crackly>=14
            and sum(v.get('irregular') and _number(v.get('quiet_frames'),0)>=2 and _number(v.get('quiet_clicks'),0)>=2 for v in sections)>=2
            and not precision.get('music_dominated_clicks'))
        if surface['certainty']=='Tentative' and corroborated: w=3.5 if quiet>=5 and quiet_sections>=2 else 2.5
        why=(' Repeated crackly quiet frames give limited additional support, even without an established repeating click.' if surface['certainty']=='Tentative' and corroborated else '')
        if surface.get('certainty')=='Tentative' and precision.get('music_dominated_clicks') and quiet_clicks==0 and quiet<3 and not valid_rotation:
            w=0.;screens=precision.get('click_screens',[])
            why+=f" {sum(v.get('matched',0) for v in screens)} of {sum(v.get('clicks',0) for v in screens)} screened clicks follow the musical beat grid; no independent quiet-passage click support."
        # Both detectors use short impulses; discount overlap, not the RPM fit.
        if valid_rotation and rotation.get('certainty') in CONFIRMED: w *= .75
        elif not valid_rotation and surface.get('certainty')=='Possible':
            w *= .75;why+=' Without a validated rotational pattern, crackle is less specific to discs.'
        add('Vinyl / Record', w, 'Disc-like impulsive noise or granular crackle was measured; percussion and other noise can imitate it.'+why,
            'specific' if surface.get('certainty') in CONFIRMED else 'support', test='crackle')
    if valid_rotation:
        w = 9.5 if rotation['certainty'] in CONFIRMED else 6.5
        fits=rotation.get('click_matches') or []
        if rotation.get('nominal_rpm') is not None:
            fits=[v for v in fits if v.get('rpm')==rotation['nominal_rpm']]
        best_fit=max(fits,key=lambda x:x.get('score',0),default={})
        groups=best_fit.get('phase_groups') or []
        extra=(f' {len(groups)} distinct recurring phase group(s), {best_fit.get("linked_pairs",0)} within-group click pairs and {best_fit.get("missing_turns",0)} missing turns in the strongest excerpt.' if groups else '')
        add('Vinyl / Record', w, f'Repeated clicks fit {rpm}.'+extra+' Musical rhythm can sometimes imitate a revolving disc.',
            'specific' if w>=4 else 'support', test='rotation')

    texture=rotation.get('surface_rotation') or {}
    event=rotation.get('event_rotation') or {}
    # Treat these related measures as a single evidence family. Highest
    # quality clicks outrank localized bursts, which outrank texture alone.
    # A matching second method can add at most 2 points, not a second full score.
    existing=sum(v['points'] for v in contributions['Vinyl / Record'] if v['test']=='rotation')
    event_valid=transport['event_record']
    texture_valid=transport['texture_record']
    if event_valid:
        w=max(0.,2.25-existing)
        if w:add('Vinyl / Record',w,f"Similar noise bursts independently fitted a {event['measured_rpm']:.2f} RPM interval in {event['matched_sections']} of {event['tested_sections']} excerpts; musical attacks can imitate these events.",'support',test='rotation')
        existing+=w
    if texture_valid:
        target=2.0
        w=max(0.,target-existing)
        if w:add('Vinyl / Record',w,f"Broadband high-frequency noise repeats every {texture['period_s']:.3f} seconds (about {texture['measured_rpm']:.1f} RPM) in {texture['matched_sections']} of {texture['tested_sections']} excerpts. Repetition is compatible with a rotating record but not proof.",'specific' if w>=4 else 'support',test='rotation')
        existing+=w
    agreement=rotation.get('rotation_agreement') or {}
    if agreement.get('agreeing_pairs') and not agreement.get('conflicting_pairs') and not event.get('ambiguous') and existing>0 and (valid_rotation or (event_valid and texture_valid)):
        add('Vinyl / Record',min(1. if valid_rotation else .5,max(0.,10.5-existing)), 'Different rotation measurements agree within 2%; limited additional support because they use the same recording.', 'support',test='rotation')

    # One modest mechanical evidence family. Don't reward an isolated, ambiguous
    # or rhythm-like fit, or turn a moderately off-speed historical disc into tape.
    mechanical_points=0.
    def tape_mechanical(weight,reason):
        nonlocal mechanical_points
        if transport.get('tempo_related') and not (transport['pitch_match'] or transport['drift'] or transport['periodic_treble_losses']):
            weight *= .25
            reason += ' Close to a measured musical beat subdivision; reduced weight.'
        w=min(weight,5.-mechanical_points)
        if w>0:
            add('Cassette / Tape',w,reason,'support',test='mechanical_rotation')
            mechanical_points+=w
    if transport['cassette_candidate']:
        if transport['tape_noise_conflict']:
            tape_mechanical(.5 if transport['related_rpm_ratio'] else 1.,f"Nonstandard noise at {transport['measured_rpm']:.2f} RPM is cassette-compatible, but another timing fit competes"+('; a simple ratio may indicate a shared disturbance or musical rhythm.' if transport['related_rpm_ratio'] else '. Reduced weight.'))
        elif agreement.get('conflicting_pairs'):
            pass
        elif transport['drift']:
            d=transport['drift']
            tape_mechanical(3.,f"Measured repetition changes monotonically from {d['start_rpm']:.2f} to {d['end_rpm']:.2f} RPM across {d['excerpts']} excerpts; a changing tape-spool diameter is possible, but not proven.")
        elif transport['tape_noise_candidate']:
            component='a possible cassette roller mechanism' if transport['roller_candidate'] else 'a possible tape mechanism'
            tape_mechanical(1.0 if transport['event_noise_qualified'] else .5,f"Repeatable noise at {transport['measured_rpm']:.2f} RPM is outside the standard-record neutral zone; consistent with {component}, but music or other machinery can imitate it.")
        if not transport['tape_noise_conflict'] and not agreement.get('conflicting_pairs') and transport['periodic_treble_losses'] and not valid_rotation and transport['qualified_noise_repetition']:
            tape_mechanical(1.5,f"{transport['periodic_treble_losses']} measured treble-loss events repeat near the mechanical interval; compatible with tape contact variation. Limited additional credit for timing.")
        if not transport['tape_noise_conflict'] and not agreement.get('conflicting_pairs') and transport['nonstandard'] and transport['pitch_match'] and not valid_rotation and transport['qualified_noise_repetition']:
            tape_mechanical(2.,'Tracked pitch modulation agrees with the nonstandard noise repetition rate; limited corroboration of a possible tape mechanism, not identification of a specific roller.')
        # Hiss already has its own score. Only add a small interaction bonus
        # for an otherwise qualified nonstandard fit, within the family cap.
        if transport['tape_noise_candidate'] and not transport['tape_noise_conflict'] and hiss.get('certainty') in CONFIRMED and 'hiss' in str(hiss.get('result','')).lower() and not str(hiss.get('result','')).lower().startswith('no '):
            tape_mechanical(.25,'A separately measured sustained hiss floor corroborates the nonstandard mechanical repetition; limited extra credit, since hiss is nonspecific and already scored.')
    if transport['measured_rpm'] and not any((valid_rotation,event_valid,texture_valid)):
        context.append('The measured mechanical repetition is not sufficiently specific to a standard record speed; it does not establish record rotation.')

    # Broadband hiss is common on analog tape, but is not tape-specific. Only
    # a fairly steady broadband floor earns weight: high cymbals or electronic
    # music alone can resemble hiss.
    hm = hiss.get('metrics') or {}
    hiss_result = str(hiss.get('result', '')).lower()
    hiss_found = bool(hiss.get('certainty') in USABLE and 'hiss' in hiss_result and 'no ' not in hiss_result and 'not detected' not in hiss_result and 'beneath music' not in hiss_result)
    if hiss_found:
        strength = 'support'  # a noise bed alone is not tape-specific
        w, vinyl_w = (3.0,2.2) if hiss.get('certainty') in CONFIRMED else (1.8,1.5) if hiss.get('certainty')=='Possible' else (.7,.6)
        pers = _number(hm.get('persistent_percent'))
        level = _number(hm.get('quiet_hiss_dbfs'))
        # Reward a well-isolated, very flat and stable floor even when a short
        # quiet introduction cannot meet the strong-hiss duration threshold.
        stable = any(v.get('possible') and _number(v.get('floor_frames'),0)>=3
                     and _number(v.get('flatness'),0)>=.85
                     and _number(v.get('spread_db'),99)<=1.5
                     for v in (analog.get('hiss') or {}).get('sections',[]))
        bonus = stable and hiss.get('certainty')=='Possible'
        if bonus: w,vinyl_w = 2.6,2.0
        pieces = []
        if bonus: pieces.append('very stable broadband floor for at least 3 seconds')
        if pers is not None: pieces.append(f'{pers:.0f}% of checked quieter frames')
        if level is not None: pieces.append(f'around {level:.0f} dBFS')
        at = ' ('+', '.join(pieces)+')' if pieces else ''
        add('Cassette / Tape',w,'A sustained broadband hiss-like noise floor'+at+' supports a noise-bearing recording, slightly favouring tape over vinyl.',strength, test='hiss')
        add('Vinyl / Record', vinyl_w, 'Vinyl and analog transfers can also carry broadband hiss.', test='hiss')

    # Intermittent losses favour tape; a few cuts could instead be an edit.
    drops_match = re.search(r'(\d+)', str(dropout.get('result','')))
    drops = int(drops_match.group(1)) if drops_match and dropout.get('certainty') in USABLE else 0
    if drops >= 2:
        add('Cassette / Tape', min(2.0, .7 + .22*drops),
            f'{drops} brief sound dropouts can be caused by damaged or poorly contacting tape.',
            'support', test='dropouts')

    wm = wow.get('metrics') or {}
    wobble_cents = _number(wm.get('rms_cents'))
    wobble_rate = _number(wm.get('rate_hz'))
    wobble_pm = _number(wm.get('prominence_db'), 12)
    musical_wow=wm.get('reference_type')=='musical_harmonics' or wow.get('reference_type')=='musical_harmonics'
    wobble_good = (not musical_wow and wow.get('certainty') in USABLE and wobble_cents is not None
                   and wobble_rate is not None and 0.10 <= wobble_cents <= 12.0
                   and 0.30 <= wobble_rate <= 25.0 and wobble_pm >= 6
                   and ('wow' in str(wow.get('result','')).lower() or
                        'flutter' in str(wow.get('result','')).lower()))
    corroborated_wow=bool(valid_rotation and wobble_good and fitted_rpm and abs(wobble_rate-fitted_rpm/60)/(fitted_rpm/60)<=.045)
    if wobble_good:
        matched = next(((label, hz) for label,hz in (('33⅓ RPM', 1/1.8),
                         ('45 RPM', .75), ('78 RPM', 1.30))
                        if abs(wobble_rate-hz)/hz <= .045), None)
        if corroborated_wow or (matched and wobble_rate <= 1.45 and (valid_rotation or event_valid or texture_valid)):
            explanation=(f'consistent with the independently fitted {fitted_rpm:.2f} RPM click pattern' if corroborated_wow else f'near the {matched[0]} nominal rotation rate')
            add('Vinyl / Record', (3.5 if wow.get('certainty') in CONFIRMED else 2.5) if corroborated_wow else (2.0 if wow.get('certainty') in CONFIRMED else 1.2),
                f'Pitch wobbles about {wobble_rate:.3f} times per second, {explanation}; an off-centre record can do this.', 'support', test='wow')
            add('Cassette / Tape', .5, 'Tape transports can also produce regular pitch wobble.', test='wow')
        else:
            weight = (3.0 if wobble_rate>=6 else 2.3) if wow.get('certainty') in CONFIRMED else (2.4 if wobble_rate>=6 else 1.6)
            add('Cassette / Tape', weight,
                f'The measured pitch varies {wobble_cents:.1f} cents RMS at {wobble_rate:.2f} cycles/second, consistent with mechanical tape-transport instability.',
                'support', test='wow')
            # Non-specific motor variation does not count as record rotation.
    elif wobble_cents is not None and wobble_cents > 12:
        context.append('An implausibly large pitch variation was excluded because the tone tracker may have followed music instead of the reference.')

    # Independent, measured cassette-vs-disc features. A generic stereo offset
    # is not azimuth; the dedicated detector requires coherent delay in two bands.
    al=analog.get('alignment') or {}; tr=analog.get('treble') or {}
    ru=analog.get('rumble') or {}
    variable=int(al.get('variable_sections',0)); fixed=int(al.get('fixed_sections',0))
    alignment_supported=bool(variable or fixed)
    if alignment_supported:
        spans=[a.get('span_ms') for a in al.get('sections',[]) if a.get('span_ms') is not None and (a.get('variable') or a.get('fixed'))]
        span=max(spans,default=0)
        n=len(al.get('frames',[]))
        add('Cassette / Tape', (7.0 if variable>=2 else 5.5) if variable else 2.5 if fixed>=2 else 1.5,
            f'Coherent interchannel timing differences in two frequency bands: {n} accepted half-second frames; {variable} varying and {fixed} fixed-delay excerpt(s), largest measured delay span {span:.3f} ms. Compatible with tape-head alignment; stereo processing remains an alternative.',
            'specific' if variable else 'support', test='alignment')
    # A handful of shifted frames in different excerpts may corroborate a
    # stable broad-band delay, without accepting unrelated studio channels.
    sparse_alignment=bool(any(v.get('sparse_fixed') for v in al.get('sections',[])))
    pm=phase.get('metrics') or {}; overall_delay=_number(pm.get('median_delay_ms'),_number(pm.get('delay_ms'),0))
    sparse_sections=[v for v in al.get('sections',[]) if _number(v.get('shifted'),0)>=1 and abs(_number(v.get('median_ms'),999)-overall_delay)<=.04]
    repeated_sparse=(len(sparse_sections)>=2 and abs(overall_delay)>=.10 and _number(pm.get('aligned_corr'),0)>=.94 and _number(pm.get('aligned_corr'),0)-_number(pm.get('zero_corr'),1)>=.15)
    sparse_alignment=sparse_alignment or repeated_sparse
    envelope_noise=any((v.get('under_music') or {}).get('candidate') for v in (analog.get('hiss') or {}).get('sections',[]))
    if not alignment_supported and sparse_alignment:
        corroborating_noise=hiss_found or envelope_noise
        add('Cassette / Tape',1.4 if corroborating_noise else .8,
            'Coherent two-band delayed frames share the same offset; separately measured broadband noise strengthens the tentative tape interpretation.' if corroborating_noise else 'Coherent two-band delayed frames share the same offset; weak tape-compatible clue.',test='alignment')
    small_delay=[v for v in al.get('sections',[]) if _number(v.get('accepted'),0)>=6 and _number(v.get('accepted'),0)>=.3*_number(v.get('tested'),999) and .065<=abs(_number(v.get('median_ms'),0))<.10 and _number(v.get('span_ms'),999)<=.07]
    small_delay_ok=bool(len(small_delay)>=2 and (hiss_found or envelope_noise) and max(v['median_ms'] for v in small_delay)-min(v['median_ms'] for v in small_delay)<=.04)
    if small_delay_ok and not alignment_supported and not sparse_alignment:
        add('Cassette / Tape',2.2,'Repeated coherent small two-band channel delays (0.065–0.10 ms) accompanied by independently measured broadband hiss; compatible with tape-head alignment, not proof of tape.',test='alignment')
        alignment_supported=True
    micro=[v for v in al.get('sections',[]) if v.get('small_delay_stable')]
    if not alignment_supported and not sparse_alignment and len(micro)>=2:
        delays=[v['median_ms'] for v in micro]
        changed=max(delays)-min(delays)>=.035 and max(abs(d) for d in delays)>=.065 and min(delays)*max(delays)>0
        interpartial=sum(bool(((v.get('under_music') or {}).get('interpartial_floor') or {}).get('candidate')) for v in (analog.get('hiss') or {}).get('sections',[]))
        if changed:
            add('Cassette / Tape',.75,'Small coherent channel delays vary across excerpts; tentative tape-compatible alignment, although changing stereo processing can imitate it.',test='alignment')
        if (changed or small_delay) and interpartial>=2:
            add('Cassette / Tape',.5,'A repeated diffuse inter-partial noise floor accompanies measured channel delay; weak corroboration, not proof of tape.',test='hiss')
    if musical_wow and wm.get('independent_pitch_pair') and .3<=_number(wobble_rate,0)<=25 and .5<=_number(wobble_cents,0)<=12 and (hiss_found or envelope_noise or alignment_supported or sparse_alignment):
        add('Cassette / Tape',.8,'Independent musical partials share measured pitch modulation; other analogue evidence supports a tentative transport interpretation.',test='wow')
    treble_events=tr.get('events') or []
    if treble_events:
        depth=max(float(v.get('loss_db',0)) for v in treble_events)
        repeat=len(treble_events)>=2
        add('Cassette / Tape', min(3.5,1.0+.8*len(treble_events)) if repeat else .8,
            f'{len(treble_events)} short treble-only loss candidate(s), up to {depth:.1f} dB relative to lower frequencies. Lower-band sound remained present; tape contact loss is plausible, although changes in the music or editing can mimic this.',
            'support', test='treble')
    # Separately measured high-rate flutter only earns additional weight when
    # the slow peak was scored instead, to avoid double-counting the same track.
    fast=_number(wm.get('fast_rms_cents')); fast_prom=_number(wm.get('fast_prominence_db'),0); fast_peak=_number(wm.get('fast_peak_hz'))
    if not musical_wow and wow.get('certainty') in USABLE and fast is not None and .35<=fast<=12 and fast_peak is not None and fast_prom>=12 and (not wobble_good or wobble_rate<6):
        add('Cassette / Tape',1.1,f'Separate faster 6–25 Hz variation: {fast:.2f} cents RMS, peak {fast_peak:.2f} Hz. This can be compatible with tape transport but shares the same reference-tone measurement.','support', test='wow')
    # Variable alignment, treble-only losses, and technical flutter are
    # different mechanical measurements. Whole-sound and treble losses
    # are grouped so the same defect cannot count twice toward the bonus.
    tape_families=[]
    if variable:tape_families.append('varying channel alignment')
    elif fixed and (len(treble_events)>=1 or drops>=3):tape_families.append('coherent fixed channel alignment')
    if len(treble_events)>=2 or drops>=3 or (len(treble_events)>=1 and drops>=2):tape_families.append('repeated signal loss')
    short_events=tr.get('short_events') or []
    if len(short_events)>=2 and (alignment_supported or len(treble_events)>=1 or drops>=3):
        add('Cassette / Tape',min(1.0,.3*len(short_events)),f'{len(short_events)} separate 50–75 ms high-band loss candidates corroborate other measured tape-compatible defects.',test='treble')
        if 'repeated signal loss' not in tape_families:tape_families.append('repeated signal loss')
    mod=[v for v in (analog.get('noise_modulation') or {}).get('sections',[]) if v.get('candidate')]
    if mod and (alignment_supported or len(treble_events)>=1 or drops>=3 or wobble_good):
        add('Cassette / Tape',.5 if len(mod)==1 else 1.,f'Correlated quiet-band noise changes in {len(mod)} excerpt(s) reinforce other tape-compatible findings.',test='hiss')
        tape_families.append('quiet-band noise modulation')
    if wobble_good and not corroborated_wow and wobble_rate>=6:tape_families.append('tracked flutter')
    if len(tape_families)>=2:
        add('Cassette / Tape',2.0 if len(tape_families)==2 else 3.,'Distinct mechanical tape-compatible effects corroborate one another: '+', '.join(tape_families)+'.',test='tape_corroboration')
    rsecs=[r for r in ru.get('sections',[]) if r.get('candidate')]
    if rsecs:
        add('Vinyl / Record',.8 if len(rsecs)>=2 else .4,
            f'Persistent 10–35 Hz low-frequency energy in {len(rsecs)} excerpt(s) could be turntable rumble; bass, handling and other machinery can mimic it.', test='rumble')
    resonance=[v for v in ru.get('sections',[]) if v.get('resonance_candidate')]
    if resonance:
        freqs=[v['resonance_hz'] for v in resonance]
        consistent=len(freqs)>=2 and max(freqs)-min(freqs)<=2.0
        already=.8 if len(rsecs)>=2 else .4 if rsecs else 0.
        w=max(0.,(.8 if consistent else .35)-already)
        if w:add('Vinyl / Record',w,f'Persistent 5–15 Hz subsonic resonance near {sum(freqs)/len(freqs):.1f} Hz in {len(freqs)} excerpt(s); possible tonearm resonance, also compatible with other low-frequency vibration.',test='rumble')
    vertical=[v.get('vertical_motion') or {} for v in ru.get('sections',[])]
    vertical=[v for v in vertical if _number(v.get('tested'),0)>=3 and v.get('side_relative_db') is not None]
    qualifying_vertical=[v for v in vertical if _number(v.get('side_relative_db'),-999)>=-35 and _number(v.get('side_dbfs'),-999)>=-65 and _number(v.get('side_mid_db'),-999)>=0]
    vertical_weight=0.
    if polarity_suspected(phase):
        qualifying_vertical=[]
        context.append('Opposite-polarity shared content may inflate stereo-difference rumble; vertical-motion points withheld.')
    if len(qualifying_vertical)>=2 and len(qualifying_vertical)>=.5*len(vertical):
        rel=sorted(v['side_relative_db'] for v in qualifying_vertical)
        median=(rel[(len(rel)-1)//2]+rel[len(rel)//2])/2
        vertical_weight=2.5 if median>=-30 else 1.8
    elif len(qualifying_vertical)==1:
        vertical_weight=.5
    if vertical_weight:
        # Same physical rumble family: replace weaker positive weight, not add it twice.
        previous=sum(c['points'] for c in contributions['Vinyl / Record'] if c['test']=='rumble' and c['points']>0)
        if vertical_weight>previous:
            add('Vinyl / Record',vertical_weight-previous,f"Subsonic stereo-difference energy (5–15 Hz) in {len(qualifying_vertical)}/{len(vertical)} measured excerpts, relative to 80–300 Hz bass. Compatible with vertical groove movement; vibration and stereo processing remain alternatives.",test='rumble')
    low_fit=rotation.get('low_rotation') or {}
    if low_fit.get('strong') and low_fit.get('nominal') and not polarity_suspected(phase):
        prior=sum(c['points'] for c in contributions['Vinyl / Record'] if c['test']=='rumble' and c['points']>0)
        if prior<1.5:
            add('Vinyl / Record',1.5-prior,f"Repeated stereo rumble at {low_fit['rpm']:.2f} RPM in both halves, consistent with disc motion. Other machinery remains possible.",test='rumble')
    # Historical disc timing (not an assumed nominal playback reference).
    # 90/100 require independent physical support, since cassette rollers
    # can also run in this range. Keep within the existing rotation bucket.
    for fit in (texture,event):
        hzrpm=_number(fit.get('measured_rpm'),0)
        historical=76<=hzrpm<=84 or any(abs(hzrpm/n-1)<=.025 for n in (90.,100.))
        if historical and not transport.get('tempo_related') and fit.get('certainty') in USABLE and not fit.get('ambiguous') and not fit.get('rhythm_like') and _number(fit.get('matched_sections'),0)>=2 and (len(resonance)>=2 or (surface.get('certainty') in ('High','Strong','Possible') and 'crackle' in s and not s.startswith('no '))):
            already=sum(max(0.,v['points']) for v in contributions['Vinyl / Record'] if v['test']=='rotation')
            if already<2.0:add('Vinyl / Record',2.0-already,f'{hzrpm:.2f} RPM recurring noise with separate disc-like resonance or crackle; compatible with historical grooved-disc speeds, not a confirmed nominal speed.',test='rotation')
            break
    # Changes in the measured high-band level are not independent evidence of
    # hiss modulation: the music itself can raise the noise-floor estimate.
    # Report those readings but award no extra points for variation.
    # The user's preference: credible head-alignment evidence outranks isolated
    # disc-like noise. Strong independent disc signatures can still win, e.g.
    # a disc subsequently recorded onto tape. Keep the adjustment transparent.
    disc_pattern=valid_rotation and rotation.get('certainty') in CONFIRMED
    disc_crackle=surface.get('certainty') in CONFIRMED and 'crackle' in s and not s.startswith('no ')
    disc_wow=corroborated_wow
    repeat_rpm=sum(bool(f.get('strict')) for f in rotation.get('click_matches',[]) if nominal_rpm is not None and abs((_number(f.get('rpm'),0))-nominal_rpm)<.2)>=2
    strong_disc=bool((disc_pattern and (disc_crackle or disc_wow or repeat_rpm)) or (disc_crackle and rotation.get('certainty') in ('High','Strong','Possible') and disc_wow))
    if variable and strong_disc:
        context.insert(0,'Both credible head-alignment and corroborated disc signatures are present; a record copied to tape is plausible.')

    # Generic polarity or fixed channel offset does not discriminate a medium.
    # The dedicated two-band alignment test above is more selective; avoid
    # counting the same channel delay again. Mono is assessed with AM bandwidth.

    bw = str(bandwidth.get('result',''))
    fm_gate, fm_cut, fm_drop = _fm_cutoff(bandwidth,metadata)
    response=bandwidth.get('metrics') or {}
    # A narrow abrupt filter is not inherently a cassette characteristic.
    # Give only weak support to gradual treble loss, never to a sample-rate
    # ceiling, a known broadcast-compatible edge, or a lossy-codec cutoff.
    cutoff_type=response.get('response_kind')
    codec_limited=str(metadata.get('codec','')).lower() in ('mp3','aac','opus','vorbis') and _number(response.get('codec_bitrate_kbps'),256)<176
    n_response=_number(response.get('tested_sections'),0)
    gradual_count=_number(response.get('gradual_rolloff_sections'),0)
    gradual=bool(n_response>=1 and gradual_count>=max(1,math.ceil(n_response*.5)) and cutoff_type=='Spectral reach only')
    if gradual and ('Limited highs' in bw or 'Narrow range' in bw) and not fm_gate and not response.get('sample_rate_limited') and not codec_limited:
        add('Cassette / Tape', 2.0 if hiss_found else 1.0,
            'A gradual measured decline in upper-band energy is weak evidence of tape wear or copying.'+(' A measured broadband hiss floor provides limited corroboration; the combined bandwidth contribution is capped at 2 points.' if hiss_found else '')+' Music, equalization and other media can imitate this response.', test='bandwidth')
    elif ('Limited highs' in bw or 'Narrow range' in bw) and not fm_gate:
        context.append('Restricted spectral reach alone does not establish tape wear; a smooth rolloff or another medium-specific artifact is needed.')
    if response.get('sample_rate_limited'):
        context.append('The stored sample rate limits measurable bandwidth; this ceiling does not identify the recording source.')
    elif codec_limited:
        context.append('Lossy encoding may impose its own low-pass cutoff, distinct from the original medium.')
    if 'Wide range' in bw:
        context.append('Wide frequency range alone does not establish a digital original; record/tape hiss can extend above the music.')

    # A 19k pilot and a 10k notch are recorded as observations regardless of
    # the result. For an *FM verdict*, additionally require a measured FM-like
    # 15k audio cutoff; codec ambiguity reduces edge weight, not the pilot. Repeated decoded
    # RDS is direct multiplex evidence, not merely a pilot-like spectral peak.
    pr = str(pilot.get('result','')).lower()
    pilot_found = (pilot.get('certainty') in USABLE and 'pilot' in pr
                   and not pr.startswith('no ') and 'unavailable' not in pr and 'not detected' not in pr
                   and (pilot.get('metrics') or {}).get('pilot_tier') not in ('unqualified_trace','persistent_faint_trace'))
    residual_pilot=pilot_found and (pilot.get('metrics') or {}).get('pilot_tier')=='residual'
    direct_pilot=pilot_found and not residual_pilot
    pilot_tier=(pilot.get('metrics') or {}).get('pilot_tier')
    tape_shift_support=bool(not valid_rotation and (alignment_supported or
        (wobble_good and not corroborated_wow and wobble_rate>=6)))
    shifted_support=shifted_pilot_support(pilot,speed,tape_shift_support)
    ndr_result=str(ndr.get('result','')).lower()
    ndr_found = (ndr.get('certainty') in USABLE and 'detected' in ndr_result and 'not detected' not in ndr_result and not ndr_result.startswith('no '))
    notch_metrics=ndr.get('metrics') or {}
    notch_center=_number(notch_metrics.get('notch_median_hz'),_number(notch_metrics.get('notch_candidate_hz')))
    measured_reach=_number(response.get('estimated_cutoff_khz'))
    notch_in_band=not (notch_center is not None and measured_reach is not None and measured_reach+.5<notch_center/1000)
    if not notch_in_band:
        ndr_found=False
        context.append('The measured 10 kHz notch lies above the programme cutoff; residual codec/noise-band structure is not scored as broadcast evidence.')
    decoded = rds.get('decoded') if isinstance(rds.get('decoded'),dict) else {}
    groups = _number((rds.get('metrics') or {}).get('rds_groups'),0)
    rds_real = bool(decoded and groups>=2 and rds.get('certainty') in CONFIRMED)
    fm_codec_status='FM bandwidth not established'
    fm_codec_category='not_qualified'
    if fm_gate:
        edge_weight,fm_codec_status,fm_codec_category=_fm_codec_weight(fm_cut,response,metadata)
        observed=_number(response.get('fm_edge_khz'),fm_cut)
        if abs(observed-fm_cut)>.01:
            # Encoder cutoff is in the stored file, not the speed-corrected domain.
            _,fm_codec_status,fm_codec_category=_fm_codec_weight(observed,response,metadata)
            if fm_codec_category in ('encoder_match','codec_band_match'):edge_weight=min(edge_weight,.25)
            elif fm_codec_category=='codec_adaptive':edge_weight=min(edge_weight,.5)
            elif fm_codec_category=='ambiguous':edge_weight=min(edge_weight,1.)
            fm_codec_status+=f'; observed {observed:.2f} kHz, corrected {fm_cut:.2f} kHz'
        # A cutoff materially above ordinary 15 kHz FM audio is weak on its
        # own, even if it predates the final encoder. A shifted, corroborated
        # reference is handled by the speed-adjusted cutoff above.
        if fm_cut>16.0 and not (pilot_found or rds_real or ndr_found):
            edge_weight=min(edge_weight,2.0)
            fm_codec_status+='; above the usual FM programme cutoff, with no corroborating broadcast signature'
        add('FM radio', edge_weight * (.6 if direct_pilot or rds_real else 1.0),
            f'A persistent steep cutoff near {fm_cut:.2f} kHz ({fm_drop:.1f} dB local decline). '+fm_codec_status+'.', test='bandwidth')
        # Diffuse side-channel noise is weak corroboration only, never an FM
        # verdict by itself. Do not stack it with direct multiplex evidence.
        reception=bandwidth.get('fm_reception') or {}
        rm=reception.get('metrics') or {}
        if not (direct_pilot or rds_real) and not polarity_suspected(phase) and _number(rm.get('candidate_excerpts'),0)>=1:
            w=2.0 if _number(rm.get('candidate_excerpts'),0)>=2 else 1.0
            w=max(0.,w-1.5) if residual_pilot else w
            if w: add('FM radio',w,'Diffuse excess stereo-difference noise in quiet correlated audio is compatible with stereo reception; mixing, tape and lossy encoding can imitate it.',test='fm_reception')
        upper_count=_number(rm.get('upper_noise_candidate_excerpts'),0)
        if not (direct_pilot or rds_real) and not polarity_suspected(phase) and upper_count>=2 and not _number(rm.get('candidate_excerpts'),0):
            add('FM radio',.5,'Repeated diffuse, rising stereo-difference noise between 8 and 14 kHz is reception-compatible; tape noise, stereo processing and lossy encoding can imitate it. Weak support only.',test='fm_reception')
        if pilot_found and not rds_real:
            # A persistent technical reference is much more discriminating than
            # hiss, generic treble loss, or a plausible low-pass edge alone.
            w = 1.5 if residual_pilot else 20.0 if pilot['certainty'] in CONFIRMED else 9.0 if pilot['certainty']=='Possible' else 2.3
            if pilot_tier=='corroborated_shifted':w=min(w,4.5)
            hz = _number((pilot.get('metrics') or {}).get('measured_hz'))
            add('FM radio', w,
                f'A weak persistent residual at {hz:,.1f} Hz accompanies the cutoff.' if residual_pilot and hz else
                f'A repeatable {hz:,.1f} Hz stereo pilot-like tone accompanies the cutoff.' if hz else
                'A repeatable 19 kHz stereo pilot-like tone accompanies the cutoff.',
                'specific' if w>=5 else 'support', test='pilot')
        if ndr_found:
            m = ndr.get('metrics') or {}
            cen = _number(m.get('notch_median_hz'))
            occ = _number(m.get('notch_sections'),0)
            total = _number(m.get('notch_tested_sections'),0)
            repeat = bool(total and occ/total>=.67)
            w=2.0 if ndr.get('certainty') in CONFIRMED and repeat else 1.2 if ndr.get('certainty') in CONFIRMED else .6
            add('FM radio',w,
                f'A repeated broadcast-chain filter dip near {cen:,.0f} Hz supports a filtered radio path.' if cen else
                'A 10 kHz-band filter dip supports a radio-processing path, but is not specific to FM.',
                'support', test='notch')
    else:
        if direct_pilot and not rds_real and pilot.get('certainty') in ('High','Strong','Possible'):
            # An independently consistent pilot is evidence even if no sharp
            # audio edge survives. Wideband programme evidence still opposes FM.
            w=14.0 if pilot['certainty'] in CONFIRMED else 4.5
            if (pilot.get('metrics') or {}).get('pilot_tier')=='corroborated_shifted':w=min(w,3.)
            add('FM radio',w,'A consistent pilot-like line supports an FM-related stage even without a qualifying programme cutoff.', 'specific' if w>=10 else 'support',test='pilot')
            context.append('No qualifying FM cutoff was measured; the independent pilot contributes reduced weight.')
        elif (pilot_found or ndr_found) and not rds_real:
            context.append('A weak pilot or isolated notch requires corroborating FM bandwidth or multiplex evidence.')
    # Opposing programme bandwidth is evaluated even if a pilot or an
    # FM-compatible filter also exists. Use one penalty, not two overlapping votes.
    # Verified raw multiplex data is not ordinary demodulated programme audio.
    if not rds_real and n_response>=1:
        required=max(1,math.ceil(n_response*.5))
        # If independently corroborated fast playback can explain the guard-band
        # energy, avoid penalizing it on that basis alone.
        ratio=_number(response.get('speed_reference_ratio'),1.)
        # Only attenuate the contradiction when a reliable independent pilot
        # is present. Stationary upper-band energy alone is not FM evidence.
        measured_pilot=_number((pilot.get('metrics') or {}).get('measured_hz'))
        reliable_pilot=bool(direct_pilot and pilot.get('certainty') in CONFIRMED and measured_pilot is not None and abs(measured_pilot-19000)<=4.)
        qualified_pilot=bool(reliable_pilot or shifted_support)
        if _number(response.get('broad_high_sections'),0)>=required and 18/ratio>15.5:
            if qualified_pilot and _number(response.get('broad_high_sections'),0)-_number(response.get('upper_stationary_sections'),0)<required:
                add('FM radio',-1.5,'Upper-band energy is unusually stationary relative to changing programme audio in the measured excerpts. Receiver leakage or later interference may explain it; reduced bandwidth contradiction, not an extra FM vote.',test='bandwidth')
            else:add('FM radio',-3.0 if n_response<2 else -6.0,'Substantial broadband energy above 18 kHz weighs against ordinary FM programme audio; isolated tones and weak residual hiss are excluded.',test='bandwidth')
        elif _number(response.get('broad_above_fm_sections'),0)>=required and 16.5/ratio>15.5:
            if qualified_pilot and _number(response.get('broad_above_fm_sections'),0)-_number(response.get('above_fm_stationary_sections'),0)<required:
                add('FM radio',-1.0,'Stationary guard-band energy is less persuasive evidence of wideband programme audio when a corroborated pilot-like line survives.',test='bandwidth')
            else:add('FM radio',-2.0 if n_response<2 else -4.0,'Substantial broadband content at 16.5–18 kHz extends above the usual 15 kHz FM programme cutoff; isolated tones and weak residual hiss are excluded.',test='bandwidth')
        if any(c['points']<0 and c['test']=='bandwidth' for c in contributions['FM radio']):
            context.append('High-frequency energy can weigh against ordinary FM reception; unusually stationary energy with a reliable pilot receives a reduced deduction because interference or receiver leakage may explain it.')
    # Repeated decoded RDS groups are direct FM multiplex evidence; a raw
    # MPX file contains energy above programme bandwidth by design.
    if rds_real:
        add('FM radio',20.,f'{int(groups)} validated RDS groups decoded from FM multiplex data; a separate pilot score is unnecessary.', 'specific', test='rds')
        if not fm_gate:context.append('Decoded RDS identifies an FM multiplex even when the ordinary programme-audio cutoff test does not apply.')
    if ndr_found:
        context.append('A 10 kHz-band notch is a broadcast/copying filter clue, not proof of NDR or FM.')
    if fm_gate and not (pilot_found or ndr_found or rds_real):
        context.append('The measured cutoff is FM-compatible but not unique to FM; without a pilot or decoded station data this remains a possible broadcast stage, not a confirmed reception.')

    tv_result = str(broadcast.get('result','')).lower()
    tv_found = (any(name in tv_result for name in ('ntsc', 'pal/secam', 'tv interference'))
                and broadcast.get('certainty') in USABLE and not tv_result.startswith('no ') and 'not detected' not in tv_result)
    tv_relative=_number((broadcast.get('metrics') or {}).get('relative_db'))
    tv_very_faint=tv_relative is not None and tv_relative < -85
    tv_strong = tv_found and broadcast.get('certainty') in CONFIRMED and not tv_very_faint
    if tv_found:
        # Strong scan-line evidence should outrank generic analog artifacts.
        # It is still evidence of TV-related equipment, not proof of a TV broadcast.
        weight = 9.0 if tv_strong else 5.5 if broadcast.get('certainty')=='Possible' else 1.5
        add('TV / Video signal',weight,
            'A persistent narrow TV scan-frequency signal (PAL/SECAM near 15,625 Hz or NTSC near 15,734.26 Hz) strongly supports a TV-related stage when reliable; nearby-screen interference during copying remains possible.',
            'specific' if tv_strong else 'support', test='tv')
    # AM: classify the audible receiver response, not the RF carrier. Mono
    # and a repeated low-pass edge are independent support. A sample-rate
    # ceiling, low bitrate, or voice-band filter can imitate the response.
    bm=bandwidth.get('metrics') or {}
    cutoff=_number(bm.get('speed_adjusted_am_edge_khz'),_number(bm.get('am_edge_khz'),_number(bm.get('estimated_cutoff_khz'))))
    if cutoff is None:
        narrow=re.search(r'Narrow range\s*\(\s*~([\d.]+)\s*kHz\)',bw,re.I)
        cutoff=_number(narrow.group(1)) if narrow else None
    sr=_number(metadata.get('input_rate'),0); nyq=_number(bm.get('nyquist_khz'),sr/2000)
    corr=_number((stereo.get('metrics') or {}).get('median_correlation'),_number((phase.get('metrics') or {}).get('median_zero_corr')))
    mono=metadata.get('channels')==1 or str(stereo.get('result','')).strip().lower()=='mono'
    distinct=not mono and (str(phase.get('result','')).lower().startswith('distinct stereo channels') or (corr is not None and abs(corr)<.90))
    near_mono=not mono and not distinct and (str(stereo.get('result','')).lower()=='dual mono / near-mono' or (corr is not None and corr>=.98))
    count=_number(bm.get('tested_sections'),0); am_count=_number(bm.get('am_sharp_sections'),0)
    am_drop=_number(bm.get('am_edge_drop_db'))
    am_sharp=bool(count>=1 and am_count>=max(1,math.ceil(count*.5)) and am_drop is not None and am_drop>=15)
    bitrate=_number(bm.get('codec_bitrate_kbps'),_number(((metadata.get('file_history') or {}).get('facts') or {}).get('bitrate_kbps')))
    lossy=str(metadata.get('codec','')).lower() in ('mp3','aac','opus','vorbis')
    low_bit=lossy and bitrate is not None and bitrate<=112
    # An AM-like edge must be clearly below the file's Nyquist limit. Above
    # ~10.5 kHz is atypical for conventional AM reception. Very narrow audio
    # (<2 kHz) has too many competing explanations.
    broad_am=bool(count>=1 and max(_number(bm.get('broad_above_12_sections'),0),_number(bm.get('broad_high_sections'),0))>=max(1,math.ceil(count*.5)))
    if broad_am and not rds_real:
        add('AM radio',-3.0 if count<2 else -6.0,'Substantial broadband energy above 12 kHz weighs against conventional AM receiver audio.',test='bandwidth')
    features=(fingerprints or {}).get('known',[])
    def qualified(nominal,kind,channel=None):
        return any(v.get('type')==kind and v.get('nominal_hz')==nominal and abs(v.get('frequency_hz',nominal)-nominal)<=(.25 if nominal<30 else 20) and v.get('frames',0)>=3 and v.get('persistence_percent',0)>=60 and v.get('prominence_db',0)>=18 and (channel is None or v.get('channel')==channel) for v in features)
    stereo_am=bool(not mono and not near_mono and any(qualified(hz,'tone','L-R') for hz in (5,10,15,25)))
    am_gate=bool(not broad_am and not rds_real and cutoff is not None and 2<=cutoff<=10.5 and nyq>=cutoff+1.5 and 'sample rate limits' not in bw.lower() and (am_sharp or 'Narrow range' in bw) and (mono or near_mono))
    if am_gate:
        weight=((5.0 if 3<=cutoff<=5 else 2.5 if 5<cutoff<=10.5 else 2.0) if am_sharp else (1.0 if cutoff<3 else 1.5))*(1 if mono or (corr is not None and corr>=.995) else .65 if stereo_am else .75)
        # An extremely sharp wider mono edge is also typical of archival filtering.
        if cutoff>5 and am_sharp and am_drop>=45:
            weight=min(weight,1.5)
            multi=sum(any(abs(_number(v.get('edge_khz'),0)-cutoff)>=.8 and 2<=_number(v.get('edge_khz'),0)<cutoff and _number(v.get('drop_db'),0)>=20 for v in e.get('filter_steps',[])) for e in bm.get('excerpt_measurements',[]))
            if multi>=max(2,math.ceil(count*2/3)):
                weight=min(weight,.75)
                context.append('Repeated lower filtering stages and a very steep wider mono edge favour an ambiguous archival bandwidth restriction over a specific AM identification.')
        if low_bit: weight*=.80 if mono and cutoff<=6.5 and bitrate>=48 else .60
        declared=_number(response.get('encoder_lowpass_khz'),_number((metadata.get('encoder_filter') or {}).get('encoder_lowpass_khz')))
        stored_am=_number(response.get('am_edge_khz'),cutoff)
        if declared is not None and abs(declared-stored_am)<=1.25:
            weight=min(weight,.25)
            context.append('AM-compatible bandwidth matches the declared encoder low-pass; minimal bandwidth credit.')
        channel_text='one stored or effectively identical mono channel' if mono else 'stereo with a candidate low-frequency ID line' if stereo_am else (f'near-mono channel correlation {corr:.3f}' if corr is not None else 'near-mono channel format')
        edge_text=f'; {int(am_count)}/{int(count)} excerpts have a repeated {am_drop:.1f} dB filter edge' if am_sharp else '; a repeatable steep edge was not established'
        add('AM radio',weight,f'Audio is restricted to approximately {cutoff:.2f} kHz with {channel_text}{edge_text}. This is consistent with AM receiver audio, but tape, voice filters and codec filtering may imitate it.', test='bandwidth')
        if low_bit: context.append('Low-bitrate encoding can contribute to the AM-like bandwidth; confidence is reduced.')
        if not am_sharp: context.append('Mono and limited treble alone are weak evidence of AM reception.')
        if any(qualified(hz,'tone') for hz in (9000,10000)) or qualified(9000,'notch') or (ndr_found and qualified(10000,'notch')):
            add('AM radio',1.0,'A persistent 9 or 10 kHz whistle or suppression notch corroborates an AM-compatible path.',test='am_whistle')
    elif cutoff is not None and 2<=cutoff<=10.5 and not (mono or near_mono):
        if polarity_suspected(phase):
            context.append('AM-compatible narrow bandwidth with suspected opposite channel polarity: stored stereo is not reliable evidence against mono reception.')
        else:context.append('Narrow-band stereo is less typical of conventional mono AM reception; AM stereo or later stereo processing remains possible.')
        if distinct and not polarity_suspected(phase):
            add('AM radio',-.75 if stereo_am else -1.5,'Distinct stereo channels weigh modestly against conventional mono AM reception; AM stereo and later mixing remain possible.',test='phase')
        if stereo_am:
            context.append('A low-frequency stereo-difference line alone does not establish AM stereo.')

    if fm_gate and qualified(19000,'notch') and not pilot_found and not rds_real:
        add('FM radio',1.0,'A persistent, two-sided 19 kHz suppression notch with FM-compatible bandwidth is a weak receiver-filter clue.',test='pilot_notch')

    # A very steep, repeatable edge near normal FM programme bandwidth
    # is useful weak evidence even if the pilot was removed in a later copy.
    # Do not allow other nonspecific observations to stack on that edge.
    pilot_hz=_number((pilot.get('metrics') or {}).get('measured_hz'))
    fm_verified=bool(rds_real or (direct_pilot and pilot.get('certainty') in CONFIRMED
                         and pilot_hz is not None and abs(pilot_hz-19000)<=4.))
    fm_unverified_bandwidth_points=0.
    if not fm_verified:
        removed=[c for c in contributions['FM radio'] if c['points']>0]
        if removed:
            contributions['FM radio']=[c for c in contributions['FM radio'] if c['points']<=0]
        count=_number(response.get('tested_sections'),0)
        sharp=_number(response.get('sharp_sections'),0)
        no_opposing_band=not any(c['points']<0 and c['test']=='bandwidth' for c in contributions['FM radio'])
        if (fm_gate and 14.5<=fm_cut<=16.0 and fm_drop>=30 and count>=2
                and sharp>=max(2,math.ceil(count*2/3)) and no_opposing_band):
            very_steep=bool(fm_drop>=45 and sharp==count)
            fm_unverified_bandwidth_points=(.5 if fm_codec_category=='encoder_match' else
                (1.75 if very_steep else .75) if fm_codec_category=='codec_band_match' else
                .5 if fm_codec_category=='codec_adaptive' else
                (2. if very_steep else 1.) if fm_codec_category=='ambiguous' else
                (3.5 if very_steep else 2.) if fm_codec_category in ('earlier_filter','earlier_filter_band_match') else
                (3. if very_steep else 1.5))
            fm_codec_status+=f'; preliminary +{fm_unverified_bandwidth_points:g} tentative FM bandwidth points without multiplex confirmation'
            add('FM radio',fm_unverified_bandwidth_points,
                f'A steep FM-compatible edge at {fm_cut:.2f} kHz drops {fm_drop:.1f} dB in {int(sharp)}/{int(count)} excerpts. '
                +fm_codec_status+'. Bandwidth is supporting evidence only; filtering or encoding can imitate it.',test='bandwidth')
            context.append('The consistent near-15 kHz cutoff earns tentative FM points, but does not establish radio reception. No strong near-standard pilot or decoded RDS corroborates it.')
        elif fm_gate:
            fm_codec_status+='; insufficient standalone bandwidth evidence for FM points'
        if removed and not fm_unverified_bandwidth_points:
            context.append('FM-compatible features were measured, but without a strong near-nominal pilot or decoded RDS, the cutoff is not sufficiently diagnostic to earn FM points.')
    if not fm_verified and shifted_support:
        ss=shifted_support
        reason=f"Persistent shifted {ss['measured_hz']:.2f} Hz pilot-like line ({ss['offset_percent']:+.3f}% relative to 19 kHz). "
        if ss['hum_reference']:
            reason+=f"Separate {ss['hum_reference']} timing agrees ({ss['hum_offset_percent']:+.3f}%, {ss['hum_sections']} excerpt(s)). "
        if ss['tape_compatible']:
            reason+='Measured tape-compatible alignment or flutter supports a mechanical transfer. '
        reason+='Shifted FM evidence; the line is not decoded multiplex data or proof of reception.'
        add('FM radio',ss['weight'],reason,test='pilot')
        context.append(reason)
    elif not fm_verified and pilot_found:
        pm=pilot.get('metrics') or {}; hz=_number(pm.get('measured_hz')); prom=_number(pm.get('prominence_db'),0)
        nominal_line=hz is not None and abs(hz-19000)<=4
        stable=_number(pm.get('strong_sections'),0)+_number(pm.get('possible_sections'),0)>=2
        residual_ok=residual_pilot and (_number(pm.get('residual_matching_excerpts'),0)>=2 or (_number(pm.get('sampled_sections'),0)==1 and _number(pm.get('residual_matching_frames'),0)>=3))
        shifted=hz is not None and pilot_tier=='corroborated_shifted' and _number(pm.get('strong_sections'),0)>=2
        single_residual=residual_pilot and _number(pm.get('residual_matching_excerpts'),0)==1 and _number(pm.get('residual_matching_frames'),0)>=6 and _number(pm.get('residual_tested_frames'),0)>0 and _number(pm.get('residual_matching_frames'),0)>=.75*_number(pm.get('residual_tested_frames'),0)
        single_standard=pilot_tier not in ('unqualified_trace','persistent_faint_trace') and not residual_pilot and _number(pm.get('strong_sections'),0)==1 and prom>=18
        if (nominal_line and prom>=12 and (stable or residual_ok or single_residual or single_standard)) or shifted:
            weight=1.5 if residual_ok or shifted else 2. if stable else .5
            if fm_gate:weight+=.5
            add('FM radio',weight,'Persistent weak pilot-like line at %.2f Hz; limited FM evidence, not multiplex confirmation.'%hz,test='pilot')
    trace=(pilot.get('metrics') or {}).get('extended_trace_scan') or {}
    faint_trace=bool((pilot.get('metrics') or {}).get('pilot_tier')=='persistent_faint_trace' and trace.get('qualified') and trace.get('matched',0)>=3)
    if faint_trace and not fm_verified:
        weight=.5 if trace.get('level_dbfs',-200)<-135 else 1.
        if fm_gate:weight+=.5
        # Do not give a numerical-floor trace the same independence as a pilot.
        add('FM radio',weight,'Persistent near-19 kHz trace in separate native-rate excerpts; low-weight tentative clue, codec/electronic residue remains possible.', 'weak',test='pilot')
    # Weak TV findings require a measured, persistent, near-nominal line.
    if tv_found and not tv_strong:
        contributions['TV / Video signal']=[]
        tm=broadcast.get('metrics') or {}; hz=_number(tm.get('measured_hz')); prom=_number(tm.get('prominence_db'),0)
        n=_number(tm.get('matching_sections'),0); span=_number(tm.get('frequency_span_hz'),999)
        if hz is not None and min(abs(hz-x) for x in (15625.,15734.26))<=4 and ((n>=2 and span<=3 and prom>=16) or (n>=1 and prom>=22 and span<=3) or (_number(tm.get('persistent_frames'),0)>=3 and prom>=24)):
            add('TV / Video signal',(.25 if tv_relative is not None and tv_relative < -95 else .5) if tv_very_faint else 1.5 if n>=2 and prom>=14 else .5,'Weak near-standard TV scan line; limited evidence of TV-related equipment.'+ (f' Very faint relative level ({tv_relative:.1f} dB/Hz relative to signal power).' if tv_very_faint else ''), 'weak',test='tv')
        else:context.append('A weak or shifted TV-like tone without sufficient measured persistence remains unscored.')

    # Every qualified digital measurement is considered even if an analogue
    # or broadcast clue is present. A lone digital-compatible property is weak;
    # independent corroboration unlocks its full budget. Related spectral
    # findings share one budget, not separate votes.
    digital_checks=digital_origin_evidence(response,metadata,stereo,phase,wow,hiss,analog)
    qualified=[v for v in digital_checks if v['qualified']]
    spectral=[v for v in qualified if v['test'] in ('digital_highs','digital_filter')]
    distinct=[v for v in qualified if v['test'] not in ('digital_highs','digital_filter')]
    if spectral and any(v['test'] in ('digital_lines','digital_rhythm','digital_repeats') for v in distinct):distinct.append(max(spectral,key=lambda v:v['available_points']))
    # Clean quiet-band measurements plus wide programme are modest evidence
    # even without clock-stable musical notes; retain as a tentative lead.
    clean_wide_only=bool(not any(v['test'] in ('digital_lines','digital_rhythm','digital_repeats') for v in distinct) and any(v['test']=='digital_floor' for v in distinct) and any(v['test']=='digital_highs' for v in spectral))
    if clean_wide_only:distinct.append(next(v for v in spectral if v['test']=='digital_highs'))
    corroborated=len({TEST_FAMILY[v['test']] for v in distinct})>=2 and any(v['test'] in ('digital_highs','digital_floor','digital_lines','digital_rhythm','digital_repeats') for v in distinct)
    applied={v['test'] for v in distinct}
    for v in digital_checks:
        # Full strength digital clues can use up to 12 points across four
        # families; an isolated/uncorroborated clue gets a quarter of that.
        v['available_points']=min(v['available_points']*2,FAMILY_BUDGETS['Digital source'][TEST_FAMILY[v['test']]])
        v['applied_points']=round(v['available_points']*(.35 if clean_wide_only else 1 if corroborated else .8 if v['test']=='digital_lines' else .5 if v['test'] in ('digital_rhythm','digital_repeats') else .25),2) if v['test'] in applied else 0.
        if v['applied_points']:
            add('Digital source',v['applied_points'],v['reason'],test=v['test'])
    digital_note=('Measured digital-compatible properties agree; they do not establish a digital original.' if corroborated else
                  'Isolated digital-compatible measurements earn limited credit. Missing measurements and storage format alone earn none.')
    if qualified:context.append(digital_note)
    # Fractional tier: measured near-misses, not missing data or failed quality
    # controls. No second vote for a test already awarded positive points.
    def weak(which,test,weight,reason):
        if not any(e['test']==test and e['points']>0 for e in contributions[which]):
            add(which,weight,reason,'weak',test=test)
    V,T,F,A,D='Vinyl / Record','Cassette / Tape','FM radio','AM radio','Digital source'
    # Impulsive noise, quiet broadband floor, and low-frequency rumble.
    surfsecs=(analog.get('surface') or {}).get('sections',[])
    quiet_imp=sum(_number(v.get('quiet_clicks'),0) for v in surfsecs if v.get('irregular'))
    quiet_frames=sum(_number(v.get('quiet_frames'),0) for v in surfsecs if v.get('irregular'))
    if quiet_imp>=2 and quiet_frames>=1:
        weak(V,'crackle',.65 if quiet_imp>=4 else .35,f'{int(quiet_imp)} irregular quiet-passage impulses; weak disc-surface clue.')
    for v in (analog.get('hiss') or {}).get('sections',[]):
        if (v.get('usable') and _number(v.get('floor_frames'),0)>=2 and
            .55<=_number(v.get('flatness'),0) and -86<=_number(v.get('noise_dbfs'),-999)<=-28 and _number(v.get('spread_db'),999)<=5):
            weak(T,'hiss',.9,'A short, reasonably stable broadband floor gives weak tape support.')
            weak(V,'hiss',.35,'A short broadband floor can also occur in disc transfers.');break
    if not hiss_found and any((v.get('under_music') or {}).get('candidate') for v in (analog.get('hiss') or {}).get('sections',[])):
        weak(T,'hiss',.65,'Repeated broadband lower-envelope noise beneath programme audio; tentative hiss-like bed.')
        weak(V,'hiss',.5,'The same noise bed is compatible with a record transfer.')
    if any(_number(v.get('tested'),0)>=3 and _number(v.get('persistent'),0)>=2 and _number(v.get('persistent'),0)>=.5*_number(v.get('tested'),0) for v in ru.get('sections',[])):
        weak(V,'rumble',.25,'Elevated low-frequency energy in some measured frames; weak rumble clue.')
    # Nonstandard candidate must still pass rhythm screening and lie well away
    # from record speeds. A weak single excerpt cannot identify a medium.
    for v in transport.get('cassette_visual_candidates',[]):
        fit=event if v['kind']=='bursts' else texture
        bpm=_number((rotation.get('musical_tempo') or {}).get('metrics',{}).get('bpm'))
        candidate_tempo=bool(bpm and (rotation.get('musical_tempo') or {}).get('certainty')=='Possible' and any(abs(v['rpm']/(bpm*q)-1)<=.025 for q in (.25,1/3,.5,2/3,.75,1.,4/3,1.5,2.)))
        if v.get('harmonic_alternative') and not candidate_tempo and not valid_rotation and not disc_crackle:
            preferred=transport.get('harmonic_preference')
            if preferred:
                weak(T,'mechanical_rotation',.65,f"Preferred tentative {preferred['rpm']:.2f} RPM harmonic group: noise bursts and texture agree; related to {preferred['anchor']['rpm']:.2f} RPM. One capped timing clue, not independent proof of tape.")
            else:
                weak(T,'mechanical_rotation',.65 if v['matched']>=2 else .5,f"Measured {v['rpm']:.2f} RPM alternative in {int(v['matched'])}/{int(v['tested'])} excerpts is harmonically related to {v['related_to_rpm']:.2f} RPM; a possible tape mechanism, not an independent rotation confirmation.")
            break
        if not v.get('harmonic_alternative') and not candidate_tempo and not transport.get('tempo_related') and min(abs(v['rpm']/x-1) for x in RECORD_SPEEDS)>.075 and not fit.get('ambiguous') and not valid_rotation and not disc_crackle:
            weak(T,'mechanical_rotation',.5 if v['matched']>=2 else .3,f"Tentative {v['rpm']:.2f} RPM noise fit in {int(v['matched'])}/{int(v['tested'])} excerpts; limited cassette-mechanism support.");break
    if not valid_rotation and not transport.get('harmonic_preference') and not (agreement.get('conflicting_pairs') or agreement.get('harmonic_pairs')):
        # Single historical-speed texture is only a tentative lead when a separate low-frequency clue exists.
        if not any(c['points']>0 and c['test']=='rotation' for c in contributions[V]) and not transport.get('tempo_related') and any(c['points']>0 and c['test']=='rumble' for c in contributions[V]):
            candidates=[v for sec in rotation.get('rotation_noise_trials',[]) for v in sec.get('candidates',[]) if 75<=_number(v.get('rpm'),0)<=84 and _number(v.get('correlation'),0)>=.09 and _number(v.get('second_turn_correlation'),0)>=.08 and abs(_number(v.get('music_correlation'),1))<=.1 and not v.get('rhythm_like')]
            if candidates:
                lead=max(candidates,key=lambda v:v.get('score',0));weak(V,'rotation',.5,f"Weak historical-speed noise repetition at {lead['rpm']:.2f} RPM accompanies independently measured low-frequency rumble; tentative disc clue only.")
        for fit in (event,texture):
            if (record_speed_nominal(fit.get('measured_rpm')) is not None and fit.get('certainty') in USABLE and not fit.get('rhythm_like') and not fit.get('ambiguous') and _number(fit.get('matched_sections'),0)>=2 and _number(fit.get('matched_sections'),0)>=.5*_number(fit.get('tested_sections'),999)):
                weak(V,'rotation',.5 if fit is event else .3,'Repeated near-standard record timing, without confirmed clicks or independent disc evidence.');break
    dp_events=(analog.get('dropouts') or {}).get('events',[])
    if drops==1 or len(dp_events)==1:weak(T,'dropouts',.35,'One measured short interruption; weak tape clue.')
    if (analog.get('treble') or {}).get('weak_events'):
        weak(T,'treble',.6 if len(analog['treble']['weak_events'])>=2 else .35,f"{len(analog['treble']['weak_events'])} modest treble-only loss candidate(s), up to {max(_number(v.get('loss_db'),0) for v in analog['treble']['weak_events']):.1f} dB, with stable lower-band sound; weak tape-contact clue.")
    if not musical_wow and wobble_cents is not None and .06<=wobble_cents<=12 and wobble_rate is not None and .3<=wobble_rate<=25 and _number(wm.get('prominence_db'),0)>=4.5 and wow.get('certainty')!='Not measurable' and _number(wm.get('tone_hz'),_number(wm.get('nominal_hz'),0))>0:
        weak(T,'wow',.5,'Small periodic variation in a tracked reference tone; weak transport clue.')
    if not alignment_supported and any(_number(v.get('accepted'),0)>=3 and _number(v.get('shifted'),0)>=2 and _number(v.get('span_ms'),0)>=.08 for v in al.get('sections',[])):
        weak(T,'alignment',.7,'Several coherent shifted channel frames; tentative tape-head alignment clue.')
    if not response.get('sample_rate_limited') and not codec_limited and not fm_gate and n_response and gradual_count>=1 and cutoff_type=='Spectral reach only' and ('Limited highs' in bw or 'Narrow range' in bw):
        weak(T,'bandwidth',.5,'A smooth treble decline in some excerpts is weakly tape-compatible.')
    # Abrupt narrow bandwidth is a restricted recording-chain clue, not proof
    # of tape. Give only fractional credit, and only for a measured edge below
    # the sample/declared codec ceiling. It is never a standalone stage gate.
    declared=_number(response.get('encoder_lowpass_khz'),_number((metadata.get('encoder_filter') or {}).get('encoder_lowpass_khz')))
    if (not response.get('sample_rate_limited') and cutoff is not None and 3<=cutoff<=10.5 and
        am_sharp and nyq>=cutoff+1.5 and (declared is None or declared>cutoff+1.5) and not low_bit
        and any(c['points']>0 and c['test'] in ('mechanical_rotation','alignment','wow','treble','dropouts','tape_corroboration') for c in contributions[T])):
        weak(T,'bandwidth',1.0,'A repeatable restricted-bandwidth edge below the stored sampling/declared filter ceiling is compatible with a limited-bandwidth copying chain, including tape or radio; not medium-specific.')
    # Weak broadcast bandwidth: do not reward codec/sample-rate ceilings or
    # ignore strong incompatible programme content. One measured edge is enough
    # for a small clue, but the prior strong-edge and verified FM rules remain.
    edge=_number(response.get('fm_edge_khz')); edge_drop=_number(response.get('fm_edge_drop_db'),0); sharp=_number(response.get('sharp_sections'),0)
    opposing=any(e['test']=='bandwidth' and e['points']<0 for e in contributions[F])
    if edge is not None and 14<=edge<=16.5 and edge_drop>=18 and sharp>=1 and n_response>=sharp and _number(response.get('nyquist_khz'),0)>=edge+1.5 and not response.get('sample_rate_limited') and not opposing:
        _,_,category=_fm_codec_weight(edge,response,metadata)
        weak(F,'bandwidth',.25 if category in ('encoder_match','codec_band_match') else .5 if category=='codec_adaptive' else .75 if sharp>=2 else .4,f'{edge:.2f} kHz edge, {edge_drop:.1f} dB decline in {int(sharp)}/{int(n_response)} excerpts; weak FM-compatible filtering.')
    # Persistent noise and filter observations are a separate, tentative-only
    # route, not a replacement for multiplex detection or ordinary FM gates.
    # Require a steep repeated edge; do not treat the shelf as wideband music,
    # waive existing contradictions, or award new points for a known encoder.
    shelf=response.get('stationary_upper_screen') or {}
    whole_notch=notch_metrics.get('whole_file_notch') or {}
    strong_stationary=bool(shelf.get('qualified') and _number(shelf.get('level_spread_db'),999)<=1.0
        and _number(shelf.get('flatness'),0)>=.9 and _number(shelf.get('matching_blocks'),0)>=.85*_number(shelf.get('usable_blocks'),999))
    separate_filter=bool(fm_gate and edge is not None and 14.5<=edge<=16.5 and edge_drop>=45
        and n_response>=2 and sharp==n_response and not opposing and not response.get('sample_rate_limited')
        and not (response.get('codec_fingerprint') or {}).get('adaptive_codec_candidate')
        and fm_codec_category not in ('encoder_match','codec_adaptive'))
    persistent_dip=bool(ndr_found and notch_in_band and whole_notch.get('qualified'))
    # For a codec-shaped cutoff, require the independently observed 10 kHz
    # depression or exceptionally stationary shelf. Both remain ambiguous.
    tentative_spectral_fm=bool(not fm_verified and not pilot_found and not rds_real and separate_filter
        and not (valid_rotation or strong_disc or disc_crackle)
        and (persistent_dip or strong_stationary or (shelf.get('qualified') and fm_codec_category in ('earlier_filter','earlier_filter_band_match','not_applicable'))))
    if tentative_spectral_fm:
        if persistent_dip:
            weak(F,'notch',.25,'Persistent whole-recording 10 kHz depression accompanies a steep FM-compatible edge. The filters may share a cause; not station or reception proof.')
        if shelf.get('qualified') and not any(c['test']=='fm_reception' and c['points']>0 for c in contributions[F]):
            weak(F,'stationary_upper',.5 if not persistent_dip else .25,
                f"A persistent noise-like 13–15 kHz shelf varies {shelf['level_spread_db']:.2f} dB in five-second blocks despite changing programme. The edge is broadcast-compatible, but tape hiss, equalization and lossy encoding can imitate these clues; tentative only.")
        context.append('Tentative FM-compatible filter/noise combination; no reception-specific pilot or decoded RDS. A codec or other filtering/noise process can explain the measurements.')
    if not broad_am and not rds_real and (mono or near_mono) and cutoff is not None and 2<=cutoff<=10.5 and nyq>=cutoff+1.5 and not response.get('sample_rate_limited') and am_count>=1 and am_drop is not None and am_drop>=10:
        weak(A,'bandwidth',.4 if low_bit else .75,'A measured narrow-band edge in mono or near-mono audio; weak AM-compatible filtering.')
    # Near-miss technical fingerprints retain shape/persistence checks.
    pm=pilot.get('metrics') or {}; hz=_number(pm.get('measured_hz')); prom=_number(pm.get('prominence_db'),0)
    matches=_number(pm.get('strong_sections'),0)+_number(pm.get('possible_sections'),0)
    if not rds_real and pm.get('pilot_tier') not in ('unqualified_trace','persistent_faint_trace') and hz is not None and abs(hz-19000)<=4 and prom>=10 and matches>=2 and _number(pm.get('relative_db'),-90)>=-100:
        weak(F,'pilot',.75,'A weak, repeated near-19 kHz line; tentative FM pilot evidence.')
    # The dedicated notch detector owns qualification. Rejected troughs
    # remain diagnostic only; never resurrect them through weak scoring.
    if notch_in_band and not rds_real and ndr_found and fm_gate and _number(notch_metrics.get('notch_depth_db'),0)>=4.5:
        depth=_number(notch_metrics.get('notch_depth_db'),0)
        nc=_number(notch_metrics.get('notch_sections'),0); nt=_number(notch_metrics.get('notch_tested_sections'),0)
        deep_repeated_notch=bool(depth>=10 and nc>=2 and nt>=2 and nc>=math.ceil(2*nt/3))
        weak(F,'notch',1.0 if deep_repeated_notch and shifted_support else .35,
             'Exceptionally deep persistent 10 kHz dip corroborates a shifted pilot; filtering alone is not diagnostic.' if deep_repeated_notch and shifted_support else 'A qualified repeated 10 kHz dip accompanies an FM-compatible edge; weak corroboration.')
    if not rds_real and fm_gate and not opposing and not polarity_suspected(phase) and _number(((bandwidth.get('fm_reception') or {}).get('metrics') or {}).get('candidate_excerpts'),0)>=1:
        weak(F,'fm_reception',.35,'Measured stereo-difference noise accompanies FM-like bandwidth.')
    if am_gate and not rds_real and any(v.get('nominal_hz') in (9000,10000) and (v.get('type')=='tone' or (v.get('type')=='notch' and (v.get('nominal_hz')==9000 or ndr_found))) and _number(v.get('frames'),0)>=2 and _number(v.get('persistence_percent'),0)>=45 and _number(v.get('prominence_db'),0)>=12 for v in features):
        weak(A,'am_whistle',.35,'Weak recurring AM-compatible whistle/filter candidate.')
    # Digital near-misses are a separate low tier and do not unlock the full
    # corroborated digital budget. Require actual programme or quiet samples.
    fs=response.get('excerpt_measurements') or []
    weak_high=[v for v in fs if v.get('broad_high_content') and not v.get('upper_noise_like') and _number(v.get('upper_mid_correlation'),0)>=.25 and _number(v.get('upper_variation_db'),0)>=2.5]
    if weak_high and any(e['points']>0 and e['test'] in ('digital_lines','digital_rhythm','digital_repeats') for e in contributions[D]):
        weak(D,'digital_highs',.65,f'{len(weak_high)}/{len(fs)} excerpts contain programme-like upper-band energy at the weaker threshold; limited digital-compatible support.')
    # Wideband musical content need not track the midrange: distinct
    # instruments and filtered synthesizers can have independent envelopes.
    # Require repeatable, varied, non-noise-like energy plus musical precision.
    precise_notes=bool(precision.get('qualifying_line_excerpts',0) or precision.get('short_line_excerpts',0)
        or precision.get('precise_rhythm') or precision.get('local_precise_rhythm') or precision.get('waveform_excerpts',0))
    structured_high=[v for v in fs if v.get('broad_high_content') and not v.get('upper_noise_like')
        and not v.get('upper_stationary') and _number(v.get('upper_flatness'),1)<=.35
        and _number(v.get('upper_variation_db'),0)>=10]
    structured_high_lead=bool(precise_notes and len(structured_high)>=max(2,math.ceil(len(fs)/2)) and not any(c['test']=='digital_highs' and c['points']>0 for c in contributions[D]))
    if structured_high_lead:
        weak(D,'digital_highs',.85,f'{len(structured_high)}/{len(fs)} excerpts have substantially varying, non-noise-like upper-band content, independent of midrange level. Together with precise musical structure, a tentative digital-compatible path; wideband analogue recordings remain possible.')
    modulated_high=[v for v in fs if v.get('broad_high_content') and not v.get('upper_noise_like')
        and not v.get('upper_stationary') and _number(v.get('upper_variation_db'),0)>=9
        and _number(v.get('upper_mid_correlation'),0)>=.55
        and _number(v.get('upper_flatness'),1)<=.60]
    modulated_high_lead=bool(precision.get('qualifying_line_excerpts',0)>=1 and len(modulated_high)>=max(2,math.ceil(len(fs)*2/3))
        and not any(c['test']=='digital_highs' and c['points']>0 for c in contributions[D]))
    if modulated_high_lead:
        weak(D,'digital_highs',.85,f'{len(modulated_high)}/{len(fs)} excerpts show substantial, changing upper-band programme tracking midrange modulation; stable musical structure adds a separate tentative digital-compatible clue. Clean analogue transfers may also satisfy these measurements.')
    # A stored low-pass at 17–18 kHz prevents the ordinary 18–20 kHz
    # programme test. Measure the remaining upper band, not the existence
    # of the codec edge; require independent stable musical lines and enough
    # programme above ordinary FM bandwidth. Never count this twice.
    prefilter_high=[v for v in fs if 17.25<=_number(v.get('extended_edge_khz'),0)<=18.
        and _number(v.get('extended_edge_drop_db'),0)>=35
        and _number(v.get('range_khz'),0)>=17.5
        and not v.get('above_fm_noise_like') and not v.get('above_fm_stationary')
        and _number(v.get('above_fm_db_relative'),-999)>=-37
        and _number(v.get('above_12_db_relative'),-999)>=-22
        and _number(v.get('pre_edge_decay_db'),999)<=14]
    prefilter_digital_lead=bool(precision.get('qualifying_line_excerpts',0)>=1
        and len(prefilter_high)>=max(2,math.ceil(len(fs)*2/3))
        and not any(c['test']=='digital_highs' and c['points']>0 for c in contributions[D])
        and not (valid_rotation or strong_disc or disc_crackle or alignment_supported or rds_real
                 or fm_verified or (hiss_found and wobble_good)))
    if prefilter_digital_lead:
        weak(D,'digital_highs',.85,f'{len(prefilter_high)}/{len(fs)} measured excerpts retain substantial programme-like energy above the usual FM audio band below a steep 17–18 kHz cutoff. Together with precise musical lines this is a tentative digital-compatible clue; the encoder cutoff itself is not source evidence and a clean analogue transfer remains possible.')
    # In clean quiet passages even a detectable noise floor may be very low.
    # Verify that a separate interpartial measurement agrees within each block.
    clean_blocks=[]
    for sec in (analog.get('hiss') or {}).get('sections',[]):
        ip=(sec.get('under_music') or {}).get('interpartial_floor') or {}
        if (sec.get('usable') and not sec.get('adaptive_band') and _number(sec.get('quiet_frames'),0)>=2
            and -120<_number(sec.get('noise_dbfs'),999)<=-80 and _number(sec.get('flatness'),0)>=.65
            and -120<_number(ip.get('level_dbfs'),999)<=-78 and _number(ip.get('flatness'),0)>=.65
            and _number(ip.get('matching_blocks'),0)>=5 and _number(ip.get('programme_span_db'),0)>=6):
            if all(abs(_number(sec.get('start'),0)-_number(v.get('start'),0))>=25 for v in clean_blocks):
                clean_blocks.append(sec)
    clean_floor_lead=bool(precise_notes and len(clean_blocks)>=2 and not any(c['test']=='digital_floor' and c['points']>0 for c in contributions[D]))
    if clean_floor_lead:
        weak(D,'digital_floor',.85,f'{len(clean_blocks)} separated sections have very low non-silent upper-midrange quiet energy and consistent interpartial floors. Limited clean-source clue alongside musical precision; gain, microphone distance and clean or restored analogue transfers can also explain it.')
    quietvals=[_number(v.get('noise_dbfs')) for sec in (analog.get('hiss') or {}).get('sections',[]) if sec.get('usable') and not sec.get('adaptive_band') for v in sec.get('quiet_readings',[])]
    quietvals=[v for v in quietvals if v is not None and v>-120]
    if len(quietvals)>=3 and sum(v<=-68 for v in quietvals)>=.67*len(quietvals) and not hiss_found:
        weak(D,'digital_floor',.65,f'{sum(v<=-68 for v in quietvals)}/{len(quietvals)} non-silent quiet readings at or below −68 dBFS; weak clean-source clue.')
    if not musical_wow and wow.get('result')=='No clear wobble' and wobble_cents is not None and wobble_cents<=.65 and any(_number(v.get('nominal_hz'),0)>0 and v.get('result')=='No clear wobble' and _number(v.get('rms_cents'),999)<=.65 for v in (analog.get('wow') or {}).get('sections',[])):
        weak(D,'digital_stability',.4,'A measured stable reference tone gives limited digital-compatible support.')
    pm=phase.get('metrics') or {}; sm=stereo.get('metrics') or {}; co=_number(sm.get('median_correlation')); ac=_number(pm.get('aligned_corr')); bal=_number(pm.get('level_difference_db')); bands=[_number(v) for v in (pm.get('band_corr') or {}).values()]
    if metadata.get('channels')==2 and stereo.get('result')=='Stereo' and phase.get('result')=='Distinct stereo channels' and _number(pm.get('sampled_sections'),0)>=1 and co is not None and abs(co)<=.25 and ac is not None and abs(ac)<=.3 and bal is not None and abs(bal)<=6 and len(bands)>=3 and all(v is not None and abs(v)<=.35 for v in bands) and not alignment_supported:
        weak(D,'digital_stereo',.35,'Balanced distinct stereo across measured frequency bands; weak digital-compatible clue.')
    codec=str(metadata.get('codec','')).lower()
    if (codec.startswith('pcm_') or codec in ('flac','alac','wavpack','ape')) and not response.get('sample_rate_limited') and not response.get('encoder_lowpass_khz') and _number(response.get('nyquist_khz'),0)>=21 and not any(e['test']=='digital_highs' and e['points']>0 for e in contributions[D]) and any(18<=_number(v.get('extended_edge_khz'),0)<=19.5 and _number(v.get('extended_edge_drop_db'),0)>=22 for v in fs):
        weak(D,'digital_filter',.4,'Measured upper-band filter below the lossless file ceiling; weak digital-processing clue.')
    if precision.get('local_precise_rhythm') or precision.get('short_clocked_rhythm'):
        weak(D,'digital_rhythm',1.2,'A well-populated musical beat grid in one excerpt has very low timing error; tentative sequenced-production clue.')
    if precision.get('qualifying_line_excerpts',0)>=1:
        weak(D,'digital_lines',.65,'Multiple stable musical spectral lines in one excerpt; tentative precision clue.')
    if precision.get('short_line_excerpts',0)>=1:
        weak(D,'digital_lines',.50,'Multiple stable shorter musical notes; limited precision evidence.')
    if precision.get('waveform_excerpts',0)>=1:
        weak(D,'digital_repeats',1.2,'At least four measured broadband attacks match a common waveform template; possible sampled production.')
    # Shared musical pitch modulation is a weak transport clue only when
    # independently repeated and corroborated by another physical measurement.
    if precision.get('shared_pitch_excerpts',0)>=2 and (hiss_found or variable or fixed or len(treble_events)>=2):
        weak(T,'wow',.75,'Overlapping non-harmonically related musical ridges share small pitch fluctuations in multiple excerpts; possible common transport modulation.')
    # A cutoff and a shallow 10 kHz dip can both be consequences of the
    # same filtering/encoding. They do not independently identify FM.
    if not pilot_found and not rds_real:
        depth=_number(notch_metrics.get('notch_depth_db'),0)
        if depth<5 or fm_codec_category in ('encoder_match','codec_band_match','codec_adaptive'):
            for c in contributions[F]:
                if c['test']=='notch' and c['points']>0:
                    c['points']=min(c['points'],.25)
                    c['reason']+=' Reduced weight: shallow or codec-compatible filtering, not independent FM evidence.'
    # With measured precise music or repeated templates, do not count generic
    # bass and programme interruption as strong analogue evidence. Keep them
    # visible, and never suppress confirmed disc or independent tape signatures.
    precision_music=bool(precision.get('qualifying_line_excerpts',0) or precision.get('precise_rhythm') or precision.get('local_precise_rhythm') or precision.get('waveform_excerpts',0))
    physical_tape=bool(variable or fixed or wobble_good or transport.get('pitch_match') or transport.get('drift') or transport.get('periodic_treble_losses') or hiss_found)
    if precision_music and not (valid_rotation or disc_crackle or len(resonance)>=2):
        for c in contributions[V]:
            if c['test']=='rumble' and c['points']>0:
                c['points']=min(c['points'],.25);c['reason']+=' Precise musical content makes synthesizer bass a plausible explanation.'
    if not (variable or fixed or wobble_good or transport.get('pitch_match') or transport.get('drift') or transport.get('periodic_treble_losses') or treble_events):
        mechanical=[c for c in contributions[T] if c['test']=='mechanical_rotation' and c['points']>0]
        total=sum(c['points'] for c in mechanical)
        if total>1:
            for c in mechanical:c['points']*=1/total;c['reason']+=' Noise-only mechanical evidence capped at one point without transport corroboration.'
    # Full-band cuts are common in editing, music and damaged discs too.
    # Hiss or another loss from the same detector family is not independent
    # transport corroboration. Keep the measurement, but cap its weight.
    dropout_transport=bool(variable or fixed or alignment_supported or wobble_good
        or transport.get('pitch_match') or transport.get('drift')
        or transport.get('periodic_treble_losses') or len(treble_events)>=2)
    if not dropout_transport:
        for c in contributions[T]:
            if c['test']=='dropouts' and c['points']>0:
                c['points']=min(c['points'],.6 if drops>=2 else .35)
                c['reason']+=' Limited weight without separate transport evidence: edits, musical pauses and disc damage can also cause interruptions.'
    if not physical_tape:
        for c in contributions[T]:
            if c['points']<=0:continue
            if c['test']=='dropouts' and (precision_music or (dp_events and all(_number(v.get('floor_dbfs'),0)<=-100 for v in dp_events))):
                c['points']*=.25;c['reason']+=' Musical interruptions or digital editing may explain these uncorroborated losses.'
            if c['test']=='mechanical_rotation' and precision_music:
                c['points']*=.35;c['reason']+=' Precise musical production can generate repeating noise; no independent transport corroboration.'
    if not (valid_rotation or strong_disc or event_valid or texture_valid) and len(tape_families)>=2:
        for c in contributions[V]:
            if c['test']=='crackle' and c['points']>0:
                c['points']*=.6;c['reason']+=' Distinct tape-compatible defects reduce the specificity of unvalidated crackle.'
    # Generic impulsive noise can arise on tape, discs, or in electronics.
    # Preserve its measured contribution, but reduce specificity without a
    # separately measured disc rotation or resonant mechanical signature.
    # Require repeated independent excerpts and second-turn noise correlation
    # when using a weaker crackle finding as corroboration.
    clean_texture=bool(surface.get('certainty') in USABLE and 'crackle' in s and not s.startswith('no ')
        and record_speed_nominal(texture.get('measured_rpm')) is not None and not texture.get('ambiguous')
        and not agreement.get('conflicting_pairs') and not agreement.get('harmonic_pairs')
        and not transport.get('tempo_related')
        and sum(_number(v.get('correlation'),0)>=.19 and _number(v.get('second_turn_correlation'),0)>=.09
                and abs(_number(v.get('music_correlation'),1))<=.20 and not v.get('rhythm_like') for v in texture.get('excerpts',[]))>=2)
    if clean_texture:
        existing=sum(c['points'] for c in contributions[V] if c['test']=='rotation' and c['points']>0)
        if existing<2.:add(V,2.-existing,'Near-standard rotation repeats in two excerpts, including a second turn, independently of weak crackle; noise timing is tentative.',test='rotation')
    disc_motion=bool(valid_rotation or event_valid or texture_valid or clean_texture or
                     any(c['test']=='rotation' and c['points']>=1.5 for c in contributions[V]))
    disc_resonance=any(c['test']=='rumble' and c['points']>=.8 for c in contributions[V]) or vertical_weight>=1.5
    if not (variable or fixed or alignment_supported or wobble_good or treble_events or transport.get('pitch_match') or transport.get('drift') or transport.get('periodic_treble_losses')):
        for c in contributions[T]:
            if c['test']=='mechanical_rotation' and c['points']>0:
                c['points']=min(c['points'],.25);c['reason']+=' Nonstandard noise timing without independent transport evidence is not a tape signature.'
    # A rejected musical click fit is evidence of a confounder, not an
    # independent disc signature. Keep measured noise, but do not allow
    # ordinary bass and unvalidated percussion/crackle to resurrect the fit.
    if rotation.get('rhythm_rejected_fits') and not disc_motion and vertical_weight<1.5 and len(resonance)<2:
        disc_resonance=False
        for c in contributions[V]:
            if c['test']=='rumble' and c['points']>0:
                c['points']=min(c['points'],.15)
                c['reason']+=' Reduced specificity after a musical timing fit was rejected.'
    quiet_disc_specific=bool(quiet_disc_lead and not alignment_supported and not (dropout_transport and len(tape_families)>=2))
    if not disc_motion and not disc_resonance:
        for c in contributions[V]:
            if c['test']=='crackle' and c['points']>0:
                if quiet_disc_specific:
                    c['points']=min(c['points']*.85,5.5)
                    c['reason']+=' Repeated irregular quiet-passage crackle strengthens the disc interpretation; other impulsive noise remains possible.'
                else:
                    c['points']=min(c['points']*.55,2.5)
                    c['reason']+=' Uncorroborated impulsive texture is not uniquely disc noise.'
    # Independent full-file surface screening replaces the discounted
    # excerpt crackle contribution; never sum two votes for the same clicks.
    scan=analog.get('surface_scan') or {}
    surface_grade=int(_number(scan.get('grade'),0))
    if precision.get('music_dominated_clicks'):
        surface_grade=min(surface_grade,2)
    # Impulsive reception noise and a repetitive noise envelope can be
    # correlated artifacts of one broadcast, not independent evidence of a
    # disc. Preserve prior physical signatures and all measured raw counts.
    if fm_verified and 2<=surface_grade<=3 and not (valid_rotation or strong_disc or disc_resonance or quiet_disc_specific):
        surface_grade=1
        context.append('Full-recording impulses remain visible, but moderate crackle without an independent physical disc signature may reflect FM reception noise; no extra record-origin credit.')
    # Sparse isolated clicks across separate quiet passages may fail a
    # granular-density gate even when they are measurable outside musical
    # attacks. Treat these as tentative surface evidence, not a new RPM test.
    sparse_blocks=[v for v in scan.get('sections',[]) if _number(v.get('quiet_off_onset_events'),0)>=2
        and -84<=_number(v.get('granular_quiet_median_dbfs'),-999)<=-15
        and _number(v.get('granular_quiet_seconds'),0)>=.35]
    sparse_count=sum(_number(v.get('quiet_off_onset_events'),0) for v in sparse_blocks)
    repeated_surface=len(sparse_blocks)>=2 and sparse_count>=6
    dense_local_surface=any(_number(v.get('quiet_off_onset_events'),0)>=24
        and _number(v.get('granular_frames'),0)>=3 and _number(v.get('granular_quiet_seconds'),0)>=1. for v in sparse_blocks)
    sparse_surface_lead=bool(surface_grade<2 and (repeated_surface or dense_local_surface)
        and not precision.get('music_dominated_clicks') and not fm_verified
        and not any(c['test']=='am_stereo' and c['points']>=.75 for c in contributions[A])
        and not (alignment_supported and (variable>=2 or len(tape_families)>=2)))
    restricted_impulse_shape=bool(0<sr<=16000 and (mono or near_mono)
        and not (disc_motion or disc_resonance or strong_disc))
    if restricted_impulse_shape:
        surface_grade=min(surface_grade,1)
        sparse_surface_lead=False
        quiet_disc_specific=False
        quiet_disc_lead=False
    if sparse_surface_lead:surface_grade=2
    scanned_disc=bool(surface_grade>=3)
    if surface_grade>=2:
        target=1.65 if sparse_surface_lead else {2:1.5,3:2.5,4:3.6}[min(4,surface_grade)]
        raw=target/TEST_SCALE[(V,'crackle')]
        old=[c for c in contributions[V] if c['test']=='crackle' and c['points']>0]
        if sum(c['points'] for c in old)<raw:
            contributions[V][:]=[c for c in contributions[V] if c not in old]
            if sparse_surface_lead:
                add(V,raw,f'{int(sparse_count)} short off-onset impulses in {len(sparse_blocks)} qualifying quiet blocks; '+('distributed across separate passages' if repeated_surface else 'a concentrated cluster of independent short impulses')+'. Tentative disc-surface clue, not proof of groove material, RPM or a disc rather than other impulsive noise.', 'weak',test='crackle')
            else:
                add(V,raw,f"Full-recording surface screen: {scan.get('events',0)} short broadband impulses; {scan.get('quiet_events',0)} in qualifying quiet passages across {scan.get('qualified_sections',0)} independent blocks; {scan.get('off_onset_quiet_events',0)} away from musical onsets; {scan.get('granular_frames',0)} granular half-second frames. One graded surface contribution replaces overlapping excerpt crackle; no separate RPM claim. Other impulsive interference or added crackle remains possible.", 'support',test='crackle')
        if scanned_disc:quiet_disc_lead=True;quiet_disc_specific=True
    # Hiss is shared by receivers, tape, records and electronic equipment.
    # Preserve useful hiss weighting when separately measured physical clues
    # corroborate it; otherwise cap the diagnostic contribution and do not
    # permit a tape headline based on noise alone.
    tape_physical_lead=any(c['points']>=.3 and c['test'] in ('mechanical_rotation','alignment','wow','treble','tape_corroboration') for c in contributions[T]) or dropout_transport
    if not tape_physical_lead:
        for c in contributions[T]:
            if c['test']=='hiss' and c['points']>0:
                c['points']=min(c['points'],.5)
                c['reason']+=' Hiss alone cannot distinguish tape from receiver or other electronic noise.'
    # A strong earlier filter is a tentative lead only, never independent FM
    # confirmation. Require every measured excerpt, encoder separation, and
    # no matched reference or adaptive compression signature.
    fp=response.get('codec_fingerprint') or {}
    declared=_number(response.get('encoder_lowpass_khz'),_number((metadata.get('encoder_filter') or {}).get('encoder_lowpass_khz')))
    observed=_number(response.get('fm_edge_khz'))
    fm_filter_lead=bool(not fm_verified and fm_gate and 14.5<=fm_cut<=16.0 and fm_drop>=50 and n_response>=2
        and _number(response.get('sharp_sections'),0)==n_response
        and fm_codec_category in ('earlier_filter','earlier_filter_band_match')
        and declared is not None and observed is not None and declared-observed>=2.
        and not response.get('sample_rate_limited') and not fp.get('adaptive_codec_candidate') and not fp.get('reference_matches')
        and not any(c['points']<0 and c['test']=='bandwidth' for c in contributions[F]))
    # A repeated, pronounced notch accompanying a very steep FM-range edge
    # is a useful combined filtering clue, even when encoder provenance is
    # unavailable. Neither proves reception; this route is tentative only.
    fm_combined_filter_lead=bool(not fm_verified and fm_gate and 14.5<=fm_cut<=16.0
        and fm_drop>=45 and n_response>=2 and _number(response.get('sharp_sections'),0)==n_response
        and not response.get('sample_rate_limited') and not fp.get('adaptive_codec_candidate')
        and not fp.get('reference_matches') and fm_codec_category not in ('encoder_match','codec_adaptive')
        and ndr_found and notch_in_band and _number(notch_metrics.get('notch_depth_db'),0)>=5
        and any(c['test']=='notch' and c['points']>0 for c in contributions[F])
        and not any(c['test']=='bandwidth' and c['points']<0 for c in contributions[F]))
    if fm_combined_filter_lead:
        context.append('A pronounced repeated FM-range cutoff and qualified 10 kHz-region dip support tentative FM-compatible filtering. The clues may share a filtering cause; reception and the pilot are unconfirmed.')
    if fm_filter_lead:
        context.append('A very steep, repeatable earlier filter earns a tentative FM lead. A prior encoder or other low-pass filter remains possible; no independent reception signature is established.')
    fm_independent=bool(fm_verified or any(c['points']>=.75 and c['test'] in ('pilot','rds','pilot_notch') and 'native-rate excerpts' not in c['reason'] for c in contributions[F]) or
                        (fm_gate and any(c['points']>=.75 and c['test']=='fm_reception' for c in contributions[F])))
    if not fm_independent and not fm_filter_lead and not fm_combined_filter_lead and any(c['test']=='bandwidth' and c['points']>0 for c in contributions[F]):
        context.append('FM-compatible bandwidth remains a measured possibility; no independent broadcast fingerprint qualifies for the headline.')
    am_independent=bool(am_gate and not fm_verified and any(c['points']>=.75 and c['test'] in ('am_whistle','am_stereo') for c in contributions[A]))
    if not am_independent:
        for c in contributions[A]:
            if c['test']=='bandwidth' and c['points']>0:
                c['points']=min(c['points'],1.0)
                c['reason']+=' Restricted mono bandwidth alone cannot establish AM reception.'
    # A quiet stereo-difference impulse cluster can survive in a nearly
    # mono disc transfer even when the full crackle test is unqualified.
    # This is weak supporting texture, not an independent rotation or a
    # confirmed crackle finding; keep it in the existing surface budget.
    stereo_corr=_number((stereo.get('metrics') or {}).get('stereo_median_corr'),
                        _number((stereo.get('metrics') or {}).get('median_correlation'),0))
    quiet_side_sections=[v for v in (analog.get('surface') or {}).get('sections',[])
        if v.get('granular_channel')=='L-R'
        and _number(v.get('granular_quiet_events'),0)>=4
        and _number(v.get('granular_quiet_frames'),0)>=1
        and _number(v.get('granular_quiet_seconds'),0)>=2
        and _number(v.get('granular_quiet_median_dbfs'),-150)>=-78]
    quiet_side_lead=bool(quiet_side_sections and stereo_corr>=.95
        and not precision.get('music_dominated_clicks') and not alignment_supported
        and not (dropout_transport and len(tape_families)>=2)
        and not any(c['test']=='crackle' and c['points']>0 for c in contributions[V])
        and any(c['test']=='hiss' and c['points']>=1 for c in contributions[V]))
    if quiet_side_lead:
        n_events=sum(v['granular_quiet_events'] for v in quiet_side_sections)
        add(V,.5,f'{n_events} short broadband impulses in quiet stereo-difference passages of a nearly mono signal. Weak disc-compatible texture; other noise or encoding artifacts can imitate it.', 'weak',test='crackle')
    # Repeated small coherent two-band delays can fall below the formal
    # azimuth gate. Count channel behaviour and diffuse noise once each,
    # never as a verified tape defect or as a confirmed mechanical speed.
    from low_fidelity import assess, tentative_leads, subthreshold_alignment
    fidelity=assess(response,analog,phase)
    micro_repeated=[v for v in al.get('sections',[]) if v.get('small_delay_stable')
        and _number(v.get('accepted'),0)>=6 and _number(v.get('accepted'),0)>=.4*_number(v.get('tested'),999)
        and .025<=abs(_number(v.get('median_ms'),0))<.10 and _number(v.get('span_ms'),999)<=.055]
    micro_values=[v['median_ms'] for v in micro_repeated]
    # A highly invariant electronic channel skew is not mechanical evidence.
    # Use the measured within-block variation and between-block drift together.
    stable_offsets=[v for v in al.get('sections',[]) if _number(v.get('accepted'),0)>=8
        and _number(v.get('accepted'),0)>=.4*_number(v.get('tested'),999)
        and .012<=abs(_number(v.get('median_ms'),0))<.10]
    fixed_electronic_skew=bool(len(stable_offsets)>=2
        and all(_number(v.get('span_ms'),999)<=.0015 for v in stable_offsets)
        and max(v['median_ms'] for v in stable_offsets)-min(v['median_ms'] for v in stable_offsets)<=.0015)
    if fixed_electronic_skew:
        context.append('An almost invariant sub-sample channel delay is compatible with fixed electronic skew, not independent evidence of tape-head motion.')
        fidelity['delay']=False
    coherent_micro=bool(not fixed_electronic_skew and len(micro_values)>=2 and min(micro_values)*max(micro_values)>0
        and max(micro_values)-min(micro_values)<=.045)
    weak_repeat=bool(transport.get('qualified_noise_repetition') and not transport.get('tape_noise_conflict')
        and not transport.get('tempo_related') and not precision.get('music_dominated_clicks')
        and any(c['test']=='mechanical_rotation' and c['points']>=.25 for c in contributions[T]))
    weak_tape_cluster=bool(coherent_micro and fidelity['diffuse_noise'] and weak_repeat
        and not (valid_rotation or strong_disc or quiet_disc_specific))
    if weak_tape_cluster:
        if not any(c['test']=='alignment' and c['points']>0 for c in contributions[T]):
            add(T,2.4,f'Repeated small coherent two-band channel delays in {len(micro_values)} excerpts ({min(micro_values):+.3f} to {max(micro_values):+.3f} ms). Diffuse noise and separate repeating texture corroborate a possible tape copy; stereo processing remains possible.',test='alignment')
        if not any(c['test']=='hiss' and c['points']>0 for c in contributions[T]):
            add(T,1.25,f'Repeated diffuse inter-partial noise in {fidelity["noise_excerpts"]} excerpts corroborates the small channel delays and noise timing; not confirmed magnetic hiss.',test='hiss')
    # A separate low-weight route for subthreshold but repeatable two-band
    # offsets plus diffuse noise. Do not double count existing alignment/hiss,
    # infer a mechanical speed, or use this weak clue to penalize digital.
    tiny_delay_sections=subthreshold_alignment(al)
    # A modest repeated head-like delay can survive without a diffuse floor
    # in every excerpt. Require appreciable measured jitter in both sections,
    # strong frame support and a corroborating noise observation.
    from low_fidelity import varying_small_alignment
    varying_delay_sections=varying_small_alignment(al,tiny_delay_sections)
    varying_small_tape=bool(varying_delay_sections and fidelity['noise_excerpts']>=1)
    tiny_tape_cluster=bool(not fixed_electronic_skew and tiny_delay_sections and (fidelity['diffuse_noise'] or varying_small_tape)
        and not (weak_tape_cluster or alignment_supported or sparse_alignment or valid_rotation or strong_disc or quiet_disc_specific or disc_resonance or surface_grade>=2)
        and not any(c['test']=='alignment' and c['points']>0 for c in contributions[T])
        and not any(c['test'] in ('digital_highs','digital_floor','digital_stereo','digital_stability') and c['points']>=1.5 for c in contributions[D]))
    if tiny_tape_cluster:
        values=[v['median_ms'] for v in tiny_delay_sections]
        if varying_small_tape and not fidelity['diffuse_noise']:
            context.append('Two strongly populated excerpts show small but measurable variation in the two-band channel delay; an invariant electronic delay is less consistent with the observation. A variable stereo effect remains possible.')
        n_frames=sum(v['matching_frames'] for v in tiny_delay_sections)
        add(T,.9,f'Very small, same-direction channel delays recur in {len(values)} independent excerpts ({min(values):+.4f} to {max(values):+.4f} ms; {n_frames} qualifying half-second frames). Alignment improves agreement in two bands. Weak tape-compatible clue; mixing or stereo processing can imitate it.','weak',test='alignment')
        if not any(c['test']=='hiss' and c['points']>0 for c in contributions[T]):
            add(T,.75,f'Diffuse inter-partial noise was measured in {fidelity["noise_excerpts"]} excerpt(s) and corroborates the small channel delays. This is not verified magnetic hiss.','weak',test='hiss')
    # A steep earlier FM-range filter may still be codec-shaped. Preserve
    # the tentative broadcast lead alongside separate medium evidence, not
    # as proof of FM reception or a technical speed reference.
    fm_copy_filter_lead=bool(not fm_verified and fm_gate and 14.5<=fm_cut<=16.0
        and fm_drop>=50 and n_response>=2 and _number(response.get('sharp_sections'),0)==n_response
        and fm_codec_category in ('earlier_filter','earlier_filter_band_match')
        and declared is not None and observed is not None and declared-observed>=2.
        and not response.get('sample_rate_limited') and not fp.get('adaptive_codec_candidate')
        and (weak_tape_cluster or (alignment_supported and (len(tape_families)>=2 or len(treble_events)>=2)))
        and not any(c['points']<0 and c['test']=='bandwidth' for c in contributions[F]))
    if fm_copy_filter_lead:
        context.append('A steep repeatable FM-compatible earlier filter coexists with separately measured tape-compatible effects. An earlier codec or other filter remains possible; FM reception is unconfirmed.')
    # Counter-evidence must be observed, not inferred from missing detections.
    # Competing analogue stages can coexist. Never penalize independently
    # supported disc/tape signatures merely because another medium is found.
    tape_specific=bool(variable>=2 and (len(tape_families)>=2 or len(treble_events)>=2)
        or (transport.get('drift') and dropout_transport and len(tape_families)>=2))
    disc_specific=bool(valid_rotation or strong_disc or quiet_disc_specific or (disc_motion and disc_crackle))
    quiet_profile=analog.get('quiet_tail') or {}
    clean=bool(quiet_profile.get('qualified') and not hiss_found)
    stable_technical=any(c['test']=='digital_stability' and c['points']>0 for c in contributions[D])
    wide_programme=any(v['test']=='digital_highs' and v['qualified'] for v in digital_checks)
    if tape_specific and not disc_specific:
        add(V,-1.5,'Repeated independent tape-head/transport defects weaken a disc-only interpretation; a disc copied to tape remains possible.',test='conflict')
    elif variable and len(tape_families)>=2 and not disc_specific:
        add(V,-1.,'Corroborated tape-head alignment and transport defects weaken the uncorroborated disc interpretation.',test='conflict')
    if valid_rotation and rotation.get('certainty') in CONFIRMED and not (dropout_transport or alignment_supported):
        add(T,-1.,'Validated disc rotation is better explained by a record than a tape-only path; a subsequent tape copy is not ruled out.',test='conflict')
    if clean:
        # One modest deduction per medium, not separate noise/stability/dynamic votes.
        weight=.75 if stable_technical and wide_programme else .5
        tails=[t for sec in quiet_profile.get('sections',[]) for t in sec.get('tails',[])]
        measured=' '+ '; '.join(f"{t['time']:.1f}s: {t['median_dbfs']:.1f} dBFS for {t['duration']:.1f}s" for t in tails[:5])+'.' if tails else ''
        why=f"{quiet_profile.get('qualifying_tails',0)} non-silent full-band quiet tails in separate excerpts with gradual entry, at least 50 dB below active programme.{measured} A clean or restored analogue transfer remains possible."
        if not (disc_specific or disc_resonance):add(V,-weight,why,test='conflict')
        if not (dropout_transport or alignment_supported):add(T,-weight,why,test='conflict')
    # Strong shifted pilot plus repeated filtering: likely, not verified.
    pm=pilot.get('metrics') or {}
    shift_sections=_number(pm.get('strong_sections'),0)
    shift_tested=_number(pm.get('sampled_sections'),shift_sections)
    nc=_number(notch_metrics.get('notch_sections'),0); nt=_number(notch_metrics.get('notch_tested_sections'),0)
    deep_notch=bool(ndr_found and notch_in_band and _number(notch_metrics.get('notch_depth_db'),0)>=10 and nc>=2 and nt>=2 and nc>=math.ceil(2*nt/3))
    shifted_likely=bool(shifted_support and not fm_verified and fm_independent and fm_gate
        and shift_sections>=2 and shift_sections>=math.ceil(2*shift_tested/3)
        and _number(pm.get('prominence_db'),0)>=24 and _number(pm.get('relative_db'),-999)>=-85
        and 14.5<=fm_cut<=16.0 and fm_drop>=45 and n_response>=2
        and _number(response.get('sharp_sections'),0)==n_response
        and fm_unverified_bandwidth_points>=1.5 and not response.get('sample_rate_limited')
        and not fp.get('adaptive_codec_candidate')
        and (fm_codec_category not in ('encoder_match','codec_band_match','codec_adaptive','ambiguous','earlier_filter_band_match') or deep_notch)
        and not any(c['points']<0 for c in contributions[F]))
    if shifted_likely:
        context.append('Strong persistent shifted pilot and repeated FM-compatible filtering support Likely FM. Codec-shaped edges require a deep qualified notch. Not verified multiplex evidence; pilot-derived flutter is not a separate FM vote.')
    # Digital source means direct digital-only recording path, not musical
    # production or storage. One maximum contradiction, never a stack.
    digital_conflicts=[]
    if valid_rotation or strong_disc:digital_conflicts.append((4.,'Validated disc rotation'))
    elif scanned_disc:digital_conflicts.append((2. if surface_grade>=4 else 1.5,'Distributed short broadband impulses and granular crackle in qualifying quiet passages'))
    elif disc_crackle:digital_conflicts.append((2.,'Measured disc-like crackle'))
    if tape_specific:digital_conflicts.append((4.,'Corroborated tape-head and transport defects'))
    elif variable:digital_conflicts.append((2.,'Variable tape-compatible channel timing'))
    if wobble_good and not musical_wow and (alignment_supported or len(treble_events)>=2):
        digital_conflicts.append((3.,'Tracked technical pitch variation corroborated by separate transport measurements'))
    if fm_verified and (fm_gate or rds_real):digital_conflicts.append((3.,'Verified broadcast signature with compatible filtering or decoded RDS'))
    elif shifted_likely and wobble_good and not musical_wow and not corroborated_wow:
        digital_conflicts.append((1.5,'Strong shifted pilot with corroborating broadcast filtering and measured technical flutter'))
    if wobble_good and not musical_wow and hiss_found and hiss.get('certainty') in CONFIRMED and drops>=3:
        digital_conflicts.append((1.5,'Technical pitch variation, sustained broadband hiss and repeated interruptions'))
    if weak_tape_cluster:
        digital_conflicts.append((.75,'Repeated diffuse noise, coherent channel delays and possible mechanical repetition'))
    if digital_conflicts:
        weight,reason=max(digital_conflicts,key=lambda v:v[0])
        add(D,-weight,reason+' weighs against a direct digital-only path; earlier digital production, later digitization and combined stages remain possible.',test='digital_conflict')
    # v3.6.8: weights should describe specificity, not simply the ability to
    # measure a noise floor or an encoder edge. Preserve the raw measurements
    # and explicit reasons, including when a clue receives zero origin points.
    def cap_positive(stage, tests, limit, reason):
        entries=[c for c in contributions[stage] if c['test'] in tests and c['points']>0]
        total=sum(c['points'] for c in entries)
        if total>limit:
            for c in entries:
                c['points']=round(c['points']*limit/total,2)
                c['reason']+=' '+reason
    disc_anchor=bool(disc_motion or strong_disc or disc_resonance or quiet_disc_specific or scanned_disc or quiet_side_lead)
    # Weak quiet-passage impulses remain a tentative clue; unsupported hiss,
    # ordinary low bass and impulsive texture are observations, not carriers.
    if not disc_anchor:
        cap_positive(V,('hiss',),0.,'Shared broadband noise is not independent disc evidence; measurement retained.')
        cap_positive(V,('crackle',),(1.65/TEST_SCALE[(V,'crackle')] if sparse_surface_lead else 2.5) if surface_grade==2 and not precision.get('music_dominated_clicks') else .45 if quiet_imp>=2 and not precision.get('music_dominated_clicks') else 0.,'Only separately measured quiet-passage impulses receive weak disc credit without groove evidence.')
        cap_positive(V,('rumble',),.15 if quiet_imp>=2 else 0.,'Ordinary low-frequency energy is not specific to a disc.')
        if not (valid_rotation or event_valid or texture_valid):
            cap_positive(V,('rotation',),.25,'Unvalidated timing alone receives limited disc weight.')
    else:
        cap_positive(V,('hiss',),.65,'Hiss is shared across media; only limited corroboration of separate physical disc evidence.')
    if restricted_impulse_shape and not (alignment_supported or transport.get('pitch_match') or transport.get('drift') or wobble_good):
        cap_positive(T,('dropouts',),0.,'At this limited native bandwidth, isolated level interruptions cannot separate reception fading from tape without transport evidence.')
    if restricted_impulse_shape:
        cap_positive(V,('crackle',),0.,'At this narrow native sampling bandwidth, impulse shape cannot distinguish groove noise from reception or other interference without independent groove evidence.')
        context.append('Low native sampling bandwidth limits discrimination between record crackle and other impulsive interference.')
    # Repeated modest high-band losses are more relevant than a lone one;
    # they do not prove tape. Count separated events only, with no duplicate
    # contribution when the stronger loss detector already qualifies.
    weak_losses=sorted([v for v in tr.get('weak_events',[]) if _number(v.get('loss_db'),0)>=9 and v.get('start') is not None],key=lambda v:v['start'])
    isolated=[]
    for v in weak_losses:
        if not isolated or v['start']-isolated[-1]['start']>=1.:isolated.append(v)
    if len(isolated)>=2 and not treble_events and not disc_anchor:
        prior=sum(c['points'] for c in contributions[T] if c['test']=='treble' and c['points']>0)
        if prior<1.:add(T,1.-prior,f'{len(isolated)} separated modest high-band losses with lower-band programme retained; tentative tape-contact evidence, not proof of tape.','weak',test='treble')
    tape_anchor=bool(tape_physical_lead or weak_tape_cluster or tiny_tape_cluster or len(isolated)>=2 or alignment_supported)
    cap_positive(T,('hiss',),1.5 if tape_anchor else 0.,'Broadband noise is not unique to tape; independent transport or channel behaviour is needed for corroborating weight.')
    # Edge, shelf and notch can arise from one filter. A measured dip is not
    # a station identification. Retain independent pilot, RDS and genuine
    # reception evidence, including guarded shifted-pilot support.
    if not (fm_verified or fm_independent or shifted_support or rds_real or pilot_found):
        codec_shaped=fm_codec_category in ('encoder_match','codec_band_match','codec_adaptive','ambiguous')
        edge_cap=.25 if codec_shaped else .5
        cap_positive(F,('bandwidth',),edge_cap,'Without independent reception evidence this is ambiguous filtering, not proof of FM.')
        cap_positive(F,('notch',),.25,'A measured 10 kHz depression is not station- or reception-specific.')
        cap_positive(F,('bandwidth','notch','stationary_upper','pilot_notch','fm_reception'),1.0,'Related filter and noise observations share a limited tentative FM budget.')
    restricted_programme=bool(0<_number(response.get('estimated_cutoff_khz'),999)<=10.5
        and (mono or near_mono) and not (fm_verified or fm_independent or shifted_support or rds_real or pilot_found))
    # A very weak unverified 19 kHz line in heavily restricted mono
    # programme can be incidental bleed-through. Retain the measured line,
    # but don't let it override the actual band evidence.
    weak_pilot_in_narrow=bool(0<_number(response.get('estimated_cutoff_khz'),999)<=10.5
        and (mono or near_mono) and not (fm_verified or shifted_support or rds_real)
        and not fm_gate and not _number((pilot.get('metrics') or {}).get('strong_sections'),0)
        and _number((pilot.get('metrics') or {}).get('relative_db'),0)<=-90)
    if weak_pilot_in_narrow:
        cap_positive(F,('pilot',),.25,'An extremely weak pilot-like line without FM-band programme may be incidental bleed-through; not a verified reception signature.')
        fm_independent=False
    mono_codec_shelf=bool((mono or near_mono) and lossy and not (fm_verified or fm_independent or shifted_support or rds_real or pilot_found)
        and not persistent_dip and fm_codec_category in ('encoder_match','codec_band_match','codec_adaptive','ambiguous','earlier_filter_band_match')
        and shelf.get('qualified'))
    if mono_codec_shelf:
        cap_positive(F,('bandwidth','stationary_upper'),0.,'Mono codec-shaped filtering plus stationary noise alone does not establish FM reception.')
        tentative_spectral_fm=False
    if restricted_programme:
        cap_positive(F,('bandwidth','notch','stationary_upper','pilot_notch','fm_reception'),0.,'A higher noise-only edge above restricted mono programme is not independent FM evidence.')
        fm_filter_lead=fm_combined_filter_lead=fm_copy_filter_lead=tentative_spectral_fm=False
    # Codec-shaped or nonqualifying bandwidth alone cannot identify FM.
    # Preserve filtering measurements and a repeated non-codec-shaped edge
    # as a tentative lead; withhold points for the ambiguous cases below.
    if (fm_codec_category in ('encoder_match','codec_band_match','codec_adaptive','ambiguous')
            or (fm_codec_category=='earlier_filter_band_match' and fm_cut>=15.9)
            or not fm_gate) and not (fm_verified or fm_independent or shifted_support or rds_real or pilot_found
            or fm_filter_lead or fm_combined_filter_lead or fm_copy_filter_lead or tentative_spectral_fm or faint_trace):
        if not any(c['points']>0 and c['test'] in ('pilot','rds','notch','fm_reception','pilot_notch') for c in contributions[F]):
            cap_positive(F,('bandwidth',),0.,'Filter alone cannot identify FM reception; measurement retained.')
    # A solitary lower edge inside a substantially wider measured response
    # must not win the score-leader fallback. Retain genuine repeated inner
    # filter leads and independently qualified AM signals.
    wide_reach=_number(bm.get('raw_reach_khz'),_number(bm.get('estimated_cutoff_khz'),0))>10.5
    high_programme=sum(any(v.get('low_hz')==10000 and v.get('high_hz',0)>=13000
        and v.get('character')=='Programme-like variation' and _number(v.get('mid_correlation'),0)>=.6
        and _number(v.get('level_iqr_db'),0)>=5 and _number(v.get('relative_db'),-150)>=-60
        for v in e.get('upper_band_character',[])) for e in bm.get('excerpt_measurements',[]))
    am_single_edge_conflict=bool(not am_independent and wide_reach and count>=2 and am_count==1)
    if am_single_edge_conflict:
        context.append('AM not established: a single lower-frequency edge occurs inside a wider measured response; this is not a repeated receiver cutoff.')
        cap_positive(A,('bandwidth',),0.,'A solitary low-frequency edge occurs inside a wider response, not a repeated AM receiver cutoff; measurement retained.')
    if not am_independent and am_count<2 and low_bit:
        cap_positive(A,('bandwidth',),0.,'A solitary narrow edge in low-bitrate audio is too nonspecific for AM origin credit.')
    # Stable music lines describe the production, not its storage/transfer
    # path. Leave the measured clue in the production explanation, but only
    # award a carrier score when separately supported (highs, floor, etc.).
    digital_line_observation=[c['reason'] for c in contributions[D] if c['test']=='digital_lines' and c['points']>0]
    if not any(c['points']>0 and c['test'] in ('digital_highs','digital_filter','digital_stereo','digital_stability','digital_rhythm','digital_repeats','digital_lines') for c in contributions[D]):
        cap_positive(D,('digital_floor',),0.,'A low absolute noise floor alone does not establish a digital origin.')
    if fixed_electronic_skew and not (alignment_supported or transport.get('pitch_match') or transport.get('drift') or len(treble_events)>=2 or len(isolated)>=2 or drops>=2):
        cap_positive(T,('alignment','hiss','treble','mechanical_rotation','bandwidth'),0.,'The fixed skew is not mechanical corroboration; isolated weak degradation does not establish tape.')
    if not any(c['points']>0 and c['test'] in ('digital_highs','digital_floor','digital_filter','digital_stereo','digital_stability','digital_rhythm','digital_repeats') for c in contributions[D]):
        cap_positive(D,('digital_lines',),0.,'Stable musical notes alone cannot establish a digital-only recording path.')
    if not (disc_motion or strong_disc or scanned_disc or quiet_disc_specific or quiet_side_lead
            or disc_crackle or vertical_weight>=1.5 or len(resonance)>=2):
        cap_positive(V,('rumble',),.15,'Ordinary bass or vibration alone is not a distinctive groove measurement.')
    if not tape_anchor and not any(c['points']>0 and c['test'] in ('alignment','wow','treble','dropouts') for c in contributions[T]):
        cap_positive(T,('mechanical_rotation',),0.,'An uncorroborated nonstandard mechanical period cannot establish a tape path.')
        cap_positive(T,('bandwidth',),0.,'A dull spectrum alone is not a distinctive tape measurement.')
    # Isolated brief loss / weak wobble also occurs on CD and radio. A second
    # event or separate degraded/noisy-path measurement is necessary.
    if not (weak_tape_cluster or tiny_tape_cluster or fidelity.get('dull') or fidelity.get('narrow') or fidelity.get('delay')
            or alignment_supported or len(tr.get('weak_events',[]))>=2 or len(treble_events)>=2 or drops>=2):
        lone=[c for c in contributions[T] if c['points']>0 and c['test'] in ('treble','dropouts','wow')]
        if len(lone)==1 and lone[0]['strength']=='weak' and not any(c['points']>0 and c['test'] in ('alignment','mechanical_rotation','hiss') for c in contributions[T]):
            cap_positive(T,(lone[0]['test'],),0.,'An isolated weak transport-like event is not carrier evidence.')
    clocked_percussion_conflict=bool(precision.get('precise_rhythm') and transport.get('tempo_related')
        and not (valid_rotation or event_valid or texture_valid or scanned_disc
                 or sum(v.get('quiet_off_onset_events',0)>=2 for v in surfsecs)>=2
                 or vertical_weight>=1.5 or len(resonance)>=2 or low_fit.get('strong')))
    if clocked_percussion_conflict:
        cap_positive(V,('rotation',),0.,'The recurrence is harmonically locked to a precise musical beat grid.')
        cap_positive(V,('crackle',),.45,'Impulses may be sequenced percussion; no separately qualified groove evidence.')
        cap_positive(V,('rumble',),.15,'Bass accompanying clocked percussion is not distinctive disc rumble.')
        contributions[D]=[c for c in contributions[D] if not (c['test']=='digital_conflict' and c['reason'].startswith('Measured disc-like crackle'))]
    if (digital_line_observation and not (fidelity.get('diffuse_noise') or fidelity.get('dull')
            or fidelity.get('narrow') or fidelity.get('delay') or alignment_supported or hiss_found
            or wobble_good or len(treble_events)>=2 or drops>=2)
            and not any(c['points']>0 and c['test'] in ('alignment','mechanical_rotation','wow') for c in contributions[T])):
        cap_positive(T,('treble','dropouts'),0.,'Modest high-band changes alongside stable music and no further tape evidence may be programme edits or mix changes.')
    if not any(c['test']=='rumble' and c['points']>=.3 for c in contributions[V]):
        for c in contributions[V]:
            if c['points']>0 and c['reason'].startswith('Weak historical-speed noise repetition'):
                c['points']=0.
                c['reason']+=' The accompanying rumble did not qualify after independent evidence screening.'
    # A low-frequency vibration alone has too many causes (bass, handling,
    # electrical or receiver noise). Keep its measurement but no carrier vote.
    if not any(c['points']>0 and c['test'] in ('crackle','rotation') for c in contributions[V]) and (not disc_anchor or sum(c['points'] for c in contributions[V] if c['test']=='rumble' and c['points']>0)<=.15):
        cap_positive(V,('rumble',),0.,'Isolated low-frequency energy cannot identify a record.')
    # Periodicity measured on an unverified high-frequency video-like tone
    # may be electronic modulation. Require separate transport or head
    # evidence; programme-correlated noise does not validate the reference.
    uncertain_video_wow=bool(wow.get('result')=='Periodic wow'
        and 15000<=_number(wm.get('tone_hz'),0)<=16000
        and broadcast.get('certainty') not in CONFIRMED
        and not (alignment_supported or weak_tape_cluster or tiny_tape_cluster
            or transport.get('pitch_match') or transport.get('drift') or
            len(treble_events)>=2 or len(isolated)>=2 or drops>=2)
        and not any(c['points']>=.75 and c['test'] in ('alignment','treble','dropouts','mechanical_rotation') for c in contributions[T]))
    if uncertain_video_wow:
        cap_positive(T,('wow','hiss'),0.,'The periodic reference is an unverified video-band tone; electronic modulation can imitate transport variation. No separate transport evidence qualified.')
    # Channel separation is mostly a property of the mix. One isolated
    # precise musical line excerpt and separated channels alone cannot
    # distinguish a digital recording from a well-aligned analogue transfer.
    digital_stereo_only=bool(precision.get('qualifying_line_excerpts',0)<=1
        and precision.get('short_line_excerpts',0)==0
        and any(c['points']>0 and c['test']=='digital_stereo' for c in contributions[D])
        and not any(c['points']>0 and c['test'] not in ('digital_stereo','digital_lines') for c in contributions[D]))
    if digital_stereo_only:
        cap_positive(D,('digital_stereo','digital_lines'),0.,'Separated stereo and isolated stable notes alone are production observations; no independent digital-path measurement qualified.')
    # Uncorroborated impulsive noise cannot penalize a clean digital path.
    if not disc_anchor:
        contributions[D]=[c for c in contributions[D] if not (c['test']=='digital_conflict' and c['points']<0 and c['reason'].startswith('Measured disc-like crackle'))]
    # Even if a 32 kHz capture removed the pilot and ordinary FM edge,
    # a stable, diffuse, rising stereo-difference noise shape is measurable.
    # Do not treat this as verified FM or independent speed evidence.
    from fm_evidence import persistent_upper_side_shape, persistent_inner_am_edge
    am_inner_edges=persistent_inner_am_edge(response)
    am_inner_lead=bool(am_inner_edges and (mono or near_mono) and not broad_am and high_programme<max(2,math.ceil(count*.67))
        and not (fm_verified or fm_independent or rds_real or pilot_found or response.get('sample_rate_limited'))
        and not any(c['points']>0 for c in contributions[A])
        and not polarity_suspected(phase))
    if am_inner_lead:
        center=sorted(v["edge_khz"] for v in am_inner_edges)[len(am_inner_edges)//2]
        depth=sorted(v["drop_db"] for v in am_inner_edges)[len(am_inner_edges)//2]
        add(A,.85,f'A repeated inner programme edge near {center:.2f} kHz ({depth:.1f} dB drop, {len(am_inner_edges)} excerpts) survives below a higher frequency limit. Mono AM receiver audio with higher-band noise is compatible with this; an earlier speech or recording filter may imitate it. Tentative only.','weak',test='bandwidth')
    fm_side_shape=persistent_upper_side_shape(bandwidth.get('fm_reception'))
    fm_noise_shape_lead=bool(fm_side_shape and metadata.get('input_rate',0)>=30000
        and not (fm_verified or fm_independent or shifted_support or rds_real or pilot_found or opposing)
        and not (mono or near_mono or polarity_suspected(phase) or disc_anchor or tape_specific
                 or response.get('codec_fingerprint',{}).get('adaptive_codec_candidate')))
    if fm_noise_shape_lead:
        cap_positive(F,('bandwidth','notch','stationary_upper','fm_reception'),0.,'Related spectral and stereo noise evidence uses one tentative budget.')
        ratios=fm_side_shape[0]['ratios_db']
        add(F,.95,f'Diffuse stereo-difference noise rises from {ratios[0]:.1f} to {ratios[2]:.1f} dB relative to the sum channel across 8–14 kHz, with consistent shape in {len(fm_side_shape)} excerpts. Compatible with FM stereo reception even when the pilot is unavailable; stereo processing and tape may imitate it.','weak',test='fm_reception')
    # The cross-spectral fit measures the same channel defect as the
    # time-domain alignment family. Raise its floor, never stack two votes.
    # Broadcast and tape are distinct historical stages; FM is not a veto.
    from phase_delay import tape_alignment_weight
    phase_fit=phase.get('coherent_delay') or {}
    phase_target=tape_alignment_weight(phase_fit) if metadata.get('channels')==2 else 0.
    alignment_raw=sum(c['points'] for c in contributions[T] if c['test']=='alignment' and c['points']>0)
    delta=max(0.,phase_target/TEST_SCALE[(T,'alignment')]-alignment_raw)
    if delta>.005:
        add(T,delta,f"Coherent cross-spectral channel delay: {phase_fit['status']}, median {phase_fit['median_ms']:+.3f} ms, central span {phase_fit['span_ms']:.3f} ms across {phase_fit['qualified_sections']} qualifying excerpt(s). Compatible with tape-head alignment; fixed electronic skew, microphone placement and stereo effects remain possible. FM may coexist with tape. Shared alignment budget; only the difference beyond existing alignment points is applied.",'weak',test='alignment')
    # Tentative off-speed disc lead: repeated noise period and compatible
    # semitone-wrapped tuning, never a second independent speed reference.
    from shifted_record import conditional_record
    shifted_disc=conditional_record(rotation,speed)
    if shifted_disc and not (transport.get('tempo_related') or clocked_percussion_conflict or disc_motion or tape_specific or fm_verified or am_independent):
        add(V,.65,f"Repeated {shifted_disc['rpm']:.2f} RPM noise timing in {shifted_disc['matched']}/{shifted_disc['tested']} excerpts is compatible with a {shifted_disc['nominal']:.2f} RPM disc played {shifted_disc['speed_error_percent']:+.2f}% off-speed; measured tuning agrees modulo semitones. Tentative interpretation only; rhythm, nonstandard disc speed or another mechanism may imitate it.",'weak',test='rotation')
    buckets=balance_evidence(contributions)
    # Limit soft cross-medium deductions after family scaling and caps.
    # Reserve at least 60% of actual applied support, if any exists.
    for stage in (V,T):
        entries=contributions[stage]; soft=[c for c in entries if c['test']=='conflict' and c['points']<0]
        pos=sum(c['points'] for c in entries if c['points']>0)
        total=-sum(c['points'] for c in soft)
        cap=min(2.,.4*pos) if pos>0 else 2.
        if total>cap:
            remaining=math.floor(cap*100+1e-8)
            for c in soft:
                cents=min(remaining,math.floor(-c['points']*cap/total*100+1e-8))
                remaining-=cents;c['points']=-cents/100
                c['reason']+=' Deduction limited to avoid erasing independent positive clues.'
            bucket=buckets[stage]['Consistency adjustments']
            bucket['negative']=round(sum(c['points'] for c in entries if c.get('family')=='Consistency adjustments' and c['points']<0),2)
            bucket['net']=round(bucket['positive']+bucket['negative'],2)
    scores={name:round(sum(e['points'] for e in entries),2) for name,entries in contributions.items()}
    if phase_target and (scores[F]>0 or scores[A]>0):
        context.append('Broadcast and tape-compatible channel timing can coexist: the delay may have entered before broadcast, in a receiver or during a later tape recording. The ordering is not established.')
    evidence={name:[e['reason'] for e in entries if e['points']>0] for name,entries in contributions.items()}
    if not fm_verified:
        fm_unverified_bandwidth_points=round(sum(e['points'] for e in contributions['FM radio'] if e['test']=='bandwidth' and e['points']>0),2)
        fm_codec_status+=f'; final applied FM-bandwidth contribution {fm_unverified_bandwidth_points:.2f} points'
        if fm_unverified_bandwidth_points and not fm_gate:fm_codec_status='Weak measured FM-compatible edge'
        elif fm_unverified_bandwidth_points and 'insufficient standalone' in fm_codec_status:fm_codec_status=fm_codec_status.split('; insufficient standalone')[0]+'; weak measured edge'
    # Count independent positive families, not the number of detector messages.
    digital_report={'checks':digital_checks,'conclusion':digital_note,'qualified_families':len(distinct)}
    for v in digital_checks:
        v['applied_points']=round(sum(e['points'] for e in contributions['Digital source'] if e['test']==v['test']),2)
        weak_reasons=[e['reason'] for e in contributions['Digital source'] if e['test']==v['test'] and e['strength']=='weak']
        if weak_reasons:v['measurement']+=' '+weak_reasons[0]

    strongest=max(scores.values())
    media=('Vinyl / Record','Cassette / Tape'); transmissions=('FM radio','AM radio')
    def confidence(name):
        pts=scores[name]
        if name in new_leads and name in tentative_only:return 35
        if name=='Digital source':
            competitor=max(scores[x] for x in MEDIUM if x!=name)
            return min(65,round(35+30*min(1.,pts/6)*pts/(pts+max(0.,competitor)+1.)))
        competitors=MEDIUM if name in media else (TV,) if name==TV else transmissions
        competitor=max((scores[x] for x in competitors if x!=name),default=0)
        dominance=pts/(pts+max(0,competitor)+2.7) if pts>0 else 0
        completeness=min(1.,max(0,pts)/7.)
        pct=round(35+62*dominance*completeness)
        if name=='AM radio': pct=min(pct,68 if am_sharp and mono and not low_bit else 59)
        if name=='TV / Video signal': pct=min(pct,76 if tv_strong else 60)
        if name=='FM radio' and not fm_verified: pct=min(pct,64 if fm_likely_corroborated else LIKELY_INDEX-1)
        if name=='FM radio' and not rds_real and (not pilot_found or pilot.get('certainty') not in CONFIRMED): pct=min(pct,72 if direct_pilot else 65)
        if name=='FM radio' and not fm_gate and not rds_real:pct=min(pct,72 if pilot.get('certainty') in CONFIRMED else 55)
        if name=='Cassette / Tape' and sum(v['positive']>0 for v in buckets[name].values())<2: pct=min(pct,60)
        return max(26,min(95,pct))
    def distinct_stage_evidence(stage):
        # Shared hiss is compatible with many media, not independent proof of
        # a second medium. Require a meaningful medium-specific measurement.
        tests={
            'Vinyl / Record':('rotation','crackle','wow','rumble'),
            'Cassette / Tape':('alignment','dropouts','treble','wow','tape_corroboration','mechanical_rotation'),
            'FM radio':('bandwidth','pilot','rds','notch','fm_reception','pilot_notch'),
            'AM radio':('bandwidth','am_whistle','am_stereo'),
            'TV / Video signal':('tv',),
            'Digital source':('digital_highs','digital_filter','digital_floor','digital_stability','digital_stereo','digital_lines','digital_rhythm','digital_repeats'),
        }.get(stage,())
        # Tiny nonspecific cross-medium contributions (e.g. 0.5 wow) do
        # not establish a physical stage. FM/AM bandwidth gates still apply.
        if stage=='FM radio' and not fm_verified and not any(c['points']>0 and c['test'] in ('pilot','rds','notch','pilot_notch') for c in contributions[stage]): return False
        if stage=='FM radio' and not (fm_gate or rds_real or any(c['test']=='pilot' and c['points']>0 for c in contributions[stage])): return False
        if stage=='AM radio' and not am_gate: return False
        qualifying=[c for c in contributions[stage] if c['test'] in tests and c['points']>0]
        if stage=='Digital source':
            # A digital file or one isolated property is not a digital stage.
            return (sum(v['positive']>0 for v in buckets[stage].values())>=2
                    and any(c['test'] in ('digital_lines','digital_rhythm','digital_repeats') and c['points']>=.65 for c in qualifying)
                    and sum(c['points'] for c in qualifying)>=2)
        return any(c['points']>=.75 for c in qualifying) or sum(c['points'] for c in qualifying)>=1.5

    # Determine each category independently. Weak bandwidth-only FM cannot
    # hide a real physical finding, and TV equipment does not compete with FM.
    def has(stage, tests, minimum=0.):
        return any(c['test'] in tests and c['points']>=minimum and c['points']>0 for c in contributions[stage])
    # A few genuinely independent observations are more valuable than a
    # high total of correlated or nonspecific observations. These are policy
    # gates, not changes to detector thresholds or the evidence weights.
    def meaningful_families(stage):
        return sum(v['positive']>=.4 for v in buckets[stage].values())
    fm_likely_corroborated=bool((shifted_likely and scores[F]>=3.0 and meaningful_families(F)>=2) or (fm_independent and fm_gate and not fm_verified
        and scores[F]>=3.0 and meaningful_families(F)>=2
        and fm_unverified_bandwidth_points>=1.5
        and has(F,('pilot',),1.5) and not (residual_pilot or faint_trace or shifted_support)
        and pilot_tier not in ('unqualified_trace','persistent_faint_trace','full_scan','corroborated_shifted')
        and fm_codec_category not in ('encoder_match','codec_band_match','codec_adaptive')
        and not any(c['points']<0 for c in contributions[F])))
    tv_metrics=broadcast.get('metrics') or {}
    tv_hz=_number(tv_metrics.get('measured_hz'))
    tv_likely=bool(tv_strong or (scores[TV]>=1.5 and tv_hz is not None
        and min(abs(tv_hz-x) for x in (15625.,15734.26))<=4
        and _number(tv_metrics.get('matching_sections'),0)>=2
        and _number(tv_metrics.get('frequency_span_hz'),999)<=2
        and _number(tv_metrics.get('prominence_db'),0)>=22
        and tv_relative is not None and tv_relative>=-85))
    def digital_path_support():
        return has(D,('digital_highs','digital_filter','digital_floor','digital_stereo','digital_stability'),.65)
    # Distinguish separate physical measurements from a family total: treble
    # loss and generic dropouts are one observation type, not two.
    tape_groups=[]
    if (variable>=2 or fixed>=2 or coherent_micro) and has(T,('alignment',),.65):tape_groups.append('channel timing')
    if wobble_good and not corroborated_wow and has(T,('wow',),.65) and not (valid_rotation and wobble_rate<=1.45):tape_groups.append('technical pitch variation')
    if len(treble_events)>=2 and has(T,('treble',),.65):tape_groups.append('treble contact loss')
    if (transport.get('pitch_match') or transport.get('drift') or transport.get('periodic_treble_losses')) and has(T,('mechanical_rotation',),.75) and not transport.get('tempo_related'):
        # Do not reuse the same pitch or treble-loss observation.
        if transport.get('drift') and not transport.get('pitch_match') and not transport.get('periodic_treble_losses'):tape_groups.append('changing mechanical period')
    tape_corroborated=bool(len(tape_groups)>=2 and scores[T]>=1.5 and not (valid_rotation and len(tape_groups)<3))
    tape_clear=bool(len(tape_groups)>=3 and variable>=2 and scores[T]>=4.5 and not valid_rotation and wow.get('certainty') in CONFIRMED)
    def likely_support(stage):
        pts=scores[stage]; multi=meaningful_families(stage)>=2
        if stage==TV:return bool(scores[TV]>=1.5 and tv_likely)
        if stage==F:return bool(scores[F]>=1.5 and (fm_verified or fm_likely_corroborated))
        if stage==A:return bool(am_independent and am_sharp and not low_bit and pts>=LIKELY_POINTS and multi)
        if stage==V:return bool(pts>=LIKELY_POINTS and (disc_motion or quiet_disc_specific or (disc_resonance and multi and has(V,('crackle',),.5))))
        if stage==T:
            transport_families={c.get('family') for c in contributions[T] if c['points']>=.35 and c['test'] in ('alignment','wow','treble','mechanical_rotation','tape_corroboration')}
            return tape_corroborated or bool(pts>=LIKELY_POINTS and ((multi and has(T,('alignment','wow','treble','tape_corroboration'),.65))
                or (multi and len(transport_families)>=2)
                or (variable>=2 and has(T,('alignment',),2.5))
                or (multi and dropout_transport and has(T,('mechanical_rotation',),1.))
                or (weak_tape_cluster and meaningful_families(T)>=2 and has(T,('alignment',),.75) and has(T,('hiss',),.5))))
        if stage==D:return bool(pts>=LIKELY_POINTS and multi and distinct_stage_evidence(D) and digital_path_support())
        return False
    def weak_medium_lead(stage):
        # Only near a genuinely supported weak competitor: bandwidth plus
        # a separate tiny timing clue can be listed as an alternative, not a
        # confirmed tape stage. No hiss-only or bandwidth-only promotion.
        if scores[stage]<.6:return False
        if stage==T:
            return (sum(v['positive']>=.1 for v in buckets[T].values())>=2
                and has(T,('mechanical_rotation','alignment','wow','treble','dropouts'),.12)
                and not transport.get('tempo_related'))
        if stage==D:return has(D,('digital_lines','digital_rhythm','digital_repeats'),.5)
        return tentative_eligible(stage)
    def eligible(stage):
        pts=scores[stage]
        if stage==TV:return pts>=.5 and has(stage,('tv',),.5)
        if stage=='FM radio':return pts>=1.5 and fm_independent
        if stage=='AM radio':return pts>=1.5 and am_independent
        if stage=='Digital source':return pts>=1.5 and distinct_stage_evidence(stage)
        if stage=='Vinyl / Record':return likely_support(stage) or pts>=.6 and (disc_motion or (disc_resonance and has(stage,('crackle',),.5)) or (quiet_disc_specific and has(stage,('crackle',),2.)))
        if stage=='Cassette / Tape':
            if transport.get('tempo_related') and not has(stage,('alignment','dropouts','treble','wow'),.8) and pts<1.5:return False
            return likely_support(stage) or pts>=.65 and (has(stage,('mechanical_rotation','alignment'),1.) or (has(stage,('mechanical_rotation','alignment','wow','treble','dropouts'),.5) and sum(v['positive']>0 for v in buckets[stage].values())>=2))
        return False
    def tentative_eligible(stage):
        # A lower presentation threshold is not a new scoring or speed rule.
        # Preserve low-weight measured leads, without promoting contradictions,
        # format-only evidence, or a codec-compatible cutoff alone.
        pts=scores[stage]
        if stage=='Vinyl / Record':
            if quiet_side_lead and pts>=.9 and pts>=max(scores[T],scores[D])+.25:return True
            return (surface_grade>=2 and pts>=.75 and has(V,('crackle',),.75)) or (pts>=.30 and ((pts>=.75 and has(V,('crackle',),.5) and quiet_imp>=2 and quiet_frames>=1 and not precision.get('music_dominated_clicks') and not tape_specific) or (quiet_disc_lead and has(stage,('crackle',),.5)) or disc_motion or (disc_resonance and has(stage,('rumble',),.6)) or (has(stage,('crackle',),.5) and has(stage,('rumble','rotation'),.25))))
        if stage=='Cassette / Tape':
            if transport.get('tempo_related') and not has(stage,('alignment','dropouts','treble','wow','hiss'),.35):return False
            return pts>=.30 and (has(stage,('mechanical_rotation','alignment','wow','treble'),.3) or (not quiet_disc_lead and has(stage,('dropouts',),.4))) and not (transport.get('nonstandard') and not has(stage,('alignment','wow','treble','dropouts'),.3) and (has(stage,('mechanical_rotation',),.01) or texture.get('measured_rpm') or event.get('measured_rpm')))
        if stage=='FM radio':
            return (pts>=.75 and fm_independent) or (pts>=2.5 and fm_filter_lead) or (pts>=.5 and fm_combined_filter_lead) or (pts>=.5 and fm_copy_filter_lead) or (faint_trace and fm_gate and pts>=1.5) or (tentative_spectral_fm and pts>=.5) or (fm_noise_shape_lead and pts>=.5)
        if stage=='AM radio':return (am_inner_lead and pts>=.5) or (pts>=1.0 and am_independent) or (pts>=.75 and am_gate and am_sharp and count>=2 and am_count==count and am_drop>=35 and not low_bit and not fm_verified and not fm_independent and declared is None and not lossy and not response.get('sample_rate_limited') and not fp.get('adaptive_codec_candidate') and not fp.get('reference_matches'))
        if stage=='Digital source':
            if pts>=1.5 and meaningful_families(stage)>=2 and has(D,('digital_highs','digital_floor','digital_filter'),.65) and not digital_conflicts:return True
            # Clean floors and stable notes alone are not proof of digital production.
            return pts>=1.0 and sum(v['positive']>0 for v in buckets[stage].values())>=2 and has(stage,('digital_lines','digital_rhythm','digital_repeats'),.5)
        return False
    new_leads=tentative_leads(scores,contributions,fidelity,disc_specific=bool(disc_motion or disc_crackle),
        fm_verified=fm_verified,fm_independent=fm_independent,fm_filter_lead=fm_filter_lead,am_independent=am_independent,
        fm_edge=bool(fm_gate and 14.5<=fm_cut<=16.5 and n_response>=2 and fm_drop>=18 and _number(response.get('sharp_sections'),0)>=max(2,math.ceil(n_response*2/3)) and not response.get('sample_rate_limited')),
        inner_shoulder=bool((response.get('inner_fm_shoulder') or {}).get('matching_sections',0)>=2),rhythm_related=bool(transport.get('tempo_related')))
    nonspecific_low_fidelity=False
    if T in new_leads and not (weak_tape_cluster or tiny_tape_cluster or fidelity.get('delay')
            or any(c['points']>=.20 and c['test'] in ('alignment','wow','treble','dropouts','mechanical_rotation') for c in contributions[T])):
        nonspecific_low_fidelity=True
        new_leads.pop(T)
        # Broad noise/treble loss with no transport clue cannot be the tape headline.
        # Scores have already been balanced; retain observations, but avoid
        # assigning score to the general low-fidelity composite in this case.
    selected=[]
    tentative_only=set()
    origin_selection_notes=[]
    if nonspecific_low_fidelity:
        origin_selection_notes.append('Tentative low-fidelity clue: noise and treble attenuation are compatible with tape, disc or other recording paths; no independent tape-specific clue qualified.')
    if digital_line_observation and not any(c['test']=='digital_lines' and c['points']>0 for c in contributions[D]):
        origin_selection_notes.append('Tentative digital-production clue: exceptionally stable musical notes were measured, but may survive an analogue transfer. Recording medium not established by this observation.')
    if clocked_percussion_conflict:
        origin_selection_notes.append('A candidate rotation is harmonically related to precise musical tempo; record-origin credit for this pattern was withheld.')
    for category in (MEDIUM,BROADCAST,(TV,)):
        supported=sorted((x for x in category if eligible(x)),key=lambda x:scores[x],reverse=True)
        leads=sorted((x for x in category if eligible(x) or tentative_eligible(x)),key=lambda x:scores[x],reverse=True)
        if category==MEDIUM and (eligible('AM radio') or eligible('FM radio') or (tentative_eligible('FM radio') and fm_independent)):
            leads=[x for x in leads if x!='Cassette / Tape' or weak_tape_cluster or tiny_tape_cluster or likely_support(x) or (meaningful_families(x)>=2 and has(x,('alignment','wow','treble'),.35)) or has(x,('alignment','wow','treble','tape_corroboration'),.75) or (has(x,('mechanical_rotation',),1.5) and sum(v['positive']>0 for v in buckets[x].values())>=2)]
            supported=[x for x in supported if x in leads]
        if category==MEDIUM and (fm_filter_lead or fm_independent):
            # Weak digital-compatible musical precision is a production clue,
            # not a separate carrier in a plausible broadcast path.
            leads=[x for x in leads if x!='Digital source' or eligible(x)]
            supported=[x for x in supported if x in leads]
        if not leads:continue
        primary=next((x for x in supported if likely_support(x)),None) or (leads[0] if not supported else supported[0])
        selected.append(primary)
        if primary not in supported:tentative_only.add(primary)
        # A second medium/transmission needs independent, meaningful support;
        # a lone shared hiss floor or generic cutoff is not a second stage.
        for x in supported:
            if x==primary:continue
            if scores[x]<1.5 or not distinct_stage_evidence(x):continue
            if x==D and primary in media:continue
            if x in media and primary in media:
                # Two analogue media need evidence not already explained by a single noisy transfer.
                tape_specific=has('Cassette / Tape',('alignment','wow','treble'),1.5) and sum(v['positive']>0 for v in buckets['Cassette / Tape'].values())>=2
                disc_specific=valid_rotation or scanned_disc or (disc_crackle and has('Vinyl / Record',('rotation','rumble'),.75))
                if not (tape_specific and disc_specific):continue
            if primary=='Digital source' and x in media and not (valid_rotation or disc_crackle or scanned_disc or physical_tape):continue
            selected.append(x)
    # The additional low-fidelity tier is deliberately separate from weighted
    # physical scores. It may add a tentative lead only if the category has no
    # stronger finding. A tentative broadcast can coexist with a medium.
    for stage in new_leads:
        category=MEDIUM if stage in MEDIUM else BROADCAST
        if stage not in selected and not any(x in selected for x in category):
            selected.append(stage);tentative_only.add(stage)
            evidence[stage].append(new_leads[stage])
            if stage==T and not (weak_tape_cluster or tiny_tape_cluster):
                # One capped composite point, not separate votes for each
                # overlapping weak measurement. It never upgrades certainty.
                add(T,1.,new_leads[stage],'weak',test='low_fidelity_composite')
                buckets[T]['Tentative composite']={'budget':1.,'raw_positive':1.,'positive':1.,'negative':0.,'net':1.}
                contributions[T][-1].update(raw_points=1.,family='Tentative composite')
                scores[T]=round(scores[T]+1.,2)
    # Last-resort measured leads: no arbitrary highest-score guess. Require
    # at least one distinctive measured clue and a positive net balance.
    if not selected:
        fallback_candidates=[]
        for stage in MEDIUM:
            pts=scores[stage]
            if pts<.5:continue
            if stage==V and has(V,('crackle',),.5) and quiet_imp>=2 and quiet_frames>=1 and not precision.get('music_dominated_clicks') and not tape_specific:
                fallback_candidates.append(stage)
            if stage==T and weak_medium_lead(T):fallback_candidates.append(stage)
            if stage==D and has(D,('digital_lines','digital_rhythm','digital_repeats'),.5) and not digital_conflicts:
                fallback_candidates.append(stage)
        if fallback_candidates:
            stage=max(fallback_candidates,key=lambda x:scores[x]);selected.append(stage);tentative_only.add(stage)
            context.append('Tentative leading measured clue only; the recording medium is not established.')
    competing_alternatives=[]
    selected_media=[x for x in selected if x in MEDIUM]
    if len(selected_media)==1:
        lead=selected_media[0]
        for other in sorted((x for x in MEDIUM if x!=lead),key=lambda x:-scores[x]):
            if (abs(scores[lead]-scores[other])<=TIE_MARGIN+1e-9
                and weak_medium_lead(other) and weak_medium_lead(lead)
                and not (likely_support(lead) or likely_support(other))):
                competing_alternatives.append(other)
        if competing_alternatives:
            all_competing=sorted([lead]+competing_alternatives,key=lambda x:-scores[x])
            primary=all_competing[0]
            if primary!=lead:
                selected[selected.index(lead)]=primary
                tentative_only.discard(lead);tentative_only.add(primary)
            competing_alternatives=[x for x in all_competing if x!=primary]
            origin_selection_notes.append('Competing tentative medium interpretations: '+' or '.join(f'{x} ({scores[x]:.2f} points)' for x in all_competing)+'. The scores are effectively tied; these are alternatives, not separate recording stages.')
    if quiet_disc_lead and V in selected and not (disc_motion or disc_resonance):
        if not quiet_disc_specific or not eligible(V):tentative_only.add(V)
        note='Repeated irregular crackle in quiet passages supports a disc transfer without independently validated rotation or groove resonance. RPM is unconfirmed.'
        evidence[V].append(note)
        origin_selection_notes.append(note)
    # Rank by the final displayed net weights, not the eligibility grade.
    # A category that failed its physical gate is a tentative score leader,
    # not a newly verified stage. Preserve other independent findings.
    strongest=max(scores.values())
    score_leader=max(LABELS,key=lambda x:scores[x]) if strongest>0 else None
    score_leader_only=bool(score_leader and score_leader not in selected)
    if score_leader is None:
        selected=[];competing_alternatives=[];tentative_only.clear()
    elif score_leader not in selected:
        category=MEDIUM if score_leader in MEDIUM else BROADCAST if score_leader in BROADCAST else (TV,)
        replaced=[x for x in selected if x in category]
        selected=[x for x in selected if x not in category]
        selected.insert(0,score_leader)
        tentative_only.add(score_leader)
        if score_leader in MEDIUM:
            competing_alternatives=list(dict.fromkeys([x for x in competing_alternatives+replaced if x!=score_leader]))
        elif replaced:
            origin_selection_notes.append('Other broadcast evidence: '+', '.join(f'{x} ({scores[x]:.2f} points)' for x in replaced)+'. Competing interpretation, not a verified second transmission.')
        origin_selection_notes.append(f'{score_leader} has the highest net score ({scores[score_leader]:.2f} points). It is tentative because the source-specific evidence rules did not establish it as a supported origin.')
    if score_leader:
        selected.sort(key=lambda x:(-scores[x],LABELS.index(x)))
        competing_alternatives=[x for x in competing_alternatives if x not in selected and scores[x]>0]
        # The original near-tie message may name a prior ordering; use the
        # final ranked scores and retain lower-ranked interpretations only.
        origin_selection_notes=[n for n in origin_selection_notes if not n.startswith('Competing tentative medium interpretations:')]
        if competing_alternatives:
            origin_selection_notes.append('Competing medium interpretations: '+', '.join(f'{x} ({scores[x]:.2f} points)' for x in competing_alternatives)+'. These are alternatives, not separate recording stages.')
        if len(selected)>1:
            origin_selection_notes.append('Headline order follows net score; confidence is assessed separately for each finding.')
    if faint_trace and F not in selected:
        origin_selection_notes.append('Weak additional FM clue: persistent faint near-19 kHz trace; reception unconfirmed.')
    context.extend(origin_selection_notes)
    def stage_certainty(stage):
        if stage==V and sparse_surface_lead and not (disc_motion or disc_resonance or quiet_disc_specific or strong_disc):return 'Tentative'
        if stage in tentative_only:return 'Tentative'
        if stage==T and not likely_support(T):return 'Tentative'
        if stage==T and tape_clear:return 'Clear'
        if stage==D:
            if not digital_path_support():return 'Tentative'
            if (structured_high_lead or clean_floor_lead or modulated_high_lead) and not any(v['qualified'] and v['test'] in ('digital_highs','digital_floor','digital_filter','digital_stereo','digital_stability') for v in digital_checks):
                return 'Tentative'
        if stage==TV:return 'Likely' if tv_likely else 'Tentative'
        specific=any(c['strength']=='specific' and c['points']>0 for c in contributions[stage])
        independent=sum(v['positive']>0 for v in buckets[stage].values())
        clear_allowed=(stage!='Digital source' and not (stage==V and not (disc_motion or disc_resonance)) and not (stage==F and not fm_verified))
        return 'Clear' if confidence(stage)>=CLEAR_INDEX and (specific or independent>=2) and clear_allowed else 'Likely' if likely_support(stage) or (confidence(stage)>=LIKELY_INDEX and eligible(stage) and stage!=F) else 'Tentative'
    def reported_confidence(stage):
        grade=stage_certainty(stage); value=confidence(stage)
        return min(value,LIKELY_INDEX-1) if grade=='Tentative' else max(LIKELY_INDEX,min(value,CLEAR_INDEX-1)) if grade=='Likely' else max(CLEAR_INDEX,value)
    ranked_stages,groups=stage_groups(selected,scores,reported_confidence,stage_certainty,evidence,metadata,power,response,broadcast)
    if competing_alternatives:
        for group in groups:
            if group['category']=='Recording medium':group['summary']='Competing tentative alternatives: '+', '.join(competing_alternatives)+'. Not separate recording stages.'
    production=[c for c in contributions[D] if c['test'] in ('digital_lines','digital_rhythm','digital_repeats') and c['points']>0]
    if production or digital_line_observation:
        groups.insert(0,{'category':'Production characteristics','findings':[],'summary':'Measured digital-compatible musical precision: '+' '.join(dict.fromkeys([c['reason'] for c in production]+digital_line_observation))+' This may survive an analogue transfer and does not identify the carrier.'})
    fm_filter_unconfirmed=bool(not fm_verified and not fm_independent and not fm_filter_lead
        and fm_gate and 14.5<=fm_cut<=16.5 and fm_drop>=18 and n_response>=2
        and _number(response.get('sharp_sections'),0)>=max(2,math.ceil(n_response*2/3))
        and not response.get('sample_rate_limited')
        and not any(c['points']<0 and c['test']=='bandwidth' for c in contributions[F]))
    if fm_filter_unconfirmed:
        context.append('FM-compatible filtering — reception unconfirmed. The present or an earlier codec may explain this edge; no reception-specific signature qualifies.')
    if scores[F]>0 and not fm_independent and not fm_filter_lead:
        for group in groups:
            if group['category']=='Broadcast history':
                group['summary']=(group['summary']+' ' if group['summary'] else '')+f'FM-compatible filtering or other weak clues ({scores[F]:.2f} points); no qualifying independent FM fingerprint.'
    if scores[A]>0 and not am_independent:
        for group in groups:
            if group['category']=='Broadcast history':group['summary']+=' AM-compatible filtering; no qualifying independent AM reception fingerprint.'
    if not selected:
        result='Origin undetermined';certainty='Unclear';winner='Unknown';percent=0;points=strongest;runner=max(LABELS,key=lambda x:scores[x]);independent=specific=0
    else:
        winner=selected[0];points=scores[winner];percent=reported_confidence(winner)
        runner=max((x for x in LABELS if x!=winner),key=lambda x:scores[x])
        specific=sum(c['strength']=='specific' and c['points']>0 for c in contributions[winner]);independent=sum(v['positive']>0 for v in buckets[winner].values())
        if len(selected)>1:
            result='; '.join(stage_certainty(x)+' '+('TV-related interference' if x==TV else x) for x in selected)
            certainty={'Clear':'High','Likely':'Possible','Tentative':'Tentative'}[stage_certainty(winner)]
        elif winner==TV:
            result=stage_certainty(winner)+' TV-related interference; recording origin undetermined';certainty={'Clear':'High','Likely':'Possible','Tentative':'Tentative'}[stage_certainty(winner)]
        else:
            certainty='High' if stage_certainty(winner)=='Clear' else 'Possible' if stage_certainty(winner)=='Likely' else 'Tentative'
            if winner in tentative_only:certainty='Tentative'
            if winner=='Digital source' and certainty=='High':certainty='Possible'
            result=('Clear finding: ' if certainty=='High' else 'Likely ' if certainty=='Possible' else 'Tentative ')+winner
    if tentative_only:context.insert(0,'Tentative leads retain weak measured evidence for review; they are not confirmed origins.')
    if len(selected)>1:context.insert(0,'Additional supported origin and equipment clues may coexist; each has its own confidence grade.')
    if competing_alternatives:context.insert(0,'Competing medium clues are alternative interpretations, not evidence of multiple transfers.')
    if T in selected:
        context.append('Cassette / Tape denotes analogue magnetic-tape-compatible evidence; compact cassette, open reel, cartridge and microcassette are not individually identified. DAT is digital and need not exhibit mechanical audio pitch variation.')
    if TV in selected:context.insert(0,'A TV scan line may originate from nearby equipment; TV-related interference is not proof of a television broadcast.')
    if not selected:detail='Evidence remains insufficient to identify a recording medium or broadcast source. See individual measurements and weighted scores.'
    else:detail=' '.join([v for x in selected+competing_alternatives for v in evidence[x]]+context[:4])
    detail+=' Scores are heuristic evidence weights, not calibrated probabilities or a reconstruction of the original master.'
    return {'result':result,'certainty':certainty,'detail':detail,'evidence':evidence.get(winner,[]),'supported_stages':ranked_stages,'competing_origins':[{'source':x,'score':scores[x],'certainty':'Tentative','evidence':evidence[x]} for x in competing_alternatives],'stage_assessments':groups,'context':context,'score_contributions':contributions,'evidence_buckets':buckets,'alternative':runner,'guess_percent':int(percent),'fallback_guess':False,'low_fidelity':fidelity,'tentative_lead_reasons':new_leads,'origin_selection_notes':origin_selection_notes,'digital_evidence':digital_report,
            'metrics':{'clue_scores':dict(sorted(scores.items(),key=lambda x:-x[1])),'leading_score':round(points,2),'runner_up_score':round(scores[runner],2),'score_margin':round(points-scores[runner],2),'independent_supports':independent,'specific_supports':specific,'confidence_percent':int(percent),'source_rank':winner,'score_leader_only':score_leader_only,'fm_cutoff_qualifies':fm_gate,'fm_origin_verified':fm_verified,'fm_independent_support':fm_independent,'fm_filter_lead':fm_filter_lead,'fm_side_shape_lead':fm_noise_shape_lead,'fm_side_shape_excerpts':fm_side_shape,'tentative_spectral_fm':tentative_spectral_fm,'fm_combined_filter_lead':fm_combined_filter_lead,'fm_copy_filter_lead':fm_copy_filter_lead,'weak_tape_cluster':weak_tape_cluster,'subthreshold_tape_cluster':tiny_tape_cluster,'subthreshold_alignment_excerpts':tiny_delay_sections,'varying_small_alignment':varying_delay_sections,'fixed_electronic_skew':fixed_electronic_skew,'restricted_impulse_shape':restricted_impulse_shape,'modulated_high_lead':modulated_high_lead,'prefilter_digital_lead':prefilter_digital_lead,'uncertain_video_wow':uncertain_video_wow,'digital_stereo_only':digital_stereo_only,'surface_scan_grade':surface_grade,'sparse_surface_lead':sparse_surface_lead,'structured_high_lead':structured_high_lead,'clean_floor_lead':clean_floor_lead,'tape_physical_groups':tape_groups,'tape_corroborated':tape_corroborated,'fm_filter_unconfirmed':fm_filter_unconfirmed,'shifted_pilot_support':shifted_support,'fm_shifted_likely':shifted_likely,'fm_likely_corroborated':fm_likely_corroborated,'fm_unverified_bandwidth_points':fm_unverified_bandwidth_points,'fm_codec_status':fm_codec_status,'fm_codec_category':fm_codec_category,'rds_validated':rds_real,'fm_cutoff_khz':round(fm_cut,2) if fm_cut else None,'am_cutoff_qualifies':am_gate,'am_inner_lead':am_inner_lead,'am_inner_edges':am_inner_edges,'am_independent_support':am_independent,'am_cutoff_khz':round(cutoff,2) if am_gate else None,'broad_high_sections':int(_number(bm.get('broad_high_sections'),0)),'broad_above_12_sections':int(_number(bm.get('broad_above_12_sections'),0)),'am_broadband_exclusion':broad_am and not rds_real,'am_single_edge_conflict':am_single_edge_conflict,'am_upper_programme_sections':high_programme,'shifted_disc_candidate':shifted_disc}}

"""Rank audible recording paths using independent, observable clues.

These scores are explanatory heuristics, not calibrated probabilities of the
original master. A cassette recording of FM can contain *both* signatures.
A consistent direct pilot can support FM without a detected edge. Weak spectral features require corroboration.
"""
from __future__ import annotations
import math
import re
from math import isfinite

LABELS = ('Vinyl / Record', 'Cassette / Tape', 'FM radio', 'AM radio',
          'TV / Video signal', 'Digital source')
CONFIRMED = ('Strong', 'High')
USABLE = CONFIRMED + ('Possible', 'Tentative')


def _number(value, default=None):
    try:
        n = float(value)
        return n if isfinite(n) else default
    except (ValueError, TypeError, OverflowError):
        return default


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
    if declared is not None and declared>=observed+1.75:
        return base,f'FM-compatible edge lies {declared-observed:.2f} kHz below the declared encoder low-pass ({declared:.2f} kHz); an earlier filter is plausible, not necessarily FM','earlier_filter'
    if declared is not None and abs(declared-observed)<=1.25:
        return min(base,1.0),f'FM-compatible bandwidth, but the measured edge is close to the declared {declared:.2f} kHz encoder low-pass','encoder_match'
    return min(base,2.0),'FM-compatible bandwidth, but potentially attributable to lossy encoding; no decisive encoder-filter distinction','ambiguous'


def score_origin(*, rotation, surface, broadcast, pilot, ndr, dropout,
                 bandwidth, metadata, stereo, phase, wow, power, speed,
                 rds=None, hiss=None, analog=None, fingerprints=None):
    """Give a ranked best guess with measured supporting evidence and caveats."""
    scores = {name: 0.0 for name in LABELS}
    evidence = {name: [] for name in LABELS}
    evidence_strengths = {name: [] for name in LABELS}
    context = []
    contributions = {name: [] for name in LABELS}

    def add(which, weight, reason, strength='support', *, test):
        weight = round(float(weight), 2)
        scores[which] += weight
        evidence[which].append(reason)
        evidence_strengths[which].append(strength)
        contributions[which].append({"points":round(float(weight),2),"reason":reason,"strength":strength,"test":test})

    rotation = rotation or {}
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
    # Power-system and absolute-speed readings do not identify a medium.
    # Keep the keyword arguments for compatibility with existing callers.
    rds = rds or {}
    hiss = hiss or {}

    rpm = str(rotation.get('result', ''))
    valid_rotation = bool(not rotation.get('display_only_guess') and rotation.get('certainty') in USABLE and re.search(r'\b(33|45|78)\s*(?:⅓\s*)?RPM\b', rpm, re.I))
    rpm_number=re.search(r'\b(33|45|78)\s*(?:⅓\s*)?RPM\b',rpm,re.I)
    nominal_rpm=_number(rotation.get('nominal_rpm'))
    if nominal_rpm is None and rpm_number:
        nominal_rpm=100/3 if rpm_number.group(1)=='33' else float(rpm_number.group(1))
    fitted_rpm=_number((rotation.get('metrics') or {}).get('measured_rpm'),nominal_rpm)
    # A record's random surface crackle AND recurring RPM-related clicks are
    # strong, complementary clues; do not count percussion as conclusive.
    analog = analog or {}
    s = str(surface.get('result', '')).lower()
    if surface.get('certainty') in USABLE and 'crackle' in s and not s.startswith('no '):
        w = 7.0 if surface['certainty'] in CONFIRMED else 4.0 if surface['certainty']=='Possible' else 1.2
        sections=(analog.get('surface') or {}).get('sections') or []
        quiet=sum(_number(v.get('quiet_frames'),0) for v in sections)
        crackly=sum(_number(v.get('crackly_frames'),0) for v in sections)
        quiet_sections=sum(_number(v.get('quiet_frames'),0)>=2 for v in sections)
        quiet_clicks=sum(_number(v.get('quiet_clicks'),0) for v in sections)
        corroborated=quiet>=3 and crackly>=14 and (quiet_sections>=2 or quiet_clicks>=2)
        if surface['certainty']=='Tentative' and corroborated: w=1.6
        why=(' Repeated crackly quiet frames give limited additional support, even without an established repeating click.' if surface['certainty']=='Tentative' and corroborated else '')
        # Both detectors use short impulses; discount overlap, not the RPM fit.
        if valid_rotation and rotation.get('certainty') in CONFIRMED: w *= .75
        add('Vinyl / Record', w, 'Disc-like impulsive noise or granular crackle was measured; percussion and other noise can imitate it.'+why,
            'specific' if surface.get('certainty') in CONFIRMED else 'support', test='crackle')
    if valid_rotation:
        w = 8.5 if rotation['certainty'] in CONFIRMED else 6.5 if rotation['certainty']=='Possible' else 1.2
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
    event_valid=bool(event.get('certainty') in CONFIRMED+('Possible',) and not event.get('ambiguous') and event.get('measured_rpm'))
    texture_valid=texture.get('certainty') in CONFIRMED+('Possible',)
    if event_valid:
        w=max(0.,6.0-existing)
        if w:add('Vinyl / Record',w,f"Similar noise bursts independently fitted a {event['measured_rpm']:.2f} RPM interval in {event['matched_sections']} of {event['tested_sections']} excerpts; musical attacks can imitate these events.",'specific',test='rotation')
        existing+=w
    if texture_valid:
        target=5.5 if texture['certainty'] in CONFIRMED else 4.0
        w=max(0.,target-existing)
        if w:add('Vinyl / Record',w,f"Broadband high-frequency noise repeats every {texture['period_s']:.3f} seconds (about {texture['measured_rpm']:.1f} RPM) in {texture['matched_sections']} of {texture['tested_sections']} excerpts. Repetition is compatible with a rotating record but not proof.",'specific' if w>=4 else 'support',test='rotation')
        existing+=w
    agreement=rotation.get('rotation_agreement') or {}
    if agreement.get('agreeing_pairs') and not agreement.get('conflicting_pairs') and not event.get('ambiguous') and existing>=4:
        add('Vinyl / Record',min(2.,max(0.,10.5-existing)), 'Different rotation measurements agree within 2%; limited additional support because they use the same recording.', 'support',test='rotation')

    # Broadband hiss is common on analog tape, but is not tape-specific. Only
    # a fairly steady broadband floor earns weight: high cymbals or electronic
    # music alone can resemble hiss.
    hm = hiss.get('metrics') or {}
    hiss_result = str(hiss.get('result', '')).lower()
    hiss_found = bool(hiss.get('certainty') in USABLE and 'hiss' in hiss_result and 'no ' not in hiss_result and 'not detected' not in hiss_result)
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
        if corroborated_wow or (matched and wobble_rate <= 1.45):
            explanation=(f'consistent with the independently fitted {fitted_rpm:.2f} RPM click pattern' if corroborated_wow else f'near the {matched[0]} nominal rotation rate')
            add('Vinyl / Record', (3.5 if wow.get('certainty') in CONFIRMED else 2.5) if corroborated_wow else (2.0 if wow.get('certainty') in CONFIRMED else 1.2),
                f'Pitch wobbles about {wobble_rate:.3f} times per second, {explanation}; an off-centre record can do this.', 'support', test='wow')
            add('Cassette / Tape', .5, 'Tape transports can also produce regular pitch wobble.', test='wow')
        else:
            weight = (3.0 if wobble_rate>=6 else 2.3) if wow.get('certainty') in CONFIRMED else (2.4 if wobble_rate>=6 else 1.6)
            add('Cassette / Tape', weight,
                f'The measured pitch varies {wobble_cents:.1f} cents RMS at {wobble_rate:.2f} cycles/second, consistent with mechanical tape-transport instability.',
                'support', test='wow')
            add('Vinyl / Record',.6,'Turntable motors can cause similar pitch fluctuations.', test='wow')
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
        add('Cassette / Tape', (6.0 if variable>=2 else 5.5) if variable else 2.5 if fixed>=2 else 1.5,
            f'Coherent interchannel timing differences in two frequency bands: {n} accepted half-second frames; {variable} varying and {fixed} fixed-delay excerpt(s), largest measured delay span {span:.3f} ms. Compatible with tape-head alignment; stereo processing remains an alternative.',
            'specific' if variable else 'support', test='alignment')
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
    if len(treble_events)>=2 or drops>=3:tape_families.append('repeated signal loss')
    if wobble_good and not corroborated_wow and wobble_rate>=6:tape_families.append('tracked flutter')
    if len(tape_families)>=2:
        add('Cassette / Tape',1.5 if len(tape_families)==2 else 3.,'Distinct mechanical tape-compatible effects corroborate one another: '+', '.join(tape_families)+'.',test='tape_corroboration')
    rsecs=[r for r in ru.get('sections',[]) if r.get('candidate')]
    if rsecs:
        add('Vinyl / Record',.8 if len(rsecs)>=2 else .4,
            f'Persistent 10–35 Hz low-frequency energy in {len(rsecs)} excerpt(s) could be turntable rumble; bass, handling and other machinery can mimic it.', test='rumble')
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
    strong_disc=bool(texture.get("certainty") in CONFIRMED or (disc_pattern and (disc_crackle or disc_wow or repeat_rpm)) or (disc_crackle and rotation.get('certainty') in ('High','Strong','Possible') and disc_wow))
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
                   and not pr.startswith('no ') and 'unavailable' not in pr and 'not detected' not in pr)
    residual_pilot=pilot_found and (pilot.get('metrics') or {}).get('pilot_tier')=='residual'
    direct_pilot=pilot_found and not residual_pilot
    pilot_tier=(pilot.get('metrics') or {}).get('pilot_tier')
    ndr_result=str(ndr.get('result','')).lower()
    ndr_found = (ndr.get('certainty') in USABLE and 'detected' in ndr_result and 'not detected' not in ndr_result and not ndr_result.startswith('no '))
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
            if fm_codec_category=='encoder_match':edge_weight=min(edge_weight,1.)
            elif fm_codec_category=='ambiguous':edge_weight=min(edge_weight,2.)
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
        if not (direct_pilot or rds_real) and _number(rm.get('candidate_excerpts'),0)>=1:
            w=2.0 if _number(rm.get('candidate_excerpts'),0)>=2 else 1.0
            w=max(0.,w-1.5) if residual_pilot else w
            if w: add('FM radio',w,'Diffuse excess stereo-difference noise in quiet correlated audio is compatible with stereo reception; mixing, tape and lossy encoding can imitate it.',test='fm_reception')
        if pilot_found and not rds_real:
            # A persistent technical reference is much more discriminating than
            # hiss, generic treble loss, or a plausible low-pass edge alone.
            w = 1.5 if residual_pilot else 18.0 if pilot['certainty'] in CONFIRMED else 9.0 if pilot['certainty']=='Possible' else 2.3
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
            w=12.0 if pilot['certainty'] in CONFIRMED else 4.5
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
        if _number(response.get('broad_high_sections'),0)>=required and 18/ratio>15.5:
            add('FM radio',-6.0,'Substantial broadband energy above 18 kHz weighs against ordinary FM programme audio; isolated tones and weak residual hiss are excluded.',test='bandwidth')
        elif _number(response.get('broad_above_fm_sections'),0)>=required and 16.5/ratio>15.5:
            add('FM radio',-4.0,'Substantial broadband content at 16.5–18 kHz extends above the usual 15 kHz FM programme cutoff; isolated tones and weak residual hiss are excluded.',test='bandwidth')
        if any(c['points']<0 and c['test']=='bandwidth' for c in contributions['FM radio']):
            context.append('High-frequency programme-like energy weighs against ordinary FM reception; a pilot or an earlier FM stage may still be present.')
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
    tv_strong = tv_found and broadcast.get('certainty') in CONFIRMED
    if tv_found:
        # Strong scan-line evidence should outrank generic analog artifacts.
        # It is still evidence of TV-related equipment, not proof of a TV broadcast.
        weight = 12.0 if tv_strong else 5.5 if broadcast.get('certainty')=='Possible' else 1.5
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
    near_mono=not mono and (str(stereo.get('result','')).lower()=='dual mono / near-mono' or (corr is not None and corr>=.98))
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
        add('AM radio',-6.0,'Repeated substantial broadband energy above 12 kHz weighs against conventional AM receiver audio.',test='bandwidth')
    features=(fingerprints or {}).get('known',[])
    def qualified(nominal,kind,channel=None):
        return any(v.get('type')==kind and v.get('nominal_hz')==nominal and abs(v.get('frequency_hz',nominal)-nominal)<=(.25 if nominal<30 else 20) and v.get('frames',0)>=3 and v.get('persistence_percent',0)>=60 and v.get('prominence_db',0)>=18 and (channel is None or v.get('channel')==channel) for v in features)
    stereo_am=bool(not mono and not near_mono and any(qualified(hz,'tone','L-R') for hz in (5,10,15,25)))
    am_gate=bool(not broad_am and not rds_real and cutoff is not None and 2<=cutoff<=10.5 and nyq>=cutoff+1.5 and 'sample rate limits' not in bw.lower() and (am_sharp or 'Narrow range' in bw) and (mono or near_mono or (stereo_am and am_sharp)))
    if am_gate:
        weight=((5.0 if 3<=cutoff<=8 else 3.5 if 8<cutoff<=10.5 else 2.0) if am_sharp else (1.0 if cutoff<3 else 2.0))*(1 if mono else .65 if stereo_am else .75)
        if low_bit: weight*=.80 if mono and cutoff<=6.5 and bitrate>=48 else .60
        channel_text='one stored or effectively identical mono channel' if mono else 'stereo with a candidate low-frequency ID line' if stereo_am else (f'near-mono channel correlation {corr:.3f}' if corr is not None else 'near-mono channel format')
        edge_text=f'; {int(am_count)}/{int(count)} excerpts have a repeated {am_drop:.1f} dB filter edge' if am_sharp else '; a repeatable steep edge was not established'
        add('AM radio',weight,f'Audio is restricted to approximately {cutoff:.2f} kHz with {channel_text}{edge_text}. This is consistent with AM receiver audio, but tape, voice filters and codec filtering may imitate it.', test='bandwidth')
        if low_bit: context.append('Low-bitrate encoding can contribute to the AM-like bandwidth; confidence is reduced.')
        if not am_sharp: context.append('Mono and limited treble alone are weak evidence of AM reception.')
        if stereo_am:
            add('AM radio',1.5,'Persistent low-frequency AM-stereo identification candidate in L−R, alongside a narrow bandwidth. Low-frequency mechanical noise can imitate it.',test='am_stereo')
        if any(qualified(hz,'tone') or qualified(hz,'notch') for hz in (9000,10000)):
            add('AM radio',1.0,'A persistent 9 or 10 kHz whistle or suppression notch corroborates an AM-compatible path.',test='am_whistle')
    elif cutoff is not None and 2<=cutoff<=10.5 and not (mono or near_mono):
        context.append('The narrow bandwidth resembles some AM receivers, but materially different stereo channels weaken the conventional AM interpretation.')

    if fm_gate and qualified(19000,'notch') and not pilot_found and not rds_real:
        add('FM radio',1.0,'A persistent, two-sided 19 kHz suppression notch with FM-compatible bandwidth is a weak receiver-filter clue.',test='pilot_notch')

    if variable and len(tape_families)>=2 and not strong_disc and scores['Vinyl / Record']>=scores['Cassette / Tape'] and scores['Vinyl / Record']-scores['Cassette / Tape']<=1.0:
        adjustment=max(-1.5,scores['Cassette / Tape']-.25-scores['Vinyl / Record'])
        scores['Vinyl / Record']+=adjustment
        reason='Head-alignment evidence is more discriminating than uncorroborated record-like noise; vinyl is ranked below tape unless independent disc signatures are strong.'
        contributions['Vinyl / Record'].append({'points':round(adjustment,2),'reason':reason,'strength':'conflict adjustment','test':'conflict'})
        context.insert(0,reason)

    strongest=max(scores.values())
    if strongest<.6:
        return {'result':'Origin undetermined','certainty':'Unclear','detail':'No measured evidence distinguishes a recording medium or broadcast source. Digital storage does not identify the original medium.','evidence':[],'supported_stages':[],'context':context,'score_contributions':contributions,'guess_percent':0,'fallback_guess':False,'metrics':{'clue_scores':{k:round(v,2) for k,v in scores.items()},'source_rank':'Unknown','leading_score':round(strongest,2),'fm_cutoff_qualifies':fm_gate,'fm_codec_status':fm_codec_status,'fm_codec_category':fm_codec_category,'am_cutoff_qualifies':am_gate,'rds_validated':rds_real}}

    winner=max(LABELS,key=lambda item:scores[item])
    points=scores[winner]
    runner=max((x for x in LABELS if x!=winner),key=lambda name:scores[name])
    margin=points-scores[runner]
    specific=sum(x=='specific' for x in evidence_strengths[winner])
    independent=len(evidence[winner])
    # Compare competing media with other media and broadcasts with other
    # broadcasts, rather than treating a tape recording of radio as a contradiction.
    media=('Vinyl / Record','Cassette / Tape'); transmissions=('FM radio','AM radio','TV / Video signal')
    def confidence(name):
        pts=scores[name]
        if name=='Digital source': return 38 if pts>=1.5 else 32
        competitors=media if name in media else transmissions
        competitor=max((scores[x] for x in competitors if x!=name),default=0)
        dominance=pts/(pts+max(0,competitor)+2.7) if pts>0 else 0
        completeness=min(1.,max(0,pts)/7.)
        pct=round(35+62*dominance*completeness)
        if name=='AM radio': pct=min(pct,68 if am_sharp and mono and not low_bit else 59)
        if name=='TV / Video signal': pct=min(pct,76 if tv_strong else 60)
        if name=='FM radio' and not rds_real and (not pilot_found or pilot.get('certainty') not in CONFIRMED): pct=min(pct,72 if direct_pilot else 65)
        if name=='FM radio' and not fm_gate and not rds_real:pct=min(pct,72 if pilot.get('certainty') in CONFIRMED else 55)
        if name=='Cassette / Tape' and len(evidence[name])<2: pct=min(pct,60)
        return max(26,min(95,pct))
    percent=confidence(winner)
    medium=max(media,key=lambda x:scores[x]); transmission=max(transmissions,key=lambda x:scores[x])
    selected=[winner]
    tentative_secondary=set()

    def distinct_stage_evidence(stage):
        # Shared hiss is compatible with many media, not independent proof of
        # a second medium. Require a meaningful medium-specific measurement.
        tests={
            'Vinyl / Record':('rotation','crackle','wow','rumble'),
            'Cassette / Tape':('alignment','dropouts','treble','wow','tape_corroboration'),
            'FM radio':('bandwidth','pilot','rds','notch','fm_reception','pilot_notch'),
            'AM radio':('bandwidth','am_whistle','am_stereo'),
            'TV / Video signal':('tv',),
        }.get(stage,())
        # Tiny nonspecific cross-medium contributions (e.g. 0.5 wow) do
        # not establish a physical stage. FM/AM bandwidth gates still apply.
        if stage=='FM radio' and not (fm_gate or rds_real or (direct_pilot and pilot.get('certainty') in ('High','Strong','Possible'))): return False
        if stage=='AM radio' and not am_gate: return False
        return any(c['test'] in tests and c['points']>=1.2 for c in contributions[stage])

    if winner!='Digital source':
        for stage in (medium,transmission):
            if stage in selected: continue
            if stage=='Cassette / Tape' and not any(
                c['test'] not in ('hiss','bandwidth') and c['points']>0
                for c in contributions[stage]):
                continue
            if scores[stage]>=3.8 and confidence(stage)>=48:
                selected.append(stage)
            elif (scores[stage]>=2.5 and distinct_stage_evidence(stage)
                  and distinct_stage_evidence(winner)
                  and ((winner in media and stage in transmissions)
                       or (winner in transmissions and stage in media))):
                # Different categories are compatible, not runners-up that
                # must defeat one another. Keep this weaker interpretation
                # explicitly tentative, without modifying the underlying score.
                selected.append(stage)
                tentative_secondary.add(stage)
        if tv_strong and (rds_real or (direct_pilot and pilot.get('certainty') in CONFIRMED and scores['FM radio']>=3.8)):
            for stage in ('FM radio','TV / Video signal'):
                if stage not in selected: selected.append(stage)
                tentative_secondary.discard(stage)
            context.insert(0,'Both FM and TV-related technical signals are supported. The TV tone may reflect nearby equipment rather than a second broadcast.')
        if variable and strong_disc and scores['Vinyl / Record']>=4 and scores['Cassette / Tape']>=4:
            for stage in media:
                if stage not in selected: selected.append(stage)
                tentative_secondary.discard(stage)
    def stage_certainty(stage):
        if stage in tentative_secondary or confidence(stage)<48: return 'Tentative'
        return 'Stronger evidence' if confidence(stage)>=70 else 'Possible'
    ranked_stages=[{'source':x,'score':round(scores[x],2),'confidence':confidence(x),
                    'certainty':stage_certainty(x),
                    'evidence':evidence[x], 'stage':'Physical medium' if x in media else 'Broadcast / transmission' if x in transmissions else 'Unresolved source'} for x in selected]
    if len(selected)>1:
        if any(x in media for x in selected) and any(x in transmissions for x in selected):
            context.insert(0,'A physical medium and broadcast transmission may coexist: a record or tape may have been played on radio or TV, or a broadcast may have been recorded onto tape or disc. Their sequence is unknown.')
        else:
            context.insert(0,'Multiple source-related signatures are supported. Their sequence and whether they represent separate recording stages are unknown.')
        if tentative_secondary:
            context.insert(0,'The additional stage is tentative; its independent evidence is compatible with the leading interpretation but does not confirm a combined recording history.')
    if winner=='Digital source':
        certainty='Tentative'
        result='Best guess: Digital source'
    else:
        certainty='High' if percent>=70 and (specific or independent>=2) else 'Possible' if percent>=48 else 'Tentative'
        result=('Likely ' if certainty=='High' else 'Possible ' if certainty=='Possible' else 'Tentative ')+winner
    if winner=='TV / Video signal':
        result=('Possible ' if certainty!='Tentative' else 'Tentative ')+'TV / video-related signal'
        certainty='Possible' if certainty=='High' else certainty
    if len(selected)>1:
        if tentative_secondary:
            result='Tentative combined origin: '+' + '.join(selected)
            # Do not promote the confidence of the leading stage merely
            # because another compatible stage was identified.
        else:
            result='Possible combined origin: '+' + '.join(selected)
            certainty='Possible' if certainty=='Tentative' else certainty
    detail_parts=[v for stage in selected for v in evidence[stage]]+context[:4]
    detail_parts.append(f'Leading clue score {points:.1f}; runner-up {runner} at {scores[runner]:.1f}.')
    detail_parts.append('The percentage is a heuristic evidence score, not a measured probability of the original master format.')
    detail_parts.append('A recording may pass through radio, tape, disc and digital copies in succession.')
    ordered=sorted(scores.items(),key=lambda x:-x[1])
    return {'result':result,'certainty':certainty,'detail':' '.join(detail_parts),
            'evidence':evidence[winner], 'supported_stages':ranked_stages, 'context':context, 'score_contributions':contributions,
            'alternative':runner,'guess_percent':int(percent),
            'fallback_guess':winner=='Digital source',
            'metrics':{'clue_scores':{k:round(v,2) for k,v in ordered},
                       'leading_score':round(points,2),'runner_up_score':round(scores[runner],2),
                       'score_margin':round(margin,2),'independent_supports':independent,
                       'specific_supports':specific,'confidence_percent':int(percent),
                       'source_rank':winner,'fm_cutoff_qualifies':fm_gate,'fm_codec_status':fm_codec_status,'fm_codec_category':fm_codec_category,'rds_validated':rds_real,
                       'fm_cutoff_khz':round(fm_cut,2) if fm_cut else None,
                       'am_cutoff_qualifies':am_gate,'am_cutoff_khz':round(cutoff,2) if am_gate else None,
                       'broad_high_sections':int(_number(bm.get('broad_high_sections'),0)),
                       'broad_above_12_sections':int(_number(bm.get('broad_above_12_sections'),0)),
                       'am_broadband_exclusion':broad_am and not rds_real}}

"""Central, inexpensive provenance decisions on existing measurements.

These are BETA decision gates, not trained probabilities. Keep measured timing,
physical media, broadcast evidence, interference and storage history separate.
"""
from math import isfinite, ceil
from collections import defaultdict

RECORD_SPEEDS = (100/3, 45., 78.)
MEDIUM = ('Vinyl / Record', 'Cassette / Tape', 'Digital source')
BROADCAST = ('FM radio', 'AM radio')
TV = 'TV / Video signal'


def number(v, default=0.):
    try:
        n = float(v)
        return n if isfinite(n) else default
    except (ValueError, TypeError, OverflowError):
        return default


def harmonic_ratio(a, b, tolerance=.025):
    if not a or not b or min(a,b)<=0:return None
    ratio=max(a,b)/min(a,b)
    return next((r for r in (2.,3.,1.5,4/3) if abs(ratio/r-1)<=tolerance),None)


def measured_harmonic_candidates(rotation):
    """Retain real, screened alternatives; never manufacture a doubled RPM."""
    anchors=[f for k in ('event_rotation','surface_rotation') if (f:=rotation.get(k)) and not f.get('ambiguous') and not f.get('rhythm_like') and number(f.get('matched_sections'))>=2 and number(f.get('measured_rpm'))>0]
    if not anchors:return []
    grouped=defaultdict(list)
    for kind, rows_key, fits_key in (('bursts','noise_event_trials','patterns'),('texture','rotation_noise_trials','candidates'),('texture','granular_rotation_trials','candidates')):
        for row in rotation.get(rows_key,[]):
            for fit in row.get(fits_key,[]):
                rpm=number(fit.get('rpm'))
                if rpm<=0 or fit.get('rhythm_like') or (fit.get('musical_screen') or {}).get('rhythm_like'):continue
                if not (18<=rpm<=45 or 60<=rpm<=110 or 300<=rpm<=450):continue
                if 76<=rpm<=84 or min(abs(rpm/r-1) for r in RECORD_SPEEDS)<=.075:continue
                anchor=next((a for a in anchors if harmonic_ratio(rpm,number(a['measured_rpm']))),None)
                if not anchor:continue
                # Require the actual measured candidate, already screened by its detector.
                if number(fit.get('score'))<=0:continue
                grouped[kind].append((rpm,row.get('excerpt'),anchor['measured_rpm'],number(fit['score'])))
    candidates=[]
    for kind, rows in grouped.items():
        for rpm, _, anchor, _ in rows:
            cluster=[v for v in rows if abs(v[0]/rpm-1)<=.018]
            excerpts={v[1] for v in cluster if v[1] is not None}
            if not excerpts:continue
            measured=sorted(v[0] for v in cluster)[len(cluster)//2]
            tested=max(len(rotation.get('noise_event_trials',[])),len(rotation.get('rotation_noise_trials',[])),len(excerpts))
            candidate={'rpm':measured,'kind':kind,'matched':len(excerpts),'tested':tested,'repeated':False,'qualified':False,'harmonic_alternative':True,'related_to_rpm':anchor,'ratio':harmonic_ratio(measured,anchor)}
            if not any(abs(c['rpm']/measured-1)<=.018 and c['kind']==kind for c in candidates):candidates.append(candidate)
    return sorted(candidates,key=lambda c:(c['matched'],c['kind']=='bursts'),reverse=True)


def validate_click_rotation(rotation):
    """A timing fit is not automatically an isolated surface-defect pattern.

    Existing density-adjusted chance screens remain in the fitter. This gate
    additionally requires independent excerpt recurrence or a particularly
    convincing single excerpt with physical click evidence. No p-value is
    claimed: the detector searched many candidate periods before this check.
    """
    nominal=rotation.get('nominal_rpm')
    fits=[f for f in rotation.get('click_matches',[]) if f.get('rpm')==nominal]
    if not fits:return {'status':'not_measured','independent_excerpts':0,'detail':'No nominal click fit to validate.'}
    strong=[]; intervals=[]; rejected=0
    for f in fits:
        screen=f.get('musical_screen') or {}
        times=f.get('click_times_s') or []
        if not times:continue
        sharp=number(screen.get('sharp_fraction'),number(f.get('impulse_energy_fraction')))
        quiet=number(screen.get('quiet_fraction'),number(f.get('quiet_click_fraction')))
        onset=number(screen.get('music_onset_fraction'))
        physical=sharp>=.30 or quiet>=.25
        music=onset>=.45 and not physical
        if f.get('rhythm_like') or music or f.get('tentative_fit') or f.get('ambiguous'):
            rejected+=1;continue
        # Nonoverlapping click support, not the count of channels or fits.
        start,end=min(times),max(times)
        if len(times)>=7 and end-start>=6 and (physical or (screen.get('checked_events',0)>=7 and onset<.35)):
            intervals.append((start,end))
        groups=f.get('phase_groups') or []
        if (physical and onset<=.30 and len(times)>=10 and number(f.get('fit_error_ms'),999)<=12
            and any(number(g.get('events'))>=8 and number(g.get('coverage'))>=.65 and number(g.get('consecutive_pairs'))>=5 for g in groups)):
            strong.append(f)
    independent=0; last=-float('inf')
    for start,end in sorted(intervals,key=lambda x:x[1]):
        if start>last:independent+=1;last=end
    verified=independent>=2 or bool(strong)
    detail=(f'{independent} nonoverlapping interval(s) with usable click support; {rejected} onset-dominated, ambiguous or weak fit(s). '
            +('A repeatable or physically impulsive click pattern supports nominal RPM.' if verified else 'Timing remains a candidate; independent recurrence or strong isolated-click evidence is lacking.'))
    return {'status':'supported' if verified else 'tentative','independent_excerpts':independent,'strong_single_fit':bool(strong),'rejected_fits':rejected,'detail':detail}


def stage_groups(selected, scores, confidence, certainty, evidence, metadata, power, response, broadcast):
    """Build an explicit report even when no stage can be identified."""
    stages=[]
    category_by_source={**dict.fromkeys(MEDIUM,'Recording medium'),**dict.fromkeys(BROADCAST,'Broadcast history'),TV:'Electrical / equipment interference'}
    for name in selected:
        stages.append({'source':name,'score':round(scores[name],2),'confidence':confidence(name),'certainty':certainty(name),'evidence':evidence[name],'stage':category_by_source[name]})
    groups=[]
    for name,unknown in (('Recording medium','Undetermined: no sufficiently specific medium evidence.'),('Broadcast history','Undetermined: no sufficiently specific radio evidence.'),('Electrical / equipment interference','No sufficiently specific equipment fingerprint established.')):
        found=[v for v in stages if v['stage']==name]
        notes=[]
        if name=='Recording medium' and any(v['source']=='Cassette / Tape' for v in found):
            notes.append('Analogue magnetic-tape-compatible evidence; cassette, open reel, cartridge and microcassette are not individually identified. DAT stores digital audio, not analogue audio on tape.')
        if name=='Electrical / equipment interference':
            if found:notes.append('TV scan-frequency evidence can arise from nearby equipment; a TV broadcast is not established.')
            if power and power.get('certainty') in ('High','Strong','Possible','Tentative') and power.get('result'):notes.append(str(power['result'])+' (mains reference; does not identify the medium).')
        groups.append({'category':name,'findings':found,'summary':' '.join(notes) if notes else ('' if found else unknown)})
    facts=(metadata.get('file_history') or {}).get('facts') or {}
    codec=metadata.get('codec')
    parts=[]
    if codec:parts.append('Stored format: '+str(codec).upper())
    if facts.get('encoder'):parts.append('Encoder: '+str(facts['encoder']))
    if response.get('encoder_lowpass_khz') is not None:parts.append('Declared encoder low-pass: '+str(response['encoder_lowpass_khz'])+' kHz')
    fp=response.get('codec_fingerprint') or {}
    if fp.get('sfb21_aligned') or fp.get('adaptive_codec_candidate'):parts.append('Measured cutoff is codec-compatible; earlier filtering remains possible')
    groups.append({'category':'Subsequent processing / stored file','findings':[],'summary':'. '.join(parts)+('. ' if parts else '')+'Storage encoding is not evidence of a digital original.'})
    return stages,groups

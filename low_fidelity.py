"""Low-fidelity clues for the tentative tier only; not a medium classifier.
No source labels, filenames or known recording histories are inputs.
"""
from math import ceil, isfinite

def number(x, default=0.):
    try:
        v=float(x)
        return v if isfinite(v) else default
    except (TypeError,ValueError):return default

def assess(response, analog, phase=None):
    sections=response.get('excerpt_measurements') or []
    n=len(sections); need=max(2,ceil(n*.5))
    slopes=[s['pre_edge_decay_db'] for s in sections if s.get('pre_edge_decay_db') is not None]
    dull=sum(v>=15 for v in slopes)
    narrow=sum(2.5<=number(s.get('range_khz'))<=9 for s in sections)
    noise=[]
    for s in (analog.get('hiss') or {}).get('sections',[]):
        f=(s.get('under_music') or {}).get('interpartial_floor') or {}
        if (number(f.get('matching_blocks'))>=5 and number(f.get('flatness'))>=.65 and -82<=number(f.get('level_dbfs'),-999)<=-27):noise.append(f)
    # Programme-dominated flat noise is not necessarily tape hiss. Use only
    # as one weak family and require recurrence, not one noisy musical note.
    delay=sum(number(s.get('accepted'))>=5 and abs(number(s.get('median_ms')))>=.025 for s in (analog.get('alignment') or {}).get('sections',[]))
    bands=((phase or {}).get('metrics') or {}).get('band_correlation_excerpts') or []
    stereo_loss=sum(v.get('Mid') is not None and v.get('High') is not None and number(v['Mid'])-number(v['High'])>=.25 and max(number(v.get('Bass')),number(v['Mid']))>=.35 for v in bands)
    return {'stereo_loss_excerpts':stereo_loss,'stereo_loss':stereo_loss>=need,'tested_excerpts':n,'pre_edge_decay_db':slopes,'dull_excerpts':dull,'narrow_excerpts':narrow,'noise_excerpts':len(noise),'delay_excerpts':delay,'dull':dull>=need,'narrow':narrow>=need,'diffuse_noise':len(noise)>=need,'delay':delay>=need}

def subthreshold_alignment(alignment):
    """Repeated sub-sample channel offsets, measured in two frequency bands.

    Requires actual frame-level correlation improvement, not only a median
    reported by the excerpt. Stereo mixing or processing can imitate this.
    Never a verified tape-head measurement or independent transport signature.
    """
    matches=[]; last_end=-float('inf')
    for section in sorted(alignment.get('sections',[]),key=lambda s:number(s.get('start'),-1)):
        start=number(section.get('start'),-1); tested=number(section.get('tested'))
        accepted=number(section.get('accepted')); dt=number(section.get('frame_s'),.5)
        median=number(section.get('median_ms')); span=number(section.get('span_ms'),999)
        if start<0 or dt<=0 or tested<10 or accepted<8 or accepted<.4*tested or not .012<=abs(median)<.065 or span>.035:continue
        end=start+tested*dt
        if start<last_end-.01:continue
        good=[]
        for frame in alignment.get('frames',[]):
            if not start<=number(frame.get('time'),-1)<end:continue
            delay=number(frame.get('delay_ms'))
            mid=number(frame.get('mid_delay_ms'),999); high=number(frame.get('high_delay_ms'),-999)
            if (.012<=abs(delay)<.065 and delay*median>0 and abs(mid-high)<=.012
                and number(frame.get('mid_corr'))>=.85 and number(frame.get('high_corr'))>=.85
                and frame.get('high_zero_corr') is not None
                and number(frame.get('high_corr'))-number(frame.get('high_zero_corr'))>=.025):good.append(delay)
        if len(good)>=max(6,ceil(.4*accepted)):
            matches.append({'start':start,'median_ms':median,'matching_frames':len(good),'accepted_frames':int(accepted)})
            last_end=end
    # Require at least two independent excerpts with same-sign offsets.
    for sign in (1,-1):
        group=[s for s in matches if s['median_ms']*sign>0]
        if len(group)>=2 and max(s['median_ms'] for s in group)-min(s['median_ms'] for s in group)<=.035:return group
    return []


def tentative_leads(scores, contributions, profile, *, disc_specific=False, fm_verified=False, fm_independent=False, fm_filter_lead=False, am_independent=False, fm_edge=False, inner_shoulder=False, rhythm_related=False):
    """Return reasons, not probability estimates. Never upgrade strong tier."""
    t='Cassette / Tape'; f='FM radio'; d='Digital source'
    def has(name,tests,threshold=0.01):
        return any(c.get('test') in tests and c.get('points',0)>=threshold for c in contributions.get(name,[]))
    def physical_tape():
        return has(t,('alignment','wow','treble','dropouts','tape_corroboration'),.3) or (not rhythm_related and has(t,('mechanical_rotation',),.25))
    result={}
    degraded=profile.get('dull') or profile.get('narrow')
    physical=physical_tape() or profile.get('delay')
    if (not disc_specific and not am_independent and not (fm_verified or fm_filter_lead or fm_independent) and scores[t]>=0 and ((degraded and (physical or profile.get('diffuse_noise'))) or (profile.get('diffuse_noise') and (profile.get('delay') or profile.get('stereo_loss')))) and not has(d,('digital_lines','digital_rhythm','digital_repeats'),.65)):
        # Broad dullness and diffuse noise are compatible with tape, but
        # also microphone, reception, mastering and other analogue media.
        why=['Repeated pre-cutoff treble attenuation or restricted programme range.'] if degraded else []
        if profile.get('stereo_loss'):why.append('Recurring reduction in high-frequency interchannel correlation relative to midrange; stereo processing can imitate this.')
        if profile.get('diffuse_noise'):why.append('Repeated diffuse noise between musical partials (not necessarily magnetic hiss).')
        if physical:why.append('Additional weak timing or channel-alignment evidence is tape-compatible.')
        result[t]=' '.join(why)+' Other low-fidelity sources can imitate these clues.'
    # A second genuinely measured filter/notch is required, not a lone MP3 edge.
    if not fm_verified and not am_independent and scores[f]>=1.5 and fm_edge and (inner_shoulder or has(f,('pilot','pilot_notch','fm_reception'),.2) or (has(f,('notch',),.2) and (physical or t in result))):
        result[f]='Persistent FM-compatible filtering plus a separate spectral clue; weak notch evidence requires additional tape-compatible evidence. Reception is unconfirmed and codec or other filtering may imitate it.'
    # Digital production can be a useful tentative clue without clean highs.
    if scores[d]>=.65 and has(d,('digital_lines','digital_rhythm','digital_repeats'),.65) and not (disc_specific or physical or fm_verified or fm_independent or fm_filter_lead or am_independent or f in result):
        result[d]='Measured musical timing or spectral precision is digital-compatible; analogue transfer is not excluded.'
    return result


def varying_small_alignment(alignment, matches=None):
    """Screen tiny delays for measured variation over independent excerpts.

    An invariant electronic delay or sparse frame fit is insufficient; variable
    stereo processing can still imitate head azimuth variation.
    """
    if matches is None:
        matches=subthreshold_alignment(alignment)
    good=[]
    for m in matches:
        s=next((v for v in alignment.get('sections',[]) if abs(number(v.get('start'),-100)-m['start'])<.01),{})
        span=number(s.get('span_ms'),999)
        if (.028<=abs(m['median_ms'])<.065 and
            m['matching_frames']>=12 and m['matching_frames']>=.70*m['accepted_frames']
            and .006<=span<=.035):
            good.append(dict(m,span_ms=span))
    return good if len(good)>=2 and max(v['median_ms'] for v in good)-min(v['median_ms'] for v in good)<=.025 else []

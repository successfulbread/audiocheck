"""Clock-like click trains, separated from physical RPM attribution.

Only observed timestamps are fitted. Related rates are descriptions of a
shared timing family, not independent evidence of a recording medium.
"""
from collections import Counter
import math
import numpy as np
from rhythm_screen import fit_screen


def related_rate(rate, anchor, tolerance=.012):
    if not rate or not anchor or min(rate,anchor)<=0:return None
    ratio=max(rate,anchor)/min(rate,anchor)
    return next((q for q in (1., 2., 3., 4., 6., 1.5, 4/3) if abs(ratio/q-1)<=tolerance),None)


def unique_times(rows):
    times=[]
    for t in sorted(float(t) for row in rows for t in row.get('click_times_s',[]) if isinstance(t,(int,float)) and math.isfinite(t) and t>=0):
        if not times or t-times[-1]>.008:times.append(t)
    return np.asarray(times)


def find_clock_runs(times):
    """Require long, densely populated, millisecond-accurate local grids.

    Fit local runs independently, allowing up to two missing cycles. Do not
    bridge unsampled gaps, and never infer a physical rotation from precision.
    """
    t=np.asarray(sorted(set(times)),float)
    if not 12<=len(t)<=1800:return []
    gaps=np.diff(t); seeds=Counter(int(round(x/.002)) for x in gaps if .20<=x<=2.5)
    candidates=[k*.002 for k,n in seeds.most_common(18) if n>=5]
    runs=[]
    for p in candidates:
        i=0
        while i<len(t)-11:
            anchor=t[i]; ix=[i]; cycles=[0]; k=1; last=0
            while k-last<=3 and anchor+k*p<=t[-1]+.015:
                target=anchor+k*p; j=int(np.searchsorted(t,target)); options=[j for j in (j-1,j) if ix[-1]<j<len(t)]
                if options:
                    j=min(options,key=lambda j:abs(t[j]-target))
                    if abs(t[j]-target)<=.015:
                        ix.append(j);cycles.append(k);last=k
                k+=1
            if len(ix)>=12 and t[ix[-1]]-anchor>=8:
                x=np.asarray(cycles,float);y=t[ix];xc=x-x.mean();period=float(np.dot(xc,y-y.mean())/np.dot(xc,xc)); intercept=float(y.mean()-period*x.mean()); err=y-intercept-period*x
                rms=float(np.sqrt(np.mean(err**2))*1000); maxerr=float(np.max(abs(err))*1000); coverage=len(ix)/(cycles[-1]+1);direct=float(np.mean(np.diff(x)==1))
                if coverage>=.80 and direct>=.70 and rms<=4.0 and maxerr<=10 and abs(period/p-1)<=.01:
                    runs.append({'period_s':period,'measured_rpm':60/period,'start_seconds':float(y[0]),'end_seconds':float(y[-1]),'click_times_s':y.tolist(),'cycles':cycles,'events':len(ix),'missing_cycles':cycles[-1]+1-len(ix),'coverage':coverage,'rms_ms':rms,'max_error_ms':maxerr,'intercept_s':intercept})
                    i=ix[-1]+1;continue
            i+=1
    # Keep actual observed dense click trains, not multiple aliases of them.
    selected=[]
    for r in sorted(runs,key=lambda r:(r['events'],r['coverage'],-r['rms_ms']),reverse=True):
        if any(min(r['end_seconds'],s['end_seconds'])-max(r['start_seconds'],s['start_seconds'])>0 for s in selected):continue
        selected.append(r)
    return sorted(selected,key=lambda r:r['start_seconds'])


def summarize(rotation, blocks=()):
    raw=(rotation.get('full_file_screen') or [])+(rotation.get('click_candidates_by_excerpt') or [])
    times=unique_times(raw); runs=find_clock_runs(times)
    if not runs:return {}
    # Use the largest observed family; never combine unrelated phase grids.
    anchor=max(runs,key=lambda r:r['events'])
    selected=[r for r in runs if abs(r['period_s']/anchor['period_s']-1)<=.006]
    if not selected:return {}
    period=float(np.median([r['period_s'] for r in selected])); rate=60/period
    for r in selected:
        r['phase_s']=float(r['intercept_s']%period)
        r['music_screen']=fit_screen(r['click_times_s'],r['period_s'],blocks)
    # Report actual measured related candidates; neither fabricate multiples
    # nor equate harmonically related noise with the same physical cause.
    related=[]
    for key,name in (('surface_rotation','Surface noise'),('event_rotation','Noise bursts'),('standard_texture_check','Standard noise cross-check')):
        v=rotation.get(key) or {}; rpm=v.get('measured_rpm'); q=related_rate(rpm,rate)
        if q:related.append({'method':name,'rpm':rpm,'ratio':q})
    # Direct burst gaps only within a measured excerpt, with repeated support.
    for row in rotation.get('noise_event_trials',[]):
        vals=row.get('candidate_times_s') or row.get('event_times_s') or []
        if not vals or not all(isinstance(x,(int,float)) for x in vals):continue
        gaps=np.diff(sorted(vals)); bins=Counter(int(round(x/.005)) for x in gaps if .10<=x<=2.5)
        used_ratios=set()
        for k,n in bins.most_common(3):
            if n<8:continue
            center=k*.005; actual=gaps[np.abs(gaps-center)<=.0075]
            if len(actual)<8:continue
            rpm=60/float(np.median(actual)); q=related_rate(rpm,rate)
            if not q or q in used_ratios:continue
            # Merge neighbouring bins of the same observed subdivision.
            actual=gaps[np.abs(gaps/center-1)<=.035]
            if len(actual)<8:continue
            used_ratios.add(q)
            related.append({'method':'Screened burst spacing','rpm':60/float(np.median(actual)),'ratio':q,'excerpt':row.get('excerpt'),'count':len(actual)})
    checked=sum(r['music_screen'].get('checked_events',0) for r in selected)
    overlaps=sum(r['music_screen'].get('checked_events',0)*r['music_screen'].get('music_onset_fraction',0) for r in selected)
    count=sum(r['events'] for r in selected)
    # A regular drum machine may be equally precise. The screen is not a veto
    # on observing clicks and is not sufficient to establish non-musical origin.
    status='Percussion plausible' if checked>=8 and overlaps/checked>=.65 else 'Percussion not excluded'
    phase_changes=[]
    for a,b in zip(selected,selected[1:]):
        delta=(b['phase_s']-a['phase_s']+period/2)%period-period/2
        phase_changes.append(round(delta*1000,2))
    return {'clock_like':True,'period_s':period,'measured_rpm':rate,'runs':selected,'matched_clicks':count,'total_clicks':len(times),'related_rates':related,'phase_changes_ms':phase_changes,'music_checked':checked,'music_onset_fraction':overlaps/checked if checked else None,'music_status':status}


def blocks_physical_timing(rotation):
    """Suppress related RPM attribution, but keep unrelated qualified fits."""
    family=rotation.get('periodic_click_family') or {}
    if not family.get('clock_like'):return False
    rate=family.get('measured_rpm')
    # Unrelated, validated physical click fits are not overwritten by this test.
    fits=[f for f in rotation.get('click_matches',[]) if not f.get('rhythm_like') and not f.get('tentative_fit') and not f.get('ambiguous')]
    if (rotation.get('rotation_validation') or {}).get('status')=='supported' and any(f.get('measured_rpm') and not related_rate(f['measured_rpm'],rate,tolerance=.015) for f in fits):return False
    return True


def apply(rotation, blocks=()):
    family=summarize(rotation,blocks)
    if not family:return
    rotation['periodic_click_family']=family
    if not blocks_physical_timing(rotation):return
    rotation.update(result=f"Regular click pattern at {family['measured_rpm']:.2f} RPM equivalent; mechanism unconfirmed",certainty='Tentative',nominal_rpm=None,display_only_guess=True,metrics={},detail=f"{family['matched_clicks']} observed clicks form {len(family['runs'])} clock-like timing run(s). Percussion, a digital disturbance or mechanical repetition remain possible. Related rates are not separate origin evidence.")
    rotation['rotation_validation']={'status':'tentative','detail':'Clock-like click timing established; no physical record speed or tape mechanism established.'}


def timing_for_origin(rotation):
    """Remove ambiguous timing from the scoring view only; raw data stays in report."""
    if not blocks_physical_timing(rotation):return rotation
    clean=dict(rotation)
    for key in ('surface_rotation','event_rotation','rotation_agreement','metrics','standard_texture_check'):
        clean[key]={}
    for key in ('click_matches','speed_trials','noise_event_trials','rotation_noise_trials','granular_rotation_trials'):
        clean[key]=[]
    clean['nominal_rpm']=None
    clean['display_only_guess']=True
    return clean

"""Conservative random-timing screen for a fitted click train.

Conditional null: independent uniform event locations in short measured
coverage strata, conditional on observed candidate counts. Finite frequency /
phase grid covers fitted continuous periods; a union bound allows the search.
This is not a posterior probability of physical rotation or vinyl.
"""
from __future__ import annotations
import math
import numpy as np
from periodic_clicks import unique_times, blocks_physical_timing

TOLERANCES=(.001,.002,.003,.005,.010,.020,.040,.080)


def _strata(rows):
    intervals=sorted((float(r['start_seconds']),float(r['start_seconds'])+float(r['duration_seconds']))
                     for r in rows if r.get('duration_seconds',0)>0)
    merged=[]
    for a,b in intervals:
        if merged and a<=merged[-1][1]+.001:merged[-1][1]=max(merged[-1][1],b)
        else:merged.append([a,b])
    # Evenly split each continuous covered interval: no tiny end bin.
    return [(float(a),float(b)) for lo,hi in merged
            for a,b in zip(np.linspace(lo,hi,max(1,math.ceil((hi-lo)/5))+1)[:-1],
                           np.linspace(lo,hi,max(1,math.ceil((hi-lo)/5))+1)[1:])]


def _tail(probabilities,k):
    # Exact Poisson-binomial tail by retaining the absorbing >=k state.
    if k<=0:return 1.
    q=np.zeros(k+1);q[0]=1.
    for p in probabilities:
        q[k]+=q[k-1]*p
        q[1:k]=q[1:k]*(1-p)+q[:k-1]*p
        q[0]*=1-p
    return float(q[k])


def _band_bound(strata,counts,k,tol,lo,hi,span):
    # A frequency grid with step <= tol*lo/span and phase grid <= tol*lo
    # cycles ensure an arbitrary fitted phase is inside an inflated band.
    step=tol*lo
    nfreq=math.ceil((hi-lo)*span/step)+1
    nphase=math.ceil(1/step)+1
    width=min(1.,2*tol*(hi+lo))
    probabilities=[]
    for (a,b),n in zip(strata,counts):
        # Whole periods plus at most one partial-period intersection, for
        # any phase, any frequency in the band. Deliberately upper bounded.
        p=min(1.,width*(1+1/((b-a)*lo)))
        probabilities.extend([p]*int(n))
    return min(1.,nfreq*nphase*_tail(probabilities,k)),nfreq*nphase


def _fit_track(rotation):
    if blocks_physical_timing(rotation):
        runs=(rotation.get('periodic_click_family') or {}).get('runs',[])
        if not runs:return None
        r=max(runs,key=lambda x:(len(x['click_times_s']),-x['rms_ms']))
        return r, r['period_s'], None, 'Clock-like click pattern', r['click_times_s'],r.get('cycles')
    fits=[f for f in rotation.get('click_matches',[]) if f.get('period_s',0)>0 and f.get('rpm')==rotation.get('nominal_rpm')]
    if not fits:return None
    best=max([f for f in fits if not f.get('rhythm_like')] or fits,key=lambda x:x.get('rank_score',x.get('score',0)))
    groups=best.get('phase_groups') or []
    g=max(groups,key=lambda x:(len(x['click_times_s']),-x.get('fit_ms',999)),default=best)
    return best,best['period_s'],best.get('rpm'),'Matched clicks',g.get('click_times_s',[]),g.get('revolutions')


def _scope_bound(strata, counts, track, tol, lo, hi):
    """Search-adjusted local interval alternative using predeclared strata.

    Every contiguous window of the fixed coverage strata is charged, not
    just the favourable one. Only a window containing the entire fit is
    considered; no removal of inconvenient matched or candidate clicks.
    """
    if not strata:return None
    i=next((i for i,(a,b) in enumerate(strata) if a-1e-6<=track.min()<b-1e-6),None)
    j=next((i for i,(a,b) in enumerate(strata) if a-1e-6<=track.max()<b-1e-6),None)
    if i is None or j is None or j<i or (i==0 and j==len(strata)-1):return None
    section=strata[i:j+1]; n=sum(counts[i:j+1]); span=section[-1][1]-section[0][0]
    bound,trials=_band_bound(section,counts[i:j+1],len(track),tol,lo,hi,span)
    return {'bound':min(1.,bound*len(strata)*(len(strata)+1)/2),'grid_trials':trials,'candidate_clicks':int(n),'window_s':[section[0][0],section[-1][1]],'window_choices':len(strata)*(len(strata)+1)//2}


def prediction_check(track, turns, raw, strata, tol):
    """Descriptive extrapolation; the fit was selected using the recording.
    Never call this an independent validation or attach another probability.
    """
    k=len(track); split=max(3,(2*k)//3)
    if k-split<2:return None
    turns=np.asarray(turns,float); period,phase=np.polyfit(turns[:split],track[:split],1)
    if not np.isfinite(period) or period<=0:return None
    errors=np.abs(track[split:]-(phase+period*turns[split:]))
    # Also count predicted turns in measured coverage outside the selected
    # train. Match candidates once; avoid unsampled gaps and double counting.
    a0,b0=float(min(track)),float(max(track)); predicted=[]
    for a,b in strata:
        for t in phase+period*np.arange(math.ceil((a-phase)/period),math.ceil((b-phase)/period)):
            if t<a0-tol or t>b0+tol:predicted.append(t)
    matches=sum(np.min(abs(raw-t))<=tol for t in predicted) if len(raw) else 0
    return {'training_clicks':split,'later_track_clicks':k-split,'later_track_hits':int(sum(errors<=tol)),
            'later_rms_ms':float(np.sqrt(np.mean(errors**2))*1000),'outside_predicted_turns':len(predicted),'outside_hits':int(matches),'tolerance_ms':tol*1000,
            'note':'Exploratory extrapolation from early matched clicks; original fit selection used the recording. Not an independent validation or a probability.'}


def click_chance(rotation):
    selected=_fit_track(rotation)
    if not selected:return {'status':'unavailable','reason':'No selected click fit with a retained, comparable candidate pool. Noise-only measurements are not assigned a chance percentage.'}
    fit,period,nominal,method,track,turns=selected
    track=np.asarray(track,float)
    if len(track)<4 or not np.all(np.isfinite(track)) or np.ptp(track)<1:return {'status':'unavailable','reason':'Too few measured clicks in one timing track.'}
    # Test the actual pre-existing excerpt/channel if the selected fit came
    # from it, rather than dilute a local train with unrelated remote clicks.
    # Allocate half the search budget to excerpt scopes and half to pooled
    # scopes. Correct for ALL excerpt/channel scopes, not just the winner.
    excerpt_rows=rotation.get('click_candidates_by_excerpt') or []
    if fit.get('local_fit'):
        rows=(rotation.get('local_click_scan') or {}).get('candidate_rows',[])
        scope='Localized impulse scan (all measured blocks)';scope_factor=2
    else:
        rows=(rotation.get('full_file_screen') or [])+excerpt_rows
        scope='All measured click-screen intervals';scope_factor=2
        matching=[r for r in excerpt_rows if r.get('channel')==fit.get('channel') and abs(r.get('start_seconds',-999)-fit.get('start_seconds',-1))<.01]
        if len(matching)==1 and not fit.get('full_file_fit'):
            rows=matching;scope='Fitted excerpt / channel';scope_factor=2*max(1,len(excerpt_rows))
    strata=_strata(rows); raw=unique_times(rows)
    if not strata or len(raw)<len(track) or len(raw)>20000:return {'status':'unavailable','reason':'Complete comparable click counts and sampled coverage are required.'}
    # Avoid estimating from only the fitted timestamps or inventing unobserved coverage.
    if any(np.min(abs(raw-t))>.009 for t in track):return {'status':'unavailable','reason':'The selected fit uses a different click detector from the retained candidate pool.'}
    counts=[np.count_nonzero((raw>=a-1e-6)&(raw<b-1e-6)) for a,b in strata]
    if sum(counts)!=len(raw):return {'status':'unavailable','reason':'Some raw candidates are outside the retained sampled intervals.'}
    if turns is None or len(turns)!=len(track):turns=np.rint((track-track[0])/period)
    residual=track-np.asarray(turns)*period; residual-=residual.mean()
    max_error=float(np.max(abs(residual))); rms=float(np.sqrt(np.mean(residual**2)))
    tol=next((t for t in TOLERANCES if t>=max_error+.0001),None)
    if tol is None:return {'status':'unavailable','reason':'Click timing spread is too broad for the bounded phase test.'}
    rate=60/period
    if nominal and 30<=nominal<=85 and abs(rate/nominal-1)<=.04:
        lo,hi=nominal*.96/60,nominal*1.04/60
        families=8 # nominal and broad bands, plus alternate detector family
    else:
        # Clock scan searches 0.20–2.5 seconds; test the selected broad band
        # and correct for all four broad bands and standard families.
        edges=(.4,.8,1.5,2.5,5.01); freq=1/period
        band=next(((a,b) for a,b in zip(edges,edges[1:]) if a<=freq<=b),None)
        if band is None:return {'status':'unavailable','reason':'Measured rate is outside the chance-screen range.'}
        lo,hi=band;families=8
    span=max(b for a,b in strata)-min(a for a,b in strata)
    k=len(track)
    # Union over phase/frequency, choice of timing tolerance, and speed family.
    bound,trials=_band_bound(strata,counts,k,tol,lo,hi,span)
    global_bound=bound
    local=_scope_bound(strata,counts,track,tol,lo,hi)
    # Allocate a fixed half of the test budget to each scope type even if
    # no distinct local window qualifies; account for all interval choices.
    scope_trials=2
    if local and local['bound']<global_bound:
        bound=local['bound'];trials=local['grid_trials'];scope+='; contiguous local interval (search adjusted)'
        tested_candidates=local['candidate_clicks']
        chosen_window=local['window_s']
    else:
        tested_candidates=len(raw);chosen_window=None
    bound=min(1.,bound*len(TOLERANCES)*families*scope_factor*scope_trials)
    prediction=prediction_check(track,turns,raw,strata,tol)
    music=fit.get('musical_screen') or fit.get('music_screen') or {}
    tempo=(rotation.get('musical_tempo') or {}).get('metrics') or {}
    bpm=tempo.get('bpm') or tempo.get('estimated_bpm') or music.get('related_bpm')
    tempo_near=bool(bpm and bpm>0 and any(abs(rate/(bpm*q)-1)<.025 for q in (.25,1/3,.5,2/3,.75,1,4/3,1.5,2)))
    return {'status':'measured','method':'Localized impulse clicks' if fit.get('local_fit') else method,'measured_rpm':rate,'matched_clicks':k,'candidate_clicks':tested_candidates,'total_screened_clicks':len(raw),'local_window_seconds':chosen_window,'local_window_choices':local['window_choices'] if local else 0,'prediction':prediction,
            'rms_ms':rms*1000,'max_error_ms':max_error*1000,'tolerance_ms':tol*1000,
            'random_match_upper_percent':bound*100,'timing_significance_percent':(1-bound)*100,
            'phase_frequency_grid_trials':trials,'multiplicity_factor':len(TOLERANCES)*families*scope_factor*scope_trials,'scope':scope,
            'tempo_related':bool(tempo_near or fit.get('rhythm_like') or music.get('rhythm_like')),
            'music_onset_fraction':music.get('music_onset_fraction'),'music_checked_events':music.get('checked_events'),'rhythm_score':music.get('rhythm_score'),'comparison_bpm':bpm,

            'model':'Independent random click positions within measured approximately five-second strata, conditional on candidate counts; search-adjusted upper bound for this timing strength, including local interval selection. Not a probability of the true RPM, vinyl or mechanical origin.'}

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
    if not strata or len(raw)<len(track) or len(raw)>2500:return {'status':'unavailable','reason':'Complete comparable click counts and sampled coverage are required.'}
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
    bound=min(1.,bound*len(TOLERANCES)*families*scope_factor)
    music=fit.get('musical_screen') or fit.get('music_screen') or {}
    tempo=(rotation.get('musical_tempo') or {}).get('metrics') or {}
    bpm=tempo.get('bpm') or tempo.get('estimated_bpm') or music.get('related_bpm')
    tempo_near=bool(bpm and bpm>0 and any(abs(rate/(bpm*q)-1)<.025 for q in (.25,1/3,.5,2/3,.75,1,4/3,1.5,2)))
    return {'status':'measured','method':'Localized impulse clicks' if fit.get('local_fit') else method,'measured_rpm':rate,'matched_clicks':k,'candidate_clicks':len(raw),
            'rms_ms':rms*1000,'max_error_ms':max_error*1000,'tolerance_ms':tol*1000,
            'random_match_upper_percent':bound*100,'timing_significance_percent':(1-bound)*100,
            'phase_frequency_grid_trials':trials,'multiplicity_factor':len(TOLERANCES)*families*scope_factor,'scope':scope,
            'tempo_related':bool(tempo_near or fit.get('rhythm_like') or music.get('rhythm_like')),
            'model':'Independent random click positions within measured approximately five-second strata, conditional on candidate counts; search-adjusted upper bound for this timing strength. Not a probability of the true RPM, vinyl or mechanical origin.'}

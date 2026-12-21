"""Bounded descriptive music and signal checks; never contribute origin points."""
from __future__ import annotations
import math
import numpy as np
from scipy import signal

_NAMES=('C','C#','D','Eb','E','F','F#','G','Ab','A','Bb','B')
# Standard major/minor tonal-profile templates (relative pitch-class weights).
_MAJOR=np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88])
_MINOR=np.array([6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17])
_TEMPLATES=np.array([np.roll(p,k) for p in (_MAJOR,_MINOR) for k in range(12)])
_TEMPLATES-=np.mean(_TEMPLATES,axis=1,keepdims=True)
_TEMPLATES/=np.linalg.norm(_TEMPLATES,axis=1,keepdims=True)


def _tempo_grid(onsets, duration):
    """Fit actual attack times to a beat grid. No inferred beats are counted."""
    t=np.asarray(onsets,float)
    t=t[np.isfinite(t)&(t>=0)&(t<duration)]
    if len(t)<8 or duration<6:return None
    t=np.unique(t)
    # Score coverage and actual on-grid attacks rather than regularity alone.
    bpm=np.arange(55.,201.,.25)
    phases=t[None,:]*bpm[:,None]/60
    center=np.angle(np.mean(np.exp(2j*np.pi*phases),axis=1))/(2*np.pi)
    delta=phases-center[:,None]
    error=np.abs(delta-np.round(delta))
    tol=np.minimum(.085,.035*bpm/60)
    hits=error<=tol[:,None]
    count=hits.sum(axis=1)
    coverage=np.array([len(np.unique(np.round(delta[i,hits[i]])))/(duration*b/60) for i,b in enumerate(bpm)])
    fraction=count/len(t)
    score=fraction*np.sqrt(np.minimum(coverage,1))
    # Prefer a well-populated beat grid over a sparse double-time grid.
    best=int(np.argmax(score))
    if count[best]<7 or fraction[best]<.42 or coverage[best]<.42 or score[best]<.34:return None
    b=float(bpm[best]); period=60/b
    obs=t[hits[best]]; turns=np.round(delta[best,hits[best]])
    # Refine from actual onset positions, not the candidate grid resolution.
    if np.ptp(turns)>=5:
        slope,offset=np.polyfit(turns,obs,1)
        if slope>0 and abs(slope/period-1)<.025:
            period=float(slope); b=60/period
        else:offset=float(np.median(obs-turns*period))
    else:offset=float(np.median(obs-turns*period))
    residual=obs-(offset+turns*period)
    # Alternating sparse attacks can leave tempo octave ambiguous.
    return {'bpm':round(b,2),'matched_attacks':int(len(obs)),
            'attack_fraction':round(float(fraction[best]),3),'beat_coverage':round(float(min(coverage[best],1)),3),
            'jitter_ms':round(float(np.sqrt(np.mean(residual**2))*1000),1),'offset_s':round(float(offset),6)}


def tempo_window(profile):
    duration=float(profile.get('duration') or 0); on=np.asarray(profile.get('onsets') or [],float)
    fit=_tempo_grid(on,duration)
    # Nonoverlapping subwindows give a measured estimate of local variation.
    local=[]
    if duration>=16:
        n=int(duration//8)
        for a,b in zip(np.linspace(0,duration,n+1)[:-1],np.linspace(0,duration,n+1)[1:]):
            f=_tempo_grid(on[(on>=a)&(on<b)]-a,b-a)
            if f:local.append(f)
    # Keep coarse tempo robust; use refined timing only for exceptional regularity.
    precise=np.asarray(profile.get('precise_onsets') or [],float)
    refined=_tempo_grid(precise,duration) if len(precise)>=8 else None
    if refined and fit and abs(refined['bpm']/fit['bpm']-1)>.015:refined=None
    return {'fit':fit,'local':local,'onsets':int(len(on)),'duration':duration,'refined':refined,'timing_resolution_ms':profile.get('timing_resolution_ms')}


def _tempo_align(value, reference):
    return min((value/2,value,value*2),key=lambda x:abs(x/reference-1))


def tempo_summary(windows, rotation=None):
    results=[w.get('music_tempo') or {} for w in windows]
    fits=[r['fit'] for r in results if r.get('fit')]
    if not fits:
        local=[f for r in results for f in r.get('local',[]) if f and f['attack_fraction']>=.65 and f['beat_coverage']>=.6]
        if len(local)>=3:
            rates=[_tempo_align(f['bpm'],local[0]['bpm']) for f in local]
            return {'result':'Local tempo varies' if max(rates)/min(rates)>1.03 else f'Approximately {np.median(rates):.1f} BPM in local passages','certainty':'Tentative','metrics':{'tempo_range':f'{min(rates):.1f}–{max(rates):.1f} BPM','local_windows':len(local),'tested_excerpts':len(results)},'detail':'Local beat grids were detected, but no consistent whole-excerpt tempo was established.','main_note':'Local rhythm varies or lacks a consistent overall beat; drum type cannot be inferred.'}
        return {'result':'No reliable regular tempo','certainty':'Not measurable','detail':'No sufficiently populated musical beat grid was found in sampled excerpts.','metrics':{'tested_excerpts':len(results)}}
    ref=max(fits,key=lambda f:f['matched_attacks']*f['attack_fraction'])['bpm']
    values=[_tempo_align(f['bpm'],ref) for f in fits]; bpm=float(np.median(values))
    # If the excerpts imply unrelated tempi, avoid a falsely precise headline.
    if max(values)/min(values)>1.12:
        return {'result':'Tempo varies / competing beat rates','certainty':'Tentative','detail':'Sampled excerpts have incompatible beat-rate estimates.','metrics':{'tested_excerpts':len(results),'matching_excerpts':len(fits),'tempo_range':f'{min(values):.1f}–{max(values):.1f} BPM'}}
    local=[_tempo_align(f['bpm'],bpm) for r in results for f in r.get('local',[]) if f]
    local_count=len(local)
    # Include whole-excerpt rates if no local estimates; do not imply a full-song measurement.
    rates=local if local_count>=3 else values
    spread=(max(rates)-min(rates))/bpm*100 if len(rates)>=2 else None
    jitter=float(np.median([f['jitter_ms'] for f in fits])); matched=sum(f['matched_attacks'] for f in fits)
    sufficiently_sampled=len(fits)>=2 or local_count>=3
    stability='Not established'
    if spread is not None and sufficiently_sampled:
        stability='Very steady' if spread<=.8 and jitter<=20 else 'Fairly steady' if spread<=3 else 'Variable'
    refined=[r['refined'] for r in results if r.get('refined') and (r.get('timing_resolution_ms') or 100)<=2]
    refined_rates=[_tempo_align(f['bpm'],bpm) for f in refined]
    refined_spread=(max(refined_rates)-min(refined_rates))/bpm*100 if len(refined_rates)>=2 else None
    exceptional=(stability=='Very steady' and len(refined)>=2 and len(refined)>=math.ceil(len(results)*.67) and sum(f['matched_attacks'] for f in refined)>=40 and refined_spread<=.15 and all(f['jitter_ms']<=3.5 and f['attack_fraction']>=.80 and f['beat_coverage']>=.75 for f in refined))
    if exceptional: note='Exceptionally precise rhythmic timing strongly suggests programmed, quantized or mechanically timed beats rather than unassisted live drumming. It does not establish the drum sound source.'
    elif stability=='Very steady': note='Regular timing is compatible with a sequenced or click-tracked performance; live drumming can also be very steady.'
    elif stability=='Variable': note='Timing varies across sampled passages; live playing or deliberate tempo changes are possible.'
    elif stability=='Fairly steady': note='Fairly steady timing; this does not distinguish live from programmed drums.'
    else:note='Insufficient independent timing measurements to assess drum or tempo stability.'
    m={'bpm':round(bpm,1),'tempo_stability':stability,'grid_jitter_ms':round(jitter,1),'matching_excerpts':len(fits),'tested_excerpts':len(results),'local_windows':local_count,'matched_attacks':matched,'tempo_spread_percent':round(spread,2) if spread is not None else None}
    if refined:
        m['refined_jitter_ms']=round(float(np.median([f['jitter_ms'] for f in refined])),2)
        m['rhythm_timing_finding']='Strong programmed / mechanically timed rhythm indication' if exceptional else 'No exceptional timing precision established'
    # Compare measured RPM candidates to tempo and subdivisions; never veto based on rate alone.
    rotation=rotation or {}; measurements=(rotation.get('rotation_agreement') or {}).get('measurements') or {}
    relation=[]
    for name,rpm in measurements.items():
        if not isinstance(rpm,(int,float)) or rpm<=0 or not math.isfinite(rpm):continue
        ratio=min((.25,1/3,.5,2/3,.75,1.,4/3,1.5,2.,3.,4.),key=lambda r:abs(rpm/(bpm*r)-1))
        if abs(rpm/(bpm*ratio)-1)<=.025:relation.append(f'{rpm:.2f} RPM ≈ {ratio:.3g} × tempo')
    if relation:m['rpm_tempo_relation']='; '.join(dict.fromkeys(relation))
    return {'result':f'Approximately {bpm:.1f} BPM','certainty':'Possible' if sufficiently_sampled else 'Tentative','metrics':m,'detail':note+' Half/double-time ambiguity is possible.', 'main_note':note}


def key_window(audio, fs=44100, tuning_cents=0.):
    """Small chroma analysis on at most 12 seconds, using resolved tonal peaks."""
    a=np.asarray(audio[:int(fs*12)],dtype=np.float32)
    if len(a)<fs*3:return {}
    if a.ndim==2:a=np.mean(a,axis=1)
    # Avoid destructive mono cancellation in strongly antiphase files.
    if np.sqrt(np.mean(a*a))<1e-5:return {}
    dec=max(1,round(fs/8000)); y=signal.resample_poly(a,1,dec); sr=fs/dec
    nfft=4096
    if len(y)<nfft:return {}
    f,_,z=signal.stft(y,fs=sr,nperseg=nfft,noverlap=nfft//2,boundary=None,padded=False)
    mag=np.abs(z); band=np.flatnonzero((f>=70)&(f<=2200)); chroma=np.zeros(12); used=0
    for col in mag.T:
        db=20*np.log10(np.maximum(col,1e-12)); floor=float(np.median(db[band]))
        peaks,_=signal.find_peaks(db,prominence=10,height=max(floor+18,-85),distance=3)
        peaks=peaks[(peaks>=band[0])&(peaks<=band[-1])]
        if not len(peaks):continue
        peaks=peaks[np.argsort(col[peaks])[-9:]]
        # Sub-bin interpolation and rejection of off-grid energy.
        den=db[peaks-1]-2*db[peaks]+db[peaks+1]
        shift=np.clip(.5*(db[peaks-1]-db[peaks+1])/np.where(abs(den)>1e-9,den,-1e-9),-.5,.5)
        hz=(peaks+shift)*sr/nfft
        notes=69+12*np.log2(hz/440)-float(tuning_cents or 0)/100
        nearest=np.rint(notes).astype(int); valid=abs(notes-nearest)<=.28
        if not np.any(valid):continue
        weights=np.sqrt(col[peaks][valid])*(200/np.maximum(hz[valid],100))**.35
        frame=np.bincount(nearest[valid]%12,weights=weights,minlength=12)
        if frame.sum()>0:chroma+=frame/frame.sum();used+=1
    if used<8:return {}
    return {'chroma':(chroma/chroma.sum()).tolist(),'frames':used,'tested_frames':int(mag.shape[1])}


def _key_candidates(chroma):
    c=np.asarray(chroma,float); c-=c.mean(); norm=np.linalg.norm(c)
    if norm<1e-8:return []
    scores=_TEMPLATES@(c/norm); order=np.argsort(scores)[::-1]
    return [(f'{_NAMES[i%12]} {"major" if i<12 else "minor"}',float(scores[i])) for i in order]


def key_summary(windows):
    valid=[w['music_key'] for w in windows if (w.get('music_key') or {}).get('chroma') and w['music_key']['frames']>=max(8,.20*w['music_key']['tested_frames'])]
    if not valid:return {'result':'No reliable musical key','certainty':'Not measurable','detail':'Insufficient tonal material in sampled excerpts.','metrics':{'tested_excerpts':len(windows)}}
    c=np.mean([v['chroma'] for v in valid],axis=0)
    # One sustained tone is not a key. Require several meaningful pitch classes.
    ranks=_key_candidates(c.copy()); distinct=int(np.sum(c>=.045))
    if distinct<4 or not ranks or ranks[0][1]<.48:
        return {'result':'No reliable musical key','certainty':'Not measurable','detail':'The pitch-class pattern is too sparse or diffuse to establish a key.','metrics':{'tonal_excerpts':len(valid),'tested_excerpts':len(windows)}}
    first,second=ranks[:2]; local_ranks=[_key_candidates(np.array(v['chroma'])) for v in valid]; agreement=sum(bool(r) and r[0][0]==first[0] for r in local_ranks)
    margin=first[1]-second[1]; clear=margin>=.08 and agreement>=max(1,math.ceil(len(valid)*.5))
    result=first[0] if clear else f'{first[0]} / {second[0]}'
    return {'result':result,'certainty':'Possible' if clear and len(valid)>=2 else 'Tentative', 'metrics':{'leading_key':first[0],'alternative_key':second[0],'profile_match':round(first[1],2),'matching_excerpts':agreement,'tonal_excerpts':len(valid),'tested_excerpts':len(windows)},'detail':'Estimated from tonal pitch-class distribution; key changes and relative major/minor ambiguity are possible.'}


def signal_window(audio, channels, fs=44100):
    a=np.asarray(audio); a=a[:,None] if a.ndim==1 else a
    # Exact zero samples and sustained zero runs in decoded excerpts, not source bit depth.
    n=len(a)//max(1,round(fs*.02)); hop=max(1,round(fs*.02))
    silent=0
    if n:
        silent=int(np.count_nonzero(np.all(a[:n*hop].reshape(n,hop,-1)==0,axis=(1,2))))
    # Reuse the already decoded array; a small downsampled bass-only channel check.
    bass=None
    if channels>=2 and a.shape[1]>=2:
        x=signal.resample_poly(a[:int(fs*12),:2],1,20,axis=0); sr=fs/20
        x=signal.sosfilt(signal.butter(2,[40,150],btype='bandpass',fs=sr,output='sos'),x,axis=0)
        mid=(x[:,0]+x[:,1])/2; side=(x[:,0]-x[:,1])/2
        mp=float(np.mean(mid*mid)); sp=float(np.mean(side*side))
        if mp+sp>1e-9:bass=10*np.log10(max(sp,1e-18)/max(mp,1e-18))
    return {'zero_frames':silent,'frames':n,'bass_side_mid_db':float(bass) if bass is not None else None}


def signal_summary(windows):
    valid=[w['music_signal'] for w in windows if w.get('music_signal')]
    if not valid:return {'result':'Signal checks unavailable','certainty':'Not measurable','detail':'No usable sampled signal.'}
    n=sum(v['frames'] for v in valid); zeros=sum(v['zero_frames'] for v in valid)
    clips=[float(w['clipped']) for w in windows if w.get('clipped') is not None]
    bass=[v['bass_side_mid_db'] for v in valid if v.get('bass_side_mid_db') is not None]
    m={'near_full_scale_percent':round(100*float(np.mean(clips)),4) if clips else None,'exact_silence_seconds':round(zeros*.02,2),'exact_silence_percent':round(100*zeros/n,3) if n else None,'bass_side_mid_db':round(float(np.median(bass)),1) if bass else None}
    notes=['Near-full-scale samples may indicate clipping or loud mastering; exact zero runs describe the decoded file.']
    if bass:notes.append('Bass is strongly centred.' if m['bass_side_mid_db']<=-15 else 'Bass contains measurable side-channel energy.')
    return {'result':'Measured audio level, silence and bass balance','certainty':'Possible','metrics':m,'detail':' '.join(notes)}

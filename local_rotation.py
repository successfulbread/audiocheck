"""Localized click train recovery; no filename or presumed disc speed input."""
import bisect
import numpy as np
from scipy import signal, ndimage
from rhythm_screen import onset_profile, event_features, beat_match


def impulses(audio, fs):
    # Align to the actual high-frequency peak, rather than the frame boundary.
    a=np.asarray(audio,dtype=np.float32)
    if a.ndim==1:a=a[:,None]
    d=np.diff(a,n=2,axis=0)
    amp=np.max(abs(d),axis=1); hop=max(1,round(fs*.002)); n=len(amp)//hop
    env=amp[:n*hop].reshape(n,hop).max(axis=1)
    floor=ndimage.median_filter(env,size=251,mode='nearest')+1e-10
    contrast=env/floor
    peaks=signal.find_peaks(contrast,height=5,distance=round(.028*fs/hop))[0]
    peaks=peaks[env[peaks]>max(1e-6,np.median(env)*.7)]
    # Bound candidate density, retaining local, not whole-file, extremes.
    kept=[]
    for lo in range(0,n,round(2*fs/hop)):
        p=peaks[(peaks>=lo)&(peaks<lo+round(2*fs/hop))]
        kept.extend(p[np.argsort(contrast[p])[-16:]])
    peaks=np.sort(kept).astype(int)
    times=[]; shapes=[]; width=round(.004*fs)
    for p in peaks:
        j=p*hop+int(np.argmax(amp[p*hop:(p+1)*hop])); lo=j-width; hi=j+width+1
        if lo<0 or hi>len(d):continue
        ch=int(np.argmax(abs(d[j]))); v=d[lo:hi,ch].copy();v-=v.mean()
        norm=np.linalg.norm(v)
        if norm<1e-12:continue
        times.append((j+1)/fs);shapes.append(v/norm)
    return np.array(times),np.array(shapes)


def train_candidates(times, shapes, fs):
    """Seed by measured adjacent periods; allow missing turns and refit."""
    t=np.asarray(times); n=len(t); out={};
    if n<5:return []
    lo_idx=np.searchsorted(t,t+.6); hi_idx=np.searchsorted(t,t+2.4)
    for i in range(n):
        for j in range(lo_idx[i],hi_idx[i]):
            p=t[j]-t[i]; ids=[i,j]; cycles=[0,1]; misses=0
            for k in range(2,24):
                target=t[i]+k*p
                if target>t[-1]+.02:break
                ix=bisect.bisect_left(t,target); opts=[q for q in (ix-1,ix) if j<q<n and q>ids[-1]]
                q=min(opts,key=lambda q:abs(t[q]-target),default=-1)
                if q>=0 and abs(t[q]-target)<=.010+min(.022,k*.002):
                    ids.append(q);cycles.append(k);misses=0
                    if len(ids)>=3:
                        pp,bb=np.polyfit(cycles,t[ids],1); p=float(pp)
                    if len(ids)>=5:
                        ee=float(np.sqrt(np.mean((t[ids]-(bb+pp*np.array(cycles)))**2))*1000); cc=len(ids)/(cycles[-1]+1); nn=sum(np.diff(cycles)==1)
                        if ee<=5 and cc>=.6 and nn>=3:out[tuple(ids)]=(pp,ee,cc,nn,list(cycles))
                else:
                    misses+=1
                    if misses>=3:break
            if len(ids)<5:continue
            p,b=np.polyfit(cycles,t[ids],1); err=float(np.sqrt(np.mean((t[ids]-(b+p*np.array(cycles)))**2))*1000)
            coverage=len(ids)/(cycles[-1]+1); consecutive=sum(np.diff(cycles)==1)
            if err>5 or coverage<.6 or consecutive<3:continue
            key=tuple(ids)
            if key in out:continue
            out[key]=(p,err,coverage,consecutive,cycles)
    # Compare shapes only for the best timing trains. A low-correlation train
    # needs much stronger isolation than a repeating defect with matching shape.
    ranked=sorted(out.items(),key=lambda q:len(q[0])*q[1][2]/(1+q[1][1]/4),reverse=True)[:300]
    rows=[]; shift=round(.0006*fs); cor_cache={}
    for ids,(p,err,cov,consecutive,cycles) in ranked:
        cor=[]
        for i,j in zip(ids,ids[1:]):
            if (i,j) not in cor_cache:
                a,b=shapes[i],shapes[j]; c=signal.correlate(a,b,mode='full',method='fft'); mid=len(a)-1
                cor_cache[i,j]=float(np.max(abs(c[mid-shift:mid+shift+1])))
            cor.append(cor_cache[i,j])
        rows.append(dict(period=float(p),error_ms=err,coverage=cov,consecutive=int(consecutive),cycles=list(cycles),times=t[list(ids)].tolist(),correlation=float(np.median(cor)),min_correlation=float(min(cor)),density=n/max(t[-1]-t[0],1)))
    return rows


def scan_block(audio, fs=44100, start=0., candidate_rows=None):
    t,shapes=impulses(audio,fs)
    if candidate_rows is not None:
        candidate_rows.append(dict(start_seconds=float(start),duration_seconds=len(audio)/fs,click_times_s=[float(start+x) for x in t]))
    rows=train_candidates(t,shapes,fs)
    if not rows:return []
    profile=onset_profile(audio,fs); out=[]
    for r in rows:
        ts=r['times']; n=len(ts); p=r['period']; rpm=60/p
        nominal=min((100/3,45.,78.,80.),key=lambda q:abs(rpm/q-1))
        if abs(rpm/nominal-1)>.03:nominal=None
        features=event_features(audio,ts,profile,fs)
        if len(features)<n:continue
        sharp=float(np.mean([x['core']>=.70 for x in features])); quiet=float(np.mean([x['quiet'] for x in features])); onset=float(np.mean([x['music'] for x in features])); rhythm,beat=beat_match(profile,p); side=float(np.mean([x['one_channel'] for x in features]))
        # Require genuine isolated impulsive energy; onset grids are a veto.
        if onset>=.6 or (rhythm>=.38 and onset>=.3):continue
        if r['correlation']>=.76 and n>=5 and r['error_ms']<=1.5 and r['coverage']>=.7 and onset<=.4 and rhythm<.38: grade='strong'
        elif n>=5 and r['consecutive']>=4 and r['error_ms']<=2.5 and onset<=.4 and rhythm<.38 and r['correlation']>=.32:grade='candidate'
        else:continue
        r.update(times=[round(start+x,6) for x in ts],rpm=float(rpm),nominal=nominal,grade=grade,sharp=sharp,quiet=quiet,onset=onset,rhythm=float(rhythm),side=side,related_bpm=60/beat if beat else None,start=float(start),score=n*r['coverage']*(.5+r['correlation'])/(1+r['error_ms']/5))
        out.append(r)
    return sorted(out,key=lambda r:r['score'],reverse=True)


def summarize(rows):
    """Deduplicate overlapping runs; compare all speeds before attribution."""
    clusters=[]
    for seed in sorted(rows,key=lambda r:r['score'],reverse=True):
        if any(abs(seed['rpm']/c['rpm']-1)<.006 for c in clusters):continue
        near=[r for r in rows if abs(r['rpm']/seed['rpm']-1)<.006]
        selected=[]
        for r in sorted(near,key=lambda r:(r['grade']=='strong',r['score']),reverse=True):
            if all(r['times'][0]>s['times'][-1]+.2 or r['times'][-1]<s['times'][0]-.2 for s in selected):selected.append(r)
        best=selected[0]; strong=any(r['grade']=='strong' for r in selected)
        good=[r for r in selected if r['coverage']>=.8 and r['consecutive']>=4 and r['error_ms']<=2.5 and r['onset']<=.4]
        count=sum(len(r['times']) for r in good)
        eligible=strong or (len(good)>=2 and count>=12 and min(r['error_ms'] for r in good)<=1.5)
        score=sum(r['score'] for r in selected[:3]) + (10 if strong else 0)
        clusters.append(dict(rpm=best['rpm'],nominal=best['nominal'],strong=strong,eligible=eligible,score=score,runs=selected[:3],independent_runs=len(good),matched_clicks=count))
    clusters.sort(key=lambda c:c['score'],reverse=True)
    qualified=[c for c in clusters if c['eligible'] and c['nominal'] is not None]
    chosen=qualified[0] if qualified else None
    if chosen:
        rivals=[c for c in clusters if c is not chosen and c['eligible'] and abs(c['rpm']/chosen['rpm']-1)>.015 and c['score']>=chosen['score']*.85]
        if rivals:chosen=None
    return {'selected':chosen,'clusters':clusters[:8]}


def scan_file(path,duration,decode):
    rows=[]; tested=0; candidate_rows=[]
    for start in np.arange(0,min(float(duration),300.),18.):
        seconds=min(36.,duration-start)
        if seconds<8:continue
        audio=decode(path,float(start),float(seconds));tested+=1
        rows.extend(scan_block(audio,44100,float(start),candidate_rows))
    return {**summarize(rows),'tested_blocks':tested,'candidate_rows':candidate_rows}


def apply_local(rotation, result, surface, precision=None):
    """Integrate only independently corroborated local fits. Keep raw rivals."""
    from periodic_clicks import blocks_physical_timing
    from origin_fusion import record_speed_nominal
    rotation['local_click_scan']=result
    chosen=result.get('selected')
    if not chosen or blocks_physical_timing(rotation):return False
    if (rotation.get('rotation_validation') or {}).get('status')=='supported' and rotation.get('nominal_rpm') is not None:return False
    disc=(surface or {}).get('certainty') in ('High','Strong','Possible','Tentative') and 'crackle' in (surface or {}).get('result','').lower() and not (surface or {}).get('result','').lower().startswith('no ')
    if not disc or (precision or {}).get('music_dominated_clicks'):return False
    if not chosen['strong'] and (surface or {}).get('certainty') not in ('High','Strong','Possible'):return False
    nominal=record_speed_nominal(chosen['rpm'])
    if nominal is None:return False
    # Do not override contradictory established rotation by a local fit.
    for key in ('surface_rotation','event_rotation'):
        r=rotation.get(key) or {}
        if r.get('certainty') in ('High','Strong','Possible') and not r.get('ambiguous') and not r.get('rhythm_like') and r.get('matched_sections',0)>=2 and r.get('measured_rpm') and abs(chosen['rpm']/r['measured_rpm']-1)>.02:return False
    fits=[]
    for r in chosen['runs']:
        n=len(r['times']); p=r['period']; ratio=r['rpm']/nominal
        if record_speed_nominal(r['rpm'])!=nominal:continue
        fits.append(dict(start_seconds=r['times'][0],rpm=nominal,period_s=p,measured_rpm=r['rpm'],fit_error_ms=r['error_ms'],channel='Local impulse scan',score=r['score'],rank_score=r['score']+(20 if r['grade']=='strong' else 0),strict=True,tentative_fit=False,rhythm_like=False,ambiguous=False,phase_groups=[dict(click_times_s=r['times'],revolutions=r['cycles'],events=n,coverage=r['coverage'],consecutive_pairs=r['consecutive'])],click_times_s=r['times'],linked_pairs=r['consecutive'],missing_turns=r['cycles'][-1]+1-n,candidate_count=round(r['density']*(r['times'][-1]-r['times'][0])),speed_error_percent=(ratio-1)*100,correction_percent=(1/ratio-1)*100,musical_screen=dict(checked_events=n,sharp_fraction=r['sharp'],quiet_fraction=r['quiet'],music_onset_fraction=r['onset'],rhythm_score=r['rhythm'],one_channel_fraction=r['side'],related_bpm=r['related_bpm']),waveform_correlation=r['correlation'],local_fit=True))
    if not fits:return False
    prior=rotation.get('click_matches') or []
    if prior:rotation['previous_click_matches']=prior
    best=max(fits,key=lambda x:x['rank_score']); label='33⅓' if nominal==100/3 else f'{nominal:g}'
    grade='Clear' if chosen['strong'] and chosen['independent_runs']>=2 else 'Likely'
    rotation.update(result=f'{grade} {label} RPM',certainty='High' if grade=='Clear' else 'Possible',nominal_rpm=nominal,click_matches=fits,display_only_guess=False,local_rotation_selected=True,local_rotation_grade=grade,local_rotation_only=True,rotation_validation={'status':'supported','independent_excerpts':chosen['independent_runs'],'strong_single_fit':chosen['strong'],'detail':'Localized repeated impulses with waveform and musical-onset screening, corroborated by disc-like surface noise.'},detail=f"Local click scan: {best['measured_rpm']:.3f} measured RPM; {len(fits)} disjoint run(s), strongest fit {best['fit_error_ms']:.2f} ms RMS, median adjacent waveform correlation {best['waveform_correlation']:.2f}. Disc-like surface noise supports a record interpretation; repeated electronic or musical impulses can imitate rotation.",metrics={})
    return True

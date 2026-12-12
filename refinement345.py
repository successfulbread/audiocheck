"""Bounded diagnostic refinements. Timing families are not physical identities."""
import math
import numpy as np
from scipy import signal


def faint_pilot_scan(path, metadata, command):
    """Native-rate full-duration screening in bounded batches of 4 s frames.

    A persistent low-level line is only a weak clue, never a verified pilot
    or speed reference. Compare with equally wide neighboring control bands.
    """
    fs=int(metadata['input_rate']); duration=min(300.,float(metadata['duration']))
    if fs<40000 or fs>192000 or duration<12:return {}
    nchan=min(int(metadata.get('channels',2)),2)
    n=4*fs; taper=np.hanning(n); scale=2/taper.sum()**2
    freq=np.fft.rfftfreq(n,1/fs)
    ix=np.where((freq>=18840)&(freq<=19160))[0]; f=freq[ix]
    target=np.where(abs(f-19000)<=25)[0]
    controls=[abs(f-c)<=25 for c in (18875,18935,19065,19125)]
    if len(target)<3:return {}
    records=[]; tested=0; local_count=[0]*nchan
    # Decode bounded 24-second batches, not the entire file in memory.
    for start in range(0,int(duration//4)*4,24):
        width=min(24.,duration-start)
        p=command(['ffmpeg','-nostdin','-v','error','-ss',f'{start:.3f}','-i',str(path),'-t',f'{width:.3f}','-map','0:a:0','-vn','-ac',str(nchan),'-f','f32le','-acodec','pcm_f32le','pipe:1'],timeout=25)
        x=np.frombuffer(p.stdout,dtype='<f4'); x=x[:len(x)//nchan*nchan].reshape(-1,nchan)
        for i in range(0,len(x)-n+1,n):
            tested+=1
            for ch in range(nchan):
                pwr=abs(np.fft.rfft(x[i:i+n,ch].astype(float)*taper)[ix])**2*scale
                j=target[np.argmax(pwr[target])]; hz=float(f[j])
                near=(abs(f-hz)>=5)&(abs(f-hz)<=50)
                level=10*np.log10(max(float(pwr[j]),1e-30))
                prom=level-10*np.log10(max(float(np.median(pwr[near])),1e-30))
                rivals=[float(np.max(pwr[c])) for c in controls]
                isolation=level-10*np.log10(max(float(np.median(rivals)),1e-30))
                # A comparable strong control-band peak makes a very faint
                # trace ambiguous, even if the median spectral floor is low.
                strongest_control=level-10*np.log10(max(max(rivals),1e-30))
                if level>=-150 and prom>=10:
                    local_count[ch]+=1
                    if isolation>=3 and strongest_control>=-1:
                        records.append(dict(start_s=float(start+i/fs),channel=ch+1,hz=hz,level_dbfs=float(level),prominence_db=float(prom),control_advantage_db=float(isolation),strongest_control_advantage_db=float(strongest_control)))
    best=[]
    for a in records:
        rows=[b for b in records if b['channel']==a['channel'] and abs(b['hz']-a['hz'])<=2]
        if len(rows)>len(best):best=rows
    count=len(best)
    result={'tested':tested,'matched':count,'qualified':False,'observations':best,'local_prominent_frames':max(local_count,default=0),'search_half_width_hz':25,'frame_seconds':4,'full_duration_scan':True}
    if count<max(3,math.ceil(tested*.67)):return result
    result.update(qualified=True,measured_hz=float(np.median([v['hz'] for v in best])),level_dbfs=float(np.median([v['level_dbfs'] for v in best])),prominence_db=float(np.median([v['prominence_db'] for v in best])),control_advantage_db=float(np.median([v['control_advantage_db'] for v in best])))
    return result


def apply_faint_pilot(pilot, result):
    if not result:return pilot
    m=pilot.setdefault('metrics',{}); m['extended_trace_scan']=result
    if result.get('tested'):
        m.update(extended_scan_frames=result['tested'], extended_matching_frames=result['matched'],
                 extended_local_prominent_frames=result.get('local_prominent_frames',0),
                 extended_search_half_width_hz=result.get('search_half_width_hz',25))
        if not result.get('qualified'):
            pilot['detail']=str(pilot.get('detail') or '')+f" Full-duration faint trace check: {result['matched']}/{result['tested']} four-second frames passed the frequency agreement and competing-peak checks; the trace remains unqualified."
    if not result.get('qualified'):return pilot
    if m.get('pilot_tier') not in (None,'unqualified_trace') or pilot.get('certainty') in ('High','Possible'):return pilot
    m.update(pilot_tier='persistent_faint_trace',measured_hz=round(result['measured_hz'],2),prominence_db=round(result['prominence_db'],1),residual_level_dbfs=round(result['level_dbfs'],1),residual_matching_excerpts=result['matched'],sampled_sections=result['tested'],deviation_hz=round(result['measured_hz']-19000,2),residual_channel=result['observations'][0]['channel'] if result.get('observations') else None)
    pilot.update(result='Tentative persistent 19 kHz trace',certainty='Tentative',detail=f"Native-rate scan: {m['measured_hz']:.2f} Hz, {m['residual_level_dbfs']:.1f} dBFS, {m['prominence_db']:.1f} dB local prominence in {result['matched']}/{result['tested']} non-overlapping four-second frames across the analyzed recording. Weak pilot-like evidence only; codec/electronic residue remains plausible. Not a verified pilot or speed reference.")
    return pilot


def polarity_suspected(phase):
    m=(phase or {}).get('metrics') or {}; rows=m.get('band_correlation_excerpts') or [m.get('band_corr') or {}]
    def opposed(r):return sum(isinstance(v,(int,float)) and v<=-.6 for v in r.values())>=2
    return bool(any(opposed(r) for r in rows) and (abs(m.get('median_delay_ms',m.get('delay_ms',999)) if m.get('median_delay_ms',m.get('delay_ms',999)) is not None else 999)<=.2))


def waveform_fingerprints(audio, times, fs=44100):
    """Extract small normalized impulse templates and original stereo contrasts."""
    x=np.asarray(audio); out=[]
    for t in times[:180]:
        j=round(float(t)*fs); lo=j-round(.012*fs); hi=j+round(.012*fs)
        if lo<0 or hi>=len(x):continue
        a=x[lo:hi].astype(float); d=np.diff(a,n=2,axis=0); k=int(np.argmax(np.max(abs(d),axis=1))); w=round(.0025*fs)
        if k<w or k+w>=len(d):continue
        s=d[k-w:k+w]; y=s.mean(axis=1); y-=y.mean(); norm=np.linalg.norm(y)
        if norm<1e-9:continue
        def corr(p,q):
            p=p-p.mean();q=q-q.mean();return float(np.dot(p,q)/max(np.linalg.norm(p)*np.linalg.norm(q),1e-20))
        pre=x[max(0,j-round(.10*fs)):max(0,j-round(.025*fs))]
        out.append({'time':float(t),'shape':(y/norm).astype(np.float32),'click_corr':corr(s[:,0],s[:,1]) if s.shape[1]>1 else None,'background_corr':corr(pre[:,0],pre[:,1]) if s.shape[1]>1 and len(pre)>8 else None})
    return out


def summarize_shapes(family, records):
    matches=[]; pairs={k:[] for k in range(1,9)}
    for run in family.get('runs',[]):
        found=[]
        for t,cycle in zip(run['click_times_s'],run['cycles']):
            best=min(records,key=lambda q:abs(q['time']-t),default=None)
            if best and abs(best['time']-t)<.012:found.append((cycle,best));matches.append(best)
        by=dict(found)
        for k in pairs:
            for i,a in found:
                if i+k not in by:continue
                b=by[i+k]; u=a['shape'];v=b['shape']; n=len(u); c=signal.correlate(u,v,mode='full',method='direct'); center=n-1
                pairs[k].append(float(np.max(abs(c[center-12:center+13]))))
    if len(matches)<8:return {}
    stats=[{'cycles':k,'pairs':len(v),'median_similarity':round(float(np.median(v)),3)} for k,v in pairs.items() if len(v)>=5]
    candidate=next((v['cycles'] for v in stats if v['median_similarity']>=.90 and (v['cycles']==1 or all(q['median_similarity']<.85 for q in stats if q['cycles']<v['cycles']))),None)
    def med(key):
        v=[q[key] for q in matches if q[key] is not None];return round(float(np.median(v)),3) if v else None
    return {'matched_waveforms':len(matches),'cycle_similarity':stats,'shape_cycle':candidate,'shape_period_s':round(candidate*family['period_s'],5) if candidate else None,'median_click_lr_correlation':med('click_corr'),'median_background_lr_correlation':med('background_corr')}


def competing_burst_preference(rotation):
    """Presentation-only preference for repeated, localized measured events.
    Never call an exact ratio a separate source, or infer a component diameter.
    """
    event=rotation.get('event_rotation') or {}; tex=rotation.get('surface_rotation') or {}
    a=event.get('measured_rpm'); b=tex.get('measured_rpm')
    if not a or not b or abs(a/b-1)<=.02 or event.get('ambiguous') or event.get('rhythm_like'):return None
    if rotation.get('nominal_rpm') and not rotation.get('display_only_guess'):return None
    if event.get('matched_sections',0)<2:return None
    rows=[r for r in event.get('excerpts',[]) if r.get('event_count',0)>=6 and r.get('coverage',0)>=.65 and r.get('fit_error_ms',999)<=15 and not r.get('rhythm_like')]
    if len(rows)<2:return None
    if max(r['rpm'] for r in rows)/min(r['rpm'] for r in rows)>1.01:return None
    return {'rpm':a,'texture_rpm':b,'matched_sections':len(rows),'basis':'Localized bursts (physical source unconfirmed)'}


def observed_timing_clusters(rotation):
    """Separate measured timing clusters; never average across unrelated fits.

    Keep at most eight supported candidates. Each excerpt counts only once
    per detector. Ratio labels are mathematical relationships, not identity.
    """
    out=[]
    for method,key,fits in (('Localized bursts','noise_event_trials','patterns'),('Noise texture','rotation_noise_trials','candidates')):
        raw=[]
        for section in rotation.get(key,[]):
            for fit in section.get(fits,[]):
                rpm=fit.get('rpm'); score=fit.get('score',0)
                if rpm and 18<=rpm<=450 and score>0 and not fit.get('rhythm_like') and not (fit.get('musical_screen') or {}).get('rhythm_like'):
                    raw.append((float(rpm),section.get('excerpt'),float(score)))
        clusters=[]
        for rpm,_,_ in raw:
            by={}
            for val,idx,score in raw:
                if abs(val/rpm-1)>.010:continue
                if idx not in by or score>by[idx][1]:by[idx]=(val,score)
            if len(by)<2:continue
            vals=[v[0] for v in by.values()]
            # A max-span check stops bridge candidates joining two clusters.
            if max(vals)/min(vals)>1.016:continue
            med=float(np.median(vals))
            clusters.append(dict(method=method,rpm=round(med,3),matched=len(by),tested=len(rotation.get(key,[])),span=[round(min(vals),3),round(max(vals),3)],score=sum(v[1] for v in by.values())))
        kept=[]
        for row in sorted(clusters,key=lambda x:(x['matched'],x['score']),reverse=True):
            if not any(abs(row['rpm']/r['rpm']-1)<=.010 for r in kept):kept.append(row)
        out+=kept[:4]
    return out

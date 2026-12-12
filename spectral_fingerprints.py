"""Bounded full-recording spectral screening. A matching frequency is not identification.
Native-rate FFTs (capped at 192 kHz), four-second non-overlapping frames,
independent L/R and low-frequency side-channel checks. No raw samples retained.
"""
from __future__ import annotations
import math
import numpy as np
from rhythm_screen import onset_profile, event_features
from scipy import signal
from origin_fusion import record_speed_reference

KNOWN_TONES={5:'AM stereo ID candidate (Magnavox)',10:'AM stereo ID candidate (Belar)',15:'AM stereo ID candidate (Kahn)',25:'AM stereo ID candidate (C-QUAM)',50:'50 Hz hum',60:'60 Hz hum',100:'100 Hz hum harmonic',120:'120 Hz hum harmonic',9000:'9 kHz AM whistle',10000:'10 kHz AM whistle',15000:'15 kHz identification-tone candidate',15625:'625-line TV scan',15734.26:'525-line TV scan',19000:'FM stereo pilot',38000:'FM stereo subcarrier-region line',54687.5:'A2 TV stereo-region line',57000:'RDS-region line (not decoded RDS)',67000:'FM auxiliary subcarrier-region line',92000:'FM auxiliary subcarrier-region line'}
KNOWN_NOTCHES={50:'50 Hz hum suppression',60:'60 Hz hum suppression',100:'100 Hz hum suppression',120:'120 Hz hum suppression',9000:'9 kHz whistle suppression',10000:'10 kHz broadcast / whistle suppression',19000:'FM pilot suppression'}

def matching_cluster(records, tolerance, key='freq'):
    """Complete-link cluster: never average distinct tones into a nominal tone."""
    valid=sorted((r for r in records if r and math.isfinite(float(r[key]))),key=lambda r:r[key])
    groups=[]
    for i,r in enumerate(valid):
        g=[v for v in valid[i:] if v[key]-r[key]<=tolerance]
        groups.append(g)
    return max(groups,key=lambda g:(len(g),sum(v.get('snr',0) for v in g)),default=[])

def _frame_lines(x,rate):
    n=len(x); df=rate/n
    w=signal.windows.hann(n,sym=False)
    p=2*np.abs(np.fft.rfft(x*w))**2/max(w.sum()**2,1e-20)
    db=10*np.log10(np.maximum(p,1e-30)); f=np.fft.rfftfreq(n,1/rate)
    # Smooth floor, not the absolute largest line in the recording. Limit
    # candidates before expensive local checks; separately examine known bands.
    peaks=signal.find_peaks(db,height=-118,prominence=12,distance=max(2,int(2/df)))[0]
    peaks=peaks[(f[peaks]>=4)&(f[peaks]<rate/2-60)]
    keep=peaks[np.argsort(db[peaks])[-35:]].tolist()
    for hz in KNOWN_TONES:
        if hz+55>=rate/2:continue
        margin=max(.6,hz*.12) if hz in (19000,15625,15734.26) else max(.6,hz*.012)
        ids=peaks[abs(f[peaks]-hz)<=margin]
        if len(ids):keep.extend(ids[np.argsort(db[ids])[-2:]].tolist())
        if hz in (19000,15625,15734.26):
            near=peaks[abs(f[peaks]-hz)<=(180 if hz==19000 else 30)]
            if len(near):keep.extend(near[np.argsort(db[near])[-2:]].tolist())
    out=[]
    for i in set(keep):
        # LF lines have a smaller local neighbourhood than HF ones.
        inner=max(1.25,4*df) if f[i]<150 else 5
        outer=7 if f[i]<150 else 45
        a=max(1,i-int(outer/df)); b=min(len(db),i+int(outer/df)+1)
        ids=np.arange(a,b); side=ids[abs(f[ids]-f[i])>=inner]
        if len(side)<8:continue
        prom=float(db[i]-np.median(db[side]))
        if prom<16:continue
        # Quadratic interpolation of the peak, limited to one bin.
        delta=0.
        if 0<i<len(db)-1:
            den=db[i-1]-2*db[i]+db[i+1]
            if den<0:delta=float(np.clip(.5*(db[i-1]-db[i+1])/den,-.5,.5))
        out.append({'freq':float((i+delta)*df),'snr':prom,'level_dbfs':float(db[i])})
    return out, f, db

def _notches(f,db):
    # Group roughly 5-Hz bands to prevent isolated FFT zeros from becoming
    # notches. Require energy on both shoulders and a local recovery.
    df=f[1]-f[0]; step=max(1,round(5/df)); n=len(db)//step
    b=np.median(db[:n*step].reshape(n,step),axis=1); hz=np.mean(f[:n*step].reshape(n,step),axis=1)
    step_hz=step*df; span=max(3,round(50/step_hz)); out=[]
    ids,props=signal.find_peaks(-b,prominence=10,distance=max(1,round(20/step_hz)))
    # Bound the candidate work on long high-resolution files. Always retain
    # the strongest local dips near documented notch frequencies.
    important=ids[np.argsort(props['prominences'])[-240:]].tolist()
    for target in (9000,10000,19000):
        nearest=ids[abs(hz[ids]-target)<=max(15,target*.012)]
        if len(nearest):important.extend(nearest[np.argsort(b[nearest])[:3]].tolist())
    ids=np.array(sorted(set(important)),dtype=int)
    # Also check narrow LF hum notches directly on the high-resolution FFT.
    for target in (50,60,100,120):
        i=int(np.argmin(abs(f-target))); d=max(1,round(.6/df)); s=max(d+1,round(3/df))
        if i-s<0 or i+s>=len(db):continue
        l=float(np.median(db[i-s:i-d])); r=float(np.median(db[i+d+1:i+s+1])); c=float(np.median(db[i-d:i+d+1])); depth=min(l,r)-c
        if depth>=12 and min(l,r)>-112 and abs(l-r)<15:out.append({'freq':float(f[i]),'snr':depth,'level_dbfs':c,'width_hz':round(2*d*df,1)})
    # Same candidate indices, windows, medians and thresholds; batch the
    # small median calculations to avoid hundreds of Python/NumPy calls.
    ids=ids[(hz[ids]>=150)&(ids>=span)&(ids+span<len(b))]
    if len(ids):
        left=np.median(b[ids[:,None]+np.arange(-span,-2)],axis=1)
        right=np.median(b[ids[:,None]+np.arange(3,span+1)],axis=1)
        centre=np.median(b[ids[:,None]+np.arange(-1,2)],axis=1)
        depth=np.minimum(left,right)-centre
        qualified=(depth>=14)&(np.minimum(left,right)>-118)&(np.abs(left-right)<=16)
        for i,d,c in zip(ids[qualified],depth[qualified],centre[qualified]):
            out.append({'freq':float(hz[i]),'snr':float(d),'level_dbfs':float(c),'width_hz':round(3*step_hz,1)})
    return sorted(out,key=lambda v:-v['snr'])[:55]

def _persistent(records, total, kind):
    if total<2:return []
    # Cluster by frequency and channel, requiring actual persistence in
    # distinct non-overlapping frames, rather than repeated FFT bins.
    tol=1.5 if kind=='tone' else 12.
    pools={}
    for r in records:pools.setdefault(r['channel'],[]).append(r)
    result=[]
    for ch,rs in pools.items():
        rs.sort(key=lambda r:r['freq']); i=0
        while i<len(rs):
            j=i+1; threshold=tol if rs[i]['freq']>=150 else (.6 if kind=='tone' else 1.)
            while j<len(rs) and rs[j]['freq']-rs[i]['freq']<=threshold:j+=1
            group=rs[i:j];i=j
            best={}
            for r in group:
                if r['frame'] not in best or r['snr']>best[r['frame']]['snr']:best[r['frame']]=r
            g=list(best.values()); needed=max(2,math.ceil(total*.6))
            if len(g)<needed:continue
            hz=float(np.median([r['freq'] for r in g])); names=KNOWN_TONES if kind=='tone' else KNOWN_NOTCHES
            nom=min(names,key=lambda k:abs(k-hz)); dist=abs(nom-hz)
            match=dist<=max(.6 if hz<150 else (15 if kind=='notch' else 2),nom*(.0019 if nom in (15625,15734.26) else .01))
            result.append({'type':kind,'frequency_hz':round(hz,3),'channel':ch,'frames':len(g),'tested_frames':total,'persistence_percent':round(100*len(g)/total,1),'prominence_db':round(float(np.median([r['snr'] for r in g])),1),'level_dbfs':round(float(np.median([r['level_dbfs'] for r in g])),1),'frequency_span_hz':round(max(r['freq'] for r in g)-min(r['freq'] for r in g),3),'nominal_hz':nom if match else None,'interpretation':names[nom] if match else 'Unidentified stable '+kind,'times_s':[r['time'] for r in sorted(g,key=lambda r:r['time'])]})
    # Same spectral observation in both channels is not independent evidence.
    result.sort(key=lambda r:(r['frames'],r['prominence_db']),reverse=True)
    unique=[]
    for r in result:
        if not any(abs(v['frequency_hz']-r['frequency_hz'])<= (1.5 if kind=='tone' else 12) and v['channel']==r['channel'] for v in unique):unique.append(r)
    return unique[:60]

def scan_file(path,metadata,command,click_detector,rotation_fit, *, intervals=None, scan_clicks=True):
    rate=min(int(metadata['input_rate']),192000); duration=float(metadata['duration']); channels=int(metadata['channels'])
    tones=[]; dips=[]; click_blocks=[]; frame=0; analyzed=0.; seen_clicks=0
    # Read bounded native-rate chunks; no full-length PCM held in memory.
    spans=[(float(start),min(16.,duration-start)) for start in np.arange(0,duration,16.)] if intervals is None else intervals
    for start,length in spans:
        if length<.1:continue
        proc=command(['ffmpeg','-nostdin','-v','error','-ss',f'{start:.3f}','-i',str(path),'-t',f'{length:.3f}','-map','0:a:0','-vn','-f','f32le','-acodec','pcm_f32le','-ac',str(channels),'-ar',str(rate),'pipe:1'],timeout=60)
        x=np.frombuffer(proc.stdout,dtype='<f4'); x=x[:len(x)//channels*channels].reshape(-1,channels); analyzed+=len(x)/rate
        for offset in range(0,len(x),rate*4):
            part=x[offset:offset+rate*4]; n=len(part)
            if n<rate*2:continue
            if np.mean(part**2)<1e-12:continue
            frame+=1; time=round(float(start+offset/rate),3)
            same=channels==2 and np.array_equal(part[:,0],part[:,1])
            for ch in range(channels):
                if ch==0 or not same:
                    lines,f,db=_frame_lines(part[:,ch],rate)
                    notches=_notches(f,db)
                tones.extend({**v,'channel':'L' if ch==0 else 'R','frame':frame,'time':time} for v in lines)
                dips.extend({**v,'channel':'L' if ch==0 else 'R','frame':frame,'time':time} for v in notches)
            if channels==2:
                # AM stereo identification signal may survive in L-R. Limit
                # the dedicated low-frequency analysis to avoid duplicates.
                side=(part[:,0]-part[:,1])*.5
                if np.mean(side**2)>1e-14:
                    low=signal.resample_poly(side,1000,rate)
                    lines,_,_=_frame_lines(low,1000)
                    tones.extend({**v,'channel':'L-R','frame':frame,'time':time} for v in lines if v['freq']<150)
        # Full-file click screening uses the same detection and fit rules.
        if scan_clicks and len(x)>=rate*2.5:
            g=math.gcd(rate,44100); work=signal.resample_poly(x,44100//g,rate//g,axis=0) if rate!=44100 else x
            times=[]
            same=channels==2 and np.array_equal(work[:,0],work[:,1])
            for ch in range(1 if same else channels):times.extend(click_detector(work[:,ch],44100,min_seconds=2.5).tolist())
            merged=[]
            for t in sorted(times):
                if not merged or t-merged[-1]>.008:merged.append(t)
            seen_clicks+=len(merged)
            if 0<len(merged)<=600:
                click_blocks.append({'start_seconds':round(float(start),3),'duration_seconds':round(len(x)/rate,3),'click_times_s':[round(float(start+t),4) for t in merged], 'music_block':{'profile':(profile:=onset_profile(work)), 'events':event_features(work,merged,profile)}})
        del x,proc
    persistent=_persistent(tones,frame,'tone')+_persistent(dips,frame,'notch')
    known=[r for r in persistent if r['nominal_hz'] is not None]; other=[r for r in persistent if r['nominal_hz'] is None]
    # Preserve actual times and candidates in screening; detailed RPM detector
    # may additionally use the continuous absolute-time clicks when qualified.
    return {'result':f'{len(known)} known-frequency and {len(other)} unidentified persistent features' if persistent else 'No persistent spectral fingerprints found','certainty':'Possible' if persistent else 'Not detected','detail':('Full-recording' if intervals is None else 'Selected-excerpt')+' screen for repeated narrow lines and two-sided notches. A frequency match is a candidate, not a verified device or station. Ultrasonic lines are not decoded subcarriers.','metrics':{'scanned_seconds':round(analyzed,2),'tested_frames':frame,'scan_rate_hz':rate,'nyquist_hz':rate/2,'click_candidates':seen_clicks},'known':known,'unidentified':other,'click_blocks':click_blocks}

def wide_reference_candidates(fingerprints, independent_refs, rotation):
    """Wider searches only with independent, qualified speed support.
    Use one reference family per match, and require a uniquely plausible standard.
    """
    ratios=[]
    for r in independent_refs:
        if r.get('sections',0)>=2 and r.get('spread_percent',99)<=.15:ratios.append((r['kind'],r['observed']/r['nominal']))
    m=(rotation or {}).get('metrics') or {}; rpm=(rotation or {}).get('nominal_rpm')
    if not (rotation or {}).get('local_rotation_only') and record_speed_reference(rotation) and rpm and m.get('measured_rpm') and rotation.get('certainty') in ('High','Strong','Possible') and not rotation.get('display_only_guess'):
        ratios.append(('RPM',m['measured_rpm']/rpm))
    if not ratios:return []
    lines=[r for r in fingerprints.get('known',[])+fingerprints.get('unidentified',[]) if r['type']=='tone' and r['frames']>=2 and r['prominence_db']>=20]
    out=[]
    for kind,nom,standard_margin in [('FM stereo pilot',19000.,180.),('525-line TV',15734.26,30.),('625-line TV',15625.,30.)]:
        candidates=[]
        for ref,ratio in ratios:
            if ref==kind or ('TV' in ref and 'TV' in kind) or abs(ratio-1)>.12 or abs(ratio-1)*nom<=standard_margin:continue
            for line in lines:
                hz=line['frequency_hz']; err=abs(hz/nom-ratio)
                if err<=.0008 and line['level_dbfs']>=-102:
                    # Reject a TV scan that is equally compatible with the other standard.
                    alt=15625. if nom==15734.26 else 15734.26 if nom==15625. else None
                    if alt and abs(hz/alt-ratio)<=.0008:continue
                    candidates.append((err,line,ref,ratio))
        if candidates:
            _,line,ref,ratio=min(candidates,key=lambda q:(q[0],-q[1]['prominence_db']))
            out.append({'kind':kind,'nominal':nom,'observed':line['frequency_hz'],'prominence_db':line['prominence_db'],'sections':line['frames'],'spread_percent':100*line['frequency_span_hz']/nom,'reference_grade':2 if 'FM' in kind else 1,'conditional':True,'corroborated_by':ref})
    # Hum is taken only from the main electrical assessment; no wider search.
    return out

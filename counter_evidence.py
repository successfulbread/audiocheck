"""Conservative full-band quiet-tail measurement; no inference from missing noise."""
import numpy as np


def quiet_tail_window(audio, rate):
    x=np.asarray(audio)
    if x.ndim==1:x=x[:,None]
    step=max(1,int(rate*.1)); n=len(x)//step
    if n<30:return {'tested_frames':n,'tails':[]}
    frames=x[:n*step].reshape(n,step,-1)
    # Use the louder channel, not the mono sum (which may cancel).
    rms=np.sqrt(np.mean(frames.astype(np.float64)**2,axis=1)).max(axis=1)
    db=20*np.log10(np.maximum(rms,1e-15))
    active=float(np.percentile(db,85)); tails=[]
    if active < -30:return {'tested_frames':n,'tails':[],'active_dbfs':round(active,2)}
    # Reject exact/near silence, clipping, hard mute and fades into a digital gate.
    quiet=(db<=-75)&(db>=-105)&(db<=active-50)
    edges=np.flatnonzero(np.diff(np.r_[False,quiet,False]))
    for a,b in zip(edges[::2],edges[1::2]):
        if b-a<6 or a<5 or b>=n:continue
        q=db[a:b]; before=db[a-5:a+1]
        if len(q)<6 or np.ptp(q[1:] if len(q)>=7 else q)>8 or np.max(np.abs(np.diff(before)))>18:continue
        if before[0]<-60 or before[0]-before[-1]<12:continue
        if db[b]<-105 or abs(db[b]-db[b-1])>35:continue
        # Repeated constants, zeros, and sparse digitally muted samples are not noise.
        f=frames[a:b]
        if float(np.mean(np.abs(f)<1e-9))>.10:continue
        tails.append({'time':round(a*.1,2),'duration':round((b-a)*.1,2),'median_dbfs':round(float(np.median(q)),2),'active_dbfs':round(active,2)})
    return {'tested_frames':n,'tails':tails,'active_dbfs':round(active,2)}


def summarize_quiet(windows, intervals):
    sections=[]; accepted=[]
    for w,(start,duration) in zip(windows,intervals):
        q=w.get('quiet_tail') or {}; tails=[]
        for t in q.get('tails',[]):
            absolute=start+t['time']; end=absolute+t['duration']
            if any(absolute<hi and end>lo for lo,hi in accepted):continue
            accepted.append((absolute,end)); tails.append({**t,'time':round(absolute,2)})
        if tails:sections.append({'start':round(start,2),'tails':tails})
    return {'sections':sections,'qualifying_tails':len(accepted),'qualified':len(sections)>=2 and len(accepted)>=2}

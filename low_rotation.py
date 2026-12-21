"""Stereo rumble recurrence. Keep the prediction interval out of the period search."""
import subprocess
import numpy as np
from scipy import signal, ndimage

def curves(y):
    mid=y.mean(axis=1)
    side=(y[:,0]-y[:,1])/2
    out=[]
    for hz in (50,60,100,120):
        side=signal.filtfilt(*signal.iirnotch(hz,40,fs=1000),side)
    for x,band in [(side,(5,18)),(side,(32,75)),(mid,(60,250)),(mid,(5,18))]:
        u=signal.sosfiltfilt(signal.butter(4,band,fs=1000,btype='bandpass',output='sos'),x)
        power=np.mean(u[:len(u)//10*10].reshape(-1,10)**2,axis=1)
        level=10*np.log10(np.mean(power)+1e-20)
        e=np.log(power+1e-15)
        e-=ndimage.uniform_filter1d(e,301)
        e=np.clip(e,*np.percentile(e,[2,98]))
        out.append(((e-e.mean())/max(e.std(),.01),level))
    return np.array([a for a,b in out]),[b for a,b in out]

def corr(x,y):
    x=x-x.mean(); y=y-y.mean()
    return float(x@y/max(np.linalg.norm(x)*np.linalg.norm(y),1e-10))

def measure(y,debug=False):
    if len(y)<24000:return {}
    bands,levels=curves(y)
    if max(levels[:2])<-95 or min(levels[:2])<-105:return {}
    a,b,m,_=bands[:,50:-50]
    e=(a+b)/2
    n=len(e)//2
    def ac(x):
        x=x-x.mean()
        c=signal.correlate(x,x,method='fft')[len(x)-1:][:500]
        return c/max(c[0],1e-10)
    def strength(x):
        c=ac(x)
        return .6*c[60:241]+.4*c[120:481:2]
    # Signed motion must recur across three turns, in both continuous halves.
    u=signal.sosfiltfilt(signal.butter(4,[5,18],fs=1000,btype='bandpass',output='sos'),y[:,0]-y[:,1])
    u=np.clip(u,-3*u.std(),3*u.std())
    def wave(x):
        c=signal.correlate(x,x,method='fft')[len(x)-1:][:7201]
        c/=max(c[0],1e-15)
        return (c[600:2401]+c[1200:4801:2]+c[1800:7201:3])/3
    first,last=map(wave,np.array_split(u,2))
    j=int(np.argmax(first)); lag=j+600
    if first[j]<.19 or last[j]<.15 or abs(int(np.argmax(last))-j)>max(5,lag*.006):return {}
    # Reject repetitive sine waves, ambiguous periods and their multiples.
    competitors=signal.find_peaks(first,distance=30)[0]
    if any(abs(i-j)>35 and first[i]>.93*first[j] and abs((600+i)/lag-2)>.02 for i in competitors):return {}
    p=lag/10
    k=round(p)
    train=strength(e[:n])
    phase=np.arange(len(e))%p/p
    bins=np.floor(phase*40).astype(int)
    template=np.bincount(bins[:n],weights=e[:n],minlength=40)/np.maximum(1,np.bincount(bins[:n],minlength=40))
    pred=ndimage.gaussian_filter1d(template,1,mode='wrap')[bins[n:]]
    hold=corr(pred,e[n:])
    scores=[float(np.max(strength(x)[max(0,k-62):k-57])) for x in (a,b,e[n:],m)]
    lo,hi,late,music=scores
    rpm=6000/p
    nominal=min((100/3,45,78),key=lambda r:abs(rpm/r-1))
    early=float(train[k-60])
    if min(early,late)<.085 or lo<.11 or min(early,late)<max(0,music)+.045:return {}
    if levels[0]<-88 or levels[0]<levels[3]-8:return {}
    if hold<.12 and min(first[j],last[j])<.55:return {}
    strong=min(first[j],last[j])>=.4 and min(early,late)>=.18 and music<.15 and (hold>=.22 or min(first[j],last[j])>.65)
    return dict(wave_first=round(float(first[j]),3),wave_last=round(float(last[j]),3),
                later_period_s=(int(np.argmax(last))+600)/1000,
                rpm=round(rpm,2),period_s=round(p/100,4),nominal=nominal if abs(rpm/nominal-1)<=.065 else None,
                strong=bool(strong),prediction=round(hold,3),train=round(float(train[k-60]),3),
                late=round(late,3),bass=round(music,3),sub=round(lo,3),upper=round(hi,3),seconds=round(len(y)/1000,2))

def scan(path,debug=False,notes=None):
    raw=subprocess.check_output(['ffmpeg','-v','error','-nostdin','-i',str(path),'-map','0:a:0','-t','300','-ar','1000','-ac','2','-f','f32le','-'],timeout=35)
    y=np.frombuffer(raw,dtype='<f4').reshape(-1,2).astype(float)
    fit=measure(y,debug)
    if not fit and notes is not None:notes.extend(moving_period(y))
    return fit

def select(item,source):
    q=item.get('low_rotation')
    if not q:return
    from evidence_ui import rotation_assessment
    old=rotation_assessment(item)
    rpm=old['rpm']
    q['alternative']=rpm
    if rpm and (old['certainty']!='Tentative' or not q['strong']):return
    agree=rpm and abs(rpm/q['rpm']-1)<.02
    tempo=(item.get('click_chance') or {}).get('tempo_related')
    if rpm and not agree and not tempo:return
    disc=any(s['source']=='Vinyl / Record' and s['certainty'] in ('Clear','Likely') for s in source.get('supported_stages',[]))
    likely=bool(q['strong'] and disc and q['nominal'])
    nom=q['nominal'] if disc or q['strong'] else None
    choice=('33⅓' if nom==100/3 else f'{nom:g}')+' RPM' if nom else 'Other RPM'
    title=('Likely ' if likely else 'Tentative ')+(choice if nom else 'mechanical repetition')+f" ({q['rpm']:.2f} RPM measured)"
    q['selected']=True
    q['view']=dict(rpm=q['rpm'],nominal=nom,choice=choice,headline=title,method='Stereo rumble',certainty='Possible' if likely else 'Tentative',conflict=False,click_rpm=None,event_rpm=None,noise_rpm=None,difference=(q['rpm']/nom-1)*100 if nom else None)
    q['prior_result']=item.get('result')
    item.update(result=title,certainty=q['view']['certainty'],detail=explain(q))

def explain(q):
    text=(f"Low-frequency stereo motion repeated every {q['period_s']:.3f} s ({q['rpm']:.2f} RPM). "
          f"The second half independently gave {q['later_period_s']:.3f} s. "
          "A record warp could produce this pattern. Other vibration or stereo effects can mimic it.")
    if q.get('alternative') and abs(q['alternative']/q['rpm']-1)>.02:
        text+=f" The competing {q['alternative']:.2f} RPM pattern "+("is close to musical rhythm." if q.get('selected') else "remains the main reading.")
    return text

def compare_speed(rotation,speed):
    """Post-origin check: only an independently supported disc and strong,
    selected rumble with a conventional nominal RPM may displace tuning.
    Never feed this late conditional interpretation back into origin scoring.
    """
    q=rotation.get('low_rotation') or {}
    if not q.get('selected') or not q.get('strong') or not q.get('nominal'):return
    ratio=q['rpm']/q['nominal']
    m=speed.get('metrics') or {}
    diff=100*(ratio-1)
    reason=f"If the record was cut for {q['nominal']:.2f} RPM, its apparent speed differs by {diff:+.2f}%. The original speed is unverified."
    tests=speed.setdefault('speed_tests',[])
    eligible=(q.get('view') or {}).get('certainty')=='Possible'
    test=dict(kind='Stereo rumble',basis='record_rotation',family='rpm',speed_ratio=ratio,speed_error_percent=round(diff,3),correction_percent=round(100*(1/ratio-1),3),evidence=reason,use='Comparison only',used=False,weight=2 if eligible else 0,applied_weight=0)
    tests.append(test)
    used_physical=any(t.get('used') and t.get('basis')!='musical_pitch' for t in tests)
    if eligible and not used_physical and (not m.get('estimate_basis') or m.get('estimate_basis')=='musical_pitch'):
        pitch=next((t for t in tests if t.get('family')=='pitch'),None)
        pitch_error=pitch.get('speed_error_percent') if pitch else m.get('speed_error_percent') if m.get('estimate_basis')=='musical_pitch' else None
        differs=pitch_error is not None and abs(pitch_error-diff)>.75
        for t in tests:
            if t.get('basis')=='musical_pitch':t.update(used=False,applied_weight=0,use='Tuning comparison only (different estimate)' if differs else 'Tuning comparison only')
        test.update(used=True,applied_weight=2,use='Supports estimate (conditional nominal disc speed)')
        direction='near normal speed' if abs(diff)<=.5 else f"{abs(diff):.2f}% {'slow' if diff<0 else 'fast'}"
        summary='Preferred: Stereo rumble (assuming nominal disc speed).'
        if pitch_error is not None:summary+=f' Tuning (comparison only): {pitch_error:+.2f}%'+(' — differs.' if differs else ' — broadly consistent.')
        speed.update(result='Best guess: '+direction,certainty='Tentative',
                     detail=reason+' A repeatable mechanical pattern and separate disc-origin support take precedence over musical tuning. This remains tentative; rumble can have other causes.',
                     selected_speed_test='Stereo rumble',selected_speed_tests=['Stereo rumble'],
                     speed_conflict=False,other_speed_disagreement=False,tuning_disagreement=differs,agreement_summary=summary,
                     metrics=dict(speed_ratio=ratio,speed_error_percent=round(diff,3),correction_percent=test['correction_percent'],
                         pitch_offset_cents=round(1200*np.log2(ratio),2),estimate_basis='record_rotation',reference_kind='Stereo rumble',
                         nominal_rpm=q['nominal'],measured_rpm=q['rpm'],references=m.get('references',[]),reference_families=m.get('reference_families',0),
                         support_weight=2,alternative_weight=0,tuning_fallback=False))
    else:
        speed['detail']=speed.get('detail','')+' '+reason
        if not eligible:
            test['use']='Comparison only — disc speed or material unconfirmed'
        elif used_physical:
            # Rumble can be the same rotation measured by clicks; don't double
            # count it. A disagreeing strong rumble limits the existing estimate.
            if isinstance(m.get('speed_error_percent'),(int,float)) and abs(m['speed_error_percent']-diff)>.75:
                test['use']='Conflicting estimate (comparison only)'
                speed.update(certainty='Tentative',speed_conflict=True,other_speed_disagreement=True)
                if not speed.get('result','').startswith('Best guess:'):speed['result']='Best guess: '+speed.get('result','')
                speed['agreement_summary']=speed.get('agreement_summary','')+f' Inconsistent: Stereo rumble ({diff:+.2f}%).'
            else:test['use']='Comparison only — not counted twice'

def trend(times,values):
    if len(times)<4 or np.ptp(times)<20:return False
    v=np.asarray(values)
    d=np.diff(v)
    return bool(.015<np.ptp(v)/np.mean(v)<.25 and (np.all(d>0) or np.all(d<0)) and abs(corr(np.asarray(times),v))>.96)

def transport(data,windows):
    notes=[]
    events=data.get('echo',{}).get('events',[])
    for sign in [-1,1]:
        pairs=sorted((v['loud_time'],abs(v['offset_s'])) for v in events if not v['reversed'] and sign*v['offset_s']>0 and v['correlation']>=.8)
        if pairs and trend(*zip(*pairs)):
            notes.append(f"Faint copies change delay from {pairs[0][1]:.3f} to {pairs[-1][1]:.3f} s across {len(pairs)} matches. Possible tape print-through or an intentional echo.")
    # Only compare independently qualified references from the same excerpts.
    from forensics import reference_candidates
    refs=[{v['kind']:v['observed']/v['nominal'] for v in reference_candidates([w])} for w in windows]
    for hum in ('50 Hz hum','60 Hz hum'):
        for tone in ('FM stereo pilot','525-line TV','625-line TV'):
            pairs=[(r[hum],r[tone]) for r in refs if hum in r and tone in r]
            if len(pairs)<5:continue
            a,b=np.array(pairs).T
            if min(np.ptp(a),np.ptp(b))>.0004 and .65<np.std(a)/np.std(b)<1.5 and corr(a,b)>.9 and corr(np.diff(a),np.diff(b))>.8:
                notes.append(f"{hum} and {tone} shift together in {len(pairs)} excerpts. A shared speed change is possible. Recording order cannot be established.")
    return notes

def moving_period(y):
    if len(y)<90000:return []
    bands,levels=curves(y)
    if levels[0]<-85:return []
    rates=[]
    for low,upper,bass in np.array_split(bands[:3],6,axis=1):
        def recurrence(x):
            c=signal.correlate(x,x,method='fft')[len(x)-1:]
            return (c[60:241]+c[120:481:2])/(2*max(c[0],1e-10))
        a,b,m=map(recurrence,(low,upper,bass))
        j=int(np.argmax(a+b))
        if min(a[j],b[j])<.16 or m[j]>.10:return []
        rates.append((60+j)/100)
    if trend(np.arange(6)*len(y)/6000,rates):
        return [f"Low-frequency repetition changes steadily from {rates[0]:.2f} to {rates[-1]:.2f} s in six sections. A changing reel speed is possible, though musical tempo can also vary."]
    return []

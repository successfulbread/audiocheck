"""ACF1/ACF2 technical-chain fingerprint, not a cryptographic or song-ID hash.

Only bounded quantized measurements; no audio, titles or embedded tags.
Comparison describes shared measured properties, not a probability of
common origin, tape, recorder, location, or recording time.
"""
import base64
import binascii
import json
import math
import re
import zlib

PREFIX="ACF1-"
EXT_PREFIX="ACF2-"
MAX_CODE=650
# Inclusive integer ranges; values are quantized in documented units.
SCHEMA={
    'p':((-4000,4000),(0,8000),(-1,1),(1,2)), # delay/span µs, polarity, quality
    'h':((50,60),(0,61000),(0,1023),(1,2)), # mains nominal, mHz, harmonics, quality
    'f':((1750000,2050000),), # FM pilot centi-Hz
    't':((1450000,1700000),), # TV line centi-Hz
    'r':((0,65535),), # validated decoded RDS PI
    'b':((100,96000),(0,1)), # cutoff Hz, repeated sharp
    'n':((8500,11500),), # recurring notch Hz
    'w':((50,25000),(0,3500)), # technical modulation mHz, cents x100
    'm':((100,100000),), # qualified mechanical rpm x100
    's':((0,1000),(1000,15000),(1000,18000)), # quiet hiss flatness x1000, band endpoints
    'i':tuple((18000,220000) for _ in range(4)), # unusual persistent tone frequencies x10
}
LEGACY_ORDER=tuple(SCHEMA)
SCHEMA.update({'a':((-800,800),(0,1600),(1,2)), # fallback two-band delay/span µs, sparse/dense
               'e':((50,60),(0,61000),(1,4095),(0,4)), # measured fundamental mHz, recurrence mask, channel
               'c':((2000,15000),(0,1000))}) # repeated inner filter Hz, depth dB x10
ORDER=tuple(SCHEMA)
LABELS={'p':'Shared-channel phase delay','h':'Electrical hum','f':'FM pilot','t':'TV scan line','r':'Decoded RDS station PI',
        'b':'Bandwidth / filter','n':'Persistent 10 kHz notch','w':'Technical wow / flutter',
        'm':'Qualified rotation/repetition','s':'Quiet noise texture','i':'Unidentified stable tones'}
GROUP={'p':'Phase','h':'Power','f':'Broadcast','t':'Broadcast','r':'Broadcast','b':'Filtering','n':'Filtering','w':'Mechanical','m':'Mechanical','s':'Noise','i':'Other tones'}
CAP={'Phase':24,'Power':18,'Broadcast':20,'Filtering':10,'Mechanical':14,'Noise':4,'Other tones':10}
LABELS.update(a='Tentative two-band channel timing',e='Electrical harmonic pattern',c='Repeated inner filter')
GROUP.update(a='Phase',e='Power',c='Filtering')
WEIGHT={'a':24,'e':4,'c':3,'p':24,'h':18,'f':8,'t':9,'r':14,'b':6,'n':5,'w':7,'m':7,'s':4,'i':10}


def num(x):
    if isinstance(x,bool):return None
    try:
        v=float(x)
        return v if math.isfinite(v) else None
    except (TypeError,ValueError,OverflowError):return None


def _valid(key,values):
    schema=SCHEMA[key]
    if not isinstance(values,list) or (not 1<=len(values)<=len(schema) if key=='i' else len(values)!=len(schema)):return False
    if not all(type(v) is int and lo<=v<=hi for v,(lo,hi) in zip(values,schema)):return False
    if key=='p' and (values[2] not in (-1,1)):return False
    if key=='h' and (values[0] not in (50,60) or (values[1] and abs(values[1]-1000*values[0])>1000)):return False
    if key=='e' and (values[0] not in (50,60) or (values[1] and abs(values[1]-1000*values[0])>1000)):return False
    if key=='s' and values[1]>=values[2]:return False
    if key=='i' and sorted(set(values))!=values:return False
    return True


def _put(out,key,*values):
    if all(num(v) is not None for v in values):
        vals=[round(float(v)) for v in values]
        if _valid(key,vals):out[key]=vals


def _metric(row,key):
    return (row.get('metrics') or {}).get(key)


def extract(rows):
    """Extract only established measurements; no derived origin scores."""
    d=dict(rows or {})
    out={}
    ph=(d.get('Stereo phase / delay') or {}).get('coherent_delay') or {}
    if ph.get('status') in ('stable','varying','aligned') and ph.get('qualified_sections',0)>=1:
        a,b=num(ph.get('median_ms')),num(ph.get('span_ms'))
        if a is not None and b is not None:
            _put(out,'p',a*1000,b*1000,ph.get('polarity'),2 if ph['qualified_sections']>=2 else 1)
    if 'p' not in out:
        wear=d.get('Analog wear / transport') or {}
        alignment=(wear.get('analog_measurements') or {}).get('alignment') or {}
        q=wear.get('provenance_alignment') or sparse_phase_summary(alignment.get('frames',[]))
        if q:_put(out,'a',q['median_us'],q['span_us'],q['quality'])
    power=d.get('Likely power system') or {}; pm=power.get('metrics') or {}
    base=power.get('selected_hum_hz')
    fam=next((x for x in pm.get('families',[]) if x.get('base_hz')==base),{})
    q=2 if power.get('speed_reference_hz')==base and base in (50,60) else 1
    if base in (50,60) and (q==2 or (fam.get('recurring_harmonics',0)>=2 and fam.get('strong_harmonics',0)>=1)):
        root=num(fam.get('fundamental_hz'))
        mask=sum(1<<(k-1) for k in {v.get('harmonic') for v in fam.get('harmonics',[]) if v.get('strong')} if type(k) is int and 1<=k<=10)
        _put(out,'h',base,root*1000 if root is not None else 0,mask,q)
        harmonics=[v for v in fam.get('harmonics',[]) if type(v.get('harmonic')) is int and 1<=v['harmonic']<=12
                   and (v.get('strong') or (v.get('prominence_db',0)>=1.3 and v.get('matching_blocks',0)>=.38*fam.get('tested_blocks',999)))]
        if len(harmonics)>=2 and fam.get('tested_blocks',0)>=3:
            rec=sum(1<<(k-1) for k in {v['harmonic'] for v in harmonics})
            fundamental=next((num(v.get('frequency_hz')) for v in harmonics if v['harmonic']==1),None)
            ch={'Left':1,'Right':2,'Mid':3,'Side':4}.get(fam.get('channel'),0)
            _put(out,'e',base,fundamental*1000 if fundamental else 0,rec,ch)
    pilot=d.get('FM stereo pilot') or {}; fm=pilot.get('metrics') or {}
    hz=num(fm.get('measured_hz'))
    if hz is not None and (pilot.get('certainty') in ('High','Strong','Possible') or (pilot.get('certainty')=='Tentative' and ((num(fm.get('strong_sections')) or 0)+(num(fm.get('possible_sections')) or 0)>=2 or fm.get('shifted_origin_support')))) and fm.get('pilot_tier') not in ('unqualified_trace','persistent_faint_trace'):
        _put(out,'f',hz*100)
    tv=d.get('Radio / TV signals') or {}; tm=tv.get('metrics') or {}; hz=num(tm.get('measured_hz'))
    if hz is not None and tv.get('certainty') in ('High','Strong','Possible') and tm.get('matching_sections',0)>=2:
        _put(out,'t',hz*100)
    rds=d.get('RDS / RadioText') or {}; pi=(rds.get('decoded') or {}).get('pi')
    if rds.get('certainty')=='High' and isinstance(pi,str) and re.fullmatch(r'0x[0-9a-fA-F]{4}',pi):
        _put(out,'r',int(pi,16))
    bw=d.get('Audio bandwidth') or {}; bm=bw.get('metrics') or {}; reach=num(bm.get('estimated_cutoff_khz'))
    if reach is not None and bm.get('tested_sections',0)>=1:
        sharp=max(bm.get('sharp_sections',0) or 0,bm.get('am_sharp_sections',0) or 0)>=2
        _put(out,'b',reach*1000,int(sharp))
    # Compare earlier steps only when repeated in separate excerpts and
    # below the outer measured response. Never treat a lone step as provenance.
    steps=bm.get('excerpt_measurements',[])
    candidates=[]
    for x in steps:
        for v in x.get('filter_steps',[]):
            h=num(v.get('edge_khz')); depth=num(v.get('drop_db'))
            if h is not None and depth is not None and 2<=h<=15 and depth>=18 and (num(x.get('raw_reach_khz')) or num(x.get('range_khz')) or 0)>=h+1.5:
                candidates.append(h)
    from statistics import median
    best=[]
    for center in sorted(set(candidates)):
        hits=[]
        for x in steps:
            opts=[v for v in x.get('filter_steps',[]) if num(v.get('edge_khz')) is not None and abs(v['edge_khz']-center)<=.4 and v.get('drop_db',0)>=18 and (num(x.get('raw_reach_khz')) or num(x.get('range_khz')) or 0)>=v['edge_khz']+1.5]
            if opts:hits.append(max(opts,key=lambda v:v['drop_db']))
        if len(hits)>len(best):best=hits
    if len(best)>=max(2,math.ceil(len(steps)*2/3)):
        _put(out,'c',median(v['edge_khz'] for v in best)*1000,median(v['drop_db'] for v in best)*10)
    notch=d.get('NDR-style 10 kHz dip') or {}; nm=notch.get('metrics') or {}; wh=nm.get('whole_file_notch') or {}
    if wh.get('qualified') or (notch.get('certainty') in ('High','Strong','Possible','Tentative') and nm.get('notch_sections',0)>=2):
        hz=num(wh.get('frequency_hz') if wh.get('qualified') else nm.get('notch_median_hz'))
        if hz is not None:_put(out,'n',hz)
    wow=d.get('Wow and flutter') or {}; wm=wow.get('metrics') or {}
    rate,rms=num(wm.get('rate_hz')),num(wm.get('rms_cents'))
    if wow.get('certainty') in ('High','Strong','Possible') and wow.get('result') in ('Periodic wow','Possible flutter') and wm.get('reference_type')!='musical_harmonics' and num(wm.get('nominal_hz')) and rate is not None and rms is not None:
        _put(out,'w',rate*1000,rms*100)
    rotation=d.get('Vinyl rotation') or {}; mo=rotation.get('mechanical_interpretation') or {}; rpm=num(mo.get('measured_rpm'))
    if rpm is not None and not rotation.get('display_only_guess') and not mo.get('tempo_related') and not mo.get('tape_noise_conflict') and any(mo.get(k) for k in ('click_record','event_record','texture_record','qualified_noise_repetition')):
        _put(out,'m',rpm*100)
    hiss=d.get('Background hiss') or {}; hm=hiss.get('metrics') or {}; flat=num(hm.get('spectral_flatness')); bands=hm.get('bands_hz') or []
    if hiss.get('certainty') in ('High','Strong','Possible') and flat is not None and len(bands)==1 and len(bands[0])==2 and hm.get('floor_frames',0)>=4:
        _put(out,'s',flat*1000,*bands[0])
    sp=d.get('Spectral fingerprints') or {}; tones=[]
    for v in sp.get('unidentified',[]):
        hz=num(v.get('frequency_hz')); span=num(v.get('frequency_span_hz'))
        if hz is None or not 1800<=hz<=22000 or span is None or span>1.:continue
        if v.get('type')!='tone' or v.get('frames',0)<5 or v.get('persistence_percent',0)<85 or v.get('prominence_db',0)<22:continue
        # Omit harmonically related mains lines, and known pilot/TV families.
        if any(abs(hz-round(hz/b)*b)<1 for b in (50,60)) or any(abs(hz-k)<25 for k in (15625,15734.26,19000)):continue
        tones.append((v['prominence_db'],round(hz*10)))
    best=sorted({v for _,v in sorted(tones,reverse=True)[:4]})
    if best:_put(out,'i',*best)
    return out


def encode(profile):
    if not isinstance(profile,dict) or any(k not in SCHEMA or not _valid(k,v) for k,v in profile.items()):
        raise ValueError('Invalid fingerprint measurements.')
    # A compact, deterministic versioned payload plus error-detection CRC.
    extended=any(k not in LEGACY_ORDER for k in profile)
    order=ORDER if extended else LEGACY_ORDER
    raw=json.dumps([profile.get(k) for k in order],separators=(',',':')).encode('ascii')
    check=zlib.crc32(raw).to_bytes(4,'big')
    return (EXT_PREFIX if extended else PREFIX)+base64.urlsafe_b64encode(raw+check).decode('ascii').rstrip('=')


def decode(code):
    code=str(code or '').strip()
    prefix=EXT_PREFIX if code.startswith(EXT_PREFIX) else PREFIX
    order=ORDER if prefix==EXT_PREFIX else LEGACY_ORDER
    if not code.startswith(prefix):raise ValueError('Enter an AudioCheQ ACF1 or ACF2 fingerprint code.')
    if len(code)>MAX_CODE or not re.fullmatch(r'[A-Za-z0-9_-]+',code[len(prefix):]):raise ValueError('Invalid fingerprint code.')
    try:
        body=code[len(prefix):]; blob=base64.b64decode(body+'='*(-len(body)%4),altchars=b'-_',validate=True)
        raw,check=blob[:-4],blob[-4:]
        if zlib.crc32(raw).to_bytes(4,'big')!=check:raise ValueError
        data=json.loads(raw)
        if not isinstance(data,list) or len(data)!=len(order):raise ValueError
        profile={k:v for k,v in zip(order,data) if v is not None}
        if any(not _valid(k,v) for k,v in profile.items()):raise ValueError
        if encode(profile)!=code:raise ValueError
        return profile
    except (ValueError,TypeError,UnicodeError,binascii.Error,RecursionError):
        raise ValueError('Invalid or damaged fingerprint code. Copy the complete ACF1 or ACF2 code.') from None


def _close(x,y,full,zero):
    return max(0.,min(1.,(zero-abs(x-y))/(zero-full)))


def describe(k,v):
    if k=='a':return f'{v[0]/1000:+.3f} ms; span {v[1]/1000:.3f} ms; '+('repeated two-band candidates' if v[2]==2 else 'sparse two-band candidates')
    if k=='e':return f'{v[0]} Hz; '+(f'{v[1]/1000:.3f} Hz measured; ' if v[1] else '')+'harmonics '+','.join(str(k+1) for k in range(12) if v[2]&(1<<k))+'; '+('unspecified','Left','Right','Mid','Side')[v[3]]
    if k=='c':return f'{v[0]/1000:.2f} kHz; {v[1]/10:.1f} dB step'
    if k=='p':return f'{v[0]/1000:+.3f} ms; span {v[1]/1000:.3f} ms; '+('normal' if v[2]==1 else 'opposite')+' polarity; '+('repeated' if v[3]==2 else 'local')
    if k=='h':return f'{v[0]} Hz'+(f' ({v[1]/1000:.3f} Hz fitted root)' if v[1] else '')+('; confirmed family' if v[3]==2 else '; tentative family')
    if k in ('f','t'):return f'{v[0]/100:.2f} Hz'
    if k=='r':return f'0x{v[0]:04X}'
    if k=='b':return f'{v[0]/1000:.2f} kHz'+('; repeated sharp edge' if v[1] else '; estimated reach')
    if k=='n':return f'{v[0]} Hz'
    if k=='w':return f'{v[0]/1000:.3f} Hz; {v[1]/100:.2f} cents RMS'
    if k=='m':return f'{v[0]/100:.2f} RPM equivalent'
    if k=='s':return f'flatness {v[0]/1000:.3f}; {v[1]/1000:.1f}–{v[2]/1000:.1f} kHz'
    if k=='i':return ', '.join(f'{x/10:.1f} Hz' for x in v)
    return ''


def _feature(k,a,b):
    """Similarity, usable weight multiplier and distinctive compatible clue."""
    if k=='a':
        return .85*_close(a[0],b[0],15,85)+.15*_close(a[1],b[1],25,150),.5 if a[2]==b[2]==2 else .25,False
    if k=='e':
        if a[0]!=b[0]:return 0.,.75,False
        j=(a[2]&b[2]).bit_count()/(a[2]|b[2]).bit_count()
        s=.65*j+.20*(1. if a[3]==b[3] else .5)+.15*(_close(a[1],b[1],25,250) if a[1] and b[1] else .5)
        return s,1.,False
    if k=='c':return .8*_close(a[0],b[0],250,1400)+.2*_close(a[1],b[1],50,200),.8,False
    if k=='p':
        scale=max(80,.30*max(abs(a[0]),abs(b[0])))
        q=min(a[3],b[3])/2
        if max(abs(a[0]),abs(b[0]),a[1],b[1])<25:q*=.30
        s=.75*_close(a[0],b[0],8,scale)+.25*_close(a[1],b[1],12,max(90,.6*max(a[1],b[1])))
        if a[2]!=b[2]:s*=.20
        anchor=bool(a[3]==b[3]==2 and min(abs(a[0]),abs(b[0]))>=25 and s>=.85 and a[2]==b[2])
        return s,q,anchor
    if k=='h':
        q=min(a[3],b[3])/2
        if a[0]!=b[0]:return 0.,q,False
        s=.4; total=.4
        if a[1] and b[1]:s+=.45*_close(a[1],b[1],40,400);total+=.45
        if a[2] and b[2]:s+=.15*((a[2]&b[2]).bit_count()/(a[2]|b[2]).bit_count());total+=.15
        anchor=bool(a[3]==b[3]==2 and a[1] and b[1] and abs(a[1]-a[0]*1000)>=100 and abs(b[1]-b[0]*1000)>=100 and abs(a[1]-b[1])<=50 and (a[2]&b[2]).bit_count()>=2)
        # Mains-family agreement alone is common and worth much less.
        return s/total,q*(.5 if not (a[1] and b[1]) else 1),anchor
    if k in ('f','t'):
        s=_close(a[0],b[0],100,2500 if k=='f' else 1500)
        nominal=1900000 if k=='f' else min((1562500,1573426),key=lambda x:abs(x-a[0]))
        anchor=abs(a[0]-nominal)>250 and abs(b[0]-nominal)>250 and abs(a[0]-b[0])<150
        # Standard pilot/scan frequencies by themselves do not identify a receiver.
        return s,.9 if anchor else .55,anchor
    if k=='r':return float(a==b),1.,a==b
    if k=='b':
        return _close(a[0],b[0],250,3500),1. if a[1] and b[1] else .45,False
    if k=='n':return _close(a[0],b[0],40,450),.8,False
    if k=='w':return .65*_close(a[0],b[0],100,max(700,.5*max(a[0],b[0])))+.35*_close(a[1],b[1],35,max(250,.7*max(a[1],b[1]))),.8,False
    if k=='m':return _close(a[0],b[0],12,max(250,.12*max(a[0],b[0]))),.7,False
    if k=='s':
        if a[1:]!=b[1:]:return 0.,0.,False
        return _close(a[0],b[0],50,350),.8,False
    if k=='i':
        i=j=matches=0
        while i<len(a) and j<len(b):
            if abs(a[i]-b[j])<=10:matches+=1;i+=1;j+=1
            elif a[i]<b[j]:i+=1
            else:j+=1
        # Missing line may simply be due to programme masking. A matching
        # pair of unidentified lines remains exploratory, never an anchor.
        return .35+.65*matches/max(len(a),len(b)),min(len(a),len(b))/4,False
    return 0.,0.,False


def compare(a,b):
    # Decode externally supplied strings before this function; validate dicts too.
    encode(a);encode(b)
    results=[];allgroups={}
    anchors=[]
    for k in ORDER:
        if k=='a' and 'p' in a and 'p' in b:continue
        if k not in a or k not in b:continue
        sim,quality,anchor=_feature(k,a[k],b[k]);w=WEIGHT[k]*quality
        if w<=0:continue
        results.append(dict(key=k,feature=LABELS[k],a=describe(k,a[k]),b=describe(k,b[k]),score=round(100*sim),raw_weight=w,group=GROUP[k],anchor=bool(anchor)))
        allgroups.setdefault(GROUP[k],[]).append(results[-1])
        if anchor:anchors.append(GROUP[k])
    total=weighted=0.
    for g,entries in allgroups.items():
        scale=min(1.,CAP[g]/sum(v['raw_weight'] for v in entries))
        for r in entries:
            w=r.pop('raw_weight')*scale
            weighted+=w*r['score'];total+=w;r['weight']=round(w,2)
    value=round(weighted/total) if total else None
    coverage=round(100*total/sum(CAP.values()))
    distinct=len(set(anchors))
    if not results:label='No shared measurable characteristics'
    elif total<20 or len(allgroups)<2:label='Limited shared evidence'
    elif value<40:label='Substantial measured differences'
    elif value<70:label='Mixed technical resemblance'
    elif distinct>=2 and coverage>=40 and value>=85:label='Strong technical resemblance (experimental)'
    else:label='Compatible measured characteristics; common origin unconfirmed'
    return dict(similarity=value,coverage=coverage,groups=len(allgroups),distinctive_groups=distinct,label=label,measurements=results,
                only_a=[LABELS[k] for k in a if k not in b],only_b=[LABELS[k] for k in b if k not in a])


def sparse_phase_summary(frames):
    """Positive two-band candidates only; no phase result from a single passage."""
    from statistics import median
    rows=[f for f in frames if abs(f.get('delay_ms',0))>=.10 and f.get('high_corr',0)>=.85
          and f.get('mid_corr',0)>=.85 and f.get('high_corr',0)-f.get('high_zero_corr',0)>=.10]
    if len(rows)<5:return {}
    md=median(f['delay_ms'] for f in rows)
    good=[f for f in rows if abs(f['delay_ms']-md)<=.045]
    if len(good)<5 or len(good)<.8*len(rows):return {}
    blocks={int(f.get('time',0)//15) for f in good}
    if len(blocks)<3 and not (len(blocks)>=2 and len(good)>=12):return {}
    vals=sorted(f['delay_ms'] for f in good)
    span=vals[int(.9*(len(vals)-1))]-vals[int(.1*(len(vals)-1))]
    return dict(median_us=round(median(vals)*1000),span_us=round(span*1000),
                quality=2 if len(good)>=12 else 1,matched=len(good),blocks=len(blocks))


def scan_sparse_alignment(path, duration, rate):
    """Bounded whole-file phase fallback; run only after a shifted candidate."""
    import subprocess
    import numpy as np
    from analog_evidence import alignment
    frames=[]
    for start in range(0,min(300,math.ceil(duration)),15):
        secs=min(15,duration-start)
        if secs<4:break
        raw=subprocess.run(['ffmpeg','-nostdin','-v','error','-ss',str(start),'-i',str(path),'-t',str(secs),'-map','0:a:0','-vn','-ac','2','-ar','44100','-f','f32le','-'],capture_output=True,check=True,timeout=20).stdout
        x=np.frombuffer(raw,'<f4'); x=x[:len(x)//2*2].reshape(-1,2)
        q=alignment(x,2,rate)
        frames.extend(dict(f,time=f['time']+start) for f in q.get('frames',[]))
    return sparse_phase_summary(frames)

import numpy as np

def profile(x,fs=16000):
    if len(x)<24*fs or not np.isfinite(x).all():return {}
    n=int(.064*fs)
    starts=np.arange(0,len(x)-n+1,int(.016*fs))
    f=np.fft.rfftfreq(n,1/fs)
    bands=[(300,800),(800,2000),(2000,4000),(4000,6000),(6000,7500)]
    masks=[(f>=l)&(f<h) for l,h in bands]
    blocks=[]
    w=np.hanning(n).astype('f')
    for s in np.array_split(starts,1+len(starts)//384):
        p=abs(np.fft.rfft(x[s[:,None]+np.arange(n)]*w,axis=1))**2
        h=p[:,masks[-1]]
        flat=np.exp(np.log(h+1e-25).mean(1))/np.maximum(h.mean(1),1e-25)
        blocks.append(np.column_stack([p[:,m].mean(1) for m in masks]+[flat]))
    a=np.vstack(blocks)
    mid=a[:,:3].mean(1)
    ref=np.percentile(mid,80)
    if ref<1e-12:return {}
    def calc(j):
        j=j[mid[j]>ref*.001]
        if len(j)<350:return None
        low,high,loud=np.percentile(mid[j],[15,30,75])
        q=j[(mid[j]>=low)&(mid[j]<=high)]
        l=j[mid[j]>=loud]
        def db(z):return 10*np.log10(np.maximum(z,ref*1e-12)/ref)
        def gain(z):return db(np.median(z[l]))-db(np.median(z[q]))
        h=a[:,4];b=a[:,3];g=gain(mid)
        return [g,gain(h)-g,gain(b)-g,db(np.median(h[q])),np.median(a[q,5]),np.median(a[l,5])-np.median(a[q,5]),np.mean(db(h[q])>db(np.median(h[q]))+12),np.median(db(h[l])-db(mid[l])),np.corrcoef(db(mid[j]),db(h[j]))[0,1] if np.std(db(h[j]))>.01 and np.std(db(mid[j]))>.01 else 0]
    j=np.arange(len(mid));v=calc(j)
    parts=[r for r in (calc(t) for t in np.array_split(j,3)) if r is not None]
    if v is None or len(parts)<2:return {}
    d=dict(zip(['mid','delta','lower','floor','flat','change','bursts','tilt','corr'],map(lambda z:round(float(z),4),v)))
    d['thirds']=[round(float(r[1]),2) for r in parts]
    d['end']=round(float(parts[-1][7]-parts[0][7]),2)
    return d

def lean(p):
    """Conservative comparisons calibrated at 16 kHz. No origin or RPM votes."""
    if not p or p['mid']<5 or p['floor'] < -58 or p['tilt'] < -52:
        return 'unclear'
    if (p['delta']<=-6.5 and p['lower']<=-5 and p['flat']>=.43
            and p['corr']<=.55 and max(p['thirds'])<0 and sum(v<=-5.5 for v in p['thirds'])>=2):
        return 'acetate'
    if (p['mid']>=7 and p['floor']>=-45 and p['delta']>=-3.5 and p['lower']>=-4 and p['corr']>=.35
            and min(p['thirds'])>-6 and sum(v>=-4 for v in p['thirds'])>=2):
        return 'vinyl'
    return 'unclear'


def suspected_stages(source):
    """Return actual selected stages plus a displayed disc alternative only.
    Nonzero background scores are not a published suspicion of a disc.
    """
    source=source or {}
    stages=list(source.get('supported_stages') or [])
    if any(v.get('source')=='Vinyl / Record' for v in stages):return stages
    disc=next((v for v in source.get('competing_origins') or [] if v.get('source')=='Vinyl / Record'),None)
    if disc is not None:
        return stages+[dict(disc,certainty='Tentative')]
    if (source.get('metrics') or {}).get('source_rank')=='Vinyl / Record':
        return stages+[{'source':'Vinyl / Record','certainty':'Tentative','score':(source.get('metrics') or {}).get('leading_score',0)}]
    return []

def assess(p,stages,rpm=None):
    names={s.get('source') for s in stages or []}
    if 'Vinyl / Record' not in names:
        return {}
    result='unclear'
    label=None
    disc=next(s for s in stages if s.get('source')=='Vinyl / Record')
    if (disc.get('score') or 0)<4 or disc.get('certainty') not in ('Likely','Clear'):
        reason='The record evidence is too weak for a material estimate.'
    elif rpm and rpm>=65:
        reason='At this speed shellac and other disc materials are plausible.'
    elif names.intersection({'Cassette / Tape','AM radio','FM radio','TV / Video signal'}):
        reason='Another possible recording stage can change treble and add noise.'
    elif not p or p['mid']<5 or p['floor'] < -58 or p['tilt'] < -52:
        reason='Too little usable treble, playing time or loudness variation for this comparison.'
    elif not rpm or not (30<=rpm<=36 or 41<=rpm<=49):
        # A spectral resemblance is still useful without a usable rotation,
        # but is not a material identification: shellac and filtering overlap.
        pattern=lean(p)
        if pattern=='acetate':
            strong=(p['delta']<=-10 and p['lower']<=-10 and max(p['thirds'])<=-10)
            result='acetate_like'
            label=('Strong acetate-like wear pattern' if strong else 'Acetate-like wear pattern')+' — material unconfirmed'
            reason=('Treble varies much less than the music in repeated sections, with noise-like quiet treble. '
                    'This resembles worn lacquer / acetate, but without an eligible 33⅓ or 45 RPM estimate, '
                    'shellac, worn vinyl, hiss and filtering cannot be excluded. '
                    'Pattern strength describes the measured contrast, not the probability of acetate.')
        elif pattern=='vinyl':
            result='vinyl_like'
            label='Vinyl-like treble response — material unconfirmed'
            reason=('Treble follows the music in repeated sections, as in many pressed vinyl transfers. '
                    'Without an eligible 33⅓ or 45 RPM estimate, clean lacquer, shellac or other transfer conditions cannot be excluded.')
        else:
            reason='The acoustic pattern overlaps between disc materials, and no eligible 33⅓ or 45 RPM estimate is available.'
    else:
        result=lean(p)
        reason={
          'acetate':'Treble changes much less than the midrange in repeated sections. The quieter treble resembles steady noise. Worn vinyl, hiss or a filtered copy can produce the same pattern.',
          'vinyl':'Treble follows the music in repeated sections, as in many pressed vinyl transfers. A clean, lightly played lacquer can sound similar.',
          'unclear':'The treble and noise measurements overlap between lacquer and vinyl, or the pattern varies across sections.'
        }[result]
    return dict(status=result,reason=reason,measurements=p or {},rpm=rpm,
        label=label or {'acetate':'Tentative acetate / lacquer','vinyl':'Tentative pressed vinyl','unclear':'Disc material unresolved'}[result])

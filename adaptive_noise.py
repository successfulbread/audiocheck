"""Exploratory surface-texture timing null, separate from click statistics.

Joint block permutations preserve within-block correlation and cross-band
relationships, but not long musical structure. This is a conditional model,
not a calibrated probability of physical rotation. Never used in scoring.
"""
import math
import numpy as np
from scipy import fft, ndimage, stats


def texture_chance(texture, samples, trials=199):
    if not texture or texture.get('ambiguous') or texture.get('method') in ('granular_crackle','stereo_difference'):
        return {'status':'unavailable','reason':'No unambiguous two-band surface-texture fit.'}
    matches=texture.get('excerpts') or []
    if len(matches)<2 or any(v.get('alignment_method')!='event_first' for v in matches):
        return {'status':'unavailable','reason':'No repeated two-band surface-texture fit.'}
    if any(v.get('excerpt',0) not in samples for v in matches):
        return {'status':'unavailable','reason':'Envelope data incomplete.'}
    # All valid measured windows, not just successful ones. Compare the
    # observed sum to the sum of independent maximum scores in the same
    # number of windows. Relaxing the same-rate constraint in the null makes
    # this comparison conservative within the chosen permutation model.
    rng=np.random.default_rng(370)
    observed=sum(float(v['score']) for v in matches)
    bounds=[]; exceedances=[]
    for seconds in (.5,1.):
        maxima=[]
        for rate, env in samples.values():
            e=np.asarray(env,dtype=np.float64)
            block=max(1,round(rate*seconds)); n=e.shape[-1]//block
            if n<12:continue
            usable=n*block
            blocks=e[:,:usable].reshape(3,n,block)
            tail=e[:,usable:]
            k=np.arange(math.ceil(rate*.6),math.floor(rate*2.4)+1)
            size=fft.next_fast_len(2*e.shape[-1]-1)
            scores=[]
            for _ in range(trials):
                x=np.concatenate((blocks[:,rng.permutation(n),:].reshape(3,usable),tail),axis=1)
                z=fft.rfft(x,n=size,axis=-1); ac=fft.irfft(z*z.conj(),n=size,axis=-1)[:,:2*k[-1]+3]
                ac/=np.maximum(ac[:,:1],1e-12)
                a,b=ndimage.maximum_filter1d(ac[1:],size=5,axis=-1,mode='nearest')
                one=np.minimum(a[k],b[k]); two=np.minimum(a[2*k],b[2*k]);
                scores.append(float(np.max(.65*one+.35*two)))
            maxima.append(scores)
        if len(maxima)<len(matches) or len(maxima)!=len(samples):
            return {'status':'unavailable','reason':'Too few usable independent envelope sections.'}
        null=np.sort(np.asarray(maxima),axis=0)[-len(matches):].sum(axis=0)
        exceed=int(np.sum(null>=observed-0.0001*len(matches)))
        exceedances.append(exceed)
        # 97.5% one-sided binomial upper limit at each block size; use
        # the worse one, and correct for the chosen number of matched sections.
        upper=1. if exceed==trials else float(stats.beta.ppf(.975,exceed+1,trials-exceed))
        bounds.append(min(1.,max(upper,(exceed+1)/(trials+1))*max(1,len(samples)-1)))
    p=max(bounds)
    return {'status':'measured','model':'joint 0.5/1-second block-permutation null (exploratory)',
            'random_match_upper_percent':100*p,'measured_rpm':texture['measured_rpm'],
            'matched_sections':len(matches),'tested_sections':len(samples),'trials':trials,'exceedances':exceedances,
            'note':'Search-adjusted surrogate tail estimate; conservative maximum over tested lags and sections, conditional on exchangeable blocks at the tested scales; includes simulation uncertainty and section-count selection. Not a validated false-positive rate or physical RPM probability.'}

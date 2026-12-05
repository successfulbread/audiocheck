"""Shared exact signal primitives, keeping detector math unchanged."""
from bisect import bisect_left, insort
import numpy as np
from scipy import ndimage


def rolling_median_1d(x, size):
    """Exact odd-width rolling median with ndimage reflect boundaries."""
    x=np.asarray(x)
    if size%2!=1 or len(x)<size or not np.all(np.isfinite(x)):
        return ndimage.median_filter(x,size=size,mode='reflect')
    half=size//2
    padded=np.pad(x,(half,half),mode='symmetric').tolist()
    ordered=sorted(padded[:size]); out=np.empty_like(x);out[0]=ordered[half]
    for i in range(1,len(x)):
        old,new=padded[i-1],padded[i+size-1]
        if old!=new:
            ordered.pop(bisect_left(ordered,old));insort(ordered,new)
        out[i]=ordered[half]
    return out

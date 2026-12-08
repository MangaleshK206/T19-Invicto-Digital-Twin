"""Construct an illustrative profile matching Class 3b phase maxima and approximate distances.
This is explicitly NOT an official WLTC time-speed trace. Run offline if regenerating demo data.
"""
import numpy as np
import pandas as pd
from pathlib import Path

# Phase durations [s], approximate distances [km], phase maxima [km/h].
# Values from standard published cycle summaries (not a pointwise homologation trace).
phases = [(589,3.095,56.5),(433,4.756,76.6),(455,7.162,97.4),(323,8.254,131.3)]
rng=np.random.default_rng(36)
parts=[]
for j,(duration,distance,max_speed) in enumerate(phases):
    ti=np.arange(duration+1)
    x=ti/duration
    # Multiple stops in urban phases; fewer and shorter stops in high-speed phase.
    centers={0:[.12,.32,.53,.75,.90],1:[.15,.37,.59,.79],2:[.09,.36,.68,.9],3:[.08,.46,.77]}[j]
    widths={0:.09,1:.13,2:.19,3:.24}[j]
    ramps=np.zeros_like(x)
    for i,c in enumerate(centers):
        ramps=np.maximum(ramps,np.maximum(0,1-np.abs(x-c)/widths)*(0.8+.2*np.cos(i*5)))
    if j >= 2:
        ramps=np.maximum(ramps,(0.73 if j==2 else 0.90)*np.maximum(0,np.sin(np.pi*x))**0.42)
    ramps=np.maximum(0,ramps)*np.maximum(0,np.sin(np.pi*x))**0.10
    ramps=ramps/max(np.max(ramps),1e-8)
    # Calibrate using a nonlinear power transform; keep maximum at phase maximum.
    target_speed=distance*3600/duration
    def speed_at(alpha): return max_speed*ramps**alpha
    lo=.03;hi=8.
    for _ in range(70):
        md=(lo+hi)/2
        av=np.trapezoid(speed_at(md),ti)/duration
        if av>target_speed: lo=md
        else: hi=md
    speeds=speed_at((lo+hi)/2)
    # Correct peak point exactly. Phases share 0 endpoint.
    if j>0: speeds=speeds[1:]
    parts.extend(speeds)
arr=np.asarray(parts)
assert len(arr)==1801
out=pd.DataFrame({'time_s':np.arange(1801),'speed_kmh':np.round(arr,5)})
path=Path(__file__).resolve().parent/'WLTC_Class3b_RECONSTRUCTED.csv'
out.to_csv(path,index=False)
print('Reconstructed only:',len(out),'pts, distance km',np.trapezoid(out.speed_kmh,out.time_s)/3600,'vmax',out.speed_kmh.max())

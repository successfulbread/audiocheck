"""Conditional shifted-disc interpretation; never an independent speed reference."""
import math

def conditional_record(rotation, speed):
    r=rotation or {}; t=r.get('surface_rotation') or {}
    if r.get('rhythm_rejected_fits') or r.get('display_only_guess') or t.get('rhythm_like') or t.get('ambiguous') or t.get('event_first_conflict'):return {}
    rpm=t.get('measured_rpm')
    if not isinstance(rpm,(int,float)) or not math.isfinite(rpm) or rpm<=0:return {}
    nominal=min((100/3,45),key=lambda x:abs(rpm/x-1))
    ratio=rpm/nominal
    if not .035<=abs(ratio-1)<=.12:return {}
    n=t.get('tested_sections',0); m=t.get('matched_sections',0)
    if m<3 or m<.6*n:return {}
    good=[v for v in t.get('excerpts',[]) if v.get('correlation',0)>=.17 and v.get('second_turn_correlation',0)>=.10 and abs(v.get('music_correlation',1))<=.15 and not v.get('rhythm_like')]
    if len(good)<3:return {}
    if any(v.get('used') and v.get('basis')!='musical_pitch' for v in (speed or {}).get('speed_tests',[])):return {}
    p=next((v for v in (speed or {}).get('speed_tests',[]) if v.get('basis')=='musical_pitch' and not v.get('local_only') and v.get('pitch_cluster_percent',0)>=50 and v.get('pitch_votes',0)>=100),None)
    if not p:return {}
    cents=1200*math.log2(ratio); measured=p.get('pitch_offset_cents')
    if not isinstance(measured,(int,float)):return {}
    delta=abs((cents-measured+50)%100-50)
    if delta>8:return {}
    return dict(rpm=rpm,nominal=nominal,speed_error_percent=round((ratio-1)*100,3),correction_percent=round((1/ratio-1)*100,3),pitch_cents=round(cents,2),measured_cents=measured,pitch_difference_cents=round(delta,2),matched=m,tested=n)

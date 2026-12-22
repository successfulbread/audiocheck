"""Safe HTML for the measured-data areas of the existing Streamlit cards."""
import html
import math
import re
from origin_fusion import record_speed_nominal, cassette_noise_candidates, harmonic_rotation_preference
from periodic_clicks import blocks_physical_timing
from refinement345 import competing_burst_preference


def esc(value):
    return html.escape(str(value))


def f(value,digits=2):
    return f'{value:.{digits}f}' if isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) else 'Unavailable'


def timestamp(s):
    if not isinstance(s,(int,float)) or not math.isfinite(s):return 'Unavailable'
    # Integer millisecond formatting avoids rollover to 00:60.000.
    ms=max(0,round(s*1000)); return f'{ms//60000:02d}:{ms//1000%60:02d}.{ms%1000:03d}'


def table(head, rows):
    if not rows:return ''
    return ('<div class="ac-data-scroll"><table class="ac-data-table"><thead><tr>'+''.join('<th>'+esc(v)+'</th>' for v in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+esc(v)+'</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table></div>')


def heading(title,body,contents=''):
    return '<div class="ac-data-section"><div class="ac-measure-head">'+esc(title)+'</div>'+contents+('<p>'+esc(concise_text(body,2,330))+'</p>' if body else '')+'</div>'


def score_table(contributions,only=None):
    rows=[]
    for source, entries in contributions.items():
        if only and source not in only:continue
        for e in entries:
            rows.append((source, f(e.get('points'),2), e.get('reason','')))
    if not rows:return ''
    return heading('Evidence used in the source ranking','Positive and negative points are heuristic weights, not probabilities. Each line is a clue or an explicit conflict adjustment.',table(('Source','Points','Reason'),rows))


def click_alignment_html(fit, *, noise=False, inner=False, label=None):
    """Show a representative run of actual clicks against evenly spaced turns.

    Anchor the expected timing to the first displayed click; a blank turn is
    not a detected click. Each column spans one fitted revolution.
    """
    period=fit['period_s']
    groups=fit.get('phase_groups') or [{'click_times_s':fit.get('click_times_s',[])}]
    runs=[]
    for group in groups:
        ts=group.get('click_times_s') or []
        if len(ts)<2:continue
        revs=group.get('revolutions') or []
        if len(revs)!=len(ts):revs=[round((t-ts[0])/period) for t in ts]
        points=sorted(zip(revs,ts))
        if fit.get('full_file_fit') and points[-1][0]-points[0][0]<=31:
            runs.append((len(points),-(points[-1][0]-points[0][0]),points));continue
        # Choose the densest run of up to eight revolutions, within a single
        # phase group; never combine clicks from different groove positions.
        for i,(r,t) in enumerate(points):
            run=[]
            for j in range(i,len(points)):
                rv,tm=points[j]
                if rv>r+7:break
                run.append((rv,tm))
            if len(run)>=2:
                runs.append((len(run),-(run[-1][0]-r),run))
    if not runs:return ''
    _,_,run=max(runs,key=lambda v:v[:2]); start,anchor=run[0]; end=run[-1][0]
    found={r:t for r,t in run}; cells=[]
    for r in range(start,end+1):
        expected=anchor+(r-start)*period; observed=found.get(r)
        delta=None if observed is None else observed-expected
        # A true time-scale position within one period-wide cell. Out-of-cell
        # offsets are clipped for display only, and retain their numeric value.
        pos=max(2,min(98,50+100*delta/period)) if delta is not None else 50
        dot=('<span class="'+('ac-rpm-noise-dot' if noise else 'ac-rpm-dot')+'" style="left:'+f'{pos:.3f}'+'%"></span>' if observed is not None else '')
        measured=timestamp(observed) if observed is not None else ('No noise match' if noise else 'No click')
        offset=f'{delta*1000:+.1f} ms' if delta is not None else 'Missed turn'
        cells.append('<div class="ac-rpm-turn"><div class="ac-rpm-turn-label">Turn '+str(r-start+1)+'</div>'
            '<div class="ac-rpm-track"><span class="ac-rpm-tick"></span>'+dot+'</div>'
            '<div class="ac-rpm-found">'+esc(measured)+'</div><div class="ac-rpm-expected">'+esc(timestamp(expected))+'</div>'
            '<div class="ac-rpm-offset">'+esc(offset)+'</div></div>')
    gaps=[]
    for (r0,t0),(r1,t1) in zip(run,run[1:]):
        turns=r1-r0
        gaps.append(f'{t1-t0:.4f} s observed vs {turns*period:.4f} s expected'+(f' ({turns} turns)' if turns>1 else ''))
    title=label or ('Matched noise bursts' if noise else 'Matched click locations — clearest sequence')
    body=('<div class="ac-rpm-run"><div class="ac-rpm-title">'+esc(title)+'</div>'
        '<div class="ac-rpm-description">'+str(len(run))+' of '+str(end-start+1)+' turns have a matched '+('noise burst' if noise else 'click')+' · '+f'{period:.4f} s/turn · {60/period:.2f} RPM'+'</div>'
        '<div class="ac-rpm-scroll"><div class="ac-rpm-sequence">'+''.join(cells)+'</div></div>'
        '<div class="ac-rpm-gaps">'+(('<strong>Observed vs expected gaps:</strong> '+esc('; '.join(gaps[:2]))+'; see timing differences above for remaining turns.') if len(gaps)>3 else '<strong>Observed vs expected gaps:</strong> '+esc('; '.join(gaps)))+'</div></div>')
    if inner:return body
    return '<div class="ac-rpm-plot">'+_rotation_legend()+body+'</div>'


def _rotation_legend():
    return ('<div class="ac-rpm-description">Each column is one predicted turn, anchored to the first observed event in that sequence. '
            'Each marker shows a measured time, not an invented event. Blank turns have no matching event. '
            'Below each marker: actual time, expected time and difference. Scroll sideways if needed.</div>'
            '<div class="ac-rpm-legend"><span><i class="ac-rpm-key-dot"></i> Actual click</span>'
            '<span><i class="ac-rpm-key-noise"></i> Similar noise burst</span>'
            '<span><i class="ac-rpm-key-tick"></i> Expected turn</span><span><i class="ac-rpm-key-texture" style="display:inline-block;width:18px;border-bottom:3px solid #187554"></i> Repeating noise interval (not an event)</span></div>')


def preferred_harmonic(item):
    mech=item.get('mechanical_interpretation') or {}
    if mech.get('harmonic_evaluated'):return mech.get('harmonic_preference')
    return harmonic_rotation_preference(item,mech.get('cassette_visual_candidates') or None,
                                        disc_supported=any(mech.get(k) for k in ('click_record','event_record','texture_record')))


def rotation_assessment(item):
    q=item.get('low_rotation') or {}
    if q.get('selected'):return q['view']
    view=legacy_assessment(item)
    validation=item.get("rotation_validation") or {}
    chance=item.get("click_chance") or {}
    if (view.get("certainty")=="Tentative" and view.get("click_rpm") and view.get("rpm")
        and abs(view["rpm"]/view["click_rpm"]-1)<.01 and chance.get("tempo_related")
        and validation.get("independent_excerpts")==0 and not validation.get("strong_single_fit")
        and not view.get("clock_like")):
        view.update(headline=f"Tentative repetition at {view['rpm']:.2f} RPM equivalent · possible musical rhythm",
                    choice="Other RPM",nominal=None,difference=None,clock_like=True)
    return view

def legacy_assessment(item):
    """Presentation-only synthesis; never modify the underlying engine evidence."""
    family=item.get("periodic_click_family") or {}
    if blocks_physical_timing(item):
        return {"rpm":family["measured_rpm"],"nominal":None,"choice":"Other RPM","certainty":"Tentative","headline":f"Clock-like click pattern at {family['measured_rpm']:.2f} RPM equivalent — source unconfirmed","method":"Observed periodic clicks","conflict":False,"clock_like":True,"click_rpm":family["measured_rpm"],"noise_rpm":None,"event_rpm":None,"difference":None}
    if item.get('local_rotation_selected'):
        m=item.get('metrics') or {}; rpm=m.get('measured_rpm'); nominal=item.get('nominal_rpm')
        if rpm and nominal:
            label='33⅓' if abs(nominal-100/3)<.2 else f'{nominal:g}'
            grade=item.get('local_rotation_grade','Tentative'); conflict=grade=='Tentative'
            return {'rpm':rpm,'nominal':nominal,'choice':label+' RPM','certainty':'High' if grade=='Clear' else 'Possible' if grade=='Likely' else 'Tentative','headline':f'{grade} {label} RPM','method':'Localized waveform-screened clicks','conflict':conflict,'click_rpm':rpm,'noise_rpm':(item.get('surface_rotation') or {}).get('measured_rpm'),'event_rpm':(item.get('event_rotation') or {}).get('measured_rpm'),'difference':(rpm/nominal-1)*100}
    texture=item.get('surface_rotation') or {}
    nominal,fits=_selected_rotation_fits(item)
    clean=[v for v in fits if not v.get('rhythm_like')]
    best=max(clean or fits,key=lambda v:v.get('rank_score',v.get('score',len(v.get('click_times_s',[])))),default=None)
    click_rpm=(best.get('measured_rpm') or 60/best['period_s']) if best else None
    noise_rpm=texture.get('measured_rpm')
    if not isinstance(noise_rpm,(int,float)) or not math.isfinite(noise_rpm) or noise_rpm<=0:noise_rpm=None
    event=item.get('event_rotation') or {}
    event_rpm=event.get('measured_rpm')
    conflict=bool(click_rpm and noise_rpm and abs(click_rpm/noise_rpm-1)>.02) or bool(event_rpm and ((noise_rpm and abs(event_rpm/noise_rpm-1)>.02) or (click_rpm and abs(event_rpm/click_rpm-1)>.02))) or bool(event.get('ambiguous')) or bool(texture.get('ambiguous'))
    competing=any(v.get('rpm')!=nominal and v.get('period_s',0)>0 for v in item.get('click_matches',[]) if nominal is not None) or bool(click_rpm and any(abs((v.get('measured_rpm') or 60/v['period_s'])/click_rpm-1)>.02 for v in fits))
    # Weak or ambiguous fits cannot become a strong finding merely by rounding.
    weak_click=bool(best and (item.get('display_only_guess') or item.get('certainty')=='Tentative' or best.get('rhythm_like') or best.get('tentative_fit')))
    if best and (not weak_click or any('clicks' in pair for pair in item.get('rotation_agreement',{}).get('agreeing_pairs',[]))):
        rpm=click_rpm; method='Matched clicks'; strong=item.get('certainty') in ('High','Strong')
    elif event_rpm and (not noise_rpm or texture.get('event_first_agreement')):
        rpm=event_rpm; method='Matched noise bursts'; strong=False
    elif noise_rpm:
        rpm=noise_rpm; method='Repeating surface noise'; strong=False
    elif best:
        rpm=click_rpm; method='Matched clicks'; strong=False
    else:
        return {'rpm':None,'nominal':None,'choice':None,'certainty':'Tentative' if item.get('certainty')=='Tentative' else 'Not detected','headline':item.get('result') or 'No reliable RPM pattern','method':None,'conflict':False}
    harmonic=preferred_harmonic(item)
    burst=competing_burst_preference(item)
    if harmonic:
        rpm=harmonic['rpm']; method='Matching noise burst and texture rates'; strong=False
    elif burst:
        rpm=burst['rpm']; method='Localized noise bursts'; strong=False
    ref,label=min(((100/3,'33⅓'),(45,'45'),(78,'78'),(80,'80')),key=lambda x:abs(rpm/x[0]-1))
    if record_speed_nominal(rpm) in (78.,80.):ref=record_speed_nominal(rpm);label=f'{ref:g}'
    # A click fit was explicitly tested against its nominal speed (up to 12%).
    if method=='Matched clicks' and nominal and abs(rpm/nominal-1)<=.12:
        ref,label=nominal,('33⅓' if abs(nominal-100/3)<.2 else f'{nominal:g}')
    near=record_speed_nominal(rpm) is not None and (abs(rpm/ref-1)<=.03+1e-9 or (ref==80 and 76<=rpm<=84))
    if item.get('adaptive_noise_record_support') is False and method in ('Repeating surface noise','Matched noise bursts'):
        near=False
    far_from_standard=not near
    uncertain=conflict or competing or weak_click or not strong or far_from_standard
    certainty='Tentative' if uncertain else 'High'
    prefix='Possible' if uncertain else 'Likely'
    headline=f'{prefix} {label} RPM' if near else f'Possible mechanical repetition at {rpm:.1f} RPM'
    mech=item.get('mechanical_interpretation') or {}
    if not near and not conflict and not competing and mech.get('roller_candidate') and abs(rpm/mech['measured_rpm']-1)<=.02:
        headline=f'Possible cassette roller mechanism ({rpm:.1f} RPM)'
    if (item.get('rotation_validation') or {}).get('status')=='tentative' and method=='Matched clicks':
        headline=f'Tentative {label} RPM ({rpm:.1f} measured)' if near else f'Tentative timing candidate: {rpm:.1f} RPM';certainty='Tentative'
    if best and not clean and method=='Matched clicks':
        headline=f'Musical rhythm suspected ({rpm:.1f} RPM timing match)';certainty='Tentative';near=False
    if item.get('adaptive_noise_record_support') is False and method in ('Repeating surface noise','Matched noise bursts'):
        headline=f'Tentative noise repetition at {rpm:.2f} RPM equivalent — mechanism unconfirmed'
    if harmonic:
        headline=f'Tentative mechanical repetition: {rpm:.2f} RPM'
    elif burst:
        headline=f'Tentative localized noise repetition: {rpm:.2f} RPM equivalent; mechanism unconfirmed';near=False
    return {'harmonic_preference':harmonic,'rpm':rpm,'nominal':ref if near else None,'choice':label+' RPM' if near else 'Other RPM','certainty':certainty,'headline':headline,'method':method,'conflict':conflict or competing,'click_rpm':click_rpm,'noise_rpm':noise_rpm,'event_rpm':event_rpm,'difference':(rpm/ref-1)*100 if near else None}


def rotation_display(item):
    result=rotation_assessment(item)
    return result['headline'],result['choice']


def prefer_record_diagram(item):
    """Do not illustrate cassette hardware for a preferred standard disc rate."""
    view=rotation_assessment(item)
    if item.get('local_rotation_selected') and view.get('nominal') is not None:return True
    if view.get('nominal') in (78.,80.):return True
    standard=view.get('nominal')
    if standard is None:return False
    click=view.get('click_rpm'); noise=view.get('noise_rpm'); event=view.get('event_rpm')
    return bool(click and any(r and record_speed_nominal(r)==standard and abs(r/click-1)<=.02 for r in (noise,event)))


def displayed_cassette_candidate(item):
    """Single source for the diagram and its prominently displayed measured rate."""
    if blocks_physical_timing(item) or prefer_record_diagram(item):return None
    # Do not illustrate a mechanism when unresolved timing alternatives compete.
    if not preferred_harmonic(item) and rotation_assessment(item).get('conflict'):return None
    mech=item.get('mechanical_interpretation') or {}
    candidates=mech.get('cassette_visual_candidates') or cassette_noise_candidates(item)
    harmonic=preferred_harmonic(item)
    candidate=harmonic['candidate'] if harmonic else candidates[0] if candidates else {'rpm':mech.get('measured_rpm')}
    rpm=candidate.get('rpm')
    if not (candidates or mech.get('cassette_candidate')) or not isinstance(rpm,(int,float)) or not math.isfinite(rpm) or rpm<=0:
        return None
    if record_speed_nominal(rpm) is not None:return None
    return candidate


def cassette_alternatives_html(item):
    """Show every measured candidate used for cassette interpretation, not inferred multiples."""
    chosen=displayed_cassette_candidate(item)
    if not chosen and (blocks_physical_timing(item) or not rotation_assessment(item).get('conflict')):return ''
    mech=item.get('mechanical_interpretation') or {}
    candidates=mech.get('cassette_visual_candidates') or cassette_noise_candidates(item) or ([chosen] if chosen else [])
    if not candidates:return ''
    rows=[]
    harmonic=preferred_harmonic(item)
    if harmonic:
        a=harmonic['anchor']
        rows.append((f"{a['rpm']:.2f} RPM",'Noise texture' if a['kind']=='texture' else 'Noise bursts',f"{int(a['matched'])}/{int(a['tested'])} excerpts",f"Related rate (ratio {harmonic['ratio']:g}:1)",'Alternative'))
    for c in candidates:
        rpm=c.get('rpm')
        if not isinstance(rpm,(int,float)) or not math.isfinite(rpm) or rpm<=0 or record_speed_nominal(rpm) is not None:continue
        support=f"{c['matched']}/{c['tested']} excerpts" if c.get('tested') else 'Not separately counted'
        relation=f"Harmonic of {c['related_to_rpm']:.2f} RPM" if c.get('harmonic_alternative') and c.get('related_to_rpm') else 'Nonstandard timing candidate'
        rows.append((f'{rpm:.2f} RPM', 'Noise bursts' if c.get('kind')=='bursts' else 'Noise texture' if c.get('kind')=='texture' else 'Measured repetition',support,relation,'Preferred / Illustrated' if harmonic and c==chosen else 'Illustrated' if c==chosen else 'Corroborating rate' if harmonic and abs(rpm/harmonic['rpm']-1)<=.02 else 'Alternative'))
    return heading('Harmonic timing candidates' if harmonic else 'Tentative timing candidates',('Burst and texture fits favour the preferred rate, but are from the same recording. ' if harmonic else '')+'Related rates may describe the same repeating disturbance; they do not establish separate recording stages or a record speed.',table(['Measured rate','Method','Support','Relationship','Use'],rows))


def cassette_mechanism_html(item):
    """Illustrate a possible component, never an identification or extra score."""
    candidate=displayed_cassette_candidate(item)
    if not candidate:return ''
    mech=item.get('mechanical_interpretation') or {}
    rpm=candidate['rpm']
    dia=60*47.625/(math.pi*rpm)
    same_rate=bool(mech.get('measured_rpm') and abs(rpm/mech['measured_rpm']-1)<=.02)
    drift=(mech.get('drift') or {}) if same_rate else {}
    notes=['This illustration assumes a standard compact cassette. Microcassette, 8-track and reel-to-reel speeds and component dimensions differ; the physical format and component are not established.']
    if candidate.get('harmonic_alternative'):notes.append(f"Measured alternative is harmonically related to {candidate['related_to_rpm']:.2f} RPM; not independent proof.")
    if (item.get('rotation_agreement') or {}).get('conflicting_pairs') or mech.get('tape_noise_conflict'):notes.append('Competing RPM fits; component is illustrative only.')
    kind='generic'; title='Possible cassette mechanism'
    if 18<=rpm<=45:
        kind='spool'; title='Possible cassette spool noise'
        notes.append('Either reel may be responsible; tape position is unknown.')
    elif 60<=rpm<=110 and not drift:
        kind='roller'; title='Possible cassette roller mechanism'
        
    elif 300<=rpm<=450 and not drift:
        kind='capstan'; title='Possible cassette capstan mechanism'
        
    else:
        notes.append('No particular cassette component can be inferred from this rate.')
    if kind!='generic':
        notes.insert(0,f'At 47.625 mm/s (normal cassette speed), {rpm:.2f} RPM gives {60/rpm:.4f} s per turn and {47.625*60/rpm:.1f} mm per turn; dividing by π gives an estimated {dia:.1f} mm diameter (one noise cycle per turn).')
    if drift:
        change=drift.get('change_percent',0)
        notes.append(f'RPM trend: {change:+.2f}% across excerpts. '+('Increasing RPM could indicate an emptying supply reel.' if change>0 else 'Decreasing RPM could indicate a filling take-up reel.' if change<0 else 'No directional change established.'))
    if same_rate and mech.get('pitch_match'):notes.append('Corroboration: measured pitch modulation matches the repetition rate.')
    if same_rate and mech.get('periodic_treble_losses'):notes.append(f"Corroboration: {mech['periodic_treble_losses']} periodic treble-loss events match the interval; variable tape-to-head contact is possible.")
    # Embed a self-contained PNG, like the other saved report graphs. SVG
    # elements can be stripped by the shared-page HTML sanitizer.
    from PIL import Image, ImageDraw, ImageFont
    from io import BytesIO
    import base64
    scale=3
    im=Image.new('RGB',(340*scale,260*scale),'#ffffff')
    draw=ImageDraw.Draw(im)
    def box(coords):return tuple(round(v*scale) for v in coords)
    def rect(coords,fill,outline='#64748b',radius=0):
        draw.rounded_rectangle(box(coords),radius=round(radius*scale),fill=fill,outline=outline,width=2*scale)
    def line(coords,fill,width=2):draw.line(box(coords),fill=fill,width=width*scale)
    def circle(x,y,r,fill,outline='#64748b',width=1):
        draw.ellipse(box((x-r,y-r,x+r,y+r)),fill=fill,outline=outline,width=width*scale)
    def text(x,y,label,size=11):
        try:font=ImageFont.load_default(size=size*scale)
        except TypeError:font=ImageFont.load_default()
        draw.text((x*scale,y*scale),label,fill='#25364a',font=font,anchor='mm')
    rect((20,20,320,209),'#e4eaf0',radius=10)
    rect((52,35,288,145),'#b8c5d1',radius=5)
    draw.polygon([ (round(x*scale),round(y*scale)) for x,y in [(68,208),(85,150),(255,150),(272,208)]],fill='#cbd5df',outline='#64748b')
    for x in (96,244):
        if kind=='spool':circle(x,91,dia*1.5,None,'#c17a17',2)
        else:circle(x,91,42,'#8393a4')
        circle(x,91,16.5,'#edf2f7','#64748b',2)
        circle(x,91,8,'#64748b')
    if kind=='spool':
        line((96-dia*1.5,91,96+dia*1.5,91),'#a8610c')
        text(170,133,f'{dia:.1f} mm candidate pack')
    line((47,172,293,172),'#604c3d',3)
    rect((151,173,189,196),'#64748b')
    circle(238,177,dia*1.5 if kind=='capstan' else 4.5,'#f6d18b' if kind=='capstan' else '#64748b','#a8610c' if kind=='capstan' else '#64748b',2)
    circle(238,198,dia*1.5 if kind=='roller' else 15,'#f6d18b' if kind=='roller' else '#64748b','#a8610c' if kind=='roller' else '#64748b',2)
    label={'roller':'Pinch roller (deck)','capstan':'Capstan (deck)','spool':'Two alternative reel locations','generic':'Component unknown'}[kind]
    if kind=='roller':line((250,202,282,225),'#a8610c')
    elif kind=='capstan':line((241,179,283,225),'#a8610c')
    text(170 if kind in ('spool','generic') else 242,239,label)
    buf=BytesIO();im.save(buf,format='PNG',optimize=True)
    png=base64.b64encode(buf.getvalue()).decode('ascii')
    svg='<img width="100%" alt="'+esc(label)+' — tentative cassette diagram" src="data:image/png;base64,'+png+'" />'

    return '<div class="ac-cassette-card"><div class="ac-cassette-card-title">'+esc(f'{title} — {rpm:.2f} RPM')+'<span class="ac-cassette-badge">Tentative</span></div><div class="ac-cassette-diagram">'+svg+'</div><div class="ac-cassette-notes">'+''.join('<div class="ac-cassette-note">'+esc(n)+'</div>' for n in notes)+'</div></div>'


def _selected_rotation_fits(item):
    matches=item.get('click_matches') or []
    nominal=item.get('nominal_rpm')
    if nominal is None and 'nominal_rpm' not in item:
        speeds={v.get('rpm') for v in matches if v.get('rpm') is not None}
        if len(speeds)==1:nominal=next(iter(speeds))
    return nominal,[v for v in matches if nominal is not None and v.get('rpm')==nominal and v.get('period_s',0)>0]


def surface_rotation_html(texture, *, event_only=False):
    """Measured noise bursts displayed with the same turn grid as clicks."""
    rpm=texture.get('measured_rpm')
    if not isinstance(rpm,(int,float)) or not math.isfinite(rpm) or rpm<=0:return ''
    readings={v.get('excerpt'):v for v in texture.get('excerpts',[]) if isinstance(v.get('rpm'),(int,float)) and v['rpm']>0}
    total=texture.get('tested_sections') or len(readings)
    rows=[]
    for i in range(1,total+1):
        v=readings.get(i)
        if not v:
            rows.append('<p>Excerpt '+str(i)+': No matching repetition at this speed.</p>');continue
        period=v.get('event_alignment_period_s') or v.get('period_s') or 60/v['rpm']
        loc=v.get('noise_alignment') or {}; start=v.get('start_seconds')
        times=[t+(start or 0) for t in loc.get('event_times_s',[])]
        title=f'Excerpt {i} · {v["rpm"]:.2f} RPM'
        if start is not None:title+=' · starts at '+timestamp(start)
        graph=click_alignment_html({'period_s':period,'click_times_s':times,'phase_groups':[{'click_times_s':times,'revolutions':loc.get('revolutions',[])}]},noise=True,inner=True,label=title) if times and start is not None else ''
        note=''
        if not graph:note='<p>No distinct matching bursts could be localized. The estimate is based on similarity of the whole noise texture, not individual clicks or timed bursts.</p>'
        if v.get('alignment_method')=='stereo_difference':
            note+='<p>Stereo-difference noise: two separate frequency bands repeat; correlations '+esc(', '.join(f'{z:.3f}' for z in v.get('band_correlations',[])))+'.</p>'
        if not event_only:
            # ACF provides a lag, not phase or absolute event positions. Draw
            # an interval ruler with a green bracket, never invented markers.
            lag=v.get('period_s') or 60/v['rpm']
            ruler='<div style="max-width:550px;margin:8px 0 12px"><svg viewBox="0 0 320 54" width="100%" role="img" aria-label="Measured repeating interval; no localized events"><path d="M22 10 V25 H298 V10" fill="none" stroke="#187554" stroke-width="3"/><text x="160" y="43" text-anchor="middle" font-size="12" fill="#18263A">'+esc(f'{lag:.4f} s repeating interval · {v["rpm"]:.2f} RPM')+'</text></svg></div>'
            note+=ruler
        # The original autocorrelation metrics are kept in the expandable evidence table.
        rows.append('<div class="ac-rotation-reading">'+(graph or '<strong>'+esc(title)+'</strong>')+note+'</div>')
    event_first=event_only or 'event_first_agreement' in texture
    title='Event-first noise burst pattern' if event_only else 'Repeating surface noise'
    if event_first:
        summary=('Bursts were detected and compared before any RPM was proposed. ' if event_only else 'Continuous-noise autocorrelation measures repetition across the whole excerpt. Diamonds, when present, come from a separately fitted event-first pattern. ')
        if not event_only:summary+=('The methods agree. ' if texture.get('event_first_agreement') else 'No clear agreement with an event-first pattern. ')
        summary+='Both use the same recording, not independent sources.'
    else:summary='Orange diamonds mark similar measured bursts where identifiable. Noise bursts are not confirmed clicks; their alignment illustrates the same noise measurement, not independent corroboration.'
    if texture.get('method')=='stereo_difference':summary='Repeating high-frequency noise is clearer in the difference between stereo channels. The interval was found in two separate bands; it is not a localized click. '+summary
    return ('<div class="ac-texture-plot"><div class="ac-rpm-title">'+title+'</div><p>'+f'{texture.get("matched_sections",len(readings))} of {total} excerpts match at about {rpm:.2f} RPM. '+summary+'</p>'+''.join(rows)+'</div>')


def rotation_graph_html(item):
    _,selected=_selected_rotation_fits(item)
    graph=''
    family=item.get('periodic_click_family') or {}
    if blocks_physical_timing(item):
        for i,r in enumerate(family.get('runs',[]),1):
            graph+=click_alignment_html({'period_s':r['period_s'],'click_times_s':r['click_times_s'],'phase_groups':[{'click_times_s':r['click_times_s'],'revolutions':r['cycles']}]},inner=True,label=f'Observed periodic clicks — run {i}')
    # Display one clear run per selected excerpt/fit using the shared layout.
    for fit in sorted(selected,key=lambda v:v.get('start_seconds') or 0):
        title='Matched click locations — musical rhythm suspected' if fit.get('rhythm_like') else 'Matched click locations'
        if len(selected)>1:title+=' · '+timestamp(fit.get('start_seconds'))
        groups=fit.get('phase_groups') or []
        if len(groups)>1:
            for i,group in enumerate(groups,1):
                graph+=click_alignment_html({**fit,'phase_groups':[group]},inner=True,label=title+f' · group {i}')
        else:graph+=click_alignment_html(fit,inner=True,label=title)
    noise=item.get('surface_rotation') or {}; event=item.get('event_rotation') or {}
    if event and noise.get('event_first_agreement'):
        texture=surface_rotation_html(event,event_only=True)
        texture+=heading('Continuous-noise cross-check',f"Autocorrelation also indicates {noise['measured_rpm']:.2f} RPM in {noise['matched_sections']} of {noise['tested_sections']} excerpts. The two methods agree.")+surface_rotation_html({**noise,'excerpts':[{**v,'noise_alignment':{}} for v in noise.get('excerpts',[])]})
    else:
        texture=surface_rotation_html(noise)
        if event:texture+=surface_rotation_html(event,event_only=True)
    if not graph and not texture:return ''
    return '<div class="ac-rpm-plot"><div class="ac-rpm-title">Rotation pattern — clicks and noise</div>'+_rotation_legend()+graph+texture+'</div>'


def rotation_evidence_details(item):
    """Verbose diagnostic tables are intentionally omitted from the user report."""
    return ''


def click_timing_gauge(item, view=None):
    if (item.get('low_rotation') or {}).get('selected'):return ''
    """One timing evidence percentage for the tested click or surface-texture fit."""
    chance=item.get('click_chance') or {}
    view=view if view is not None else rotation_assessment(item)
    # Use the separate texture model only for the displayed texture rate.
    texture=item.get('texture_chance') or {}
    noise_model=(view.get('method')=='Repeating surface noise' and texture.get('status')=='measured' and isinstance(view.get('rpm'),(int,float)) and isinstance(texture.get('measured_rpm'),(int,float)) and abs(view['rpm']-texture['measured_rpm'])<.005)
    if noise_model:chance=texture
    bound=chance.get('random_match_upper_percent')
    rate=chance.get('measured_rpm')
    valid=lambda n: isinstance(n,(int,float)) and not isinstance(n,bool) and math.isfinite(n)
    measured=(chance.get('status')=='measured' and valid(bound) and 0<=bound<=100
              and valid(rate) and rate>0)
    informative=measured and bound<100
    strength=max(0.,100-bound) if informative else 0.
    # Do not round a finite statistical bound into a claim of absolute certainty.
    shown='>99.99%' if strength>99.99 else '<0.01%' if 0<strength<.01 else f'{math.floor(strength*100+1e-9)/100:.2f}%' if informative else '—'
    # SVG paths use only the existing public-report allowlist. No CSS injection,
    # javascript, custom SVG attributes or additional image dependencies.
    track='M60 9 A51 51 0 1 1 60 111 A51 51 0 1 1 60 9'
    progress=''
    if informative:
        theta=2*math.pi*min(strength,99.9999)/100
        x=60+51*math.sin(theta); y=60-51*math.cos(theta)
        color='#45D3A0' if strength>=95 else '#79B9F5'
        progress=f'<path d="M60 9 A51 51 0 {int(theta>math.pi)} 1 {x:.5f} {y:.5f}" fill="none" stroke="{color}" stroke-width="9"/>'
    status=shown if informative else 'Inconclusive' if measured else 'Not measurable'
    svg=('<svg viewBox="0 0 120 120" width="100%" role="img" aria-label="'+esc('Evidence against random timing: '+status)+'">'
         +f'<path d="{track}" fill="none" stroke="#66758A" stroke-width="9"/>'+progress
         +'<text x="60" y="64" text-anchor="middle" font-size="20" fill="currentColor">'+esc(shown)+'</text>'
         +'<text x="60" y="79" text-anchor="middle" font-size="9" fill="currentColor">'+('Timing evidence' if informative else 'No estimate')+'</text></svg>')
    heading_text=('Surface-noise timing evidence (experimental)' if noise_model else 'Evidence against random timing') if informative else 'Random timing test: '+status
    if measured and noise_model:
        context=f"Surface texture: {rate:.2f} RPM in {chance.get('matched_sections')} of {chance.get('tested_sections')} independent sections."
    elif measured:
        context=f"Click fit: {rate:.3f} RPM. {chance.get('matched_clicks','—')} of {chance.get('candidate_clicks','—')} candidate clicks; RMS timing error {f(chance.get('rms_ms'),2)} ms."
        primary=view.get('rpm')
        if valid(primary) and abs(primary-rate)>.005:
            context+=' This score applies to the click fit, not the separately displayed RPM estimate.'
    else:
        context='No reliable percentage can be calculated from the available click evidence.'
    explanation=('Higher values mean a random click alignment of this strength is less plausible under the statistical model. '
                 'Not the probability that the RPM is physically correct.') if informative else ('The chance test could not rule out a random alignment.' if measured else 'Noise-only RPM estimates do not have click-based timing statistics.')
    if noise_model:
        explanation=('Experimental block-permutation test of repeated surface texture, including the range of lags and sections searched. Musical structure can violate this model. Not the probability that the RPM is physically correct.')
    rhythm=chance.get('music_onset_fraction')
    warning=''
    if chance.get('tempo_related') or (valid(rhythm) and rhythm>=.5):
        warning='<p class="ac-timing-warning">Musical rhythm may account for the periodic clicks; physical rotation remains unconfirmed.</p>'
    return ('<div class="ac-timing-gauge"><div class="ac-timing-ring">'+svg+'</div><div class="ac-timing-copy">'
            +'<strong>'+esc(heading_text)+'</strong><p>'+esc(context)+'</p><p>'+esc(explanation)+'</p>'+warning+'</div></div>')


def rumble_summary(item):
    q=item.get('low_rotation')
    if not q:return ''
    from low_rotation import explain
    return '<div class="ac-rpm-plot"><strong>'+('Stereo rumble' if q.get('selected') else 'Additional stereo rumble clue')+'</strong><p>'+explain(q)+'</p>'+table(('Waveform correlation','First half','Second half'),[('5–18 Hz',f(q['wave_first'],3),f(q['wave_last'],3))])+'<p>Correlations measure repetition. They do not give the probability of vinyl or establish a speed correction.</p></div>'

def groove_headline(item):
    data=item.get('groove_diagnostics') or {}
    notes=[]
    for key,label in [('pre_echo','Pre-echo'),('swish','Rotational noise')]:
        q=data.get(key) or {}
        if q.get('status')!='tentative':continue
        text=f"{label}: tentative {q['period_s']:.4f} s repeat ({q['rpm']:.2f} RPM equivalent)"
        primary=rotation_assessment(item).get('rpm')
        if primary:
            text+=' — agrees with shown timing' if abs(q['rpm']/primary-1)<=.02 else ' — differs from shown timing'
        if q.get('processing_warning'):text+=' — fixed-delay processing possible'
        notes.append('<p>'+esc(text)+'</p>')
    return ''.join(notes)


def groove_html(item):
    data=item.get('groove_diagnostics') or {}
    if not data:return ''
    if data.get('status')=='unavailable':
        return heading('Groove echo and rotational noise',data.get('reason','Optional test unavailable.'))
    out=''
    q=data.get('pre_echo') or {}
    if q.get('status') in ('tentative','ambiguous'):
        status='Tentative earlier waveform copy' if q['status']=='tentative' else 'Competing earlier-copy delays'
        rows=[('Delay',f(q.get('period_s'),5)+' s'),('Equivalent rotation',f(q.get('rpm'),3)+' RPM'),
              ('Separated matches',q.get('independent_matches')),('Median waveform correlation',f(q.get('median_correlation'),3)),
              ('Estimated copy level',f(q.get('echo_level_db'),1)+' dB relative to later sound'),
              ('Polarity agreement',f(100*q.get('polarity_agreement',0),0)+'%'),
              ('Identical sample-delay matches',f(100*q.get('exact_sample_fraction',0),0)+'%')]
        reason='A quieter copy preceding the louder sound can be consistent with adjacent-groove echo. Tape print-through, editing or processing can also cause copies.'
        if q.get('processing_warning'):reason='Warning: unusually exact delay across separated passages; digital processing could explain this. '+reason
        out+=heading('Groove pre-echo — '+status,'',table(('Measurement','Value'),rows))+'<p>'+esc(reason)+'</p>'
        out+='<details><summary>Matched waveform locations</summary>'+table(('Later sound','Earlier copy','Delay (s)','Correlation','Relative copy (dB)'),[(timestamp(r['main_time_s']),timestamp(r['main_time_s']-r['delay_s']),f(r['delay_s'],5),f(r['correlation'],3),f(r['copy_db'],1)) for r in q.get('matches',[])])+'</details>'
    else:
        out+=heading('Groove pre-echo',q.get('reason','No qualifying earlier waveform copies.'),table(('Broadband windows screened','Individual weak-copy matches'),[(q.get('tested_windows',0),q.get('screened_matches',0))]) if 'tested_windows' in q else '')
    q=data.get('swish') or {}
    if q.get('status')=='tentative':
        out+=heading('Rotational noise / swish — tentative','',table(('Measurement','Value'),[
            ('Period',f(q.get('period_s'),5)+' s'),('Equivalent rotation',f(q.get('rpm'),3)+' RPM'),
            ('Phase agreement (0–1)',f(q.get('phase_agreement'),3)),
            ('Noise bands','3.9–5.2 and 5.6–7.1 kHz'),('Peak-to-peak depth (first half)',', '.join(f(v,2) for v in q['modulation_db'][:2])+' dB'),
            ('Peak-to-peak depth (second half)',', '.join(f(v,2) for v in q['modulation_db'][2:])+' dB')]))+'<p>Both noise bands repeat at the same phase in the later half. Music, periodic gain processing or other machinery may still imitate this effect.</p>'
    else:
        out+=heading('Rotational noise / swish',q.get('reason','No reproducible noise-floor modulation at a standard-disc-like rate.'))
    profile=data.get('surface_profile') or {}
    if profile:
        out+=heading('Surface noise distribution','',table(('Measurement','Value'),[
            ('Scope',profile.get('scope')),('Short impulses per second',f(profile.get('events_per_second'))),
            ('Quiet-passage impulses per second',f(profile.get('quiet_events_per_second'))),
            ('Granular half-second frames',profile.get('granular_frames')),
            ('Quiet passage coverage (s)',f(profile.get('quiet_seconds')))]))
        out+='<details><summary>Impulse distribution by section</summary>'+table(('Start','Seconds','Impulses','Granular frames','Quiet impulses'),[(timestamp(r['start_s']),f(r['seconds']),r['events'],r['granular_frames'],r['quiet_events']) for r in profile['sections']])+'</details>'
        out+='<p>These are the existing broadband impulse measurements summarized by section; they help distinguish isolated impulses from dense crackle, not the disc material.</p>'
    return '<div class="ac-data-section"><div class="ac-measure-head">Experimental groove diagnostics (not scored)</div>'+out+'<p>Echo and swish alone do not identify acetate versus pressed vinyl. Absence does not rule out a disc. No click-chance percentage or speed correction is based on these tests.</p></div>'


def rotation_html(item, compact=False, show_graph=True):
    q=item.get('low_rotation') or {}
    if q.get('selected'):
        prior=dict(item)
        prior.pop('low_rotation')
        prior.pop('groove_diagnostics',None)
        prior['result']=q['prior_result']
        other=legacy_rotation_html(prior,compact,True) if q.get('alternative') else ''
        other=other.replace('The ring above shows','The separate click test measures')
        return rumble_summary(item)+groove_html(item)+('<details><summary>Other timing evidence</summary>'+other+'</details>' if other and not compact else '')
    return rumble_summary(item)+groove_html(item)+legacy_rotation_html(item,compact,show_graph)

def legacy_rotation_html(item, compact=False, show_graph=True):
    """Explain RPM, graph the strongest click sequence, and collapse raw data."""
    matches=item.get('click_matches') or []
    raw=(item.get('click_candidates_by_excerpt') or [])+(item.get('full_file_screen') or [])
    times=sorted({round(t*1000) for v in raw+matches for t in v.get('click_times_s',[])
                  if isinstance(t,(int,float)) and math.isfinite(t) and t>=0})
    texture=item.get('surface_rotation') or {}
    nominal,selected=_selected_rotation_fits(item)
    output=''
    chance=item.get('click_chance') or {}
    if chance.get('status')=='measured':
        text=(f"{chance['matched_clicks']} clicks in the strongest single phase track, from {chance['candidate_clicks']} screened candidates ({chance.get('scope','measured intervals')}); {chance['measured_rpm']:.3f} RPM; RMS deviation {chance['rms_ms']:.2f} ms; maximum deviation {chance['max_error_ms']:.2f} ms. The ring above shows 100 minus the search-adjusted random-match upper bound. The test accounts for searches over speed, phase, tolerance and measured excerpts/channels, conditional on observed counts within short sampled time blocks. It is not the probability of actual physical RPM. Musical rhythm and other periodic interference can also be non-random."+(' Musical tempo or a subdivision is close to this rate; physical interpretation remains uncertain.' if chance.get('tempo_related') else ''))
        if chance.get('local_window_seconds'):
            a,b=chance['local_window_seconds'];text+=f" Local window {a:.1f}–{b:.1f}s selected with correction for {chance['local_window_choices']} possible windows; {chance['total_screened_clicks']} candidates across the complete scope."
        if chance.get('music_checked_events') and chance.get('music_onset_fraction') is not None:
            text+=f" {chance['music_onset_fraction']*100:.0f}% of {chance['music_checked_events']} waveform-screened clicks coincide with musical onsets. This comparison is diagnostic, not a probability of mechanical origin."
        pred=chance.get('prediction') or {}
        if pred:
            text+=f" Extrapolating from the first {pred['training_clicks']} matched clicks predicts {pred['later_track_hits']}/{pred['later_track_clicks']} subsequent track clicks ({pred['later_rms_ms']:.2f} ms RMS). In other measured intervals {pred['outside_hits']}/{pred['outside_predicted_turns']} predicted turns match candidate clicks. Exploratory only: the original fit was selected using the recording."
        output+='<div class="ac-data-section"><div class="ac-measure-head">Click timing: random-match test</div><p>'+esc(text)+'</p></div>' 
    elif chance:
        output+=heading('Click timing: random-match test', 'No reliable click-based percentage; the separate surface-texture test is described below.' if (item.get('texture_chance') or {}).get('status')=='measured' else chance.get('reason','Not measurable.'))
    texture_test=item.get('texture_chance') or {}
    if texture_test.get('status')=='measured':
        output+=heading('Surface texture: experimental random-timing test',f"The measured {texture_test['measured_rpm']:.2f} RPM texture was checked against {texture_test['trials']} joint block permutations at each of two block lengths (0.5 and 1 second). The timing percentage uses the more conservative estimate, adjusted for simulation uncertainty and searches across periods and sections. Not a calibrated physical-rotation probability; musical structure can violate the random-block model.")
    local=item.get('local_click_scan') or {}
    if local:
        entries=[(f(q['rpm'],3),f(r['times'][0],3),f(r['times'][-1],3),str(len(r['times'])),f(r['error_ms'],2),f(r['correlation'],2),str(r['cycles'][-1]+1-len(r['times'])),', '.join(f(t,3) for t in r['times'])) for q in local.get('clusters',[]) for r in q['runs']]
        note=f"Scanned {local.get('tested_blocks',0)} overlapping local blocks. Timing is fitted to measured click peaks; waveform similarity is normalized correlation, not probability. Missing turns are allowed. Nonstandard or competing patterns are timing clues, not verified media speeds. Local fits are not used for automatic playback-speed correction."
        output+=heading('Localized rotation scan',note,table(('RPM','Start (s)','End (s)','Clicks','RMS (ms)','Shape corr.','Missing turns','Observed click times (s)'),entries) if entries else '')
    family=item.get('periodic_click_family') or {}
    if family:
        rows=[(timestamp(r['start_seconds']),timestamp(r['end_seconds']),str(r['events']),f"{r['period_s']:.6f}",f"{r['rms_ms']:.2f}",str(r['missing_cycles']), f"{r['music_screen']['music_onset_fraction']*100:.0f}% ({r['music_screen']['checked_events']} checked)" if r['music_screen'].get('checked_events') else 'Not checked', f"{r['music_screen']['sharp_fraction']*100:.0f}%" if r['music_screen'].get('checked_events') else 'Not checked') for r in family['runs']]
        note=f"{family['matched_clicks']} of {family['total_clicks']} detected clicks form {len(rows)} precise local timing run(s); {family['period_s']:.6f} s per cycle. The measured repeat rate is not a verified physical RPM. "
        if family['phase_changes_ms']:note+='Phase shift(s) between runs: '+', '.join(f'{x:+.1f} ms' for x in family['phase_changes_ms'])+'. '
        if family['music_checked']:note+=f"{family['music_onset_fraction']*100:.0f}% of {family['music_checked']} waveform-screened clicks coincide with musical attacks. "
        else:note+='Musical-onset screening was unavailable for these clicks. '
        note+=family['music_status']+'. A clock-like disturbance, drum machine, percussion or mechanical source can produce regular timing.'
        output+=heading('Clock-like click timing',note,table(('Start','End','Clicks','Cycle (s)','RMS jitter (ms)','Missing cycles','Musical onset overlap','Sharp impulses'),rows))
        wf=family.get('waveform_fingerprints') or {}
        if wf:
            text=f"Compared {wf['matched_waveforms']} measured impulse waveforms. Median click L/R correlation: {wf.get('median_click_lr_correlation')}; surrounding audio: {wf.get('median_background_lr_correlation')}. "
            if wf.get('shape_cycle'):text+=f"Waveform pattern recurs every {wf['shape_cycle']} click cycles ({wf['shape_period_s']:.4f} s). "
            text+='Repeated shapes may also be programmed percussion; timing and stereo contrast are not proof of a physical source.'
            output+=heading('Click waveform fingerprints',text,table(('Cycle separation','Pairs','Median absolute correlation'),[(v['cycles'],v['pairs'],v['median_similarity']) for v in wf['cycle_similarity']]))
        output+=heading('Interpretation', 'Timing precision alone cannot exclude percussion, especially programmed drums. Compare waveform attacks, local musical onset alignment and continuity through rhythm changes. No roller diameter is inferred from this timing alone.')
        if family['related_rates']:
            output+=heading('Related measured rates','These may be subdivisions or multiples of the same timing pattern; no extra origin points.',table(('Method','Measured RPM equivalent','Rate ratio'),[(r['method']+(f" (excerpt {r['excerpt']})" if r.get('excerpt') else ''),f"{r['rpm']:.2f}",f"{r['ratio']:.3g}:1") for r in family['related_rates']]))
    clusters=item.get('observed_timing_clusters') or []
    if clusters:
        output+=heading('Measured timing families','Each row groups measured rates within approximately 1%; separated rates are not averaged into a single speed. Mathematically related rates may represent subdivisions of one process. These raw candidate clusters are not extra origin votes.',table(('Method','RPM equivalent','Measured range','Excerpts'),[(q['method'],f(q['rpm'],3),f(q['span'][0],3)+'–'+f(q['span'][1],3),f"{q['matched']}/{q['tested']}") for q in clusters]))
    other_event=item.get('event_rotation') or {}
    if family and other_event.get('measured_rpm') and abs(other_event['measured_rpm']/family['measured_rpm']-1)>.02:
        rows2=[]
        for q in other_event.get('excerpts',[]):
            ms=q.get('musical_screen') or {}
            rows2.append((q.get('excerpt'),f(q.get('rpm'),3),q.get('event_count'),f(q.get('fit_error_ms'),2),f(ms.get('music_onset_fraction'),3),f(ms.get('related_bpm'),1)))
        output+=heading('Separate localized burst candidate',f"{other_event['measured_rpm']:.2f} RPM equivalent in {other_event.get('matched_sections',0)} excerpts. The measured burst recurrence is distinct from the primary clock-like click interval; the two could be related or arise from different processes. Neither establishes a cassette mechanism. Local onset overlap is a screen, not a proof of percussion.",table(('Excerpt','RPM equivalent','Events','Fit error (ms)','Onset overlap','Local related BPM'),rows2))
    burst=competing_burst_preference(item)
    if burst:output+=heading('Competing timing patterns',f"Localized bursts support {burst['rpm']:.2f} RPM equivalent across {burst['matched_sections']} excerpts, whereas texture supports {burst['texture_rpm']:.2f}. Preference is for the observed event interval, not a physical rotation. No component inferred.")
    agreement=item.get('rotation_agreement') or {}
    if agreement.get('measurements'):
        measured=', '.join(f'{k}: {v:.2f} RPM' for k,v in agreement['measurements'].items())
        output+=heading('Evidence summary',measured+'. '+('Some timing methods disagree. ' if agreement.get('conflicting_pairs') else 'The available timing methods agree within 2%. ' if agreement.get('agreeing_pairs') else 'Only one timing method supports this result. ')+'Evidence priority: sharp clicks, then similar noise bursts, then continuous noise texture. Noise-only repetition remains tentative; musical rhythm can mimic all three.')
    validation=item.get('rotation_validation') or {}
    if validation.get('status')=='tentative':output+=heading('Rotation reliability',validation.get('detail') or 'Candidate only; no speed-correction reference.')
    if compact or show_graph:output+=cassette_alternatives_html(item)
    if agreement.get('harmonic_pairs'):output+=heading('Harmonic alternatives','Related rates are not independent agreement; more than one defect per turn or multiple copying stages may explain them.')
    if item.get('standard_texture_check'):
        base=item['standard_texture_check']
        related=any(v['method']=='Standard noise cross-check' for v in family.get('related_rates',[]))
        output+=heading('Standard-excerpt noise cross-check',f"{base['measured_rpm']:.2f} RPM in {base['matched_sections']}/{base['tested_sections']} standard excerpts. "+('Related to the observed click rate; not a separate physical speed.' if related else 'Additional excerpts did not independently verify the original interval, or suggest a competing rate; neither is confirmed.' if item.get('standard_texture_conflict') else 'The same excerpts are included in extended analysis, not counted again.'))
    screened=[v for v in (item.get('speed_trials') or [])+(item.get('click_matches') or [])+(item.get('rhythm_rejected_fits') or []) if (v.get('musical_screen') or {}).get('checked_events')]
    rejected=item.get('rhythm_rejected') or []
    if screened or rejected:
        flagged=[v for v in screened if v.get('rhythm_like')]
        candidate=max(flagged or screened,key=lambda v:(v['musical_screen'].get('checked_events',0),v.get('rank_score',0)),default=None)
        notes=[]
        if candidate:
            m=candidate['musical_screen'];notes.append(f"{candidate.get('measured_rpm',candidate.get('rpm',0)):.2f} RPM: {m['music_onset_fraction']*100:.0f}% of {m['checked_events']} checked events coincide with musical attacks; {m['sharp_fraction']*100:.0f}% have concentrated impulse energy and {m['quiet_fraction']*100:.0f}% occur in quiet surroundings; {m['one_channel_fraction']*100:.0f}% are substantially stronger in one channel.")
            if m.get('related_bpm'):notes.append(f"Related musical onset rate about {m['related_bpm']:.1f} BPM (not a verified musical tempo).")
            if candidate.get('rhythm_like'):notes.append('Pattern resembles musical percussion; no vinyl RPM points or speed reference from this fit.')
            else:notes.append('No strong musical-rhythm warning for this fit; not proof of a record.')
        if rejected:
            values=sorted({(v.get('method','noise'),round(v.get('rpm',0),1)) for v in rejected})
            notes.append('Noise patterns rejected for musical rhythm: '+', '.join(f'{method} at {rpm:g} RPM' for method,rpm in values[:8])+'.')
        output+=heading('Musical rhythm interference',' '.join(notes))
    mech=item.get('mechanical_interpretation') or {}
    if mech and not blocks_physical_timing(item):
        explanation=('Close standard record speed and qualifying disc evidence support vinyl.' if any(mech.get(k) for k in ('click_record','event_record','texture_record')) else 'No confirmed record rotation; weaker timing evidence may still contribute.')
        if mech.get('roller_candidate') and not prefer_record_diagram(item):
            explanation+=f" Possible cassette roller mechanism: at normal compact-cassette tape speed this interval corresponds to an effective roller diameter of {mech['roller_diameter_mm']:.1f} mm, assuming one disturbance per revolution. This does not identify the component or tape position."
        elif mech.get('cassette_candidate') and not prefer_record_diagram(item):explanation+=' A cassette mechanism is possible, not proven.'
        if mech.get('median_envelope_burst_width_ms') is not None:explanation+=f" Median matched noise-envelope width: {mech['median_envelope_burst_width_ms']:.1f} ms (not a measured click duration)."
        if mech.get('periodic_treble_losses'):explanation+=f" {mech['periodic_treble_losses']} treble-loss events match the interval."
        if mech.get('pitch_match'):explanation+=' Tracked pitch modulation agrees with this rate.'
        if mech.get('drift'):explanation+=f" Excerpt rate changes by {mech['drift']['change_percent']:+.2f}%: possible spool-speed change."
        output+=heading('Mechanical interpretation',explanation)
    if selected:
        best=max(selected,key=lambda v:v.get('rank_score',v.get('score',len(v.get('click_times_s',[])))))
        period=best['period_s']; rpm=best.get('measured_rpm') or 60/period
        matched=len({round(t*1000) for v in selected for t in v.get('click_times_s',[])})
        prefix='Tentative match. ' if item.get('display_only_guess') or item.get('certainty')=='Tentative' else ''
        explanation=(f'{prefix}{matched} detected clicks fit a repeating pattern. The strongest fit gives one rotation every '
                     f'{period:.5f} seconds. RPM = 60 / {period:.5f} = {rpm:.3f}. '
                     f'The click detector tested a nominal {nominal:g} RPM interpretation.')
        if len(selected)>1:explanation+=' Other matching excerpts may have slightly different fitted intervals.'
        if any(v.get('rhythm_like') or v.get('waveform_unchecked') for v in selected):explanation+=' Repeating percussion may imitate this pattern; cross-excerpt timing alone cannot rule it out.'
        output+=heading('How RPM was calculated',explanation)
    granular=[(v.get('excerpt'),r) for v in item.get('granular_rotation_trials',[]) for r in v.get('candidates',[])]
    if granular:
        output+=heading('Granular crackle repetition', 'Candidate timing from short broadband impulses; requires consistent independent excerpts and disc-noise support.', table(('Excerpt','Candidate RPM','First turn correlation','Second turn correlation'),[(i,f(r.get('rpm'),2),f(r.get('correlation'),3),f(r.get('second_turn_correlation'),3)) for i,r in granular]))
    event=item.get('event_rotation') or {}
    if event:
        output+=heading('Similar noise bursts',f"Events were identified before fitting the spacing. 60 / {event['period_s']:.4f} seconds = approximately {event['measured_rpm']:.1f} RPM in {event['matched_sections']} of {event['tested_sections']} excerpts."+(' Competing fits make this tentative.' if event.get('ambiguous') else ''))
    if texture:
        text=f"60 / {texture['period_s']:.4f} seconds = approximately {texture['measured_rpm']:.1f} RPM."
        if 'event_first_agreement' in texture:text+=(' The event-first fit agrees.' if texture['event_first_agreement'] else ' No matching event-first noise burst sequence was confirmed.')
        if selected:
            click_speed=best.get('measured_rpm') or 60/best['period_s']
            text+=(' The click fit agrees within 2%.' if abs(click_speed/texture['measured_rpm']-1)<=.02 else ' The click fit differs by more than 2%; treat as tentative.')
        output+=heading('Repeating surface noise',text)
    elif event:output+=heading('Continuous noise check','No corroborating autocorrelation pattern was established. The event-only result remains tentative.')
    if not selected and not texture and not event:
        output+='<p>No sufficiently consistent click spacing was selected for an RPM estimate.</p>'
    elif not selected and not family:
        output+='<p>No separate repeating click sequence was established.</p>'
    if not compact and show_graph:output+=rotation_graph_html(item)
    if compact:
        return output+'<p>Open Record rotation below for the complete click measurements.</p>'
    locations=', '.join(timestamp(t/1000) for t in times) or 'None detected'
    content=heading('Actual click positions',f'{len(times)} distinct timestamps from the start of the recording (minutes:seconds.milliseconds).',
                    '<div class="ac-click-list" style="color:#000;background:#fff">'+esc(locations)+'</div>')
    noise_times=sorted({round((v.get('start_seconds',0)+t)*1000) for v in (texture.get('excerpts',[])+event.get('excerpts',[])) for t in (v.get('noise_alignment') or {}).get('event_times_s',[])})
    candidates=sorted({round((v.get('start_seconds') or 0)*1000+t*1000) for v in item.get('noise_event_trials',[]) for t in v.get('event_times_s',[])})
    if candidates:content+=heading('All screened noise burst positions',f'{len(candidates)} measured positions screened before any RPM was proposed. These are possible noise events, not confirmed scratches. Dense excerpts are limited to their 240 strongest candidates.','<div class="ac-click-list" style="color:#000;background:#fff">'+esc(', '.join(timestamp(t/1000) for t in candidates))+'</div>')
    if noise_times:content+=heading('Matched noise burst positions',f'{len(noise_times)} localized noise bursts (not confirmed clicks).','<div class="ac-click-list" style="color:#000;background:#fff">'+esc(', '.join(timestamp(t/1000) for t in noise_times))+'</div>')
    label=(f'Click / noise measurements ({len(times)} clicks; {len(candidates)} screened noise bursts; {len(noise_times)} matched)' if texture or event or candidates else f'Click measurements ({len(times)} detected)')
    return output+('<details class="ac-raw ac-click-measurements"><summary>'+esc(label)+'</summary>'+content+'</details>')


def analog_html(item,include_scores=True, origin=None, tests=None, sections_out=None):
    d=item.get('analog_measurements') or {}; out=''
    if not d:return ''
    components=item.get('component_results') or {}
    def section(group,title,body,contents,conclusion):
        if tests is not None and group not in tests:return ""
        if origin is None:return heading(title,body,contents)
        markup=origin_section(origin,group,title,contents,conclusion)
        if sections_out is not None:sections_out[group]=markup
        return markup
    surf=(d.get('surface') or {}).get('sections',[])
    out+=section('crackle','Surface crackle and pops',f'{components.get("crackle") or "Unavailable"}. Sharp, irregular clicks and crackly quiet passages favour disc surface wear; percussion, clipping and digital glitches can imitate them. Counts below use the stronger channel in each excerpt.',table(('Excerpt start','Channel','Active 0.5 s frames','Crackly frames','Quiet crackly frames','Upper-band quiet impulses','Click candidates','Quiet clicks','Irregular','Granular impulses','Quiet granular impulses','Granular channel'),[(timestamp(v.get('start')),v.get('channel') or 'Unknown',v.get('frames'),v.get('crackly_frames'),v.get('quiet_frames'),v.get('upper_band_quiet_frames',0),v.get('clicks'),v.get('quiet_clicks'),'Yes' if v.get('irregular') else 'No',v.get('granular_events'),v.get('granular_quiet_events'),v.get('granular_channel')) for v in surf]),components.get('crackle') or 'Not measurable')
    scan=d.get('surface_scan') or {}
    if scan and (tests is None or 'crackle' in tests):
        scan_markup=table(('Block start','Seconds','Broadband impulses','Quiet impulses','Quiet off-onset impulses','Granular frames'),[(timestamp(v.get('start')),v.get('duration_seconds'),v.get('granular_events'),v.get('granular_quiet_events'),v.get('quiet_off_onset_events'),v.get('granular_frames')) for v in scan.get('sections',[])])
        extra=heading('Full-recording surface scan',f"{scan.get('tested_seconds',0):.1f} seconds screened in non-overlapping blocks. Quiet impulses are candidates, not confirmed scratches. Not counted again as excerpt or rotation evidence.",scan_markup)
        out+=extra
        if sections_out is not None and origin is not None and 'crackle' in sections_out:sections_out['crackle']+=extra
    hs=(d.get('hiss') or {}).get('sections',[])
    readings=[r for v in hs for r in v.get('quiet_readings',[])]
    out+=section('hiss','Hiss and noise-floor variation',
        'Stable broadband noise supports both tape and records. A lower-envelope screen estimates a possible noise bed beneath continuous music, not an isolated hiss level.',
        table(('Excerpt start','Seconds tested','Measured band (kHz)','Quiet frames','Floor frames','Floor level (dBFS)','Flatness (0–1)','Floor IQR (dB)','All quiet IQR (dB)'),[(timestamp(v.get('start')),v.get('frames'),'–'.join(f'{x/1000:.2f}' for x in (v.get('band_hz') or [4800,7400])),v.get('quiet_frames'),v.get('floor_frames',0),f(v.get('noise_dbfs'),1),f(v.get('flatness'),3),f(v.get('spread_db'),1),f(v.get('quiet_spread_db'),1)) for v in hs])+
        table(('Quiet-frame midpoint','Level (dBFS)','Flatness','Sub-band spread (dB)','Matched floor'),[(timestamp(v.get('time')),f(v.get('noise_dbfs'),1),f(v.get('flatness'),3),f(v.get('band_spread_db'),1),'Yes' if v.get('in_floor_group') else 'No') for v in readings])+table(('Excerpt start','Adjacent quiet frames','Coherent changes','Band-change correlation','Noise modulation candidate'),[(timestamp(v.get('start')),v.get('adjacent_pairs'),v.get('coherent_changes'),f(v.get('change_correlation'),3),'Yes' if v.get('candidate') else 'No') for v in (d.get('noise_modulation') or {}).get('sections',[])])+table(('Excerpt start','Blocks tested','Matching blocks','Lower-envelope level (dBFS)','Flatness','Programme span (dB)','Level correlation','Candidate'),[(timestamp(v.get('start')),u.get('tested_blocks'),u.get('matching_blocks'),f(u.get('envelope_dbfs'),1),f(u.get('flatness'),3),f(u.get('programme_span_db'),1),f(u.get('mid_correlation'),3),'Yes' if u.get('candidate') else 'No') for v in hs if (u:=v.get('under_music'))])+table(('Excerpt start','Inter-partial floor blocks','Matching blocks','Level (dBFS)','Flatness','Programme span (dB)','Candidate'),[(timestamp(v.get('start')),u.get('usable_blocks'),u.get('matching_blocks'),f(u.get('level_dbfs'),1),f(u.get('flatness'),3),f(u.get('programme_span_db'),1),'Yes' if u.get('candidate') else 'No') for v in hs if (u:=(v.get('under_music') or {}).get('interpartial_floor'))]),
        components.get('hiss') or 'No usable quiet passages')
    wow=(d.get('wow') or {}).get('sections',[])
    out+=section('wow','Wow and flutter (speed instability)',f'{components.get("wow") or "Unavailable"}. Slow wow = 0.3–6 Hz modulation; faster flutter = 6–25 Hz in a sufficiently strong high-frequency reference. One cent is 1/100 of a semitone; RMS is typical variation. Regular wobble near 0.556, 0.750 or 1.300 Hz may match 33⅓, 45 or 78 RPM. Faster or irregular wobble supports tape transport more than an off-centre disc; motors and later electrical interference can also cause it.' if wow else 'Not measurable: neither a stable technical reference nor coherent musical pitch tracks qualified. No conclusion about the absence of wow or flutter.',table(('Excerpt start','Reference / partials (Hz)','Track duration (s)','Pair correlation','Overall RMS (cents)','Peak rate (Hz)','Peak prominence (dB)','Slow RMS (cents)','Slow peak (Hz)','Fast RMS (cents)','Fast peak (Hz)','Fast prominence (dB)'),[(timestamp(v.get('start')),', '.join(str(q) for q in v.get('musical_partials_hz') or []) or f(v.get('tone_hz'),3),f(v.get('track_duration_s'),1),f(v.get('pitch_pair_correlation'),3),f(v.get('rms_cents')),f(v.get('rate_hz'),3),f(v.get('prominence_db'),1),f(v.get('slow_rms_cents'),3),f(v.get('slow_peak_hz'),3),f(v.get('fast_rms_cents'),3),f(v.get('fast_peak_hz'),3),f(v.get('fast_prominence_db'),1)) for v in wow]),components.get('wow') if wow else 'Not measurable: no sufficiently stable reference tone')
    dp=d.get('dropouts') or {}; tr=d.get('treble') or {}
    out+=section('dropouts','Whole-sound interruptions',f'{len(dp.get("events",[]))} candidate(s) in {dp.get("tested_frames",0)} 50 ms frames. Brief losses of the whole signal may reflect a defect in tape, editing, intentional silence or digital glitches.',table(('Start','End','Duration (ms)','Level loss (dB)'),[(timestamp(v.get('start')),timestamp(v.get('end')),f((v['end']-v['start'])*1000,0),f(v.get('loss_db'),1)) for v in dp.get('events',[])]),f"{len(dp.get('events',[]))} candidates in {dp.get('tested_frames',0)} tested 50 ms frames")
    out+=section('treble','Frequency-specific treble dropouts',f'{len(tr.get("events",[]))} candidate(s) in {tr.get("tested_frames",0)} eligible 50 ms frames across {tr.get("sections",0)} excerpt(s) with candidates. Treble loss is relative to 250–2,200 Hz sound, which must remain approximately steady. This pattern may indicate worn tape or poor tape-to-head contact. Zero eligible frames means not measurable; an instrument change can still mimic the pattern.',table(('Start','End','Duration (ms)','4–7 kHz relative loss (dB)','Mid-band change (dB)'),[(timestamp(v.get('start')),timestamp(v.get('end')),f((v['end']-v['start'])*1000,0),f(v.get('loss_db'),1),f(v.get('mid_change_db'),1)) for v in tr.get('events',[])] )+table(('Weak candidate start','End','Duration (ms)','Relative loss (dB)','Mid-band change (dB)'),[(timestamp(v.get('start')),timestamp(v.get('end')),f((v['end']-v['start'])*1000,0),f(v.get('loss_db'),1),f(v.get('mid_change_db'),1)) for v in tr.get('weak_events',[])])+table(('Short candidate start','End','Loss (dB)','Mid-band change (dB)'),[(timestamp(v.get('start')),timestamp(v.get('end')),f(v.get('loss_db'),1),f(v.get('mid_change_db'),1)) for v in tr.get('short_events',[])]),f"{len(tr.get('events',[]))} candidates in {tr.get('tested_frames',0)} eligible 50 ms frames across {tr.get('sections',0)} affected excerpts")
    al=d.get('alignment') or {}; aframes=al.get('frames',[])
    out+=section('alignment','Tape-head alignment / azimuth candidates',f'{len(aframes)} shared-signal frames accepted out of {al.get("tested_frames",0)} tested (250–500 ms). {al.get("variable_sections",0)} varying-delay excerpt(s), {al.get("fixed_sections",0)} fixed-delay excerpt(s). The test compares two frequency bands (350–1,800 Hz and 2.2–6 kHz); a consistent timing shift that restores high-band correlation is compatible with head alignment. Sparse shifted frames across different excerpts may reinforce a separately measured overall delay. Changing delay is more discriminating. Mixing and stereo processing can also create delay. No accepted frames means no reliable measurement.',table(('Excerpt start','Frames tested','Accepted','Median L/R delay (ms)','10th–90th percentile span (ms)','Shifted frames','Pattern'),[(timestamp(v.get('start')),v.get('tested'),v.get('accepted'),f(v.get('median_ms'),4),f(v.get('span_ms'),4),v.get('shifted') if v.get('shifted') is not None else 'Unavailable','Varying' if v.get('variable') else 'Fixed' if v.get('fixed') else 'Sparse coherent delay' if v.get('sparse_fixed') else 'Small coherent delay' if v.get('small_delay_stable') else 'Not confirmed') for v in al.get('sections',[])])+table(('Frame midpoint','L/R delay (ms)','Mid correlation after alignment','High correlation after alignment','High correlation before alignment','Mid-band delay (ms)','High-band delay (ms)'),[(timestamp(v.get('time')),f(v.get('delay_ms'),4),f(v.get('mid_corr'),3),f(v.get('high_corr'),3),f(v.get('high_zero_corr'),3),f(v.get('mid_delay_ms'),4),f(v.get('high_delay_ms'),4)) for v in aframes]),f"{len(aframes)} accepted of {al.get('tested_frames',0)} frames; {al.get('variable_sections',0)} varying, {al.get('fixed_sections',0)} fixed-delay excerpts")
    ru=(d.get('rumble') or {}).get('sections',[])
    out+=section('rumble','Low-frequency rumble',f'{sum(bool(v.get("candidate")) for v in ru)} excerpt(s) with persistent low-frequency candidates. The measured 10–35 Hz level is compared with 80–300 Hz bass. Mechanical turntable noise and warps can cause rumble; music, handling, mains-related equipment, tape machinery and filters make it weak evidence.',table(('Excerpt start','2 s frames','10–35 Hz (dBFS)','Relative to bass (dB)','Elevated frames','Persistent candidate'),[(timestamp(v.get('start')),v.get('tested'),f(v.get('low_dbfs'),1),f(v.get('relative_db'),1),v.get('persistent'),'Yes' if v.get('candidate') else 'No') for v in ru]),f"{sum(bool(v.get('candidate')) for v in ru)} excerpts with persistent rumble candidates")
    out+=section('rumble','Subsonic resonance (5–15 Hz)','A persistent low-frequency hump can be compatible with tonearm resonance; other vibration can mimic it. Shares the rumble evidence budget.',table(('Excerpt start','Peak (Hz)','Qualifying frames','Persistent candidate'),[(timestamp(v.get('start')),f(v.get('resonance_hz'),1),v.get('resonance_frames',0),'Yes' if v.get('resonance_candidate') else 'No') for v in ru]),f"{sum(bool(v.get('resonance_candidate')) for v in ru)} excerpts with persistent subsonic resonance")
    vertical=[(v.get('start'),v.get('vertical_motion') or {}) for v in ru if (v.get('vertical_motion') or {}).get('tested')]
    if vertical:
        out+=section('rumble','Subsonic stereo difference','A persistent L−R excess at 5–15 Hz can reflect vertical groove or tonearm movement. Phase processing, vibration and other equipment can imitate it. Persistent signal across excerpts can earn limited vinyl points; other rumble measurements share the same budget.',table(('Excerpt start','Frames','Qualifying','L−R / L+R (dB)','Relative to bass (dB)','L−R level (dBFS)'),[(timestamp(a),v.get('tested'),v.get('qualifying_frames'),f(v.get('side_mid_db'),1),f(v.get('side_relative_db'),1),f(v.get('side_dbfs'),1)) for a,v in vertical]),f"{sum(bool(v.get('candidate')) for _,v in vertical)} excerpt(s) meeting the original strict vertical-motion diagnostic; scoring also considers repeated, less extreme stereo-difference measurements.")
    periodic=[(v.get('start'),q) for v in ru for q in v.get('subsonic_rotation',[])]
    if periodic:out+=heading('Subsonic rotational modulation','Measured low-frequency stereo-difference envelope recurrence, screened against bass recurrence. Experimental only; no RPM or origin points.',table(('Excerpt start','Nominal RPM candidate','One-turn correlation','Two-turn correlation','Bass correlation'),[(timestamp(a),f(q.get('nominal_rpm'),3),f(q.get('correlation'),3),f(q.get('second_turn_correlation'),3),f(q.get('bass_correlation'),3)) for a,q in periodic]))
    pm=[(v.get('start'),v.get('programme_modulation')) for v in (d.get('noise_modulation') or {}).get('sections',[]) if v.get('programme_modulation')]
    if pm:out+=heading('Experimental programme-dependent noise','Changes in flat high-band energy with programme level may reflect modulation noise or musical content. Diagnostic only.',table(('Excerpt','Eligible frames','Mid-band span (dB)','Band correlations','Candidate'),[(timestamp(a),q.get('tested_frames'),f(q.get('mid_span_db')),', '.join(f(c,3) for c in q.get('band_correlations',[])),'Yes' if q.get('candidate') else 'No') for a,q in pm]))
    if origin is None:
        out+=echo_diagnostics_html(item)
        if d.get('transport_notes'):out+=heading('Tentative transport clues','These comparisons do not add origin points.',table(('Observation',),[(n,) for n in d['transport_notes']]))
    return out+(score_table(item.get('score_contributions') or {},('Vinyl / Record','Cassette / Tape')) if include_scores else '')


def echo_diagnostics_html(item):
    e=(item.get('analog_measurements') or {}).get('echo') or {}
    if not e:return ''
    events=e.get('events',[])
    return heading('Experimental echo / reverse-copy screening',f'{e.get("tested_templates",0)} suitable loud templates compared with substantially quieter passages within 0.65–7 seconds; {len(events)} similarity candidate(s). A faint forward copy before/after a loud passage can resemble tape print-through. A reversed copy can be consistent with bleed, but intentional echoes, repeated music and production effects can mimic either. Unknown audio from the opposite cassette side cannot be verified without a matching reference. Not used in origin scoring.',table(('Quiet passage','Loud passage','Offset (s)','Relative level (dB)','Similarity (0–1)','Direction','Groove RPM candidate'),[(timestamp(v.get('quiet_time')),timestamp(v.get('loud_time')),f(v.get('offset_s'),3),f(v.get('level_db'),1),f(v.get('correlation'),3),'Reversed' if v.get('reversed') else 'Forward',f(v.get('groove_rpm_candidate'),3)) for v in events]))


def material_html(item,compact=False):
    q=item.get('disc_material') or {}
    if not q:return ''
    title=esc(q.get('label') or 'Disc material unresolved')
    if compact:
        return '' if q.get('status')=='unclear' else '<p class="ac-origin-summary"><strong>'+title+'</strong> · experimental</p>'
    p=q.get('measurements') or {}
    body='<p>'+esc(q.get('reason') or 'No material estimate was established.')+'</p>'
    if q.get('rpm'):
        body+='<p><strong>Measured rotation:</strong> '+f(q['rpm'],2)+' RPM. Speed does not identify disc material.</p>'
    else:
        body+='<p><strong>Measured rotation:</strong> No reliable RPM established. Acoustic resemblance can still be reported, but disc material cannot be confirmed.</p>'
    if p:
        # Keep actual readings next to the comparators; these are calibrated
        # pattern gates, not independently weighted votes or probabilities.
        def db(v):return f(v,1)+' dB' if v is not None else 'Unavailable'
        mid,delta=p.get('mid'),p.get('delta')
        body+=table(('Measurement','This recording','Interpretation'),[
            ('Midrange level change (0.3–4 kHz)',db(mid),'At least 5 dB of variation needed for any comparison'),
            ('Treble level change (6–7.5 kHz)',db(mid+delta if mid is not None and delta is not None else None),'How much high-frequency energy changes with the music'),
            ('Treble minus midrange change',db(delta),'≤ −6.5 dB favours lacquer-like wear; ≥ −3.5 dB favours vinyl-like response. Strong wear-pattern contrast without eligible RPM requires ≤ −10 dB in both treble bands and every measured section.'),
            ('Treble minus midrange by section',', '.join(db(v) for v in p.get('thirds',[])) or 'Unavailable','Checks whether the trend repeats, rather than occurring only in one passage'),
            ('4–6 kHz minus midrange change',db(p.get('lower')),'≤ −5 dB supports lacquer-like wear; ≥ −4 dB supports vinyl-like response'),
            ('Quiet treble flatness (0–1)',f(p.get('flat'),2),'≥ 0.43 in the lacquer-like pattern; higher values mean more noise-like treble'),
            ('Midrange / treble correlation',f(p.get('corr'),2),'≤ 0.55 in the lacquer-like pattern; ≥ 0.35 in vinyl-like response (overlapping)'),
            ('Quiet treble level relative to midrange',db(p.get('floor')),'Extremely weak treble makes comparison unsuitable'),
            ('Loud treble relative to midrange',db(p.get('tilt')),'Extreme roll-off may be caused by filtering or wear')])
        body+='<p>Negative changes mean the treble varies less than the midrange. These readings are considered together, not as a checklist of independent votes. Wear, EQ, restoration and encoding can change the pattern.</p>'
    else:body+='<p>No usable wear-profile readings were saved or the test could not measure sufficient treble.</p>'
    return '<div class="ac-data-section"><strong>'+title+'</strong>'+body+'<p>Experimental comparison only. No effect on origin scores, RPM or playback speed.</p></div>'


def disc_material_card(item):
    from disc_material import suspected_stages
    if not suspected_stages(item):return ''
    q=item.get('disc_material') or {}
    positive=q.get('status') in ('acetate','vinyl','acetate_like','vinyl_like')
    title=q.get('label') or 'Disc material unresolved'
    reason=q.get('reason') or 'Material measurements are not available in this report. Reanalyse the recording to attempt the BETA comparison.'
    # Headline and reason are visible even when the numeric details are folded.
    return ('<section class="ac-card ac-feature '+('maybe' if positive else 'none')+' ac-disc-material">'
            '<div class="ac-top"><span class="ac-icon">&#9673;</span><span class="ac-label">Disc material comparison</span><span class="ac-pill">BETA</span></div>'
            '<div class="ac-result">'+esc(title)+'</div><p>'+esc(reason)+'</p>'
            '<p>Acoustic resemblance only, not proof of the physical disc material. A 78 RPM or mixed-source recording may remain unresolved.</p>'
            '<details><summary>Measurements &amp; interpretation</summary>'+
            (material_html(item) or '<p>No material readings available.</p>')+'</details></section>')


def origins_html(item):
    """Present selected origins together, without reconstructing a recording path."""
    findings=item.get('supported_stages') or []
    if not findings:return ''
    rows=[]
    for finding in findings:
        source='TV-related interference (not proof of a TV broadcast)' if finding.get('source')=='TV / Video signal' else str(finding.get('source'))
        rows.append('<li><strong>'+esc(source)+'</strong> — '+esc({'Possible':'Likely','Stronger evidence':'Clear','Strong equipment evidence':'Likely'}.get(finding.get('certainty'),finding.get('certainty') or 'Evidence estimate'))+'; '+esc(f(finding.get('score'),2))+' weighted points.</li>')
    for finding in item.get('competing_origins') or []:
        rows.append('<li><strong>'+esc(finding.get('source'))+'</strong> — Tentative alternative; '+esc(f(finding.get('score'),2))+' weighted points (not a separate stage).</li>')
    return '<div class="ac-origin-summary"><ul class="ac-origin-list">'+''.join(rows)+'</ul><p>Weighted points are not probabilities.</p></div>'


def stage_html(item):
    # Compatibility for callers of older presentation helpers.
    return origins_html(item)


def frequency_conclusion(m,gates,result=None):
    def number(key):
        v=m.get(key)
        return v if isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) else None
    n=number('tested_sections') or 0
    edge=number('fm_edge_khz'); drop=number('fm_edge_drop_db'); sharp=number('sharp_sections') or 0
    am=number('am_edge_khz'); amdrop=number('am_edge_drop_db'); reach=number('estimated_cutoff_khz'); raw=number('raw_reach_khz')
    broad=number('broad_high_sections'); above12=number('broad_above_12_sections'); smooth=number('gradual_rolloff_sections') or 0
    parts=[]
    if edge is not None and drop is not None and sharp:
        parts.append(f'A steep edge at {edge:.2f} kHz drops {drop:.1f} dB in {int(sharp)}/{int(n)} excerpts' if n else f'A steep edge at {edge:.2f} kHz drops {drop:.1f} dB')
    elif am is not None and amdrop is not None and number('am_sharp_sections'):
        parts.append(f'A narrow edge at {am:.2f} kHz drops {amdrop:.1f} dB')
    elif reach is not None:
        parts.append(f'Effective spectral reach is {reach:.1f} kHz, without a qualifying steep broadcast edge')
    else:
        parts.append('No reliable upper frequency limit was measured')
    if raw is not None: parts.append(f'Raw energy including noise reaches {raw:.2f} kHz')
    if gates.get('fm_cutoff_qualifies'):
        category=gates.get('fm_codec_category'); codec=str(m.get('stored_codec') or 'lossy codec').upper(); rate=number('codec_bitrate_kbps')
        if category=='ambiguous':
            parts.append(f'This is FM-compatible, but {codec}'+(f' at {rate:.0f} kbps' if rate else '')+' could explain the same edge')
        elif category=='codec_band_match': parts.append('The edge aligns with the MP3 upper scalefactor band; encoding is plausible even below the declared low-pass')
        elif category=='codec_adaptive': parts.append('Moving edges and repeated spectral gaps are compatible with adaptive encoding')
        elif category=='encoder_match': parts.append('The edge closely matches the declared encoder filter')
        elif category in ('earlier_filter','earlier_filter_band_match'): parts.append('The edge lies below the declared encoder filter, supporting an earlier FM-compatible bandwidth limit'+('; the MP3 band boundary also matches' if category=='earlier_filter_band_match' else ''))
        else: parts.append('The edge supports FM-compatible bandwidth')
        if gates.get('fm_origin_verified') is False:
            points=gates.get('fm_unverified_bandwidth_points',0)
            if points: parts.append(f'+{points:g} FM points: steep, repeatable bandwidth limit; tentative evidence only, because filtering or encoding may imitate it')
            if points and gates.get('fm_filter_lead'): parts.append('A very steep earlier filter qualifies for a tentative FM lead only; previous encoding or other filtering remains possible')
            elif points and gates.get('fm_independent_support') is False: parts.append('No independent broadcast fingerprint; FM remains a bandwidth lead, not a headline finding')
            if not points: parts.append('No FM bandwidth points from the measured edge')
    elif gates.get('fm_unverified_bandwidth_points',0)>0: parts.append(f"+{gates['fm_unverified_bandwidth_points']:g} FM points: weak measured edge")
    elif n and broad is not None and broad>=math.ceil(n*.5) and not gates.get('rds_validated'): parts.append(f'Broad energy above 18 kHz in {int(broad)}/{int(n)} excerpts weighs against ordinary FM')
    else: parts.append('No qualifying FM bandwidth pattern')
    inner=m.get('inner_fm_shoulder') or {}
    if inner:
        parts.append(f"A secondary shoulder near {inner['edge_khz']:.2f} kHz drops {inner['local_drop_db']:.1f} dB wholly below the outer edge in {inner['matching_sections']}/{inner['tested_sections']} excerpts; residual level {inner['residual_relative_db']:.1f} dB relative to midrange. Possible earlier filtering, not independent FM evidence or extra points")
    if m.get('upper_stationary_sections',0): parts.append(f"Upper-band energy is unusually stationary in {m['upper_stationary_sections']} excerpt(s); receiver leakage, interference or other steady signals may explain it")
    if n and broad==0 and gates.get('fm_cutoff_qualifies'): parts.append('No conflicting broad energy above 18 kHz')
    if gates.get('am_cutoff_qualifies'):
        am_points=(gates.get('clue_scores') or {}).get('AM radio')
        parts.append('Narrow bandwidth and compatible channel characteristics are AM-compatible' + ('; the low score reflects ambiguity from filtering or encoding' if am_points is not None and am_points<1.5 else ''))
    elif gates.get('am_broadband_exclusion') or ('am_broadband_exclusion' not in gates and n and above12 is not None and above12>=math.ceil(n*.5)): parts.append(f'Broad energy above 12 kHz in {int(above12)}/{int(n)} excerpts weighs against AM' if above12 is not None and n else 'Broad upper-band energy weighs against AM')
    else: parts.append('No qualifying AM bandwidth pattern')
    if n and m.get('broad_above_fm_sections',0)>=math.ceil(n*.5) and not gates.get('rds_validated') and 16.5/(m.get('speed_reference_ratio') or 1)>15.5: parts.append(f"Substantial 16.5–18 kHz content in {m['broad_above_fm_sections']}/{n} excerpts weighs against ordinary FM")
    if m.get('upper_noise_like_sections'): parts.append(f"{m['upper_noise_like_sections']}/{n} excerpts contain a stable noise-like upper band rather than clear programme energy")
    if m.get('speed_adjusted_fm_edge_khz') is not None:parts.append(f"Corroborated timing gives a speed-adjusted edge of {m['speed_adjusted_fm_edge_khz']:.2f} kHz")
    if n and smooth>=math.ceil(n*.5): parts.append('A gradual treble decline was measured')
    elif n and smooth==0: parts.append('No smooth treble rolloff was found')
    return '. '.join(parts)


def frequency_guide_html():
    """Shared, visible reference guide for interpreting the measured spectrum."""
    guide=table(('Effective upper range','Typical interpretation'),[
        ('Below 3 kHz','Very narrow AM, telephone or poor recording; weakly diagnostic'),
        ('3–5 kHz','Common consumer AM bandwidth; stronger with mono and a sharp edge'),
        ('5–8 kHz','AM, restricted tape or older recording'),
        ('8–10.5 kHz','Wideband AM or limited analog equipment'),
        ('10.5–13 kHz','Restricted recording or filtering; not typical AM'),
        ('13–14.5 kHz','Possible FM or tape'),
        ('14.5–17 kHz','FM programme audio typically ends near 15 kHz; a steep repeatable cutoff is compatible'),
        ('17–18 kHz','Broad content weighs against ordinary FM'),
        ('18–20 kHz','Broad energy weighs against ordinary FM; vinyl, tape and digital overlap'),
        ('Above 20 kHz','Can occur in analog or high-resolution digital; beyond this bandwidth scan')])
    reference='<div class="ac-measure-head">Frequency interpretation guide</div>'+guide+'<p>Typical ranges overlap; the cutoff is the filter edge, not the last detectable noise.</p>'
    return reference


def bandwidth_html(item,source=None,compact=False,include_guide=True):
    m=item.get('metrics') or {}; rows=[]
    for i,v in enumerate(m.get('excerpt_measurements') or [],1):
        rows.append((str(i)+' / '+timestamp(v.get('start_seconds')),f(v.get('range_khz'),2),f(v.get('raw_reach_khz'),2),f(v.get('fm_edge_khz'),2),f(v.get('fm_edge_drop_db'),1),f(v.get('am_edge_khz'),2),f(v.get('am_edge_drop_db'),1),f(v.get('upper_band_db_relative'),1),'Yes' if v.get('broad_high_content') else 'No'))
    source=source or {}; gates=source.get('metrics') or {}; n=m.get('tested_sections') or 0
    summary=[('Measured response',m.get('response_kind') or item.get('result') or 'Unavailable'),('Filter edge / spectral reach (kHz)',f(m.get('estimated_cutoff_khz'))),('Raw reach incl. noise (kHz)',f(m.get('raw_reach_khz'))),('File Nyquist ceiling (kHz)',f(m.get('nyquist_khz'))),('Analysis ceiling (kHz)',f(m.get('frequency_scan_ceiling_khz'))),('FM-compatible edge (kHz)',f(m.get('fm_edge_khz'))),('FM edge drop (dB)',f(m.get('fm_edge_drop_db'),1)),('FM edge persistence',f"{m.get('sharp_sections',0)}/{n}" if n else 'Unavailable'),('AM-compatible edge (kHz)',f(m.get('am_edge_khz'))),('AM edge drop (dB)',f(m.get('am_edge_drop_db'),1)),('AM edge persistence',f"{m.get('am_sharp_sections',0)}/{n}" if n else 'Unavailable'),('Broad 18–20 kHz excerpts',f"{m.get('broad_high_sections',0)}/{n}" if n else 'Unavailable'),('Stored codec',m.get('stored_codec') or 'Unavailable'),('Codec bitrate (kbps)',f(m.get('codec_bitrate_kbps'),0))]
    summary.extend([('Broad 16.5–18 kHz excerpts',f"{m.get('broad_above_fm_sections',0)}/{n}" if n else 'Unavailable'),('16.5–18 kHz level relative to midrange (dB)',f(m.get('above_fm_db_relative'),1)),('Broad 12–14.5 kHz excerpts',f"{m.get('broad_above_12_sections',0)}/{n}" if n else 'Unavailable'),('12–14.5 kHz level relative to midrange (dB)',f(m.get('above_12_db_relative'),1)),('Smooth treble rolloff excerpts',f"{m.get('gradual_rolloff_sections',0)}/{n}" if n else 'Unavailable'),('Spectral slope (dB/kHz)',f(m.get('rolloff_slope_db_per_khz'),2)),('Slope median residual (dB)',f(m.get('rolloff_residual_db'),1))])
    summary.extend([('Declared encoder low-pass (kHz)',f(m.get('encoder_lowpass_khz'))),('Encoder filter source',m.get('encoder_filter_source') or 'No readable declared filter'),('FM edge versus encoder low-pass',gates.get('fm_codec_status') or 'Unavailable')])
    cf=m.get('codec_fingerprint') or {}
    if cf:
        summary.extend([('Codec assessment',cf.get('finding')),('MP3 upper band boundary (kHz)',f(cf.get('sfb21_khz'),3)),('Short frames with edge',f"{cf.get('edge_frames',0)}/{cf.get('usable_frames',0)}"),('Frames with spectral gaps',cf.get('hole_frames')),('Frames with upper-band recovery',cf.get('upper_recovery_frames')),('Median transition width (kHz)',f(cf.get('median_transition_width_khz'))),('Median edge span (kHz)',f(cf.get('median_edge_span_khz')))])
        for ref in cf.get('reference_matches',[]):
            summary.append(('Controlled encoder reference',f"{ref['setting']} / {ref['signal']}: {ref['edge_khz']} kHz, {ref['bitrate_kbps']} kbps"))
    if 'fm_cutoff_qualifies' in gates:summary.append(('FM origin bandwidth test',gates.get('fm_codec_status') or ('FM-compatible' if gates['fm_cutoff_qualifies'] else 'Not established')))
    if 'am_independent_support' in gates:summary.append(('Independent AM reception evidence','Established' if gates['am_independent_support'] else 'Not established'))
    if 'am_cutoff_qualifies' in gates:summary.append(('AM-compatible bandwidth and mono test','Passed' if gates['am_cutoff_qualifies'] else 'Not established'))
    # A single narrow table works on mobile and retains every measured detail.
    measurements=[('Overall',label,value) for label,value in summary]
    labels=('Edge / reach (kHz)','Raw reach (kHz)','FM edge (kHz)','FM drop (dB)','AM edge (kHz)','AM drop (dB)','Upper-band level (dB rel.)','Broad high band')
    for row,v in zip(rows,m.get('excerpt_measurements',[])):
        scope='Excerpt '+row[0]
        measurements.extend((scope,label,value) for label,value in zip(labels,row[1:]))
        if 'short_frames_tested' in v:
            measurements.extend((scope,label,value) for label,value in (
                ('Short frames tested',v.get('short_frames_tested')),('Usable frames',v.get('short_frames_usable')),('Frames with edge',v.get('short_frames_with_edge')),('Median edge (kHz)',f(v.get('short_edge_median_khz'))),('Edge span (kHz)',f(v.get('short_edge_span_khz'))),('Local spectral holes',v.get('local_spectral_holes')),('Frames with gaps',v.get('spectral_hole_frames')),('Upper-band recovery frames',v.get('upper_recovery_frames')),('Transition width (kHz)',f(v.get('transition_width_khz')))))
        for band in v.get('upper_band_character',[]):
            measurements.append((scope,f"{band['low_hz']/1000:g}–{band['high_hz']/1000:g} kHz character",f"{band['character']}; {band['relative_db']:+.1f} dB rel., flatness {band['flatness']:.3f}, IQR {band['level_iqr_db']:.1f} dB, midband correlation {band['mid_correlation']:.3f}"))
        for j,step in enumerate(v.get('filter_steps',[]),1):
            measurements.append((scope,f'Candidate filter step {j}',f"{f(step.get('edge_khz'))} kHz / {f(step.get('drop_db'),1)} dB drop"))
    measurements.extend(('Upper band',label,value) for label,value in [('Noise-like upper-band excerpts',f"{m.get('upper_noise_like_sections',0)}/{n}" if n else 'Unavailable'),('Upper-band flatness',f(m.get('upper_flatness'),3)),('Upper-band level variation (dB)',f(m.get('upper_variation_db'),1)),('Upper/midband energy correlation',f(m.get('upper_mid_correlation'),3))])
    if m.get('speed_reference_ratio'):
        measurements.extend(('Speed-adjusted',label,value) for label,value in [('Corroborated speed ratio',f(m.get('speed_reference_ratio'),5)),('FM edge corrected (kHz)',f(m.get('speed_adjusted_fm_edge_khz'),3)),('AM edge corrected (kHz)',f(m.get('speed_adjusted_am_edge_khz'),3))])
    data=table(('Scope','Measurement','Result'),measurements)
    reference=frequency_guide_html() if include_guide else ''
    conclusion=frequency_conclusion(m,gates,item.get('result'))
    if compact:
        return reference+origin_section(source,'bandwidth','Measured frequency response and broadcast assessment',data,conclusion)
    return reference+heading('Measured frequency response and broadcast assessment','',data+'<p>'+esc(concise_text(conclusion,2,300))+'</p>')


# These explanations describe the actual scoring rules, not an independent model.
TESTS={
 'low_fidelity_composite':('Low-fidelity composite (tentative only)','Repeated noise, restricted or attenuated highs and/or changing channel behaviour can suggest tape. Other media and acoustic or digital processing may imitate these properties. One capped point, never strong identification.'),
 'bandwidth':('Frequency response / channel bandwidth','A steep, repeated 14.5–16 kHz edge may earn 0.5–3.5 tentative FM points even without a pilot; codec ambiguity reduces the weight. A gradual treble decline can weakly favour tape. The guide below explains the measured ranges.'),
 'stationary_upper':('Stationary upper-band noise','A persistent flat 13–15 kHz noise-like shelf can weakly accompany a separately measured steep FM-compatible edge. It cannot establish radio, tape or digital provenance, or musical bandwidth; capped at 0.5 raw points.'),
 'fm_reception':('FM stereo reception noise','Diffuse L−R noise in quiet, correlated passages is a nonspecific clue. Without a strong pilot or decoded RDS it adds no FM origin points. Music mixing, tape and codec effects can mimic it.'),
 'pilot':('FM stereo pilot','A consistent 19 kHz pilot strongly supports FM. With a matching cutoff it earns up to 18 points; without one it earns up to 12. Stable weak near-standard lines and corroborated shifted tones earn limited points; unstable traces do not. A strong near-standard pilot or validated RDS is required for confirmed multiplex evidence; qualifying steep bandwidth alone may earn tentative FM points.'),
 'tv':('TV scanning signals','A stable near-standard scan tone can earn up to 9 points; very faint tones receive only 0.25–0.5 points. Nearby-screen interference is also possible.'),
 'notch':('10 kHz broadcast-filter dip','A qualified two-sided notch must be sufficiently deep, unusually distinct from other dips and persistent. The separate full-recording screen can retain a shallow persistent dip as tentative; the stronger excerpt checks are unchanged. It is not proof of FM or NDR. Rejected dips earn no points.'),
 'rds':('Decoded RDS signal','Repeated validated RDS groups directly identify FM multiplex data (20 points even without an ordinary audio cutoff). Stored tags do not count.'),
 'rotation':('Record rotation','Qualified repeating clicks at standard speeds are strongest. Noise bursts and continuous texture earn at most 1.5 and 1 points respectively before limited agreement support; noise-only rotation remains tentative. Dense event streams require longer, statistically screened runs. Musical onset coincidences and short-impulse characteristics screen for percussion before a fit can support vinyl; rhythm or processing can still imitate repetition.'),
 'mechanical_rotation':('Mechanical repetition — cassette / tape','Repeatable nonstandard noise earns 0.5 points for texture or 1 for matched bursts; competing fits earn 0.5–1 point when otherwise qualified. Clear disc crackle and musical rhythm limit scoring. A reliable BPM subdivision reduces noise-only mechanical points by 75%. A possible roller mechanism, spool drift, matching treble loss, pitch modulation or strong hiss can support tape; raw mechanical points are capped at 5, then limited to the 3-point family budget. These are not proof of a tape mechanism.'),
 'crackle':('Surface crackle','Irregular clicks favour vinyl (1.2, 4 or 7 points by certainty). Tentative crackle earns 2.5–3.5 raw points when quiet-frame texture recurs across excerpts or quiet clicks corroborate it; strong RPM evidence reduces crackle points by 25% to avoid counting the same impulses twice.'),
 'hiss':('Hiss and noise-floor variation','Broadband hiss supports both tape and vinyl. Stable, flat noise in quiet passages earns more weight; flatness near 1 indicates broadband noise, and IQR measures level variation.'),
 'wow':('Wow and flutter','Slow cyclic wow near disc rotation rates gives up to 3.5 vinyl points with click corroboration, or 2 without. Non-disc wow or faster flutter gives up to 3 tape points, plus at most 1.1 for separate faster variation; RMS cents measure typical pitch deviation.'),
 'dropouts':('Whole-sound interruptions','Repeated brief losses favour tape weakly to moderately (up to 2 points); edits and digital interruptions can mimic them.'),
 'treble':('Treble dropouts','Repeated short high-band loss while mid-band sound remains steady favours tape contact problems (up to 3.5 points, with limited short-event corroboration); changes in music can imitate it.'),
 'alignment':('Tape-head alignment','Coherent two-band L/R delay supports tape: 5.5–6 points for varying delay, 1.5–2.5 for fixed delay. Mixing and stereo processing can imitate fixed offsets.'),
 'rumble':('Rumble','Persistent 10–35 Hz energy relative to bass gives weak vinyl support (up to 2 provisional points for repeated subsonic stereo-difference energy); machinery and handling may cause it.'),
 'phase':('AM channel format','Mono with a persistent narrow edge earns at most one AM bandwidth point without independent reception evidence. With corroboration, a 3–5 kHz edge can earn up to five points. Distinct stereo channels count against ordinary AM when the bandwidth is AM-like; ordinary stereo delay and polarity are not scored.'),
 'conflict':('Bounded medium counter-evidence','Measured clean quiet tails or corroborated competing transport signatures can reduce a medium score; independent physical evidence is protected.'),
 'tape_corroboration':('Corroborating tape defects','Two or three distinct mechanical evidence families add raw 2 or 3 points before family limits; similar dropout measurements are grouped.'),
 'am_stereo':('AM stereo identification candidates','Low-frequency stereo-difference lines are candidate clues, not sufficient confirmation of AM stereo.'),
 'am_whistle':('AM whistle / suppression notch','Persistent 9 or 10 kHz tones or two-sided notches weakly corroborate an AM-compatible path.'),
 'pilot_notch':('FM pilot suppression notch','A two-sided dip near 19 kHz can support an FM receiver filter when bandwidth is independently compatible.'),
 'digital_highs':('Programme-like upper frequencies','Wide programme bandwidth is descriptive unless independently corroborated by precise musical lines, rhythm or repeated waveforms.'),
 'digital_floor':('Low measured quiet-band level','Up to 3 digital points for consistently low fixed 4.8–7.4 kHz energy in non-silent quiet passages. Adaptive-band readings and missing measurements earn no digital cleanliness points.'),
 'digital_lines':('Precise musical spectral lines','Multiple sustained resolved tones with very low measured pitch variation support clock-stable production. Clean analogue transfers may preserve these lines.'),
 'digital_repeats':('Repeated musical waveforms','Near-identical broadband attacks at observed onsets can indicate sampled production or repeated edits; analogue copies can retain them.'),
 'digital_rhythm':('Precision of musical timing','Consistent beat grids across excerpts support sequenced or clocked production; not proof of the recording medium.'),
 'digital_stability':('Stable measured reference pitch','Up to 2 digital points for exceptionally stable tracked technical references in multiple excerpts; missing wow measurements do not qualify.'),
 'digital_stereo':('Distinct stereo mix','Up to 1 digital point for low measured cross-channel correlation across multiple bands and balanced channels; this is not a direct crosstalk test.'),
 'digital_filter':('Sharp upper-band filtering','Up to 2 digital points for repeatable steep upper-band filtering in lossless audio; a codec setting or sample-rate limit alone does not qualify. Combined spectral points are capped at 3.'),
 'digital_conflict':('Digital-origin contradictions','Distinct physical or broadcast signatures, or corroborated weaker analogue-compatible measurements, weigh against a direct digital-only path. They do not negate digital production or storage.'),
 'fallback':('Digital fallback','No distinctive evidence means origin undetermined, not a digital master.'),
}
SOURCES=('Vinyl / Record','Cassette / Tape','FM radio','AM radio','TV / Video signal','Digital source')
SHORT=('Vinyl','Tape','FM','AM','TV','Digital')
def test_points(item,test):
    return {name:round(sum(e.get('points',0) for e in entries if e.get('test')==test),2) for name,entries in (item.get('score_contributions') or {}).items()}

def concise_text(value, max_sentences=2, limit=360):
    """Keep complete short sentences; avoid splitting decimal measurements."""
    text=' '.join(str(value or '').split())
    parts=re.split(r'(?<=[.!?])\s+(?=[A-Z])',text)
    text=' '.join(parts[:max_sentences])
    if len(text)>limit:
        text=text[:limit-1].rsplit(' ',1)[0].rstrip(' ,;:')+'…'
    return text


def origin_section(item,test,title,data,conclusion):
    points=test_points(item,test)
    applied='; '.join(f'{name} {v:+.2f}' for name,v in points.items() if v) or '0 points'
    entries=[(name,e) for name,es in (item.get('score_contributions') or {}).items() for e in es if e.get('test')==test and e.get('points')]
    supported=[name for name,v in points.items() if v>0]
    opposed=[name for name,v in points.items() if v<0]
    weak=bool(entries and all(e.get('strength')=='weak' for _,e in entries if e['points']>0) and supported)
    if supported or opposed:
        # Prefer actual applied scoring reasons to generic detector instructions.
        # Show one short reason for the main positive and one for a conflict.
        pos=sorted((e for _,e in entries if e['points']>0),key=lambda e:-e['points'])
        neg=sorted((e for _,e in entries if e['points']<0),key=lambda e:e['points'])
        chosen=pos[:1]+neg[:1] if neg else pos[:2]
        interpretation=' '.join(dict.fromkeys(concise_text(e.get('reason'),1,220).rstrip('.')+'.' for e in chosen))
        finding=('Tentative support' if weak else 'Supports')+' '+', '.join(supported) if supported else ''
        if opposed:finding+=('; ' if finding else '')+'Weighs against '+', '.join(opposed)
    else:
        interpretation=concise_text(conclusion,2,300) or 'No qualifying measurement.'
        finding='No additional points' if test=='pilot' and (item.get('metrics') or {}).get('rds_validated') else 'Neutral / insufficient evidence'
    return ('<div class="ac-data-section ac-origin-'+('positive' if supported else 'negative' if opposed else 'nil')+'" data-origin-test="'+esc(test)+'"><div class="ac-measure-head">'+esc(title)+'</div><p><strong>Interpretation:</strong> '+esc(interpretation)+'</p>'+data+'<div class="ac-origin-score">'+esc(finding)+'</div><p class="ac-applied-weight"><strong>Applied weight: '+esc(applied)+'.</strong></p></div>')


def finding_data(item):
    notes=item.get('observations') or []
    # Scalar readings not captured in the per-excerpt observations stay visible.
    metrics=item.get('metrics') or {}
    vals=[(k.replace('_',' '),f(v,3) if isinstance(v,(float,int)) and not isinstance(v,bool) else str(v)) for k,v in metrics.items() if isinstance(v,(str,int,float,bool)) and v is not None]
    return table(('Measurement','Value'),vals+[(f'Observation {i+1}',n) for i,n in enumerate(notes[:12])])

def origin_group(title,content):
    return '<div class="ac-origin-group"><h4 class="ac-origin-group-title">'+esc(title)+'</h4>'+content+'</div>' if content else ''


def origin_details(item, frequency_graphs="", *, nested=False):
    findings=item.get('test_findings') or {}
    def measured_section(test,key):
        measured=findings.get(key) or {}
        if test=='rds':
            metrics={k:v for k,v in (measured.get('metrics') or {}).items() if k!='tagged_rds_fields'}
            groups=metrics.get('rds_groups',0)
            result=(f'{groups} validated RDS groups decoded' if groups and measured.get('decoded') else
                    'Multiplex not measurable' if measured.get('certainty')=='Not measurable' or measured.get('result')=='RDS tags only' else
                    'No validated RDS groups decoded')
            return origin_section(item,test,TESTS[test][0],finding_data({'metrics':metrics}),result)
        return origin_section(item,test,TESTS[test][0],finding_data(measured),str(measured.get('result') or 'No detailed measurement saved')+' ('+str({'Possible':'Likely','High':'Clear','Strong':'Clear'}.get(measured.get('certainty'),measured.get('certainty') or 'unavailable'))+')')
    sections=[]
    def add(test,group,markup):
        if markup:sections.append((test,group,markup))
    add('bandwidth','Frequency response — FM, AM and tape',frequency_graphs+bandwidth_html(item.get('frequency_clue') or {},source=item,compact=True,include_guide=not nested))
    shelf=((item.get('frequency_clue') or {}).get('metrics') or {}).get('stationary_upper_screen') or {}
    if shelf:
        sd=table(('Measurement','Value'),[("Tested five-second blocks",shelf.get('tested_blocks')),('Usable blocks',shelf.get('usable_blocks')),('Matching blocks',shelf.get('matching_blocks')),('13–15 kHz spectral flatness',f(shelf.get('flatness'),3)),('Level spread (dB, 90th–10th percentile)',f(shelf.get('level_spread_db'),2)),('500–3000 Hz programme spread (dB)',f(shelf.get('mid_spread_db'),2)),('Upper/mid-band correlation',f(shelf.get('mid_correlation'),3))])
        add('stationary_upper','Frequency response — noise versus programme',origin_section(item,'stationary_upper',TESTS['stationary_upper'][0],sd,'Stationary noise-like shelf; not a medium-specific measurement' if shelf.get('qualified') else 'No qualifying stationary upper-band shelf'))
    reception=findings.get('FM stereo reception') or {}
    reception_data=finding_data(reception)+table(('Excerpt','Frames tested','Quiet correlated frames','Noise candidates','High-band L−R / L+R (dB)','Mid-band L−R / L+R (dB)','Side flatness','Side ratio variation (dB)','8–14 kHz side/mid (dB)'),[(i+1,v.get('tested_frames'),v.get('eligible_frames'),v.get('candidate_frames'),f(v.get('median_side_mid_high_db')),f(v.get('median_side_mid_low_db')),f(v.get('median_side_flatness'),3),f(v.get('side_ratio_spread_db')),f(v.get('upper_side_mid_db'))) for i,v in enumerate(reception.get('excerpt_measurements') or [])])
    upper=[(i+1,v['upper_reception']) for i,v in enumerate(reception.get('excerpt_measurements') or []) if v.get('upper_reception')]
    if upper:reception_data+=heading('Upper-band stereo noise','Diffuse stereo-difference noise rising across 8-14 kHz; not specific to reception. Weak corroboration only.',table(('Excerpt','Eligible frames','Matching frames','Side/mid by band (dB)','Candidate'),[(i,v.get('eligible_frames'),v.get('matching_frames'),', '.join(str(q) for q in v.get('band_side_mid_db',[])),'Yes' if v.get('candidate') else 'No') for i,v in upper]))
    blend=[(i+1,v['stereo_blend']) for i,v in enumerate(reception.get('excerpt_measurements') or []) if v.get('stereo_blend')]
    if blend:reception_data+=heading('Experimental receiver stereo blend','Coincident stereo and treble changes during stable mid-band sound; musical production can imitate this. No independent points.',table(('Excerpt','Eligible transitions','Coincident changes','Candidate'),[(i,v.get('eligible_transitions'),v.get('coincident_changes'),'Yes' if v.get('candidate') else 'No') for i,v in blend]))
    for test,key in [('pilot','FM stereo pilot'),('notch','NDR-style 10 kHz dip'),('rds','RDS / RadioText')]:
        add(test,'Tests supporting FM radio',measured_section(test,key))
    add('fm_reception','Tests supporting FM radio',origin_section(item,'fm_reception',TESTS['fm_reception'][0],reception_data,reception.get('result') or 'Not measurable'))
    stereo=findings.get('Stereo format') or item.get('channel_format') or {}
    features=(item.get('spectral_fingerprints') or {}).get('known',[])
    def related(test,values):
        return origin_section(item,test,TESTS[test][0],fingerprint_table(values),f'{len(values)} persistent candidate(s)' if values else 'No qualifying candidate')
    add('pilot_notch','FM receiver-filter evidence',related('pilot_notch',[v for v in features if v.get('type')=='notch' and v.get('nominal_hz')==19000]))
    add('phase','Tests supporting AM radio',origin_section(item,'phase',TESTS['phase'][0],finding_data(stereo),str(stereo.get('result') or 'Unavailable')))
    add('am_stereo','Tests supporting AM radio',related('am_stereo',[v for v in features if v.get('nominal_hz') in (5,10,15,25) and v.get('channel')=='L-R']))
    add('am_whistle','Tests supporting AM radio',related('am_whistle',[v for v in features if v.get('nominal_hz') in (9000,10000)]))
    add('tv','Tests supporting TV / video',measured_section('tv','Radio / TV signals'))
    wear=item.get('analog_wear') or {}; rot=item.get('rotation_evidence') or {}
    if rot:add('rotation','Tests supporting vinyl',origin_section(item,'rotation','Record rotation',rotation_html(rot,compact=True),str(rotation_display(rot)[0] or 'No pattern')+(' — tentative fit' if rot.get('display_only_guess') else '')))
    mech=rot.get('mechanical_interpretation') or {}
    mechanical_entries=[v for v in (item.get('score_contributions') or {}).get('Cassette / Tape',[]) if v.get('test')=='mechanical_rotation']
    mech_data=table(('Candidate RPM','Matched excerpts'),[(f(v.get('rpm'))+' RPM',f"{int(v.get('matched',0))}/{int(v.get('tested',0))}") for v in mech.get('cassette_visual_candidates',[])])
    if mech.get('measured_rpm') is not None:
        mech_data=table(('Measurement','Value'),[('Measured repetition',f(mech['measured_rpm'])+' RPM'),('Close standard record speed','Yes' if mech.get('standard_rpm') else 'No'),('Qualified repeated noise','Yes' if mech.get('qualified_noise_repetition') else 'No'),('Matching treble losses',mech.get('periodic_treble_losses',0)),('Matching pitch modulation','Yes' if mech.get('pitch_match') else 'No')])+mech_data
    add('mechanical_rotation','Tests supporting cassette / tape',origin_section(item,'mechanical_rotation',TESTS['mechanical_rotation'][0],mech_data,'Possible tape-mechanism evidence' if mechanical_entries else 'No qualifying tape-mechanism support'))
    analog_sections={}
    analog_html(wear,include_scores=False,origin=item,sections_out=analog_sections)
    for test in ('crackle','rumble','hiss','alignment','dropouts','treble','wow'):
        group='Tests supporting vinyl' if test in ('crackle','rumble') else 'Tests distinguishing vinyl and tape' if test=='wow' else 'Tests supporting cassette / tape'
        add(test,group,analog_sections.get(test,''))
    if any(test_points(item,'tape_corroboration').values()):
        add('tape_corroboration','Corroborating tape characteristics',origin_section(item,'tape_corroboration',TESTS['tape_corroboration'][0],table(('Evidence',),[(v['reason'],) for v in (item.get('score_contributions') or {}).get('Cassette / Tape',[]) if v.get('test')=='tape_corroboration']),'Independent mechanical effects agree'))
    digital=item.get('digital_evidence') or {}
    for v in digital.get('checks',[]):
        test=v['test'];add(test,'Tests supporting digital',origin_section(item,test,TESTS[test][0],table(('Measured evidence','Finding'),[(v['measurement'],'Qualifies' if v['qualified'] else 'Weak candidate' if v.get('applied_points',0)>0 else 'Insufficient evidence')]),'Measured digital-compatible property' if v['qualified'] else 'Below full-strength threshold' if v.get('applied_points',0)>0 else 'Insufficient qualifying digital evidence'))
    # Never omit a scored test because its optional measurement payload is absent.
    shown={t for t,_,_ in sections}
    for test in dict.fromkeys(v.get('test') for entries in (item.get('score_contributions') or {}).values() for v in entries if v.get('points')):
        if test in shown:continue
        if test not in TESTS:continue
        data=table(('Source','Points','Reason'),[(name,f"{v['points']:+.2f}",v['reason']) for name,entries in (item.get('score_contributions') or {}).items() for v in entries if v.get('test')==test])
        add(test,'Other applied scoring evidence',origin_section(item,test,TESTS[test][0],data,'Applied scoring contribution'))
    # Classify by actual applied points, not by a detector's positive label.
    # A test can support one origin while opposing another; preserve both.
    def tier(test):
        pts=test_points(item,test).values()
        return 0 if any(v>0 for v in pts) else 1 if any(v<0 for v in pts) else 2
    out=''
    for index,title in enumerate(('Positive findings — points awarded','Contrary findings — points deducted','NIL findings — no points awarded')):
        entries=[(t,g,m) for t,g,m in sections if tier(t)==index]
        if not entries:continue
        entries.sort(key=lambda v:-sum(max(0,p) if index==0 else abs(min(0,p)) for p in test_points(item,v[0]).values()))
        content=''.join('<div class="ac-origin-test-group">'+esc(g)+'</div>'+m for t,g,m in entries)
        if nested:
            # Each test appears once, even when its points support one source and
            # oppose another. The collapsed label exposes the actual net weight.
            tests=[]
            for test,group,markup in entries:
                label=TESTS.get(test,(test,))[0]
                scores='; '.join(f'{name} {v:+.2f}' for name,v in test_points(item,test).items() if v) or '0 points'
                tests.append('<details class="ac-origin-test"><summary>'+esc(label)+' — '+esc(scores)+'</summary><div class="ac-origin-test-group">'+esc(group)+'</div>'+markup+'</details>')
            out+='<details class="ac-origin-evidence-group"><summary>'+esc(title)+f' ({len(entries)})</summary>'+''.join(tests)+'</details>'
        elif index==2:
            out+='<details class="ac-origin-nil-group"><summary>'+esc(title)+f' ({len(entries)})</summary>'+content+'</details>'
        else:out+=origin_group(title,content)

    notes=(wear.get("analog_measurements") or {}).get("transport_notes") or []
    if notes:out+=heading("Tentative transport clues","These comparisons add no origin points.",table(("Observation",),[(n,) for n in notes]))
    quality=item.get('signal_quality') or {}
    if quality and not nested:
        m=quality.get('metrics') or {}
        data=table(('Measurement','Result'),[
            ('Near-full-scale samples',f(m.get('near_full_scale_percent'),4)+' %' if m.get('near_full_scale_percent') is not None else 'Unavailable'),
            ('Exact decoded silence',f(m.get('exact_silence_seconds'),2)+' s' if m.get('exact_silence_seconds') is not None else 'Unavailable'),
            ('Bass side / mid (40–150 Hz)',f(m.get('bass_side_mid_db'),1)+' dB' if m.get('bass_side_mid_db') is not None else 'Unavailable')])
        quality_body=data+'<p>'+esc(quality.get('detail') or quality.get('result') or '')+'</p><p>Descriptive measurements only; no additional origin points.</p>'
        out+=('<details class="ac-origin-evidence-group"><summary>Additional signal checks (no points)</summary>'+quality_body+'</details>') if nested else origin_group('Additional signal checks',quality_body)
    return out

def origin_score_chart(item):
    """Diverging applied-support chart, with common scale and explicit net."""
    totals=(item.get('metrics') or {}).get('clue_scores') or {}
    if not totals:return ''
    contributions=item.get('score_contributions') or {}
    rows=[]
    for name,net in sorted(totals.items(),key=lambda kv:-kv[1]):
        entries=contributions.get(name,[])
        pos=round(sum(e['points'] for e in entries if e['points']>0),2)
        neg=round(-sum(e['points'] for e in entries if e['points']<0),2)
        # Legacy saved analyses may have only net totals. Do not invent a breakdown.
        known=abs(pos-neg-net)<.011
        rows.append((name,float(net),pos if known else max(0.,net),neg if known else max(0.,-net),known))
    scale=max(1.,max(max(p,n) for _,_,p,n,_ in rows))
    out=['<div class="ac-source-scores"><strong>All origin scores:</strong><div class="ac-score-key"><span class="ac-score-minus">Deductions (−)</span><span class="ac-score-plus">Support (+)</span></div>']
    for name,net,pos,neg,known in rows:
        label=f'{name}: support +{pos:.2f}, deductions −{neg:.2f}, net {net:+.2f}' if known else f'{name}: net {net:+.2f}; breakdown unavailable'
        l=154*neg/scale;r=154*pos/scale
        out.append('<div class="ac-score-row"><div class="ac-score-label"><span>'+esc(name)+'</span><strong>'+f'{net:+.2f}'+'</strong></div>')
        out.append('<svg viewBox="0 0 320 14" width="100%" role="img" aria-label="'+esc(label)+'"><path d="M160 0 V14" stroke="currentColor" stroke-width="0.7" fill="none"/>')
        if l:out.append(f'<path d="M{160-l:.3f} 2 H160 V12 H{160-l:.3f} Z" fill="'+('#B64F53' if known else '#84929E')+'"/>')
        if r:out.append(f'<path d="M160 2 H{160+r:.3f} V12 H160 Z" fill="'+('#25815F' if known else '#84929E')+'"/>')
        out.append('</svg><div class="ac-score-values">'+(f'<span>−{neg:.2f}</span><span>+{pos:.2f}</span>' if known else '<span>Net only</span>')+'</div></div>')
    return ''.join(out)+'</div>'


def origin_totals(item):
    contrib=item.get('score_contributions') or {}; totals=(item.get('metrics') or {}).get('clue_scores') or {}
    if not totals:return score_table(contrib)
    rows=[]
    for test,(label,_) in TESTS.items():
        pts=test_points(item,test)
        if test in ('conflict','fallback','phase') and not any(pts.values()):continue
        rows.append((label,*[f'{pts.get(name,0):+.2f}' if pts.get(name,0) else '0' for name in SOURCES]))
    rows.sort(key=lambda row: (0 if any(v.startswith('+') for v in row[1:]) else 1 if any(v.startswith('-') for v in row[1:]) else 2, -sum(abs(float(v)) for v in row[1:])))
    rows.append(('SUPPORT',*[f'{sum(e.get("points",0) for e in contrib.get(name,[]) if e.get("points",0)>0):+.2f}' for name in SOURCES]))
    rows.append(('DEDUCTIONS',*[f'{sum(e.get("points",0) for e in contrib.get(name,[]) if e.get("points",0)<0):+.2f}' for name in SOURCES]))
    rows.append(('TOTAL',*[f'{totals.get(name,0):.2f}' for name in SOURCES]))
    rank=sorted(totals,key=lambda name:-totals[name]); winning=(item.get('metrics') or {}).get('source_rank') or (rank[0] if rank else 'Unresolved')
    stages=item.get('supported_stages') or []
    result='; '.join(f"{v['source']} ({v['score']:.2f} points; {v.get('certainty','estimate').lower()})" for v in stages) or ('Origin undetermined' if winning=='Unknown' else winning)
    if item.get('competing_origins'):
        result+=' or '+ ' or '.join(f"{v['source']} ({v['score']:.2f} points; tentative alternative)" for v in item['competing_origins'])
    # Explicitly surface score adjustments and fallback when active.
    adjustments=[]
    for name,entries in contrib.items():
        for e in entries:
            if e.get('points',0)<0 or e.get('test')=='fallback':
                adjustments.append((name,e.get('test'),f"{e['points']:+.2f}",e.get('reason','')))
    buckets=item.get('evidence_buckets') or {}
    bucket_html=''
    if buckets:
        names=list(next(iter(buckets.values())))
        rows_b=[]
        for family in names:
            cells=[]
            for source in SOURCES:
                b=buckets.get(source,{}).get(family,{})
                cap=b.get('budget',0);pos=b.get('positive',0);neg=b.get('negative',0);raw=b.get('raw_positive',0)
                cell=f'{pos:g} / {cap:g}' if cap else '—'
                if raw>pos:cell+=f' (raw {raw:g})'
                if neg:cell+=f' ({neg:+g})'
                cells.append(cell)
            rows_b.append((family,*cells))
        bucket_html=heading('Evidence-family balance','Applied positive points / family budget; deductions in parentheses. Strong FM fingerprints may exceed the ordinary 12-point total.',table(('Evidence family',*SHORT),rows_b))
    return heading('Final weightings and conclusion','Positive supports, negative opposes, zero is neutral.',bucket_html+table(('Test',*SHORT),rows)+table(('Source','Adjustment','Points','Reason'),adjustments)+'<p><strong>Conclusion:</strong> '+esc(result)+'. '+esc('Competing medium interpretations are alternatives, not separate recording stages.' if item.get('competing_origins') else 'Multiple origins may coexist; each has its own confidence grade.' if len(stages)>1 else 'No origin is established.' if winning=='Unknown' else 'Highest-scoring interpretation: '+winning+'.')+'</p>')

def speed_html(item):
    tests=item.get('speed_tests') or []
    rows=[]
    for t in tests:
        rows.append((t['kind'],t['evidence'],f"{t['speed_error_percent']:+.3f}%",f"{t['correction_percent']:+.3f}%",
                     f"{t.get('applied_weight',0):g} / {t.get('weight',0):g}",t.get('use','Comparison only')))
    for basis,label in [('technical_reference','Technical frequency references'),('record_rotation','Record rotation'),('musical_pitch','Musical tuning (A440)')]:
        if not any(t.get('basis')==basis for t in tests):rows.append((label,'No qualifying measurement','—','—','0','Unavailable'))
    m=item.get('metrics') or {}
    totals=table(('Winning evidence points','Best separate alternative'),[(f(m.get('support_weight'),2),f(m.get('alternative_weight'),2))]) if tests else ''
    q=item.get('shifted_disc_candidate') or {}
    conditional=heading('Conditional off-speed record hypothesis',
        f"Measured {q['rpm']:.2f} RPM noise period; if originally {q['nominal']:.2f} RPM, speed is {q['speed_error_percent']:+.2f}% and rate correction is {q['correction_percent']:+.2f}%. Predicted tuning agrees within {q['pitch_difference_cents']:.1f} cents modulo semitones. This is a hypothesis, not a validated rotation or an independent speed reference; original musical tuning is unknown.") if q else ''
    return conditional+'<div class="ac-data-section"><div class="ac-measure-head">Weighted playback-speed tests</div><p>Qualified FM pilot, electrical hum, TV and mechanical timing references take priority. Musical tuning is a fallback only; otherwise it has zero applied weight and does not affect confidence.</p>'+table(('Test','Measured evidence','Speed deviation','Rate correction','Used / available points','Use'),rows)+totals+'<p>Only the selected, qualifying hum family is eligible. Reliable recurring disc clicks receive the highest individual weight. Agreeing physical references increase confidence; conflicting offsets are not averaged. All rate corrections assume the measured reference was introduced before the speed change.</p></div>'


def fingerprint_table(values):
    return table(('Feature','Frequency (Hz)','Channel','Frames','Prominence/depth (dB)','Level (dBFS)','Span (Hz)','Possible significance'),[(v.get('type'),f(v.get('frequency_hz'),3),v.get('channel'),f"{v.get('frames')}/{v.get('tested_frames')}",f(v.get('prominence_db'),1),f(v.get('level_dbfs'),1),f(v.get('frequency_span_hz'),3),v.get('interpretation')) for v in values])

def fingerprint_html(item,category='other'):
    known=item.get('known') or []; unknown=item.get('unidentified') or []
    if category=='electrical':
        values=[v for v in known if v.get('nominal_hz') in (50,60,100,120)]
        title='Hum harmonics and suppression notches'
    elif category=='broadcast':
        values=[v for v in known if v.get('nominal_hz') not in (50,60,100,120)]
        title='Known broadcast-frequency candidates'
    else:
        values=unknown;title='Unidentified recurring tones and dips'
    m=item.get('metrics') or {}
    extra=''
    if category=='other':
        extra=heading('Persistent low-frequency equipment candidates','Stable 16–90 Hz lines can come from electrical interference, motors, music or other equipment. These measurements do not identify a medium.',table(('Excerpt start','Frequency (Hz)','Frames','Prominence (dB)','Relative level (dB)','Mains-like'),[(timestamp(sec.get('start')),f(v.get('frequency_hz'),2),f"{v.get('frames')}/{v.get('tested_frames')}",f(v.get('prominence_db'),1),f(v.get('relative_db'),1),'Yes' if v.get('mains_like') else 'No') for sec in item.get('low_frequency_lines',[]) for v in sec.get('lines',[])])) if item.get('low_frequency_lines') else ''
    return heading(title,f"Scanned {m.get('scanned_seconds',0):.1f} seconds at {m.get('scan_rate_hz',0):,} Hz; {m.get('tested_frames',0)} usable spectral frames. Narrow features must recur across frames. Frequency matches are not verified station or device identities.",fingerprint_table(values) or '<p>No persistent features met the screening threshold.</p>')+extra


def other_findings_html(quality, fingerprints):
    """Readable measured findings with scope and units; no origin points."""
    q=quality or {}; m=q.get('metrics') or {}; fingerprints=fingerprints or {}
    near=m.get('near_full_scale_percent')
    silence=m.get('exact_silence_seconds')
    bass=m.get('bass_side_mid_db')
    readings=[]
    def number(v):return isinstance(v,(float,int)) and not isinstance(v,bool) and math.isfinite(v)
    if number(near):
        reading=f(near,4)+'% of samples'
        meaning=('No near-maximum samples observed in the measured excerpts.' if near==0 else 'Some samples approach full scale. Loud mastering or clipping is possible; this is not a clipping count or proof of digital origin.')
    else:reading,meaning='Not measurable','No usable near-maximum-level measurement.'
    readings.append(('Near-maximum audio level',reading,meaning))
    if number(silence):
        reading=f(silence,2)+' seconds total'
        if number(m.get('exact_silence_percent')):reading+=' ('+f(m['exact_silence_percent'],3)+'%)'
        meaning=('No completely silent 20 ms blocks found in the sampled audio.' if silence==0 else 'Decoded samples were exactly zero in these 20 ms blocks, possibly from edits, pauses or noise gating. This does not identify the original medium.')
    else:reading,meaning='Not measurable','No usable decoded-silence measurement.'
    readings.append(('Exact silence',reading,meaning))
    if number(bass):
        reading=f(bass,1)+' dB (difference vs. shared bass)'
        meaning=('Bass is strongly centred (left and right are similar).' if bass<=-15 else 'Bass contains substantial left/right differences.' if bass>=0 else 'Bass is not completely centred; some left/right differences are present.')
        meaning+=' Mixing, mono bass mastering, turntable rumble and channel phase can affect this.'
    else:reading,meaning='Not measurable','Requires usable stereo low-frequency audio; mono or insufficient bass cannot be compared.'
    readings.append(('Bass stereo balance (40–150 Hz)',reading,meaning))
    # Stack readings rather than use a wide table so the main findings stay
    # easy to read on a phone.
    body=''.join('<div class="ac-data-section"><div class="ac-measure-head">'+esc(label)+'</div><p><strong>'+esc(value)+'</strong> — '+esc(meaning)+'</p></div>' for label,value,meaning in readings)
    unidentified=fingerprints.get('unidentified') or []
    tones=sum(v.get('type')=='tone' for v in unidentified)
    dips=sum(v.get('type')=='notch' for v in unidentified)
    lf=fingerprints.get('low_frequency_lines') or []
    lf_count=sum(len(sec.get('lines') or []) for sec in lf)
    fm=fingerprints.get('metrics') or {}
    scanned=number(fm.get('tested_frames')) and fm['tested_frames']>0
    if scanned:
        summary=f'{tones} recurring unidentified tone(s), {dips} recurring unidentified dip(s).'
        if len(unidentified)!=tones+dips:summary+=f' {len(unidentified)-tones-dips} other unidentified feature(s).'
        if lf_count:summary+=f' {lf_count} low-frequency line observation(s) across sampled excerpts.'
        if not unidentified and not lf_count:summary='No additional recurring tones, dips or low-frequency lines met the screening thresholds.'
    elif unidentified or lf_count:summary=f'{len(unidentified)} unidentified recurring feature(s) and {lf_count} low-frequency line observation(s).'
    else:summary='No usable spectral screening results are available.'
    body+='<div class="ac-data-section"><div class="ac-measure-head">Recurring tones, dips &amp; equipment noise</div><p><strong>'+esc(summary)+'</strong> A tone is a narrow recurring peak; a dip is a narrow recurring loss of energy. Either can reflect interference, filtering, production or equipment. The measured frequency alone does not identify a device or origin.</p>'
    if fingerprints:
        body+='<details><summary>Frequency readings &amp; persistence</summary><p>Prominence/depth is the difference from neighbouring frequencies; level (dBFS) is relative to digital full scale, not loudness. Frames shows how often the feature recurred; span describes how far its frequency varied.</p>'+fingerprint_html(fingerprints,'other')+'</details>'
    body+='</div><p>These are descriptive checks, not additional votes for a recording origin. Audio-level, silence and bass readings cover the sampled excerpts.</p>'
    return '<section class="ac-card ac-feature ac-other-findings"><div class="ac-top"><span class="ac-icon">&#8766;</span><span class="ac-label">Signal characteristics &amp; recurring frequencies</span></div>'+body+'</section>'


def mains_comb_html(item):
    m=item.get('metrics') or {}
    if m.get('method')!='full-file harmonic comb':return ''
    families=m.get('families') or []
    rows=[]
    for fam in families:
        base=fam['base_hz']; n=fam.get('tested_blocks',0)
        rows.append((f'{base} Hz family',f(fam.get('score'),2),f(fam.get('fundamental_hz'),3) if fam.get('score',0)>0 else 'Not established',fam.get('channel','Unavailable'),f"{fam.get('coherent_sections',0)}/{n}",f"{fam.get('strong_harmonics',0)} / {fam.get('recurring_harmonics',0)}"))
    harmonic_rows=[]
    for fam in families:
        for h in fam.get('harmonics',[]):
            harmonic_rows.append((f"{fam['base_hz']} Hz × {h['harmonic']}",f(h.get('frequency_hz'),3),f(h.get('comb_frequency_hz'),3),f(h.get('prominence_db'),1),f"{h['matching_blocks']}/{fam['tested_blocks']}",'Strong line' if h['strong'] else 'Weak candidate'))
    msg=(f"Scanned {m.get('scanned_seconds',0):.2f} seconds in {m.get('block_count',0)} non-overlapping blocks ({m.get('block_seconds',0):.2f} s each; FFT bin spacing {m.get('fft_resolution_hz',0):.3f} Hz). "
         'The comb score compares recurring narrow energy at a shared frequency spacing with nearby off-family spacings; it is an evidence index, not a probability. Shared 300/600 Hz harmonics are excluded. A fitted comb is not itself a measured fundamental.')
    if any(a.get('internal_conflict') for a in families):msg+=' Competing roots within a family prevent confirmation.'
    msg+=(' Qualified for the existing speed-reference check.' if m.get('speed_reference_eligible') else ' Not used as an electrical playback-speed reference.')
    return heading('Whole-recording harmonic comparison',msg,table(('Family','Evidence index','Fitted root (Hz)','Channel','Coherent blocks','Strong / recurring lines'),rows)+table(('Harmonic','Measured peak (Hz)','Comb position (Hz)','Median prominence (dB)','Blocks ≥3 dB','Assessment'),harmonic_rows))


def plain_finding_reason(key,item,default):
    """Lead every Why with a short, file-specific interpretation, not a method lecture."""
    m=item.get('metrics') or {}; detail=item.get('detail') or default
    state=item.get('certainty'); positive=state in ('High','Strong','Possible','Tentative')
    if key=='Likely audio source':
        stages=item.get('supported_stages') or []
        if not stages:return 'No origin has enough distinctive support to be selected. The measured positive and negative clues below may still help narrow the possibilities.'
        descriptions={'rotation':'repeating disc-like timing','crackle':'surface impulses and crackle','pilot':'a pilot-like narrow tone','notch':'a narrow broadcast-compatible filter gap','bandwidth':'the measured frequency cutoff','alignment':'channel timing differences','mechanical_rotation':'repeating mechanical noise','hiss':'background noise','wow':'pitch instability','dropout':'brief signal losses','fm_reception':'stereo reception-like noise','stationary_upper':'a stationary upper-frequency noise shelf','rds':'decoded broadcast information','digital_rhythm':'precise musical timing','digital_filter':'filtering compatible with digital processing','tv':'a television scan-frequency tone','surface_scan':'distributed surface crackle','low_fidelity_composite':'combined recording defects'}
        parts=[]
        for a in stages[:3]:
            source=a.get('source','Origin'); entries=sorted((e for e in (item.get('score_contributions') or {}).get(source,[]) if e.get('points',0)>0),key=lambda e:-e['points'])
            phrases=list(dict.fromkeys(descriptions.get(e.get('test'),TESTS.get(e.get('test'),('measured signal evidence',))[0].lower()) for e in entries))[:2]
            parts.append(f"{a.get('certainty','Tentative')} {source} is supported by "+' and '.join(phrases or ['the measured evidence']))
        reason='; '.join(parts)+'.'
        if item.get('competing_origins'):return reason+' Closely matched alternatives are not confirmed separate recording stages.'
        return reason+(' Several recording stages may coexist.' if len(stages)>1 else ' The score is an evidence weight, not proof of the original medium.')
    if key=='Likely power system':return concise_text(detail,2,390)
    if key=='NDR-style 10 kHz dip':
        hz=m.get('notch_median_hz') or m.get('notch_candidate_hz'); depth=m.get('notch_depth_db')
        if hz is not None and depth is not None:return f"A narrow reduction in sound near {hz:,.0f} Hz measures {depth:.1f} dB below nearby frequencies. "+('It is consistent with a broadcast filter, but does not identify a station.' if positive else 'It did not meet the required persistence or depth checks.')
        return 'No sufficiently repeatable narrow 10 kHz gap was established. Filtering or limited bandwidth can prevent this test.'
    if key=='FM stereo pilot':
        hz=m.get('measured_hz'); prom=m.get('prominence_db')
        if hz is not None and positive:return f"A narrow tone near {hz:,.2f} Hz "+(f"stands {prom:.1f} dB above nearby frequencies. " if prom is not None else 'was measured. ')+('It is compatible with the FM stereo pilot, but is not verified.' if state=='Tentative' or 'shifted' in str(item.get('result','')).lower() else 'Its frequency and persistence support the FM pilot interpretation.')
        return 'No qualified 19 kHz pilot was established. Receiver filtering or a later low-bandwidth copy can remove this tone.'
    if key=='Audio bandwidth':
        reach=m.get('estimated_cutoff_khz'); kind=m.get('response_kind')
        return (f'The measured filter edge or usable frequency reach is approximately {reach:.2f} kHz. ' if isinstance(reach,(int,float)) else 'No reliable frequency edge was measured. ')+(f'{kind}; compare the encoder and broadcast clues below.' if kind else 'A cutoff alone cannot identify the recording medium.')
    if key=='Analog wear / transport':return (f"The measured wear and transport clues give record {f(m.get('record_score'),2)} points and tape {f(m.get('tape_score'),2)} points. " if m.get('record_score') is not None and m.get('tape_score') is not None else '')+concise_text(detail,1,210)
    if key=='Vinyl rotation':return concise_text(detail,2,360) or 'No reliable rotation pattern was measured.'
    if key in ('Stereo / phase','Disc surface noise','Background hiss','Possible tape dropouts','Pitch / musical tuning','Radio / TV signals','Wow and flutter','Digital file history','Embedded metadata','RDS / RadioText'):
        return concise_text(default,2,380)
    return concise_text(detail,2,380) or 'No reliable measurement was available for this test.'


def phase_delay_text(q):
    if not q:return 'Unavailable'
    status=q.get('status')
    return {'stable':'Stable offset','varying':'Varying offset','aligned':'No substantial offset',
            'uncertain':'Small or inconsistent offset','unmeasurable':'Not reliably measurable'}.get(status,'Unavailable')


def phase_delay_html(q):
    """Evidence for the independent descriptive phase fit. No added points."""
    if not q:return ''
    title=phase_delay_text(q)
    n=q.get('qualified_sections',0)
    body='<p><strong>'+esc(title)+'</strong> · '+esc(str(q.get('accepted',0)))+' of '+esc(str(q.get('tested',0)))+' one-second frames accepted; '+esc(str(n))+' qualifying excerpt(s).</p>'
    if q.get('median_ms') is not None:
        m=q['median_ms']
        direction='left follows right' if m>0 else 'right follows left' if m<0 else 'no median offset'
        body+='<p>Median '+f(m,3)+' ms ('+direction+'); central 80% of accepted delays '+f(q.get('p10_ms'),3)+' to '+f(q.get('p90_ms'),3)+' ms. '+('Only one excerpt qualified; this is a local observation. ' if n==1 else '')+'Median coherence '+f(q.get('coherence'),3)+' (0–1); typical worst-band phase-fit residual '+f(q.get('phase_error_deg'),1)+'°.</p>'
        if q.get('polarity')==-1:body+='<p>Shared audio fits opposite polarity in addition to the measured shift; this is not an ordinary time shift alone.</p>'
        if q['status']=='varying':
            body+='<p>Changing interchannel delay can be consistent with tape-head alignment or tape movement. Changing stereo effects, microphone geometry and varying mixtures of shared sounds can also produce this pattern.</p>'
        elif q['status']=='stable':
            body+='<p>A fixed delay can originate in tape-head alignment, stereo processing, microphone spacing or electronic channel skew. It does not distinguish these causes.</p>'
        else:
            body+='<p>No clearly established substantial fixed shift. This does not rule out tape or another analogue stage.</p>'
        # Phase angle is calculated from fitted delay, not independently measured
        # at the indicated frequencies. Display the unwrapped phase difference.
        body+='<p>Equivalent delay-induced phase difference (left minus right, not wrapped): 1 kHz '+f(-360*m,1)+'°; 5 kHz '+f(-1800*m,1)+'°. Polarity inversion is separate.</p>'
    else:
        body+='<p>'+esc(q.get('reason') or 'No usable phase fit was established.')+'</p>'
    body+=table(('Excerpt start','Accepted / tested','Median (ms)','10–90% span (ms)'),[
        (timestamp(s.get('start')),f"{s.get('accepted',0)}/{s.get('tested',0)}",f(s.get('median_ms'),3),f(s.get('span_ms'),3))
        for s in q.get('sections',[])])
    body+='<p>Broadband shared sound must fit the same delay in both 350–1,800 Hz and 2,200–6,000 Hz (upper band limited by original rate). Distinct stereo content and narrow-band tones may not yield a measurement. Interpolated values are apparent delays, not certified accuracy. A qualified nonzero or varying delay can contribute limited tape-compatible evidence within the existing shared alignment budget, not a second independent vote. Broadcast and tape stages can coexist.</p>'
    return '<div class="ac-measure-head">Interchannel phase delay (BETA)</div>'+body


def provenance_html(rows):
    from provenance import extract,encode,describe,LABELS
    p=extract(rows)
    if not p:
        content='<p>No qualified technical measurements are available for a provenance fingerprint. Reanalyse audio if this is an older report.</p>'
    else:
        code=encode(p)
        content='<p class="ac-fingerprint-code">'+esc(code)+'</p>'
        content+='<p>Versioned comparison code containing '+str(len(p))+' measured feature type(s). Paste it into the comparison field in another report.</p>'
        content+='<details><summary>Fingerprint measurements</summary>'+table(('Feature','Encoded measurement'),[(LABELS[k],describe(k,v)) for k,v in p.items()])+'</details>'
    return ('<section class="ac-card ac-feature"><div class="ac-top"><span class="ac-icon">&#9673;</span><span class="ac-label">Recording provenance fingerprint</span><span class="ac-pill">BETA</span></div>'+
            content+'<p>Technical resemblance, not a song hash or proof of a particular tape. This code is not authenticated and can be edited outside AudioCheQ. Missing measurements never count as a match. Use the similarity score and shared evidence coverage together.</p></section>')

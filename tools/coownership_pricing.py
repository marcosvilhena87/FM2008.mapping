"""Componentes condicionais da avaliação 52395. Sem escrita no processo."""
import argparse
import json
from collections import Counter
from datetime import date
from pathlib import Path
from struct import unpack
from tools.coownership_clock import bounds, model, unlinked
from tools.coownership_context_value import youth_component, contextual_argument
from tools.coownership_judgment import live, analyze, compare
from src.fm2008.loader import LoadError, word, exact
from src.fm2008.positions import POSITIONS

AGE = (5,10,11,12,15,20,30,40,60,80,100,98,96,92,88,84,79,75,70,65)
# índice de posição, milhões, referência inferior
COEFS = ((6,15,26),(5,14,27),(4,13,27),(3,12,27),(0,10,31),(2,12,27),(1,12,27))


def position(scores,level):
    if len(scores)!=7 or any(not 0<=s<=20 for s in scores) or level not in (0,1,2):
        raise ValueError('Posições ou nível inválidos')
    entries=[(scores[i],m,a+level) for i,m,a in COEFS if scores[i]>=15]
    if not entries:
        entries=[(20,12,29 if level==2 else 27)]
    total=sum(s for s,_,_ in entries)
    return (sum(s*m for s,m,_ in entries)*1000000/total,
            sum(s*a for s,_,a in entries)/total)


def age_pct(gap,level):
    if level:
        gap=gap*(0.5 if level==2 else 2/3) if gap<0 else max(gap-1.5,gap*2/3)
    i,t=divmod(int(10*min(19,max(0,10-gap))),10)
    return (AGE[i]*(10-t)+AGE[min(i+1,19)]*t)//10


def reputation(r,w,low=True):
    if r>7500:
        if r>1.25*w:
            r=max(7500,int(r//2+0.625*w))
        return int(7500+(r-7500)*min(2,max(1,w*0.0005-2)))
    if low and r<6250:
        x=int(0.00016*r*r)
        if x<5750:
            x=int((1/5750)*x*x)
        return max(x,r//2,r-2000)
    return r


def financial(value,code,rep):
    if code not in (-1,-2):
        return value
    rates=(0.85,0.90) if code==-1 else (0.65,0.75)
    return int(value*rates[rep>=5250])


def compress(value):
    for threshold,rate in ((45000000,1/3),(25000000,2/3),(15000000,0.8)):
        if value>threshold:
            value=threshold+(value-threshold)*rate
    return value if value>100 else 0


def national_factor(n247,ref,league132,restricted,relation_a=0,relation_b=0):
    scale=max(1,n247/3) if n247 is not None else 1
    factor=min(1.1,max(0.25,1-(20-scale)**2/375))
    if not restricted:
        factor=max(factor,min(ref,8000)/10000)
    elif league132 is not None and league132>8:
        factor=max(factor,min(ref,(league132-4)*500)/10000)
    factor+=(relation_a+relation_b)*0.00125
    return factor


def late_stage(value,factor,team_rep,nation,status,n247,league132,restricted):
    """A38446 até a entrada de A23130. Fator já inclui relações."""
    if restricted:
        cut=0.15
        if n247 is not None and league132 is not None:
            cut-=n247*league132*0.0005
        factor=max(factor*0.5,factor-cut)
    value*=factor
    if restricted:
        value=min(value,130*team_rep)
    if nation is not None and (nation in (801,789,134,785) or status==1):
        value=max(value,500)
    return compress(value)


def collect(source,index,rows):
    from src.fm2008.player_capture import CaptureReads
    from src.fm2008.club import FINANCE_TAGS
    from src.fm2008.squad import _teams
    from src.fm2008.player import PlayerSnapshot
    mem=CaptureReads(source)
    players,clubs={},{}
    for r in rows:
        i,c=r['player_id'],r['club_id']
        if i not in players:
            shot=PlayerSnapshot.from_id(mem,index,i)
            if str(shot.player.game_date)!='2007-07-13' or not shot.skills:
                raise LoadError('Data ou posições divergentes')
            players[i]=[shot.skills.positions[k] for k in POSITIONS[:7]]
        if c not in clubs:
            team=_teams(mem,index,c)[0]
            p=team.club.ptr
            f=word(mem,p+284)
            n=word(mem,p+220)
            if n not in index.snapshot.nations:
                raise LoadError('Nação desconhecida')
            code=unpack('<b',exact(mem,p+420,1))[0] if f else 0
            league=word(mem,team.team.ptr+84)
            clubs[c]=dict(nation=word(mem,n+20),nation247=unpack('<b',exact(mem,n+247,1))[0],
                          competition132=unpack('<h',exact(mem,league+132,2))[0] if league else None,
                          financial_code=code if code!=100 else None,
                          finance_tag_ok=bool(f and word(mem,f)==FINANCE_TAGS[index.snapshot.build.name]))
    mem.verify()
    index.snapshot.validate(source)
    return players,clubs


def run(rows,judgment,extra=None):
    sides={(r['player_id'],r['index']):r for r in rows}
    if len(sides)!=len(rows) or len(rows)!=254 or len(judgment['rows'])!=len(rows):
        raise ValueError('Esperados 254 vínculos únicos')
    seen=set()
    out=[]
    counts=Counter()
    for j in judgment['rows']:
        i,k=j['player_id'],j['index']
        r=sides[i,k]
        if (i,k) in seen or (r['club_id'],r['raw64'])!=(j['club_id'],j['raw64']):
            raise ValueError('Par incompatível')
        seen.add((i,k))
        y=r['raw64']
        age=(date(2007,7,13)-date.fromisoformat(j['birth'])).days*(1/365)
        item=dict(player=i,club=r['club_id'],index=k,raw64=y,source=j['source'],years=age)
        if 'estimate' in j:
            e=j['estimate']
            if j['staff'] and contextual_argument(j['pa'],j['adjusted'],j['staff']['judging_pa'],i,j['staff']['id'])!=e:
                raise ValueError('Estimativa divergente')
            item.update(estimate=e,youth=youth_component(e,age))
            counts['estimated']+=1
        if extra:
            scores=extra[0][i]
            item.update(positions=scores,position_scenarios=[])
            for level in range(3):
                v,peak=position(scores,level)
                item['position_scenarios'].append(dict(level=level,base=v,peak=peak,
                    age_pct_without_international_adjustment=age_pct(age-peak,level)))
        if y>0:
            counts['positive']+=1
            if 'estimate' in j:
                counts['positive_with_estimate']+=1
            item['unlinked']=bounds(lambda v:unlinked(r,v),y)
            item['linked']={}
            for half,quarter in ((False,False),(True,False),(False,True),(True,True)):
                def f(v):
                    return model(r,sides[i,1-k],v,j['effective_age'],
                                 j['v224'],j['v228'],national_half=half,quarter=quarter)
                label=str(2**(int(half)+2*int(quarter)))
                interval=bounds(f,y)
                item['linked'][label]=interval
                if label=='1':
                    item['floor']=f(0)
                    item['baseline']='intervalo' if interval else 'abaixo_do_piso' if y<f(0) else 'salto'
                if interval:
                    counts['possible_'+label]+=1
            if any(item['linked'].values()):
                counts['possible_any']+=1
        out.append(item)
    counts['no_linked_scenario']=counts['positive']-counts['possible_any']
    return dict(summary=counts,clubs=extra[1] if extra else {},rows=out)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('amount','clock','judgment'):
        p.add_argument(key,type=Path)
    p.add_argument('--live',action='store_true')
    p.add_argument('--save',type=Path,required=True)
    args=p.parse_args()
    data,clock,old=[json.loads(x.read_text(encoding='utf-8-sig')) for x in (args.amount,args.clock,args.judgment)]
    rows=data['rows']
    analyze(rows,clock)
    extra=None
    j=old
    if args.live:
        from src.fm2008.windows import game
        from src.fm2008.loader import load
        from src.fm2008.entities import build_index
        with game() as (source,version,private):
            index=build_index(source,load(source,version,private,include_nations=True))
            j=analyze(rows,clock,live(source,index,rows))
            extra=collect(source,index,rows)
    check=compare(j,old)
    people={x['id']:x for x in clock['players']}
    for row in j['rows']:
        person=people[row['player_id']]
        if row['birth']!=person['birth']:
            raise ValueError('Nascimento incompatível')
        row.update(v224=person['v224'],v228=person['v228'],effective_age=row['age']-3*(person['gk']>=15))
    report=run(rows,j,extra)
    report['comparison']=check
    report['judgment']=j
    with args.save.open('x',encoding='utf-8') as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
    print(json.dumps(dict(summary=report['summary'],comparison=check),indent=2))


if __name__=='__main__':
    main()

"""Cenários italianos da 52395. Apenas arquivos, sem leitura do processo."""
import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
from struct import pack, unpack
from zipfile import ZipFile

from tools.coownership_classification import fields
from tools.coownership_db800 import read_db, version_of
from tools.coownership_dates import normalize
from tools.coownership_payroll import audit
from tools.coownership_clock import bounds, age88, model


def single(x):
    return unpack('<f', pack('<f', x))[0]


def early(w, kind, status, age, ca, enabled):
    if w < 0:
        raise ValueError('Salário negativo')
    if age >= 17 and w < 110 and (kind == 1 or (kind == 5 and status == 1)):
        w = 0
    if enabled and (age < 17 or (not w and ca < 90 and age < 18)):
        return 50
    return w


def youth(age, status, raw500=0):
    if status == 3:
        return 0
    w = 55 if 15 <= age <= 18 else 90
    if raw500 > 0:
        w = min(w, raw500//2)
    return w if status == 1 else w//2


def keep(w, base, kind):
    return ((kind == 0 and 0 < w < 300) or (w > 0 and abs(w-base) < 100)
            or 9*base < 10*w < 25*base)


def adjusted(base, age, current, world, team, ca):
    """C79CCA–C79E73 com Player e Team presentes."""
    v = single(base)
    if world > 4250 and current+500 > team:
        return single(v*(1.15 if age < 28 else 1.05 if age < 34 else 1))
    if age > 34:
        return single(v*.75)
    if age > 28:
        return single(v*(1-(age-28)*single(.025)))
    floor = world*team//20000
    if age < 24 and v > floor:
        rate = single(.10 if current <= 4750 and ca <= 120 else .05)
        return single(floor+(v-floor)*max(.25, 1-(24-age)*rate))
    return v


def division(v, days, previous, current, team, limit=-1, league_id=None):
    if (days > 365 and previous is not None and current is not None
            and v > 200 and previous < current):
        diff = (team//500-current+128)%256-128
        v = single(v*max(.25, 1+diff*single(.10)))
    if limit >= 0 and 2*limit < v and league_id != 40:
        v = single(limit)
    return int(v)


def later(w, offer, cap=-1):
    if min(w,offer)<0 or cap < -1:
        raise ValueError('Domínio salarial inválido')
    return max(w,w//2+(offer if cap==-1 else min(cap,offer))//2)


def inverse_later(w, final):
    if final<w:
        return None
    return [0 if final==w else 2*(final-w//2),2*(final-w//2)+1]


def run(db, database, amount, clock, market):
    if (db['summary']['database']!=802 or db['summary']['date']!='2007-07-13'
            or amount['rule']['nation']!=776 or len(amount['rows'])!=254):
        raise ValueError('Requer censo italiano 802 de 13/07/2007')
    with ZipFile(database) as z:
        if version_of(z)!=0x477:
            raise ValueError('Requer DB 802')
        blob=read_db(z,'people')
    source={}
    for pid,s in db['sources'].items():
        cs=s['contracts']
        for c,item in zip(cs,fields(blob,s['offset'],cs,0x477)):
            key=int(pid),c['matched_club']
            if key in source or key[1] is None or c['owner_type']!=0:
                raise ValueError('Vínculo ambíguo')
            source[key]={**c,**item}
    rows=amount['rows']
    if set(source)!={(r['player_id'],r['club_id']) for r in rows} or len(source)!=254:
        raise ValueError('Censos incompatíveis')
    info={(r['player_id'],r['club_id']):r for r in db['rows']}
    people={p['id']:p for p in clock['players']}
    report=audit(rows,clock,market,{k:c['wage_raw'] for k,c in source.items()})
    stats=Counter()
    before={}
    for r in rows:
        k=r['player_id'],r['club_id']
        w=source[k]['wage_raw']
        use_db=(w>=110 and source[k]['end']=='1900-01-01' and r['wage']>w and r['type58']==1)
        before[r['player_id'],r['index']]=dict(r,wage=w if use_db else r['wage'])
    for out,r in zip(report['rows'],rows):
        k=r['player_id'],r['club_id']
        d,c=info[k],source[k]
        if (r['index'],r['end'],r['start'])!=(d['index'],d['end'],d['start']):
            raise ValueError('Contrato divergente')
        age=people[k[0]]['ages']['0x1b1ee1c']
        final=r['wage']
        w=c['wage_raw']
        candidates=[early(w,c['type58'],r['club_status'],age,r['ca'],flag) for flag in (False,True)]
        out.update(name=d['name'],type_db=c['type58'],type_final=r['type58'],
                   age=age,early_off_on=candidates,db_end=c['end'],end=r['end'],
                   reference=d['reference'],date_state=d['comparison'])
        stats['positive64']+=int(r['raw64']>0)
        if r['raw64']>0:
            p=people[k[0]]
            def price(v):
                return model(before[k[0],r['index']],before[k[0],1-r['index']],v,
                             age-3*(p['gk']>=15),p['v224'],p['v228'],national_half=True)
            out['preblend_floor2']=price(0)
            out['preblend_control2']=price(p['value36'])
            out['preblend_interval2']=bounds(price,r['raw64'])
            stats['preblend_below']+=int(price(0)>r['raw64'])
            stats['preblend_matches']+=int(price(p['value36'])==r['raw64'])
            stats['preblend_possible']+=int(bool(out['preblend_interval2']))
        if r['type58']==3:
            predicted=youth(age,r['club_status'],amount['rule']['raw500'])
            end=normalize(date(1900,1,2),date.fromisoformat(d['reference']))
            out.update(youth_wage=predicted,youth_end=str(end))
            stats['youth_wage_matches']+=int(predicted==final)
            stats['youth_end_matches']+=int(str(end)==r['end'])
            stats['explicit_end_resolved_in_model']+=int(d['comparison']=='divergente' and str(end)==r['end'])
        elif final!=w:
            stats['professionals_changed' if w else 'professionals_zero']+=1
            if w>=110 and c['end']=='1900-01-01' and final>w:
                interval=inverse_later(w,final)
                out['capped_offer_if_original']=interval
                stats['conditional_blend']+=1
                if not all(later(w,v)==final for v in interval):
                    raise ValueError('Inversão inválida')
            if not w:
                # Intervalo inteiro supondo divisão inalterada e sem revisão posterior.
                today=date.fromisoformat(db['summary']['date'])
                start=date.fromisoformat(c['start'])
                ref=start if 0<(today-start).days<2000 else today
                at_start=age88(date.fromisoformat(people[k[0]]['birth']),ref)
                out['age_if_db_start']=at_start
                def calc(v):
                    return int(adjusted(v,age,r['current_rep'],r['world_rep'],r['team_rep'],r['ca']))
                out['base_if_age_only']=bounds(calc,final)
                out['base_if_db_start']=bounds(lambda v:int(adjusted(v,at_start,r['current_rep'],
                    r['world_rep'],r['team_rep'],r['ca'])),final)
                stats['age_sensitive']+=int(out['base_if_age_only']!=out['base_if_db_start'])
                stats['age_only_possible']+=int(bool(out['base_if_age_only']))
    report['summary'].update(database=802,stages=stats)
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('db','database','amount','clock','market'):
        p.add_argument(name,type=Path)
    p.add_argument('--save',type=Path,required=True)
    a=p.parse_args()
    def read(path):
        return json.loads(path.read_text(encoding='utf-8-sig'))
    result=run(read(a.db),a.database,read(a.amount),read(a.clock),read(a.market))
    with a.save.open('x',encoding='utf8') as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
    print(json.dumps(result['summary'],indent=2))

"""Blocos condicionais de A51F80 para a coleta italiana 802, 13/07/2007."""
import argparse
from collections import Counter
import json
from pathlib import Path
from tools.coownership_salary import single, later, inverse_later, adjusted, bounds
from tools.coownership_clock import live as clock_live, model


def role(age, gk, current, team, potential):
    a = age - 3*(gk >= 15)
    if current > team and 24 <= a < 34:
        return 1
    if 4*current > 3*team and a >= 19:
        return 2 if a >= 21 else 3
    if (2*current > team and a >= 17) or age > 23:
        return 4
    return 5 if potential*200 > 3*team else 6


def score(ca, potential, current, world, home_scaled, a, mode):
    peak = max(current, world, home_scaled)
    if mode == 1 and peak < 8250:
        peak = 7250
    elif mode == 2:
        peak = max(7250, peak)
    elif mode == 4:
        peak = min(10000, peak+500)
    # Ramo sem desconto por contrato de papel 7
    base = (50*(ca+potential)+current+world+4*peak+home_scaled)//9
    return int(base*(.8 if a > 36 else .9 if a > 33 or a < 20 else .95 if a > 29 else 1))


def shift(pid, key, status):
    if not 0 <= key < 2**31:
        raise ValueError('Chave fora do domínio da coleta')
    return (key % 40)*(4 if status == 2 else 8)*(1 if pid % 2 else -1)


def curve(base, x, flags=1):
    x = max(1, x)
    threshold = 2500 if flags & 2 else 4000
    cubic = base*1e-12*x*x*x
    if x > threshold:
        return single(cubic)
    weight = x//(threshold//100)
    return single((base*1e-8*x*x*(100-weight)+cubic*weight)*.01)


def price_factor(w):
    for edge, origin, start, rate in (
            (500,0,60,.1),(2000,500,10,.004),(5000,2000,4,1/3000),
            (10000,5000,3,.0001),(25000,10000,2.5,1/30000),
            (50000,25000,2,.00002),(100000,50000,1.5,.000005)):
        if w < edge:
            return min(50., start-(w-origin)*rate)
    return 1.25


def budget_weight(x, team, a, special=False):
    k = min(10,max(0,68-2*a))
    s = team+x//2
    if s < 9750 and not special:
        k = max(0,k-((9750-s*s//9750)*10//9750))
    return k


def intermediate(w, previous, elapsed, x, team, a, reference, code, special=False):
    """A5317C–A537FA. elapsed é a diferença nativa, sem corrigir o calendário."""
    anchor, damp = w, 1.
    if 0 < previous < w:
        weight = int(max(0, min(100, 100-(elapsed-500)*.1)))
        anchor = max(1., ((100-weight)*w+weight*previous)*.01)
        damp = 1/(1+.04*(100-weight))
    k = budget_weight(x,team,a,special)
    budget = int((10-k)*anchor+k*reference)//10
    s = team+x//2
    f = price_factor(anchor)
    ceiling = 3-damp+max(0,s-5000)*.0004
    if f > ceiling:
        f = ceiling+(f-ceiling)/(10*damp)
    if code in (4,5,6):
        ceiling *= .5 if code==6 else .75
        if f > ceiling:
            f = ceiling+(f-ceiling)/(3*damp)
    if code!=1 and s<5000:
        fraction = s*s/50000000
        f = min(f,1.1)*(1-fraction)+fraction*f
    if w < budget:
        target = min(budget,w+max(20000,budget//2))
        part = {1:single(2/3),2:.5,3:.5,4:single(1/3),5:single(1/3)}.get(code,.25)
        other = {1:single(1/3),4:single(2/3),5:single(2/3)}.get(code,1-part)
        w = single(target*part+w*other)
    return dict(anchor=anchor,weight=k,reference_blend=budget,factor=f,
                result=single(w if special else max(w,anchor*f)))


def indices(r, a, pa, h, delta):
    team = r['team_rep']
    output = {}
    for mode in (0,1,2):
        val = score(r['ca'],pa,r['current_rep'],r['world_rep'],h,a,mode)
        x = min(10000,val+delta) if r['player_id']%2 else max(1,val+delta)
        output[mode] = dict(x=x,budget_weight=budget_weight(x,team,a,mode!=0),
                            per_10000=curve(10000,x))
    return output


def position_limit(w, mask, exempt=False):
    limit = 125000 if exempt else next((v for m,v in
        ((64,95000),(56,85000),(4,70000)) if mask & m),60000)
    return single(w if w <= limit else limit+.15*(w-limit))


TABLE = {1:(.6,1.25,1.5,.3), 2:(.3,.6,1,.3), 3:(.25,.3,.6,.25),
         4:(.1,.15,.3,.1), 5:(.05,)*4, 6:(.02,)*4}


def negotiation(w, previous, team, status, a, code, enabled):
    """A5425C–A54875, antes dos ajustes sobre o contrato anterior."""
    power = (team*(.00015 if status == 1 else .00012 if team > 2250 else .0001))**6
    ratio = 29/a if a > 29 else 1
    ceiling = single(max(w, (previous if previous > 0 else w)*power*ratio**2))
    multiplier = 3*team*min(1,power)*ratio**3
    if not enabled:
        rates = [.02 if a < 24 else .05]
    elif code == 0:
        raise ValueError('Papel zero requer dados adicionais')
    elif code not in TABLE:
        return w
    else:
        rates = [TABLE[code][(a>=20)+(a>=24)+(a>34)]]
        if code == 3 and a < 20:
            rates.append(.3)
    for rate in rates:
        target = multiplier*rate
        if w < target:
            w = single(min(ceiling,(w+target)/2))
    return w


def finance(w, reference, code, state, low_word):
    """A54DC6, já após a eventual ponderação de +224."""
    if low_word == 1 or w >= reference:
        return w
    if (code,state) == (1,2):
        return single(reference//2+w*.5)
    if (code,state) in ((1,1),(2,2)):
        return single((2*w+reference)*single(1/3))
    if (code,state) in ((1,0),(2,1)):
        return single((3*w+reference)*.25)
    return w


def finish(w, limit=-1):
    if limit != -1:
        w = min(w,limit)
    return 50000 if w > 250000 else int(w)


def initial(mode, role_code, age, a, current, world, mask, enabled, v224, v228,
            v22c, team_nation, kind=1, boost=False, club_nation=None):
    """A525D3–A52AD3. mask representa respostas individuais de CBB950."""
    elite = world > 7250 or (v224 < 6 and v22c < 6 and world > 6250)
    if mode == 3:
        base = 75000
    elif mode == 1:
        base = 87500 if v224 < 15 and v228 > 15 else 75000 if enabled else 65000
    elif mode == 2:
        base = 65000
    elif kind in (3,21) and age > 35:
        base = 10000
    elif role_code in (5,6) and current < 6250:
        base = 5000 if current >= 2500 else 2500 if age >= 17 else 1250
    elif mask & 64:
        if current <= 6750:
            base = 15000 if world < 1750 else 25000
        else:
            base = (80000 if enabled else 65000) if elite else (65000 if enabled else 55000)
    elif mask & 56:
        if current <= 7250:
            base = 15000 if world < 1750 else 20000
        else:
            base = (75000 if enabled else 57500) if elite else (57500 if enabled else 45000)
    elif mask & 1:
        if world > 7750 and v224 < 3:
            base = 25000
        elif team_nation in (769,776):
            base = 15000 if world < 1750 else 20000
        else:
            base = 9375 if world < 1750 else 12500
    elif mask & 6 and world > 7500 and v224 < 6:
        base = 30000
    else:
        base = 11250 if world < 1750 else 15000
    base = max(base,5*world)
    if boost:
        if club_nation in (765,776,796):
            base = single(base*1.05)
        base = single(base*(1.25 if world>9250 else 1.2 if world>8750 else
                            1.15 if world>8250 else 1.1 if world>7250 else 1.05))
    return base


def control(r,p,d,code,x,mask):
    """Experimento sem orçamento, salário anterior, piso nacional ou ajuste de divisão."""
    age, team = d['age'],r['team_rep']
    a = age-3*(p['gk']>=15)
    base = initial(0,code,age,a,r['current_rep'],r['world_rep'],mask,True,
                   p['v224'],p['v228'],d.get('live',{}).get('v22c',10),776)
    w = curve(base,x)
    mid = intermediate(w,0,0,x,team,a,-1,code)
    w = position_limit(mid['result'],mask)
    offer = finish(negotiation(w,0,team,r['club_status'],a,code,True))
    generated = int(adjusted(offer,age,r['current_rep'],r['world_rep'],team,r['ca']))
    return dict(base=base,curve=curve(base,x),offer=offer,generated=generated)


def position_mask(pos):
    names = ('PosGK','PosSweeper','PosDefender','PosDefMid','PosMidfielder','PosAtcMid','PosAtacker')
    mask = sum(1<<i for i,name in enumerate(names) if pos[name]>=15)
    return mask | 16 if mask & 40 else mask


def capture(source,index,amount):
    from src.fm2008.loader import word,exact,LoadError
    from src.fm2008.player_capture import CaptureReads
    from src.fm2008.player import PlayerSnapshot
    from struct import unpack
    mem = CaptureReads(source)
    if index.snapshot.build.name != 'v8_0_2v1':
        raise LoadError('Requer 52395')
    result = {}
    for r in amount['rows']:
        if not r['roster_side']:
            continue
        pid = r['player_id']
        shot = PlayerSnapshot.from_id(mem,index,pid)
        p = shot.player.identity.ptr
        person = p+236
        if (word(mem,p)!=0x15ab414 or word(mem,person)!=0x15ab12c
                or word(mem,person-4)!=0 or word(mem,person+20)!=pid
                or str(shot.player.game_date)!='2007-07-13'):
            raise LoadError('Identidade ou data divergente')
        nation = word(mem,person+80)
        if nation and (len(index.resolve(nation,'nacao'))!=1 or word(mem,nation)!=0x15aa73c):
            raise LoadError('Nação ambígua')
        home,current,world = unpack('<hhh',exact(mem,p+14,6))
        if (current,world,shot.player.info.ca)!=(r['current_rep'],r['world_rep'],r['ca']):
            raise LoadError('Atributos divergentes')
        attributes = word(mem,person+204)
        if attributes and not 65536<=attributes<2**32-32:
            raise LoadError('Personalidade inválida')
        v22c = unpack('<b',exact(mem,attributes+32,1))[0] if attributes else 0
        result[pid] = dict(mask=position_mask(shot.skills.positions),v22c=v22c,key=word(mem,person+24),home=home,
                           national=unpack('<b',exact(mem,nation+247,1))[0] if nation else None)
    mem.verify()
    index.snapshot.validate(source)
    return result


def audit(salary,amount,clock,judgment,census,observed=None):
    def keyed(rows, fields):
        d = {tuple(r[f] for f in fields):r for r in rows}
        if len(d)!=len(rows):
            raise ValueError('Chave duplicada')
        return d
    fields = ('player_id','club_id','index')
    src = keyed(salary['rows'],('player','club','index'))
    values = keyed(amount['rows'],fields)
    judged = keyed(judgment['rows'],fields)
    people = keyed(clock['players'],('id',))
    cases = keyed(census['cases'],('player_id',))
    if (salary['summary']['database']!=802 or census['build']!='v8_0_2v1'
            or len(src)!=254 or src.keys()!=values.keys() or src.keys()!=judged.keys()
            or len(people)!=127 or people.keys()!=cases.keys()
            or {(p,i) for p,c,i in src}!={(p,i) for p, in people for i in (0,1)}):
        raise ValueError('Censos incompatíveis')
    out, stats = [], Counter()
    for k,r in values.items():
        pid,cid,i = k
        d,j,p,c = src[k],judged[k],people[pid,],cases[pid,]
        if (c['game_date']!='2007-07-13' or r['raw64']!=j['raw64']
                or (r['wage'],r['raw64'],r['type58'])!=(d['wage'],d['raw64'],d['type_final'])
                or j['age']!=d['age'] or p['birth']!=j['birth']):
            raise ValueError(f'Coletas divergentes em {k}')
        delta = shift(pid,c['person_key'],r['club_status'])
        a = d['age']-3*(p['gk']>=15)
        pa = j['adjusted']
        team = r['team_rep']
        code = role(d['age'],p['gk'],r['current_rep'],team,pa)
        row = dict(d,delta=delta,role_scenario=code,role37=r['role37'],effective_age=a,pa_adjusted=pa)
        stats['role_equal'] += code==r['role37']
        row['scenario_home_scaled_equals_current']=indices(r,a,pa,r['current_rep'],delta)
        if observed is not None:
            obs = observed[pid]
            if obs['key']!=c['person_key']:
                raise ValueError('Person mudou')
            h = int(obs['home']*(.65 if obs['national'] is None else .375+obs['national']/32))
            row.update(live=obs,scaled_home=h,indices={})
            row['indices']=indices(r,a,pa,h,delta)
        if r['type58']==1 and d['db_wage']!=d['wage']:
            branch = 'zero' if not d['db_wage'] else 'low' if d['db_wage']<110 else 'blend'
            stats[branch]+=1
            stats[branch+'_below64']+=int(d['raw64']>0 and d['preblend_floor2']>d['raw64'])
            if branch=='blend':
                interval = inverse_later(d['db_wage'],d['wage'])
                if not interval or not all(later(d['db_wage'],v)==d['wage'] for v in interval):
                    raise ValueError('Mistura incompatível')
                row['offer_interval']=interval
            if branch=='low':
                row['after_reset_if_age_only']=bounds(lambda v:int(adjusted(
                    v,d['age'],r['current_rep'],r['world_rep'],team,r['ca'])),d['wage'])
            if branch=='zero':
                b=d['base_if_age_only']
                stats['unique_inverse']+=bool(b and b[0]==b[1])
            stats['delta_nonzero']+=delta!=0
            row['branch_scenario']=branch
        out.append(row)
    # Dois controles fixos. Nenhum escolhe a máscara pelo resultado observado.
    for mask in ((4,64) if observed is None else (4,64,"observed")):
        tag = f'control_mask_{mask}'
        pairs = {}
        for row in out:
            k = row['player'],row['club'],row['index']
            r,p = values[k],people[k[0],]
            x = row.get('indices',row['scenario_home_scaled_equals_current'])[0]['x']
            case = control(r,p,row,row['role_scenario'],x,
                           row['live']['mask'] if mask=='observed' else mask)
            old = row['db_wage']
            branch = row.get('branch_scenario')
            pre = (old if branch=='blend' else case['generated']) if branch else row['wage']
            if branch:
                candidate = later(old,case['offer']) if branch=='blend' else pre
                case['candidate']=candidate
                stats[tag+'_equal_'+branch]+=candidate==row['wage']
            pairs[k[0],k[2]] = dict(r,wage=pre)
            row[tag]=case
        for row in out:
            if row['raw64']<=0:
                continue
            pid,i = row['player'],row['index']
            p = people[pid,]
            def amount64(v):
                return model(pairs[pid,i],pairs[pid,1-i],v,row['effective_age'],
                             p['v224'],p['v228'],national_half=True)
            row[tag].update(floor64=amount64(0),value64=amount64(p['value36']))
            stats[tag+'_below64']+=amount64(0)>row['raw64']
            if row.get('branch_scenario'):
                stats[tag+'_changed_match64']+=amount64(p['value36'])==row['raw64']
            stats[tag+'_match64']+=amount64(p['value36'])==row['raw64']
    return dict(summary=dict(stats,checked=len(out),live=observed is not None,
                             native_wages_verified=0),rows=out)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files',nargs=5,type=Path,help='salário, valores64, datas, julgamento PA, integral')
    parser.add_argument('--save',required=True,type=Path)
    parser.add_argument('--live',action='store_true')
    args=parser.parse_args()
    data=[json.loads(f.read_text(encoding='utf-8-sig')) for f in args.files]
    obs=None
    if args.live:
        from src.fm2008.windows import game
        from src.fm2008.loader import load
        from src.fm2008.entities import build_index
        with game() as (source,version,private):
            index=build_index(source,load(source,version,private,include_nations=True))
            checked=clock_live(source,index,data[1])
            def snapshot(report):
                return {r['id']:(str(r['birth']),r['gk'],r['value36'],r['v224'],r['v228'])
                        for r in report['players']}
            if snapshot(checked)!=snapshot(data[2]):
                raise ValueError('O save diverge da coleta de referência')
            obs=capture(source,index,data[1])
    report=audit(*data,observed=obs)
    with args.save.open('x',encoding='utf-8') as f:
        json.dump(report,f,indent=2,ensure_ascii=False)
    print(json.dumps(report['summary'],indent=2))

"""Modelo aritmético da 52395. Entradas explícitas, sem executar código do jogo."""
from math import isfinite

LIMITS = (1000000,)*6 + (2000000,3000000,4000000,5000000,6000000,7500000,
    9000000,10500000,12000000,14000000,17000000,35000000,75000000,100000000,100000000)


def bend(x, threshold, rate):
    return x if x <= threshold else threshold + (x-threshold)*rate


def curve(x, *bands):
    for threshold, intercept, rate in bands:
        if x > threshold:
            return intercept+(x-threshold)*rate
    return x


def domestic(n, x, *, age=None, v4=None, v8=None, club244=None, special=None):
    """A231A2 e continuações. v4 e v8 são retornos das virtuais de Player."""
    if n in (0x2fd,0x31c):
        return x
    if n == 776:
        if x > 17500000:
            return int(x+2500000)
        return 7500000-int((x-7500000)*-1.25) if x > 7500000 else x
    if n == 45:
        y=x*.5
        return bend((int((y-100000)*.2+50000) if y>100000 else y)*.85,325000,.25)
    if n == 0x2f8:
        return x*.275 if x<500000 else int((x-137500)*.15+137500)
    if n == 0x314:
        return max(5000,x*(x*(1/6000000)*.6+.3)) if x<6000000 else x*.9
    if n in (0x23f,0x2fb):
        rate=next((r for a,b,r in ((24,4500,.65),(25,4250,.625),(26,4000,.575),
            (27,3250,.55),(28,32767,.525)) if age<a or v8>b),.35)
        y=x*rate
        return curve(y,(2000000,757500,.5),(1000000,407500,.35),(250000,220000,.25),
                     (100000,145000,.5)) if y>100000 else y*4 if y<15000 else y+45000
    if n == 0x300:
        return curve(x*.75,(650000,275000,.1),(250000,175000,.25),(100000,100000,.5))
    if n == 0x17b:
        return curve(x,(650000,650000,.25),(250000,250000,.375),(100000,100000,.5))
    if n == 111:
        return curve(x,(240000,77750,.1),(40000,27750,.25),(5000,5000,.65))
    if n == 0x303:
        return x*.25 if x<500000 else x-500000
    if n == 0x301:
        return curve(x,(12500000,14000000,.9),(8000000,9500000,1),(2000000,2000000,1.25))
    if n in (0x2f6,0x305):
        return bend(x*.5,50000 if n==0x2f6 else 100000,.2)
    if n == 125:
        return curve(x,(70000,71875,.25),(25000,36875,.8)) if x>=12500 else x*1.75
    if n == 134:
        return (x-100000)*.35+80000 if x>105000 else bend(x,5000,.75)
    if n == 0x307:
        return bend(x*.25,100000,.35)-50000 if x>400000 else x*.125
    if n in (801,789,785):
        return bend(x*.5,35000,.1)
    if n == 0x304:
        y=500000-int((x-1500000)*-.65) if x>1500000 else int(x*.33)
        return y if y>=5000 else 0
    if n == 0x316:
        y=x*.75
        return (y-2000000)*.35+1150000 if y>2320000 else curve(y,(320000,220000,.65),(120000,120000,.75))
    if n == 0x2f5:
        t=min(1,max(0,(v8-4500)*.001))
        y=x*.65
        low=(y-750000)*.35+375000 if y>750000 else y*.5
        return (1-t)*low+t*bend(x,2500000,.35)
    if n in (0x2fc,0x312,0x2f9,0x31d):
        return x if v4>=160 else bend(x*.65,750000,.25)
    if n == 0x313:
        return bend(bend(x,500000,.4),2000000,.6)
    if n in (0x31a,135):
        return bend(x*.5,750000 if n==135 else 500000,.25)
    if n == 0x319 and club244<15000:
        y=x*.85
        if club244>=10000:
            return y
        if age<=23:
            if v4>150:
                return y
            rates=(.65 if v4>130 else .5,.75,.85)
        else:
            if special is None:
                raise ValueError('Falta o teste A23D72')
            rates=(.25,.45,.65) if special else (.1,.25,.5)
        return curve(y,(550000,127500,rates[0]),(50000,27500,rates[1]),(5000,5000,rates[2]))
    if n == 110:
        return curve(x,(650000,475000,.1),(150000,175000,.6),(50000,100000,.75)) if x>50000 else x*2
    if n in (800,1651):
        return bend(x if n==800 else x*.85,4000000,.5)
    if n == 0x59b:
        return curve(x*.35,(100000,82500,.35),(50000,50000,.65))
    if n == 0x31b:
        y=x*.75
        return (y-30000)*.1+96000 if y>270000 else bend(y,30000,.275)
    return bend(x*.75,5000000,.5)


def limit_index(n, nation247, world, team):
    if not (0<=world<=10000 and 0<=team<=10000 and -128<=nation247<=127):
        raise ValueError('Reputação ou indicador fora do domínio')
    k=nation247-2*(n==0x303)
    a=(world+250)//500
    if a<15:
        a=a*a//15
    if k>a:
        k=(k+a+1)//2
    if team//500>k:
        k=(team+500)//1000+int(k/2)
    return k


def market(x, n, nation247, world, team, scale=1., **context):
    """A23130 para valores econômicos não negativos e finitos."""
    if not all(isfinite(v) and 0<=v<=2**31-1 for v in (x,scale,x*scale)):
        raise ValueError('Montante inválido')
    if n is None or x==0:
        return int(min(x,x*scale))
    y=domestic(n,x,**context)
    k=limit_index(n,nation247,world,team)
    limited=bend(y*scale,LIMITS[k],.2) if 0<=k<=20 else x*scale
    return int(min(y if n==125 else x,y*scale,limited))


def reconcile(x, result, before_age, world, home_nation, home247, league132):
    """A3867F–A38803, segundo argumento igual a 1, depois A38EFF."""
    value=max(result,0)
    gap=x-value
    reserve=before_age-x
    if home_nation==110 or (home_nation is not None and home247>14 and
            league132 is not None and league132>10 and reserve>x*.1 and gap>x*.1):
        value=min(x,value+min(reserve,gap*(1/7500)*world))
    return int(value)


def audit(rows, clock, pricing=None):
    """Controle com +36 e pisos independentes do preço. Sem inferir preços históricos."""
    from tools.coownership_clock import model, bounds
    from collections import Counter
    sides={(r['player_id'],r['index']):r for r in rows}
    people={p['id']:p for p in clock['players']}
    if len(sides)!=len(rows) or len(people)!=len(clock['players']) or set(sides)!={(p,i) for p in people for i in (0,1)}:
        raise ValueError('Pares inconsistentes')
    if pricing:
        expected={(r['player_id'],r['index'],r['club_id'],r['raw64']) for r in rows}
        if len(pricing['rows'])!=len(rows) or expected!={(p['player'],p['index'],p['club'],p['raw64']) for p in pricing['rows']}:
            raise ValueError('Coletas incompatíveis')
    counts=Counter()
    out=[]
    for (pid,i),r in sides.items():
        p=people[pid]
        other=sides[pid,1-i]
        if r['roster_side']==other['roster_side']:
            raise ValueError('Elenco ambíguo')
        y=r['raw64']
        if y<0:
            raise ValueError('Montante negativo')
        if not y:
            counts['zero']+=1
            continue
        counts['positive']+=1
        age=p['ages']['0x1b1ee10']-3*(p['gk']>=15)
        def calc(v,d,wage=None):
            return model(r if wage is None else dict(r,wage=wage),other,v,age,p['v224'],p['v228'],
                         national_half=d in (2,8),quarter=d in (4,8))
        factors=(1,2,4,8)
        floors={d:calc(0,d) for d in factors}
        possible=[d for d in factors if bounds(lambda v:calc(v,d),y)]
        row=dict(player=pid,club=r['club_id'],index=i,raw64=y,floors=floors,possible=possible)
        if not possible:
            counts['incompatible']+=1
            if min(floors.values())>y:
                counts['below_all_floors']+=1
                if r['roster_side']:
                    row['max_wage_at_min_floor']=bounds(lambda w:int(calc(0,8,w)>y),0)[1]
                    row['wage']=r['wage']
        if pricing:
            c=pricing['clubs'][str(r['club_id'])]
            if c['nation']!=776:
                raise ValueError('Controle restrito à Itália')
            args=(776,c['nation247'],r['world_rep'],r['team_rep'])
            k=limit_index(*args)
            z=market(p['value36'],*args)
            row.update(limit_index=k,control36=p['value36'],market36=z,
                       control64={d:calc(z,d) for d in factors})
            counts['changed36']+=int(z!=p['value36'])
            counts['control_match_any']+=int(y in row['control64'].values())
        out.append(row)
    return dict(summary=counts,rows=out)


if __name__=='__main__':
    import argparse,json
    from pathlib import Path
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('amount',type=Path)
    parser.add_argument('clock',type=Path)
    parser.add_argument('--pricing',type=Path)
    parser.add_argument('--save',required=True,type=Path)
    args=parser.parse_args()
    def read(path):
        return json.loads(path.read_text(encoding='utf-8-sig'))
    result=audit(read(args.amount)['rows'],read(args.clock),read(args.pricing) if args.pricing else None)
    with args.save.open('x',encoding='utf8') as f:
        json.dump(result,f,indent=2)
    print(json.dumps(result['summary'],indent=2))

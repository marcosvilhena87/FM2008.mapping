"""DB 802, 52395. Cenários separados e auditoria passiva da competição."""
import argparse
import json
from collections import Counter
from pathlib import Path
from struct import unpack
from tools.coownership_finance import scenario, finance_link
from tools.coownership_salary import adjusted, later


def fallback(age,status,rep):
    """A54BE2 apenas se EDI nulo. Ordem dos testes preservada separadamente."""
    if status in (1,None):
        return 75 if age<20 else 100
    return 75 if rep>2250 else 50


def fallback_apply(w,age,status,rep):
    if status not in (1,None) and rep<3250 and age<18 and w<30:
        return 30
    return max(w,fallback(age,status,rep))


def reputation(r,n):
    if not 0<=r<=10000:
        raise ValueError('Reputação inválida')
    if r<1500: return 250+r*.25
    if r<3250: return r-875
    if r<5250: return 5*r-13575
    if r<6750: return 7*r-26575
    if r<8250: return 10*r-46825
    if n is None: return 15*r-88075
    return 35675+(r-8250)*(15+int(n/2)+r//750)


def role_scale(x,role,r,current,world):
    k,limit,slope={1:(1.5,50000,.25),2:(1.1,42500,.25),3:(.95,35000,.25),
                   4:(.75,20000,.25),5:(.35,7500,.25),6:(.15,3200,.2)}.get(role,(.01,3200,.125))
    y=x*k
    if role in (1,2,3) and (world>=5250 or current+1000+250*role>=r):
        return int(y)
    return int(y if y<=limit else limit+(y-limit)*slope)


def player_path(r,n,age,current,world,role,status=1,pa=None,position_cap=None):
    """CD2DC1–CD32BD. Não inclui renovação, CCC310 nem piso de saída."""
    x=reputation(r,n)
    if age<20:
        if current<3750 or role==6 or (pa is not None and pa<140):
            x*=.5
        elif pa is None:
            raise ValueError('PA necessária')
        elif world<3750 and current+750<r:
            x*=.75
    elif (age<23 or age>34) and (current<3750 or (world<5750 and current+750<r)):
        x*=.75
    if position_cap is not None and x>position_cap:
        x=position_cap+.15*(x-position_cap)
    if status!=1: x*=.75
    if world>7250: x*=1.1
    x*=1.25 if current>7250 else 1.1 if current>4750 else 1
    return role_scale(x,role,r,current,world)


def special_reference(league,role):
    if league==40:
        return {1:60000,2:2250,3:2000,4:1750,5:1500}.get(role,750)
    return {42:420,43:210,0xefae5:30}.get(league,-1)


def contract_steps(value,age,role,world,state,*,same_club,contract_wage=None,
                   contract_type=None,days=None,person_wage=None,level=0):
    """CD32C2–CD34C7. Contratos de equipe e pessoa são entradas distintas."""
    if same_club:
        if (age<32 and contract_type in (1,2) and contract_wage is not None
                and value<contract_wage):
            if value<3200:
                raised=int(value*1.5)
            elif value<10000:
                raised=4800+int((value-3200)*1.25)
            else:
                raised=13300+int((value-10000)*1.15)
            value=min(contract_wage,raised)
        if world>4750 and age<33 and state>=0 and days is not None:
            if role==1 and days<800:
                value=int(value*(1.15 if age<30 else 1.1))
            elif role==2 and days<400:
                value=int(value*(1.1 if age<30 else 1.05))
    if person_wage is not None and level<=1 and role<=2 and state>=0:
        value=max(value,person_wage)
    return value


def nonplayer_reference(raw,state):
    return int(raw*{-2:.8,-1:.9,1:1.1,2:1.25}.get(state,1))


def final_reference(after_ccc310,minimum):
    return max(after_ccc310,minimum) if minimum<500 else after_ccc310


def gate(a,b,field240=None,mode=None):
    if a==0xA1C3C0 or b==0xD6D3A0 and mode==2:
        return False
    if a==0xD6D380 and field240==-3:
        return False
    if a==0xD6D380 and field240 is not None and b in (0x433B70,0xD6D3A0):
        return True
    return None


def competition(index,mem,team):
    from src.fm2008.loader import word,exact,LoadError
    p=word(mem,team+84)
    if not p:
        return dict(eligible=False,league=None)
    if len(index.resolve(p,'liga'))!=1:
        raise LoadError('Team+84 não indexado')
    vt=word(mem,p)
    if not 0x1200000<=vt<0x1800000:
        raise LoadError('VTable fora do perfil')
    a,b=word(mem,vt+104),word(mem,vt+116)
    field=unpack('<h',exact(mem,p+240,2))[0] if a==0xD6D380 else None
    mode=None
    if b==0xD6D3A0:
        ptr=word(mem,p+220)
        if ptr:
            if not 65536<=ptr<2**32-21:
                raise LoadError('Competition+220 inválido')
            mode=exact(mem,ptr+21,1)[0]
    return dict(league=word(mem,p+20),tag=hex(vt),v68=hex(a),v74=hex(b),field240=field,
                mode=mode,eligible=gate(a,b,field,mode))


def inspect_live(report,amount):
    from src.fm2008.windows import game
    from src.fm2008.loader import load,word,LoadError
    from src.fm2008.entities import build_index
    from src.fm2008.squad import _teams
    from src.fm2008.player_capture import CaptureReads
    from tools.coownership_wage_curve import capture
    with game() as (source,version,private):
        idx=build_index(source,load(source,version,private,include_nations=True))
        capture(source,idx,amount)
        mem=CaptureReads(source)
        results={}
        for key,club in report['live']['clubs'].items():
            try:
                t=_teams(mem,idx,int(key))[0]
                _,n,kind,fin=finance_link(mem,idx,t.club.ptr)
                if (kind!='CLUB' or t.team.id!=club['team'] or fin!=club['finance']
                        or word(mem,n+20)!=776):
                    raise LoadError('Clube divergente')
                info=competition(idx,mem,t.team.ptr)
                expected=info['eligible']
                info.update(finance=fin,agrees=None if expected is None else expected==(fin=='CLUB_FINANCE'))
                results[key]=info
            except (IndexError,OSError,LoadError) as exc:
                results[key]=dict(error=str(exc))
        mem.verify()
        idx.snapshot.validate(source)
    return results


def audit(report,curve,amount):
    clubs=report['live']['clubs']
    rows=report['rows']
    if len(amount['rows']) != 254 or len(curve['rows']) != 254:
        raise ValueError('Esperados exatamente 254 registros por coleta')
    amounts={(x['player_id'],x['club_id'],x['index']):x for x in amount['rows']}
    curves={(x['player'],x['club'],x['index']):x for x in curve['rows']}
    keys={(x['player'],x['club'],x['index']) for x in rows}
    if (len(clubs)!=63 or len(rows)!=101 or len(keys)!=101 or len(amounts)!=254
            or amounts.keys()!=curves.keys() or amount['rule']['nation']!=776
            or keys!={k for k,v in curves.items() if v.get('branch_scenario')}):
        raise ValueError('Amostra italiana incompleta')
    out=[]
    stats=Counter()
    for item in rows:
        key=item['player'],item['club'],item['index']
        a,c=amounts[key],curves[key]
        club=clubs[str(key[1])]
        w=item['wage']
        if (a['wage']!=w or c['wage']!=w or a['team_rep']!=club['rep']
                or item['finance']!=club['finance'] or club['status234']!=1
                or scenario(c,a,-1)!=item['control'] or item['offer']!=c['control_mask_observed']['offer']):
            raise ValueError(f'Coletas divergentes {key}')
        age=c['age']
        def apply(v):
            if item['branch']=='blend':
                return later(item['original'],v)
            return int(adjusted(v,age,a['current_rep'],a['world_rep'],club['rep'],a['ca']))
        offer=item['offer']
        mid=None
        ref=item.get('proxy28')
        if club['finance']=='CLUB_FINANCE_BASE':
            mid=player_path(club['base_rep'],club['nation247'],age,a['current_rep'],
                            a['world_rep'],item['role28'])
            ref=mid
        if ref is None:
            raise ValueError('Referência ausente')
        if apply(offer)!=item['control']:
            raise ValueError('Controle divergente')
        cases=dict(control=item['control'],reference=scenario(c,a,ref),
                   no_finance=apply(fallback_apply(offer,age,1,club['rep'])),
                   italy_offer=apply(max(100,offer)),post100=max(100,item['control']))
        for k,v in cases.items():
            stats[k]+=int(v==w)
        stats['reference_changed']+=cases['reference']!=cases['control']
        stats['checked']+=1
        out.append(dict(name=item['name'],key=key,age=age,offer=offer,wage=w,
                        finance=club['finance'],midpoint=mid,reference_input=ref,cases=cases))
    return dict(summary=stats,rows=out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('files',nargs=3,type=Path)
    p.add_argument('--live',action='store_true')
    p.add_argument('--save',required=True,type=Path)
    args=p.parse_args()
    data=[json.loads(x.read_text(encoding='utf-8-sig')) for x in args.files]
    result=audit(*data)
    if args.live:
        result['competition']=inspect_live(data[0],data[2])
        result['summary']['competition']=dict(Counter(str(x.get('agrees','erro')) for x in result['competition'].values()))
    with args.save.open('x',encoding='utf8') as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
    print(json.dumps(result['summary'],indent=2))

"""CLUB_FINANCE 52395. Auditoria passiva e intervalos condicionais."""
import argparse
from collections import Counter
import json
from pathlib import Path
from struct import unpack
from tools.coownership_wage_curve import (adjusted, intermediate, negotiation,
                                          position_limit, later, clock_live, capture)


def reference_role(role):
    return role+1 if role in (1,2,3,5) else role


def context(rep, flag, nation, division, cash):
    if flag:
        rep = min(10000,rep+1250)
    v = rep//2
    if division is not None:
        v += (75*nation+175*division if division < nation-3 else 125*(nation+division))
    return 2+.002*max(4750 if cash>10000000 else 1500,v)


def margin(value, role, budget, used):
    """A48DFD, jogador e último argumento zero."""
    room = min(budget-used,int(.1*budget))
    share = {1:.9,2:.75,3:.5,4:.25,5:.35,6:.15}.get(role,.05)
    return max(value,min(int(room*share),int(value*(1.5 if role==1 else 1.25))))


def band(x, role, m):
    """A49382–A496CC, entrada intermediária positiva."""
    if x < 0 or m not in (1,1.5,2):
        raise ValueError('Domínio inválido')
    if role==1:
        if x<1000: return int(x*m*1.25)
        if x<10000: return 1250+int((x-1000)*m*1.1)
        if x<70000: return 11150+int((x-10000)*m)
        return int(71150+(x-70000)*m*.65)
    if role==2:
        if x<2000: return int(x*m*.75)
        if x<10000: return int(1500+(x-2000)*m*.95)
        if x<55000: return 9500+int((x-10000)*m*.85)
        return int(47750+(x-55000)*m*.25)
    if role==3:
        if x<2000: return int(x*m*.5)
        if x<40000: return int(1000+(x-2000)*m*.75)
        return int(30000+(x-40000)*m*.25)
    if role==4:
        x=int(x*m*.4 if x<1000 else 400+(x-1000)*m*.25)
        return int(10000+(x-10000)*m*.25) if x>10000 else x
    if role==5:
        if x>150: x=int(150+(x-150)*m*.25)
        return int(5000+(x-5000)*m*.25) if x>5000 else x
    if role==6:
        if x>100: x=int(100+(x-100)*m*.2)
        return int(500+(x-500)*m*.1) if x>500 else x
    return 50


def ceiling(value,role,budget,state):
    if budget<=5000:
        return value
    limit=budget*{2:1.25,1:1.1}.get(state,1)*{1:.1,2:.075}.get(role,.05)
    return min(value,int(limit))


def personality_gate(rep,ambition,loyalty,professional):
    score=rep+25*ambition+50*(22-professional-loyalty)
    if score<3250:
        return 0
    return 2 if score>=5750 and ambition>14 and professional<6 else 1


def scenario(row,r,ref,enabled=True):
    old=row['control_mask_observed']
    code=row['role_scenario']
    a=row['effective_age']
    team=r['team_rep']
    w=intermediate(old['curve'],0,0,row['indices']['0']['x'],team,a,ref,code)['result']
    w=position_limit(w,row['live']['mask'])
    offer=int(negotiation(w,0,team,r['club_status'],a,code,enabled))
    if row['branch_scenario']=='blend':
        return later(row['db_wage'],offer)
    return int(adjusted(offer,row['age'],r['current_rep'],r['world_rep'],team,r['ca']))


def inverse(fn,target):
    # Antes da substituição descontínua acima de 250000.
    def first(v):
        lo,hi=0,250001
        while lo<hi:
            mid=(lo+hi)//2
            if fn(mid)<v:
                lo=mid+1
            else:
                hi=mid
        return lo
    a,b=first(target),first(target+1)
    return [a,b-1] if a<b else None


def finance_link(mem,index,c):
    from src.fm2008.loader import LoadError,word
    from src.fm2008.club import FINANCE_TAGS
    tag=word(mem,c)
    kind={0x15996c4:'CLUB',0x15eb544:'LEAGUE_BODY_CLUB'}.get(tag)
    if not kind:
        raise LoadError(f'Classe Club desconhecida {tag:#010x}')
    f=word(mem,c+284)
    if not 65536<=f<=2**32-256:
        raise LoadError('Ponteiro Club+284 inválido')
    actual=word(mem,f)
    if actual not in (0x0159865C,FINANCE_TAGS["v8_0_2v1"]):
        raise LoadError(f'Classe financeira desconhecida {actual:#010x}')
    if word(mem,f+8)!=c:
        raise LoadError('Proprietário financeiro divergente')
    n=word(mem,c+220)
    if not n or len(index.resolve(n,'nacao'))!=1:
        raise LoadError('Nação ausente ou ambígua')
    return f,n,kind,('CLUB_FINANCE_BASE' if actual==0x0159865C else 'CLUB_FINANCE')


def finance_fields(num,f,finance):
    if finance=='CLUB_FINANCE_BASE':
        return dict(method28='0x00CD2B10',constant50=1000,constant54=1000)
    if finance!='CLUB_FINANCE':
        raise ValueError('Classe financeira desconhecida')
    used=num(f,192)
    base=num(f,184)
    extra=num(f,252)
    budget=(base+extra+2**31)%2**32-2**31
    room=(budget-used+2**31)%2**32-2**31
    return dict(method28='0x00A47500',budget184=base,extra252=extra,total54=budget,
                cached192=used,room=room,cached_test=used*11<budget*10)


def collect(source,index,amount,rows):
    from src.fm2008.loader import LoadError,word,exact
    from src.fm2008.squad import _teams
    from src.fm2008.player_capture import CaptureReads
    persons={p["id"]:p for p in clock_live(source,index,amount)["players"]}
    observed=capture(source,index,amount)
    if any(observed[r['player']]!=r['live'] for r in rows):
        raise LoadError('Jogadores diferentes da coleta')
    mem=CaptureReads(source)
    def num(p,off,fmt='i'):
        return unpack('<'+fmt,exact(mem,p+off,dict(i=4,h=2,b=1,H=2)[fmt]))[0]
    def clock(p):
        return [num(p,6,'H'),num(p,4,'h'),num(p,8,'b')]
    clocks=[clock(p) for p in (0x1b1ee10,0x1b1ee1c)]
    gates={}
    for pid,person in persons.items():
        player,=index.search(pid,'jogador')
        if word(mem,player.ptr)!=0x15ab414 or word(mem,player.ptr+256)!=pid:
            raise LoadError('Identidade divergente')
        attr=word(mem,player.ptr+440)
        if attr and not 65536<=attr<2**32-32:
            raise LoadError('Personalidade inválida')
        ambition=num(attr,29,'b') if attr else 0
        gates[pid]=personality_gate(num(player.ptr,16,'h'),ambition,person['v224'],observed[pid]['v22c'])
    clubs={}
    for cid in sorted({r['club'] for r in rows}):
        try:
            t=_teams(mem,index,cid)[0]
            c=t.club.ptr
            f,n,kind,finance=finance_link(mem,index,c)
            team=t.team.ptr
            league=word(mem,team+88) or word(mem,team+84)
            if league and len(index.resolve(league,'liga'))!=1:
                raise LoadError('Liga não indexada')
            division=num(league,132,'h') if league else None
            rep=num(team,112,'h')
            cash=num(f,4)
            flag=num(f,12,'b')
            national=num(n,247,'b')
            state=num(c,420,'b')
            fields=finance_fields(num,f,finance)
            if finance=='CLUB_FINANCE':
                fields['m']=None if state==100 else 2 if fields['room']>1000000 else 1.5 if state==2 else 1
                fields['context']=context(rep,flag,national,division,cash)
            else:
                fields['base_rep']=min(10000,max(4250,rep+1250)) if flag else rep
            clubs[cid]=dict(native=kind,finance=finance,name=t.club.name,team=t.team.id,
                            rep=rep,cash=cash,flag12=flag,state420=state,status234=num(c,234,'b'),
                            nation247=national,division132=division,
                            league=word(mem,league+20) if league else None,**fields)
        except (LoadError,OSError,IndexError) as exc:
            clubs[cid]=dict(error=str(exc))
    mem.verify()
    index.snapshot.validate(source)
    return dict(gates=gates,clocks=clocks,clock_gate=clocks[1]>clocks[0],clubs=clubs)


def audit(data,amount,live=None):
    rows=data['rows']
    src={(r['player_id'],r['club_id'],r['index']):r for r in amount['rows']}
    keys={(r['player'],r['club'],r['index']) for r in rows}
    if (not data['summary']['live'] or len(keys)!=254 or len(rows)!=254 or len(src)!=254
            or len(amount['rows'])!=254 or keys!=src.keys() or amount['rule']['nation']!=776):
        raise ValueError('Requer as duas coletas italianas completas')
    result=[]
    stats=Counter()
    matches=[]
    groups={}
    for row in rows:
        pid,cid,i=row['player'],row['club'],row['index']
        r=src[pid,cid,i]
        if any(row[k]!=r[k] for k in ('wage','raw64','role37')):
            raise ValueError('Contratos divergentes')
        branch=row.get('branch_scenario')
        if not branch:
            continue
        stats[branch]+=1
        role=reference_role(row['role_scenario'])
        fn=lambda v:scenario(row,r,v)
        predicted=fn(-1)
        old=row['control_mask_observed']
        if predicted!=old['candidate']:
            raise ValueError(f'Controle não reproduzido em {pid}/{cid}')
        interval=inverse(fn,row['wage'])
        item=dict(player=pid,name=row['name'],club=cid,index=i,branch=branch,
                  role28=role,original=row['db_wage'],wage=row['wage'],offer=old['offer'],
                  control=predicted,raw64=row['raw64'],control64=old.get('value64'),
                  reference_interval=interval)
        if predicted==row['wage']:
            matches.append(item)
        item['disabled_negotiation']=scenario(row,r,-1,False)
        stats['disabled_matches']+=item['disabled_negotiation']==row['wage']
        stats['below_control']+=row['wage']<predicted
        stats['compatible']+=bool(interval)
        if live:
            item['gate84']=live['gates'][pid]
            club=live['clubs'][cid]
            item['finance']=club.get('finance')
            if item['finance']=='CLUB_FINANCE_BASE':
                stats['base_pending']+=1
                item['reference_state']='CD2B10_pendente'
            elif club.get('m') is not None:
                # Sensibilidade apenas, sem conhecer a entrada real de A48DFD.
                x=margin(old['offer'],role,club['total54'],club['cached192'])
                ref=ceiling(band(x,role,club['m']),role,club['total54'],club['state420'])
                item.update(proxy28=ref,proxy_wage=fn(ref))
                stats['proxy_checked']+=1
                stats['proxy_changed']+=item['proxy_wage']!=predicted
                stats['proxy_equal']+=item['proxy_wage']==row['wage']
        groups.setdefault((cid,role),[]).append(interval)
        result.append(item)
    shared=[v for v in groups.values() if len(v)>1]
    stats['shared_individually_possible']=sum(bool(all(g)) for g in shared)
    stats['shared_groups']=len(shared)
    stats['shared_feasible']=sum(all(g) and max(x[0] for x in g)<=min(x[1] for x in g) for g in shared)
    stats['checked']=len(result)
    stats['control_matches']=len(matches)
    if live:
        stats['club_errors']=sum('error' in v for v in live['clubs'].values())
        stats['clubs']=len(live['clubs'])
        stats['finance_classes']=dict(Counter(v['finance'] for v in live['clubs'].values() if 'finance' in v))
        stats['club_classes']=dict(Counter(v['native'] for v in live['clubs'].values() if 'native' in v))
        stats['club_failures']=dict(Counter(v['error'] for v in live['clubs'].values() if 'error' in v))
        stats['proxy_checked']+=0
        stats['proxy_equal']+=0
        stats['clock_gate']=live['clock_gate']
    return dict(summary=stats,matches=matches,rows=result,live=live)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('curve',type=Path)
    p.add_argument('amount',type=Path)
    p.add_argument('--live',action='store_true')
    p.add_argument('--save',type=Path,required=True)
    a=p.parse_args()
    data,amount=[json.loads(f.read_text(encoding='utf-8-sig')) for f in (a.curve,a.amount)]
    report=audit(data,amount)
    if a.live:
        from src.fm2008.loader import load
        from src.fm2008.entities import build_index
        from src.fm2008.windows import game
        with game() as (source,version,private):
            index=build_index(source,load(source,version,private,include_nations=True))
            report=audit(data,amount,collect(source,index,amount,data['rows']))
    with a.save.open('x',encoding='utf8') as f:
        json.dump(report,f,indent=2,ensure_ascii=False)
    print(json.dumps(report['summary'],indent=2))

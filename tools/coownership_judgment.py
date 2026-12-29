"""Avaliação condicional da PA na 52395, sem executar funções do jogo."""
import argparse
import json
from collections import Counter
from datetime import date
from pathlib import Path
from struct import unpack

from tools.coownership_clock import age88
from tools.coownership_context_value import contextual_argument, cache_argument, youth_component
from src.fm2008.loader import exact, word, LoadError


def adjusted(ca, rep, club_rep, age, limit):
    if not (1 <= ca <= 200 and 0 <= rep <= 10000 and 0 <= club_rep <= 10000
            and 14 <= age <= 100 and 0 <= limit <= 32767):
        raise ValueError('Dados fora do domínio')
    base = ca // 2 + max(rep, club_rep // 2) // 100
    value = base
    if age < 25:
        value += int(((37-age)*0.05)**4 * 0.1 * base * (25-age))
        if value > limit:
            value = max(base, int(limit + (value-limit)*0.35))
    return min(200, max(ca, value))


def native(raw):
    if not 0 <= raw <= 100:
        raise ValueError('Atributo fora da escala')
    return max(1, min(20, (raw+2)//5))


def professional(mem, index, ptr):
    from src.fm2008.medical_department import LAYOUT
    tag = word(mem, ptr)
    for role,(offset,expected,person_tag) in LAYOUT.items():
        if tag != expected:
            continue
        person = ptr+offset
        staff = index.resolve(person,'comissao')
        if (len(staff)!=1 or staff[0].role!=role or word(mem,person)!=person_tag
                or word(mem,person+20)!=staff[0].id or word(mem,person-4)!=0):
            raise LoadError('Person da comissão não confirmada')
        attrs = word(mem,ptr+44)
        if not 65536 <= attrs <= 0xffffffff-68:
            raise LoadError('Bloco Coach inválido')
        ca,pa = exact(mem,attrs+56,2)
        return dict(id=staff[0].id,name=staff[0].name,role=role,
                    job=exact(mem,person+116,1)[0],raw_ca=ca,raw_pa=pa,
                    judging_ca=native(ca),judging_pa=native(pa))
    raise LoadError('NonPlayer desconhecido')


def select(teams):
    """Equipes em ordem nativa, com listas já validadas."""
    for c in teams[0] if teams else ():
        if c['job'] & 128:
            return 'lista_128',c
    for team in teams:
        for c in team:
            if c['job'] & 126 == 20:
                return 'lista_20',c
    for team in teams:
        if team:
            return 'reputacao_atual',max(team,key=lambda c:c['rep'])
    return None,None


def global_view(mem,index,ptr):
    if not 65536 <= ptr <= 2**32-316 or (
            word(mem,ptr),word(mem,ptr+4),word(mem,ptr+52)) != (0x15B09CC,0x15B0ADC,0x15B06E4):
        raise LoadError('Global não confirmado')
    q = word(mem,ptr+44)
    if not 65536 <= q <= 2**32-68 or word(mem,q)!=0x1510144:
        raise LoadError('Atributos globais inválidos')
    ca,pa = exact(mem,q+56,2)
    return dict(id=unpack('<i',exact(mem,ptr+72,4))[0],name=None,role='global',
                staff_hits=len(index.resolve(ptr+52,'comissao')),raw_ca=ca,raw_pa=pa,
                judging_ca=native(ca),judging_pa=native(pa))


def club_view(mem,index,cid,trace=None):
    from src.fm2008.squad import _teams,_vector
    choices = _teams(mem,index,cid)
    if not choices or choices[0].team_type != 0 or len(choices)>127:
        raise LoadError('Sem primeira equipe convencional')
    club = choices[0].club.ptr
    t = choices[0].team.ptr
    if word(mem,t+56)!=club or exact(mem,t+64,1)!=b'\0':
        raise LoadError('Proprietário ou categoria divergente')
    direct = word(mem,t+116)
    alt = word(mem,club+256)
    shared = word(mem,0x1b1ee0c)
    if trace is None:
        trace = {}
    trace.update(first_team=choices[0].team.id,direct=bool(direct),
                 club256=bool(alt),same_global=bool(alt and alt==shared),teams=[])
    if direct:
        return 'direto',professional(mem,index,direct)
    teams=[]
    for choice in choices:
        t=choice.team.ptr
        group=exact(mem,t+64,1)[0]
        count=exact(mem,t+200,1)[0]
        if count>127 or word(mem,t+56)!=club:
            raise LoadError('Equipe ou contagem inválida')
        team=[]
        for ptr in _vector(mem,word(mem,t+196),count):
            if not ptr:
                raise LoadError('NonPlayer nulo na lista')
            candidate=professional(mem,index,ptr)
            candidate.update(team_id=choice.team.id,rep=unpack('<h',exact(mem,ptr+10,2))[0])
            if group:
                from src.fm2008.medical_department import LAYOUT
                person=ptr+LAYOUT[candidate['role']][0]
                candidate['job']=exact(mem,person+100,1)[0]
            team.append(candidate)
        teams.append(team)
        trace['teams'].append(dict(team_id=choice.team.id,group=group,members=team))
    state,member=select(teams)
    if member:
        return state,member
    if alt:
        return 'club_256',global_view(mem,index,alt) if alt==shared else professional(mem,index,alt)
    if word(mem,club) not in (0x15996c4,0x15eb544):
        raise LoadError('Contexto de clube desconhecido')
    nation=word(mem,club+220)
    if not shared or not nation:
        return 'sem_avaliador',None
    if index.snapshot.nations.count(nation)!=1:
        raise LoadError('Nação do contexto não confirmada')
    rep=unpack('<h',exact(mem,choices[0].team.ptr+112,2))[0]
    trace.update(nation=word(mem,nation+20),team_rep=rep,projected_ca_pa=max(20,min(180,rep//50)))
    return 'global_projetado',global_view(mem,index,shared)


def live(source,index,rows):
    from src.fm2008.player_capture import CaptureReads
    from src.fm2008.player import PlayerSnapshot
    from src.fm2008.squad import _teams
    mem = CaptureReads(source)
    if index.snapshot.build.name!='v8_0_2v1':
        raise LoadError('Requer 52395')
    persons, clubs, traces = {},{},{}
    for r in rows:
        pid,cid = r['player_id'],r['club_id']
        if cid not in clubs:
            try:
                clubs[cid] = club_view(mem,index,cid,traces.setdefault(cid,{}))
            except (LoadError,OSError,ValueError) as exc:
                clubs[cid] = (str(exc),None)
        if not r['roster_side']:
            continue
        shot = PlayerSnapshot.from_id(mem,index,pid)
        p = shot.player.identity.ptr
        if (str(shot.player.game_date)!='2007-07-13' or word(mem,p)!=0x15ab414
                or word(mem,p+236)!=0x15ab12c or word(mem,p+232)!=0):
            raise LoadError('Data ou classe incompatível')
        for j,c in enumerate((shot.player.contract,shot.secondary_contract)):
            old, = [x for x in rows if x['player_id']==pid and x['index']==j]
            if not c or word(mem,c.club+20)!=old['club_id'] or word(mem,c.pointer+64)!=old['raw64']:
                raise LoadError('Par divergente')
        team = word(mem,p+236+112)
        if not team or len(index.resolve(team,'equipe'))!=1 or word(mem,team+56)!=shot.player.contract.club or exact(mem,team+64,1)!=b'\0':
            raise LoadError('Clube do elenco divergente')
        first = _teams(mem,index,cid)[0].team.ptr
        ref = word(mem,first+84)
        if not ref:
            alt = word(mem,p+236+84)
            if alt:
                hits = index.resolve(alt,'clube')
                if len(hits)!=1:
                    raise LoadError('Clube alternativo não resolvido')
                teams = _teams(mem,index,hits[0].id)
                ref = word(mem,teams[0].team.ptr+84) if teams else 0
        limit = (unpack('<h',exact(mem,ref+132,2))[0]+5)*8 if ref else 40
        info = shot.player.info
        if (info.ca,info.current_rep,info.world_rep,word(mem,first+112)&65535)!=(r['ca'],r['current_rep'],r['world_rep'],r['team_rep']):
            raise LoadError('Atributos alterados')
        persons[pid] = dict(pa=info.pa,limit=limit,birth=str(info.birthday))
    mem.verify()
    index.snapshot.validate(source)
    return persons,clubs,traces


def analyze(rows,clock,observed=None):
    people = {p['id']:p for p in clock['players']}
    if (len(people)!=len(clock['players']) or not people or len(rows)!=2*len(people)
            or {(x['player_id'],x['index']) for x in rows}!={(i,j) for i in people for j in (0,1)}):
        raise ValueError('Censos incompatíveis')
    roster = {r['player_id']:r for r in rows if r['roster_side']}
    if len(roster)!=len(people) or sum(bool(r['roster_side']) for r in rows)!=len(people):
        raise ValueError('Elenco ambíguo')
    day = date.fromisoformat(clock['clocks']['0x1b1ee10']['date'])
    if day!=date(2007,7,13):
        raise ValueError('Referência incompatível')
    result = []
    for r in rows:
        i = r['player_id']
        b = people[i]['birth']
        age = age88(date.fromisoformat(b),day)
        args = (r['ca'],r['current_rep'],roster[i]['team_rep'],age)
        lo,hi = adjusted(*args,40),adjusted(*args,32767)
        item = dict(player_id=i,club_id=r['club_id'],index=r['index'],age=age,
                    raw64=r['raw64'],pa40=lo,pa_uncapped=hi,source='offline')
        if observed:
            data = observed[0][i]
            if data['birth']!=b:
                raise LoadError('Nascimento alterado')
            state,staff = observed[1][r['club_id']]
            a = adjusted(*args,data['limit'])
            item.update(data,source=state,staff=staff,adjusted=a,
                        cache_arg=cache_argument(a,r['world_rep'],r['ca']))
            if state=='sem_avaliador':
                estimate=a//2+r['current_rep']//100
                item.update(estimate=estimate,delta=estimate-data['pa'])
            if staff and 1<=data['pa']<=200:
                estimate = contextual_argument(data['pa'],a,staff['judging_pa'],i,staff['id'])
                item.update(estimate=estimate,delta=estimate-data['pa'],
                            youth=youth_component(estimate,(day-date.fromisoformat(b)).days/365))
        result.append(item)
    return dict(clubs=observed[2] if observed and len(observed)>2 else {},summary=dict(players=len(people),contracts=len(rows),
                sources=Counter(x['source'] for x in result),
                estimated=sum('estimate' in x for x in result),
                sensitive_players=sum(x['index']==0 and x['pa40']!=x['pa_uncapped'] for x in result)),
                rows=result)


def compare(report,previous):
    def keyed(data):
        rows=data['rows']
        table={(x['player_id'],x['club_id'],x['index']):x for x in rows}
        if len(table)!=len(rows):
            raise ValueError('Chave duplicada')
        return table
    old,new=keyed(previous),keyed(report)
    if old.keys()!=new.keys():
        raise ValueError('Censos diferentes')
    changes=[]
    pending=[]
    resolved=Counter()
    for k,x in old.items():
        y=new[k]
        if any(x[f]!=y[f] for f in ('raw64','birth','pa','limit','adjusted')):
            raise ValueError(f'Dados alterados em {k}')
        if x['source']=='direto' and any(x.get(f)!=y.get(f) for f in ('source','staff','estimate')):
            changes.append(k)
        if 'estimate' not in y:
            pending.append(k)
        elif 'estimate' not in x:
            resolved[y['source']]+=1
    return dict(changed_direct=changes,new_estimates=resolved,pending=pending)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('amount',type=Path)
    parser.add_argument('clock',type=Path)
    parser.add_argument('--live',action='store_true')
    parser.add_argument('--save',type=Path,required=True)
    parser.add_argument('--against',type=Path)
    args=parser.parse_args()
    if args.against and not args.live:
        parser.error('--against requer --live')
    rows=json.loads(args.amount.read_text(encoding='utf-8-sig'))['rows']
    clock=json.loads(args.clock.read_text(encoding='utf-8-sig'))
    report=analyze(rows,clock)
    if args.live:
        from src.fm2008.windows import game
        from src.fm2008.loader import load
        from src.fm2008.entities import build_index
        with game() as (source,version,private):
            index=build_index(source,load(source,version,private,include_nations=True))
            report=analyze(rows,clock,live(source,index,rows))
    if args.against:
        report['summary']['comparison']=compare(report,json.loads(args.against.read_text(encoding='utf-8-sig')))
    with args.save.open('x',encoding='utf-8') as out:
        json.dump(report,out,ensure_ascii=False,indent=2)
    print(json.dumps(report['summary'],indent=2))

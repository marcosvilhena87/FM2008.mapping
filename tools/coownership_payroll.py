"""Auditoria salarial italiana da 52395, sem executar virtuais do jogo."""
import argparse
import json
import zipfile
from collections import Counter
from pathlib import Path

from tools.coownership_clock import model, bounds, unlinked


def originals(database, sources):
    from tools.coownership_classification import fields, read_db
    from tools.coownership_db800 import version_of
    with zipfile.ZipFile(database) as z:
        version = version_of(z)
        blob = read_db(z, 'people')
    wages = {}
    for pid, source in sources.items():
        contracts = source['contracts']
        for info, c in zip(fields(blob, source['offset'], contracts, version), contracts):
            if c['matched_club'] is None:
                continue
            key = int(pid), c['matched_club']
            if key in wages:
                raise ValueError('Clube duplicado na origem')
            wages[key] = info['wage_raw']
    return wages


def half(nation, method, field100=None, field233=None):
    if method == 0x433b70:
        return True
    if method == 0xd6d1b0:
        if field100 is None or field233 is None:
            return None
        if not field100 or field233:
            return True
    elif method is not None:
        return None
    return nation is not None and nation not in (765,796,776,769,771,788)


def collect(rows):
    from src.fm2008.windows import game
    from src.fm2008.loader import load, word, exact, LoadError
    from src.fm2008.entities import build_index
    from src.fm2008.squad import _teams
    from src.fm2008.player_capture import CaptureReads
    from tools.coownership_judgment import live
    with game() as (source, version, private):
        idx = build_index(source, load(source, version, private, include_nations=True))
        live(source, idx, rows)
        mem = CaptureReads(source)
        clubs = {}
        for cid in sorted({r['club_id'] for r in rows}):
            t = _teams(mem, idx, cid)[0]
            club = t.club.ptr
            nation = word(mem, club+220)
            if nation not in idx.snapshot.nations or word(mem, nation+20) != 776:
                raise LoadError('Nação italiana não confirmada')
            comp = word(mem, t.team.ptr+84)
            if comp and comp not in idx.snapshot.leagues:
                raise LoadError('Competição fora do índice')
            fn = word(mem, word(mem, comp)+156) if comp else None
            a = b = None
            if fn == 0xd6d1b0:
                a = bool(word(mem, comp+100))
                b = exact(mem, comp+233, 1)[0]
            clubs[cid] = dict(method=hex(fn) if fn else None, field100_present=a,
                              field233=b, half_now=half(776,fn,a,b),
                              nation247=int.from_bytes(exact(mem,nation+247,1),'little',signed=True))
        mem.verify()
        idx.snapshot.validate(source)
        return clubs


def audit(rows, clock, market, wages, clubs=None):
    sides = {(r['player_id'],r['index']):r for r in rows}
    people = {p['id']:p for p in clock['players']}
    controls = {(x['player'],x['index']):x for x in market['rows']}
    if (len(rows)!=len(sides) or len(people)!=len(clock['players']) or
            set(sides)!={(p,i) for p in people for i in (0,1)} or
            len(controls)!=len(market['rows']) or
            set(controls)!={k for k,r in sides.items() if r['raw64']>0}):
        raise ValueError('Cobertura inconsistente')
    totals, below, matches, now = Counter(), Counter(), Counter(), Counter()
    output = []
    for (pid,i),r in sides.items():
        c,y = r['club_id'],r['raw64']
        other = sides[pid,1-i]
        w = wages.get((pid,c))
        status = ('missing' if w is None else 'same' if w==r['wage']
                  else 'zero_source' if not w else 'changed')
        totals[status]+=1
        row = dict(player=pid,index=i,club=c,raw64=y,db_wage=w,wage=r['wage'],status=status)
        output.append(row)
        if y==0:
            continue
        p = people[pid]
        age = p['ages']['0x1b1ee10']-3*(p['gk']>=15)
        x = controls[pid,i]
        if (x['club'],x['raw64'],x['control36'])!=(c,y,p['value36']):
            raise ValueError('Controle incompatível')
        def calc(price,d,own=r,ref=other):
            return model(own,ref,price,age,p['v224'],p['v228'],
                         national_half=d in (2,8),quarter=d in (4,8))
        for d in (1,2,4,8):
            if (calc(0,d),calc(x['market36'],d))!=(x['floors'][str(d)],x['control64'][str(d)]):
                raise ValueError('Piso ou controle divergente')
        floor = calc(0,2)
        if y<floor:
            below[status]+=1
        if y==calc(x['market36'],2):
            matches[status]+=1
        row.update(floor2=floor,control2=calc(x['market36'],2),below2=y<floor,
                   interval2=bounds(lambda v:calc(v,2),y),
                   absent2=bounds(lambda v:unlinked(r,v,True),y))
        ref = wages.get((pid,other['club_id']))
        if w is not None and (r['roster_side'] or ref is not None):
            own = dict(r,wage=w)
            alt = dict(other,wage=ref if ref is not None else other['wage'])
            row['db_floors'] = {d:calc(0,d,own,alt) for d in (1,2,4,8)}
        if clubs:
            h = clubs[c]['half_now']
            q = clubs[r['club_id'] if r['roster_side'] else other['club_id']]['nation247']<12
            if h is None:
                now['unknown']+=1
            else:
                d = (2 if h else 1)*(4 if q else 1)
                row.update(current_divisor=d,current_control=calc(x['market36'],d))
                now['divisor_'+str(d)]+=1
                now['matches']+=int(row['current_control']==y)
    return dict(summary=dict(wages=totals,below2=below,matches2=matches,current=now),
                clubs=clubs,rows=output)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('amount','clock','market'):
        parser.add_argument(key,type=Path)
    parser.add_argument('--live',action='store_true')
    parser.add_argument('--database',type=Path)
    parser.add_argument('--archive',type=Path)
    parser.add_argument('--save',type=Path,required=True)
    args=parser.parse_args()
    def read(path):
        return json.loads(path.read_text(encoding='utf-8-sig'))
    if bool(args.database)!=bool(args.archive):
        parser.error('Use --database e --archive juntos')
    rows=read(args.amount)['rows']
    wages={}
    if args.database:
        from tools.coownership_db800 import compare_db
        db=compare_db(read(args.archive),args.database)
        wages=originals(args.database,db["sources"])
    report=audit(rows,read(args.clock),read(args.market),wages,collect(rows) if args.live else None)
    if args.database:
        report["summary"]["database"]=db["summary"]["database"]
    with args.save.open('x',encoding='utf8') as f:
        json.dump(report,f,indent=2)
    print(json.dumps(report['summary'],indent=2))

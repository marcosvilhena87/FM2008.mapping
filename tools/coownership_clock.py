"""Datas e ensaio condicional de +64 na 52395. Nunca executa métodos do jogo."""
import argparse
from calendar import isleap
from collections import Counter
from datetime import date, timedelta
import json
from pathlib import Path
from struct import unpack

from src.fm2008.player_info import decode_date


def age88(birth, day):
    """0xC80B80 para datas humanas, inclusive o caso de 29 de fevereiro."""
    if not birth or not day or birth > day or day.year-birth.year > 127:
        return None
    b = birth.timetuple().tm_yday-1
    d = day.timetuple().tm_yday-1
    if abs(b-d) <= 1:
        if isleap(birth.year) and not isleap(day.year) and b > 58:
            b -= 1
        elif not isleap(birth.year) and isleap(day.year) and b > 59:
            b += 1
    return min(100,max(14,day.year-birth.year-int(b>d)))


def model(r, other, economic, age, v224, v228, *, national_half=False, quarter=False):
    """Cenário com vínculo de referência no clube do elenco. Sem overflow."""
    rep = r["current_rep"]
    salary = max(r["wage"],other["wage"]) if not r["roster_side"] else r["wage"]
    weeks = r["days"]//7 if r["team_rep"] >= 7250 else 52
    if weeks <= 0 or economic < 0 or salary < 0:
        raise ValueError("Entradas fora do cenário")
    div = 25 if r["team_rep"] < 1500 else 20 if r["team_rep"] < 3000 else 15 if r["team_rep"] < 4750 else 10
    n = max(economic//div, salary*weeks*(10000+r["world_rep"])//100000)
    if rep < 5750:
        factor, cap = (50,50000) if rep < 4250 else (75,100000)
        n = n*factor//100
        if n > cap:
            n = cap+(n-cap)//4
    if national_half:
        n //= 2
    if r["roster_side"]:
        if age < 19 and rep < 3750:
            return 0
        if age < 21 and rep < (85+v224)*50:
            pct = 25 if rep < 3250 and v228 < 15 else 35 if v228 < 10 else 50
        elif rep < 3500 and r["team_rep"] < 4250:
            pct = 40
        elif 22 < age < 32 and (rep < 4250 or v224 > 15):
            pct = 75
        else:
            pct = 105 if v224 < 6 and age < 32 else 90
        n = (n*pct//100)*{1:110,2:85,3:75,4:35}.get(r["role37"],25)//100
    elif other["team_rep"] < 4250:
        n //= 2
    return n//4 if quarter else n


def unlinked(r, economic, national_half=False):
    """Person +0x17C nulo, sem clube de referência para os ajustes finais."""
    rep, club = r["current_rep"], r["team_rep"]
    div = 25 if club < 1500 else 20 if club < 3000 else 15 if club < 4750 else 10
    n = economic // div
    if rep < 2750 and club < 4250:
        pct, limit, excess = 25, 5000, 10
    elif rep < 4250:
        pct, limit, excess = 50, 50000, 25
    elif rep < 5750:
        pct, limit, excess = 75, 100000, 25
    else:
        return n//2 if national_half else n
    n = n*pct//100
    if n > limit:
        n = limit+(n-limit)*excess//100
    return n//2 if national_half else n


def bounds(fn, value):
    """Intervalo inverso em [0, INT_MAX] de um cenário monótono."""
    def first(target):
        lo, hi = 0, 2**31
        while lo < hi:
            mid = (lo+hi)//2
            if fn(mid) < target:
                lo = mid+1
            else:
                hi = mid
        return lo
    a,b = first(value),first(value+1)
    return [a,b-1] if a < b else None


def evaluate(data, origins):
    def key(x):
        return x["player_id"],x["club_id"],x["index"],x["end"]
    rows = data["rows"]
    db = {key(x):x for x in origins["rows"]}
    sides = {(x["player_id"],x["index"]):x for x in rows}
    if (len(db)!=len(origins["rows"]) or len(sides)!=len(rows) or
            len(rows)!=len(db) or set(map(key,rows))!=db.keys()):
        raise ValueError("Censos incompatíveis")
    result, stats, controls = [], Counter(), []
    for r in rows:
        pid, i = r["player_id"],r["index"]
        other = sides[pid,1-i]
        if other["roster_side"] == r["roster_side"]:
            raise ValueError("Elenco ambíguo")
        original = db[key(r)]
        birth = original.get("birth_candidate")
        birth = date.fromisoformat(birth) if birth else None
        age = age88(birth,date(2007,1,1))
        if birth and r["roster_side"]:
            controls.append((birth,r["current_rep"],r["raw64"]==0))
        item = dict(player_id=pid,club_id=r["club_id"],name=original["name"],raw64=r["raw64"],
                    age_jan1=age,age_jul13=age88(birth,date(2007,7,13)))
        if r["raw64"] == 0:
            status = "zero_sem_data" if age is None else "zero_compativel" if (
                r["roster_side"] and age<19 and r["current_rep"]<3750) else "zero_divergente"
        elif age is None and r["roster_side"]:
            status = "positivo_sem_data"
        else:
            def fn(v):
                return model(r,other,v,age,10,10)
            item["minimum"] = fn(0)
            item["economic_interval"] = bounds(fn,r["raw64"])
            status = "inversao_possivel" if item["economic_interval"] else "fora_do_cenario"
        if r["raw64"] > 0:
            item["unlinked_interval"] = bounds(lambda v: unlinked(r,v),r["raw64"])
        stats[status]+=1
        result.append(dict(item,state=status))
    days = [date(2006,1,1)+timedelta(days=i) for i in range(730)]
    matches = [day for day in days if all((age88(b,day)<19 and rep<3750)==zero
                                         for b,rep,zero in controls)]
    return dict(summary=dict(unlinked_positive=sum(bool(x.get("unlinked_interval")) for x in result),states=stats,controls=len(controls),days=len(matches),
                first=min(matches,default=None),last=max(matches,default=None)),
                scenario="01/01/2007, sem ajuste de goleiro, virtuais 10/10, sem fatores nacionais. Inversão não é previsão.",rows=result)


def live(source,index,data):
    from src.fm2008.player import PlayerSnapshot
    from src.fm2008.player_capture import CaptureReads
    from src.fm2008.loader import exact,word,LoadError
    mem = CaptureReads(source)
    if index.snapshot.build.name != "v8_0_2v1":
        raise LoadError("Requer 52395")
    def read_clock(addr):
        d,y = unpack("<HH",exact(mem,addr+4,4))
        return dict(day=d,year=y,date=decode_date(y,d))
    clocks = {hex(a):read_clock(a) for a in (0x1b1ee10,0x1b1ee1c,0x1b20590)}
    out = []
    for r in data["rows"]:
        if not r["roster_side"]:
            continue
        shot = PlayerSnapshot.from_id(mem,index,r["player_id"])
        p = shot.player.identity.ptr
        if (str(shot.player.game_date)!="2007-07-13" or word(mem,p)!=0x15ab414 or
                not shot.skills or not shot.secondary_contract):
            raise LoadError(f"Captura incompatível em {r['player_id']}")
        for j,c in enumerate((shot.player.contract,shot.secondary_contract)):
            old, = [x for x in data["rows"] if x["player_id"]==r["player_id"] and x["index"]==j]
            if (word(mem,c.club+20)!=old["club_id"] or str(c.end)!=old["end"] or
                    c.salary!=old["wage"] or unpack("<i",exact(mem,c.pointer+64,4))[0]!=old["raw64"]):
                raise LoadError("Par alterado")
        birth = shot.player.info.birthday
        gk = shot.skills.positions["PosGK"]
        person = p+236
        if word(mem,person)!=0x15ab12c or word(mem,person-4)!=0:
            raise LoadError("Vista Person divergente")
        ptr = word(mem,person+204)
        if ptr and not 65536<=ptr<2**32-32:
            raise LoadError("Referência de atributos inválida")
        attr = unpack("<bb",exact(mem,ptr+30,2)) if ptr else (0,0)
        out.append(dict(id=r["player_id"],birth=birth,gk=gk,v224=attr[0],v228=attr[1],
                        value36=word(mem,p+36),ages={k:age88(birth,v["date"]) for k,v in clocks.items()}))
    mem.verify()
    index.snapshot.validate(source)
    return dict(clocks=clocks,checked=len(out),players=out)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("amount",type=Path)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--live",action="store_true")
    mode.add_argument("--origins",type=Path)
    parser.add_argument("--save",type=Path,required=True)
    args=parser.parse_args()
    data=json.loads(args.amount.read_text(encoding="utf-8-sig"))
    if args.live:
        from src.fm2008.windows import game
        from src.fm2008.entities import build_index
        from src.fm2008.loader import load
        with game() as (source,version,private):
            report=live(source,build_index(source,load(source,version,private,include_nations=True)),data)
    else:
        report=evaluate(data,json.loads(args.origins.read_text(encoding="utf-8-sig")))
    with args.save.open("x",encoding="utf-8") as f:
        json.dump(report,f,default=str,ensure_ascii=False,indent=2)
    print(json.dumps({k:v for k,v in report.items() if k not in ("players","rows")},default=str,indent=2))

"""Conferência passiva dos pares italianos da build 52395."""
import argparse
from collections import Counter
import json
from pathlib import Path
from struct import unpack

from src.fm2008.coownership import capture
from src.fm2008.contracts import contract_count
from src.fm2008.entities import build_index
from src.fm2008.loader import load, word, exact, LoadError
from src.fm2008.player_capture import CaptureReads


def italy(mem, nations):
    hits = [n for n in nations if n and word(mem,n)==0x15AA73C and word(mem,n+20)==776]
    if len(hits)!=1:
        raise LoadError("Itália ausente ou ambígua")
    n = hits[0]
    result = dict(nation=776, raw500=unpack("<i",exact(mem,n+500,4))[0])
    p = word(mem,n+460) if exact(mem,0x1b1ede4,1)[0] else 0
    for offset in (40,92):
        if not 65536 <= p < 2**32-128:
            return dict(result, state="sem_caminho_direto")
        p = word(mem,p+offset)
    if not 65536 <= p < 2**32-128 or word(mem,p)!=0x16594b4:
        return dict(result, state="regra_nao_confirmada")
    maximum, minimum = unpack("<bb",exact(mem,p+81,2))
    return dict(result,state="ITA_TRANSFER_RULES", age51=maximum, age52=minimum)


def check(source, index, data):
    snap = index.snapshot
    if snap.build.name != "v8_0_2v1" or data["build"] != snap.build.name:
        raise LoadError("Requer 52395")
    cases = data["cases"]
    ids = [c["player_id"] for c in cases]
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("Censo vazio ou duplicado")
    mem = CaptureReads(source)
    rule = italy(mem,snap.nations)
    _, _, shots = capture(mem,index,ids)
    rows = []
    for c, shot in zip(cases,shots):
        if (str(shot.game_date)!=c["game_date"] or len(c["contracts"])!=2
                or shot.status!="registro_e_par_confirmados" or shot.person_key!=c["person_key"]):
            raise LoadError(f"Partida ou par divergente em {shot.player_id}")
        person = snap.persons[shot.person_slot]
        link = word(mem,person+160)
        if contract_count(mem,person+160,link)!=2:
            raise LoadError("Par alterado")
        for i, side in enumerate(shot.contracts):
            old = c["contracts"][i]
            p = word(mem,link+4*i)
            if ((side.club_id,str(side.start),str(side.end))!=(old["club_id"],old["start"],old["end"])
                    or word(mem,p)!=0x12A7F74 or word(mem,p+4)!=person
                    or word(mem,word(mem,p+8)+20)!=side.club_id):
                raise LoadError(f"Contrato divergente em {shot.player_id}")
            rows.append(dict(player_id=shot.player_id,club_id=side.club_id,index=i,
                             type58=exact(mem,p+58,1)[0],wage=unpack("<i",exact(mem,p+16,4))[0],
                             raw59_60=list(exact(mem,p+59,2)),end=str(side.end)))
    mem.verify()
    snap.validate(source)
    return dict(rule=rule,checked=len(rows),types=Counter(r["type58"] for r in rows),rows=rows)


if __name__ == "__main__":
    from src.fm2008.windows import game
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("--save",type=Path,required=True)
    args = parser.parse_args()
    data = json.loads(args.archive.read_text(encoding="utf-8-sig"))
    with game() as (source,version,private):
        result = check(source,build_index(source,load(source,version,private,include_nations=True)),data)
    with args.save.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!="rows"},indent=2))

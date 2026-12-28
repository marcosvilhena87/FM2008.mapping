"""Isola as palavras do vínculo contratual sem autorizar edição."""
import argparse
from collections import Counter
import json
from src.fm2008.contracts import contract_count, LOAN_TAG
from src.fm2008.entities import build_index
from src.fm2008.loader import exact, CONTRACT_LINK, LoadError, load, word
from src.fm2008.player import PlayerSnapshot, LAYOUTS
from src.fm2008.player_capture import CaptureReads


from src.fm2008.player_info import decode_date
from struct import unpack

FULL = 0x12A7F74
CLASSES = {FULL: "FULL_CONTRACT", LOAN_TAG: "LOAN_CONTRACT", 0x159A8E4: "CONTRACT"}


def describe(mem, index, e, ptr, day):
    tag = word(mem, ptr)
    result = dict(native=CLASSES.get(tag, hex(tag)))
    if tag not in CLASSES:
        return result
    if tag == FULL:
        result["raw_70"] = exact(mem, ptr+70, 1)[0]
    owner, club = word(mem, ptr+4), word(mem, ptr+8)
    clubs = index.resolve(club, "clube") if club else ()
    def date_at(offset):
        d, y = unpack("<hh", word(mem, ptr+offset).to_bytes(4, "little"))
        return decode_date(y, d)
    a, b = date_at(24), date_at(32)
    phase = "indeterminada"
    if day and a and b and a <= b:
        phase = "futuro" if a > day else "anterior" if b < day else "data_no_intervalo"
    result.update(owner={e.ptr: "Player", e.ptr+236: "Person", 0: "nulo"}.get(owner, "outro"),
                  club=clubs[0].id if len(clubs)==1 else None,
                  start=a.isoformat() if a else None, end=b.isoformat() if b else None,
                  phase=phase)
    return result


def state(value):
    if not value:
        return "nulo"
    if value < 65536 or value > 0xfffffffc:
        return "invalido"
    return "candidato"


def inspect(mem, snap, e):
    p = e.ptr
    if (e.kind != "jogador" or not 0 <= e.slot < len(snap.players)
            or snap.players[e.slot] != p or word(mem, snap.players_vector+4*e.slot) != p
            or word(mem, p) != LAYOUTS[snap.build.name].player_tag
            or word(mem, p+256) != e.id):
        raise LoadError("Identidade Player divergente")
    link = word(mem, p+CONTRACT_LINK)
    row = {"link": state(link)}
    if snap.build.name == "v8_0_2v1":
        row["count"] = contract_count(mem, p+CONTRACT_LINK, link)
    if not link or state(link) != "candidato" or link > 0xfffffff8:
        if link:
            row.update(link="invalido", raw_link=link)
        return row
    for label, offset in (("main", 0), ("second", 4)):
        if offset and row.get("count") == 1:
            row[label] = "fora_da_lista"
            continue
        value = word(mem, link+offset)
        if offset and row.get("count") == 2 and state(value) == "candidato":
            row["second_tag"] = hex(word(mem, value))
            row["loan_tag"] = word(mem, value) == LOAN_TAG
        row[label] = state(value)
        if row[label] == "invalido":
            row["raw_"+label] = value
    return row


def probe(source, index, key, census=False):
    mem = CaptureReads(source)
    s = index.snapshot
    s.validate(mem)
    shot = PlayerSnapshot.from_id(mem, index, key, detailed=False)
    e = shot.player.identity
    row = inspect(mem, s, e)
    result = dict(build=s.build.name, date=str(shot.player.game_date), id=e.id,
                  name=e.name, slot=e.slot, fields=row, ca=shot.player.info.ca,
                  pa=shot.player.info.pa)
    if row["link"] != "invalido" and row.get("main") != "invalido":
        try:
            detailed = PlayerSnapshot.diagnostic_from_id(mem, index, key)
            contract = detailed.player.contract
            result.update(main_read=contract is not None,
                          loan_diagnostic=detailed.loan_evidence.state,
                          clubs=[c.id for c in detailed.contract_clubs],
                          relations=len(detailed.player.relations))
        except (LoadError, OSError) as exc:
            result["detail_error"] = str(exc)
    if census:
        groups, errors, adjacent, low = Counter(), [], Counter(), Counter()
        controls = Counter()
        tags, pairs, cases = Counter(), Counter(), []
        for other in index.entities:
            if other.kind != "jogador":
                continue
            try:
                fields = inspect(mem, s, other)
                if "count" in fields:
                    adjacent[str(fields["count"])+"/"+fields.get("second","-")] += 1
                if fields.get("count") == 1:
                    primary = word(mem, word(mem, other.ptr+CONTRACT_LINK))
                    if primary and word(mem, primary) == FULL:
                        controls[exact(mem, primary+70, 1)[0]] += 1
                if fields.get("count") == 2:
                    if fields["main"] == fields["second"] == "candidato":
                        link = word(mem, other.ptr+CONTRACT_LINK)
                        first, second = word(mem, link), word(mem, link+4)
                        a = describe(mem, index, other, first, shot.player.game_date)
                        b = describe(mem, index, other, second, shot.player.game_date)
                        pairs[a["native"]+"/"+b["native"]] += 1
                        if b["native"] == "FULL_CONTRACT":
                            cases.append(dict(id=other.id, name=other.name, same_pointer=first==second,
                                              first=a, second=b))
                    tags[fields.get("second_tag", fields["second"])] += 1
                if "raw_second" in fields:
                    low[fields["raw_second"]] += 1
                groups["/".join(fields.get(k, "-") for k in ("link","main","second"))] += 1
            except (LoadError, OSError):
                errors.append(other.id)
        result.update(single_full_70=controls, pairs=pairs, full_cases=cases, second_tags=tags, loan_tag=hex(LOAN_TAG), byte_164_by_second=adjacent, low_values=low.most_common(12))
        result.update(conventional_checked=sum(groups.values()), groups=groups,
                      errors=len(errors), examples=errors[:5], index_issues=len(index.issues))
    mem.verify()
    s.validate(source)
    return result


def anchor(index, requested):
    if requested is not None:
        return requested
    players = [e.id for e in index.entities if e.kind == "jogador"]
    if not players:
        raise LoadError("Sem jogador convencional para o censo")
    return 2000001614 if 2000001614 in players else players[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--player", type=int)
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()
    from src.fm2008.windows import game
    with game() as (mem, version, private):
        index = build_index(mem, load(mem, version, private))
        print(json.dumps(probe(mem, index, anchor(index, args.player), args.all), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

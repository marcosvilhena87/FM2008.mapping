"""Isola as palavras do vínculo contratual sem autorizar edição."""
import argparse
from collections import Counter
import json
from src.fm2008.entities import build_index
from src.fm2008.loader import CONTRACT_LINK, LoadError, load, word
from src.fm2008.player import PlayerSnapshot, LAYOUTS
from src.fm2008.player_capture import CaptureReads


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
        row["raw_person_164"] = list(word(mem, p+400).to_bytes(4, "little"))
    if not link or state(link) != "candidato" or link > 0xfffffff8:
        if link:
            row.update(link="invalido", raw_link=link)
        return row
    for label, offset in (("main", 0), ("second", 4)):
        value = word(mem, link+offset)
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
        for other in index.entities:
            if other.kind != "jogador":
                continue
            try:
                fields = inspect(mem, s, other)
                if "raw_person_164" in fields:
                    adjacent[str(fields["raw_person_164"][0])+"/"+fields.get("second","-")] += 1
                if "raw_second" in fields:
                    low[fields["raw_second"]] += 1
                groups["/".join(fields.get(k, "-") for k in ("link","main","second"))] += 1
            except (LoadError, OSError):
                errors.append(other.id)
        result.update(byte_164_by_second=adjacent, low_values=low.most_common(12))
        result.update(conventional_checked=sum(groups.values()), groups=groups,
                      errors=len(errors), examples=errors[:5], index_issues=len(index.issues))
    mem.verify()
    s.validate(source)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--player", type=int, default=2000001614)
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()
    from src.fm2008.windows import game
    with game() as (mem, version, private):
        index = build_index(mem, load(mem, version, private))
        print(json.dumps(probe(mem, index, args.player, args.all), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

"""Auditoria offline dos dois contratos na inicialização da build 52395."""
import argparse
from collections import Counter
from datetime import date, timedelta
import json
from pathlib import Path

CONTROLS = (829394, 7983987, 6100725, 7984581)


def normalize(end, reference, *, loan=False):
    """Bloco 008E73B1, para datas válidas e após as condições de entrada."""
    if not loan and (end-reference).days < 50:
        return reference + timedelta(weeks=52)
    return end


def inverse(end, reference):
    """Pré-imagem condicionada a uma passagem FULL sem mudanças posteriores."""
    delta = (end-reference).days
    if delta < 50:
        return "incompativel"
    return "ambiguo" if delta == 364 else "preservado"


def audit(data, originals=()):
    if data["build"] != "v8_0_2v1" or any(data.get(k) for k in
            ("issues", "errors", "other_keys", "census_errors", "full_pair_unconfirmed")):
        raise ValueError("Build incompatível ou censo incompleto")
    cases = data["cases"]
    records = data["records"]
    if (not cases or len(cases) != data["count"] or len(records) != len(cases)
            or len({c["game_date"] for c in cases}) != 1):
        raise ValueError("Cobertura ou data inconsistente")
    source = {}
    for o in originals:
        key = o["player_id"], o["club_id"]
        if key in source:
            raise ValueError("Original repetido")
        source[key] = date.fromisoformat(o["end"])
    counts = [Counter(), Counter()]
    matrix, flags, states, checks = Counter(), Counter(), Counter(), Counter()
    players, keys, slots, clubs = set(), set(), set(), set()
    rows = []
    for c in cases:
        pid, info = c["player_id"], c["info"]
        key = c["person_key"]
        if (not info or pid in players or key in keys or info["person_key"] != key
                or info["slot"] in slots or not 0 <= info["slot"] < len(records)
                or records[info["slot"]] != info or len(c["contracts"]) != 2
                or c["status"] != "registro_e_par_confirmados"):
            raise ValueError(f"Identidade ou par inválido para {pid}")
        players.add(pid)
        keys.add(key)
        slots.add(info["slot"])
        ref = date.fromisoformat(info["reference_date"])
        side = c["roster_contract_index"]
        pair = c["contracts"]
        if (side not in (0, 1) or pair[side]["club_id"] != c["current_club"]
                or pair[0]["club_id"] == pair[1]["club_id"]):
            raise ValueError(f"Clube divergente para {pid}")
        days = []
        for i, contract in enumerate(pair):
            club = contract["club_id"]
            clubs.add(club)
            end = date.fromisoformat(contract["end"])
            if date.fromisoformat(contract["start"]) > end:
                raise ValueError(f"Intervalo inválido para {pid}")
            delta = (end-ref).days
            days.append(delta)
            counts[i][delta] += 1
            raw = [contract["flag60"], *contract["raw_68_71"]]
            flags["/".join(map(str, raw))] += 1
            state = inverse(end, ref)
            states[state] += 1
            original = source.pop((pid, club), None)
            expected = normalize(original, ref) if original else None
            check = None
            if original:
                check = ("divergente" if expected != end else
                         "ajustado" if original != end else "mantido")
                checks[check] += 1
            rows.append(dict(player_id=pid, name=c["name"], index=i, roster=i == side,
                             club_id=club, club=contract["name"], start=contract["start"],
                             end=end, reference=ref, days=delta, inverse=state,
                             original=original, expected=expected, check=check))
        if days != c["end_minus_reference_days"]:
            raise ValueError(f"Diferença de datas incorreta para {pid}")
        matrix["/".join(map(str, days))] += 1
    if source:
        raise ValueError("Original sem contrato correspondente")
    return dict(summary=dict(date=cases[0]["game_date"], players=len(players),
                             clubs=len(clubs), contracts=len(rows), first=counts[0],
                             second=counts[1], matrix=matrix, raw=flags, inverse=states,
                             original_checks=checks, roster_first=sum(
                                 c["roster_contract_index"] == 0 for c in cases)),
                controls=[r for r in rows if r["player_id"] in CONTROLS], rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--originals", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    def read(p):
        return json.loads(p.read_text(encoding="utf-8-sig"))
    try:
        result = audit(read(args.archive), read(args.originals) if args.originals else ())
        if args.save:
            with args.save.open("x", encoding="utf-8") as stream:
                json.dump(result, stream, indent=2, default=str, ensure_ascii=False)
        print(json.dumps(result["summary"], indent=2))
    except (ValueError, KeyError, IndexError, TypeError, OverflowError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

"""Conferência em leitura de Player e Staff na mesma sessão 52395."""
import json

from tools.field_probe import _hybrid_probe
from src.fm2008.entities import build_index
from src.fm2008.loader import load, LoadError
from src.fm2008.player import PlayerSnapshot
from src.fm2008.player_capture import CaptureReads
from src.fm2008.player_info import read_game_date
from src.fm2008.staff import StaffSnapshot


def report(mem, index):
    snap = index.snapshot
    if snap.build.name != "v8_0_2v1":
        raise LoadError("Somente build 52395")
    day = read_game_date(mem, snap.build.name)
    if not day:
        raise LoadError("Data ausente")
    rows = []
    for link in index.hybrid_players.values():
        capture = CaptureReads(mem)
        item = dict(slot=link.slot, id=link.staff.id)
        try:
            entity = link.checked(capture, index)
            player = PlayerSnapshot.read(capture, index, entity)
            staff = StaffSnapshot.read(capture, index, entity)
            c = staff.career
            if c != player.coach:
                raise LoadError("Carreiras técnicas divergentes")
            p = player.player
            shared = ("personality", "contract", "relations")
            differences = [k for k in shared if getattr(p, k) != getattr(staff, k)]
            medical = _hybrid_probe(capture, player, snap)
            contract = p.contract
            owner = None if contract is None else {
                link.base: "Player", entity.ptr: "Person", 0: "nulo"
            }.get(contract.player, "outro")
            capture.verify()
            item.update(medical_candidate=medical, loan="indeterminado",
                        contract_owner=owner, contract_club_resolved=bool(
                            contract and len(player.contract_clubs) == 1))
            item.update(name=entity.name, player_ca=p.info.ca, player_pa=p.info.pa,
                        coach_ca=c.ca, coach_pa=c.pa, reputations=[c.home_rep, c.current_rep, c.world_rep],
                        coach_attributes=c.attributes is not None,
                        shared_differences=differences,
                        review=bool(differences) or c.attributes is None or not (0 <= c.ca <= 200 and -10 <= c.pa <= 200))
        except (LoadError, OSError, UnicodeError) as exc:
            item["error"] = str(exc)
        rows.append(item)
    snap.validate(mem)
    if read_game_date(mem, snap.build.name) != day:
        raise LoadError("Data mudou")
    return dict(date=day.isoformat(), build=snap.build.name, hybrids=rows,
                distinct_home_current=sum(r["reputations"][0] != r["reputations"][1]
                                          for r in rows if "reputations" in r),
                reviews=sum(bool(r.get("review")) for r in rows),
                unmapped=len(index.unmapped_players), errors=sum("error" in r for r in rows))


if __name__ == "__main__":
    from src.fm2008.windows import game
    with game() as (source, version, private):
        snapshot = load(source, version, private, include_nations=True)
        print(json.dumps(report(source, build_index(source, snapshot)), ensure_ascii=False, indent=2))

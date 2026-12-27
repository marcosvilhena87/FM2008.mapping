"""Captura diagnóstica somente leitura de candidatos, sem promovê-los a campos."""
import argparse
import json
from dataclasses import asdict

from src.fm2008.club import ClubSnapshot
from src.fm2008.entities import PROFILES, build_index
from src.fm2008.loader import LoadError, exact, load, word
from src.fm2008.nation import NationSnapshot
from src.fm2008.player import LAYOUTS, PlayerSnapshot
from src.fm2008.player_capture import CaptureReads
from src.fm2008.player_info import GAME_DATES, read_game_date


def _optional(fn):
    try:
        return fn()
    except (LoadError, OSError):
        return None


def _hybrid_probe(mem, shot, snapshot):
    """P-244 é apenas a hipótese por translação de P-292+48."""
    p = shot.identity.person
    addr = _optional(lambda: word(mem, p-244))
    report = {"offset": -244, "evidence": "hipotese", "pointer_state": "ilegivel",
              "injury_marker": None, "suspension_marker": None}
    if addr is None:
        return report
    if not addr:
        report["pointer_state"] = "nulo"
        return report
    if addr % 4 or not 0x10000 <= addr <= 2**32-33:
        report["pointer_state"] = "invalido"
        return report

    # Não seguir ponteiros que atingem estruturas próprias identificadas.
    known = [(p-292, 556),
             (GAME_DATES[snapshot.build.name], 4),
             (PROFILES[snapshot.build.name][2], 4)]
    # Inclui descritores e vetores globais já carregados, sem varredura
    # de regiões arbitrárias nem alegação de propriedade global.
    for header, vector, count in snapshot.headers:
        known.append((header, 8))
        if header != snapshot.build.players:
            known.append((header-4, 4))
        known.append((vector, 4*count))
    for offset, size in ((160, 8), (208, 12)):
        descriptor = word(mem, p+offset)
        if descriptor:
            known.append((descriptor, size))
    for nation in shot.identity.nations:
        known.append((nation.ptr, 393))
    for name in shot.names.pointers:
        if name:
            known.append((name, 40))
            ref = word(mem, name+36)
            if ref:
                known.append((ref, 12))
                text = word(mem, ref+8)
                if text:
                    # Janela conservadora de leitura, não tamanho de alocação.
                    known.append((text, 1024))
    for component, size in ((shot.skills, 108), (shot.coach, 68),
                            (shot.player.personality, 36), (shot.player.contract, 84),
                            (shot.player.loan, 60)):
        if component and component.pointer:
            known.append((component.pointer, size))
    if shot.relations_ptr and shot.player.relations:
        known.append((shot.relations_ptr, 8*len(shot.player.relations)))
    if any(addr < base+size and base < addr+33 for base, size in known):
        report["pointer_state"] = "sobreposicao_conhecida"
        return report

    layout = LAYOUTS[shot.player.build]
    report["pointer_state"] = "candidato_nao_comprovado"
    for name, off, expected in (("injury_marker", 12, layout.injury_tag),
                                 ("suspension_marker", 24, layout.suspension_tag)):
        marker = _optional(lambda: word(mem, addr+off))
        report[name] = {"raw": marker, "matches": None if marker is None else marker == expected}
        if snapshot.build.name == "v8_0_2v1":
            native = {12: 0x015E9848, 24: 0x015E9884}[off]
            report[name]["native_matches"] = None if marker is None else marker == native
    # Não interpretar os bytes +20/+32 como estados, nem fornecer plano.
    return report


def probe(source, index, kind, key):
    if type(key) is not int or not 0 <= key <= 0xffffffff:
        raise ValueError("ID inválido")
    mem = CaptureReads(source)
    snapshot = index.snapshot
    if not snapshot:
        raise LoadError("Índice sem captura")
    snapshot.validate(mem)
    out = {"build": snapshot.build.name, "kind": kind, "id": key,
           "evidence": "observacao_bruta_sem_enderecamento_comprovado"}
    game_date = _optional(lambda: read_game_date(mem, snapshot.build.name))
    out["game_date"] = game_date.isoformat() if game_date else None
    if kind == "player":
        shot = PlayerSnapshot.diagnostic_from_id(mem, index, key)
        out["loan_diagnostic"] = asdict(shot.loan_evidence)
        out["role"] = shot.player.identity.role
        out["skills_offset_70"] = shot.skills.raw[42] if shot.skills else None
        out["relation_offset_5"] = [r.unknown5 for r in shot.player.relations]
        contract = shot.player.contract
        out["goal_bonus_offset_76"] = contract.goal_bonus if contract else None
        out["controls"] = {
            "contract_gbp": {"salary": contract.salary, "appearance_bonus": contract.appearance_bonus,
                             "clean_sheet_bonus": contract.clean_sheet_bonus} if contract else None,
            "skills_neighbors": {str(off): shot.skills.raw[off-28] for off in (69, 71)}
                                if shot.skills else None,
            "relations": [{"type1": rel.type1, "type3": rel.type3, "value": rel.value,
                           "targets": [{"kind": e.kind, "id": e.id} for e in targets]}
                          for rel, targets in zip(shot.player.relations, shot.relation_targets)],
        }
        if shot.identity.entity.role == "jogador-tecnico":
            out["hybrid_medical"] = _hybrid_probe(mem, shot, snapshot)
        else:
            out["medical_control"] = {
                "injury": shot.status.injury.raw, "suspension": shot.status.suspension.raw}
    elif kind == "nation":
        shot = NationSnapshot.from_id(mem, index, key)
        p = shot.nation.ptr
        out["window_244_269"] = {
            str(off): _optional(lambda: exact(mem, p+off, 1)[0])
            for off in range(244, 270)}
        out["fifa_ranking"] = out["fifa_points"] = None
        out["controls"] = {k: getattr(shot, k) for k in
                           ("development", "eu_member", "importance", "league_standard",
                            "economic_factor", "reputation")}
    elif kind == "club":
        shot = ClubSnapshot.from_id(mem, index, key)
        # A largura de quatro bytes é uma janela diagnóstica, não um tipo.
        raw = _optional(lambda: exact(mem, shot.club.ptr+152, 4))
        out["window_152_155"] = raw.hex() if raw is not None else None
        out["squad_total"] = None
        out["controls"] = {"teams": [{"id": t.choice.team.id, "type": t.choice.team_type,
                                      "count": t.choice.count} for t in shot.teams],
                           "wage_used": shot.finances.wage_used if shot.finances else None}
    else:
        raise ValueError("Tipo de diagnóstico inválido")
    snapshot.validate(mem)
    mem.verify()
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("player", "nation", "club"))
    parser.add_argument("id", type=int)
    args = parser.parse_args()
    from src.fm2008.windows import game
    with game() as (mem, version, private):
        snapshot = load(mem, version, private, include_nations=True)
        index = build_index(mem, snapshot)
        print(json.dumps(probe(mem, index, args.kind, args.id),
                         ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

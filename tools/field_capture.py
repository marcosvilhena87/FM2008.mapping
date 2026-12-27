"""Registro antes/depois da sondagem de candidatos; nunca homologa automaticamente."""
import argparse
from datetime import date, datetime, timezone
import json
import os
from pathlib import Path
import re

from src.fm2008.entities import build_index
from src.fm2008.loader import BUILDS, LoadError, identify, load
from .field_probe import probe

SCHEMA = 1
BUILDS_BY_PRIVATE = {private: build.name for (_, private), build in BUILDS.items()}
CASES = {
    "contract": ("player", "goal_bonus_offset_76"),
    "hybrid-medical": ("player", "hybrid_medical"),
    "medical-control": ("player", "medical_control"),
    "skills": ("player", "skills_offset_70"),
    "relations": ("player", "relation_offset_5"),
    "nation": ("nation", "window_244_269"),
    "club": ("club", "window_152_155"),
}


def _validate_request(case, experiment, stage, observed):
    if case not in CASES or stage not in ("before", "after"):
        raise ValueError("Caso ou etapa inválidos")
    if not isinstance(experiment, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", experiment):
        raise ValueError("Experimento: 1–64 caracteres, letras, dígitos, _ ou -")
    if not isinstance(observed, str) or not observed.strip() or len(observed) > 2000:
        raise ValueError("Registre observação independente (1–2000 caracteres)")


def _validate(record):
    """Valida estrutura e vínculo; não autentica arquivo fornecido por terceiros."""
    if not isinstance(record, dict) or record.get("schema") != SCHEMA:
        raise ValueError("Esquema de captura inválido")
    _validate_request(record.get("case"), record.get("experiment"),
                      record.get("stage"), record.get("observed"))
    if record.get("source") not in ("windows_read_only", "fixture"):
        raise ValueError("Origem não declarada")
    private = record.get("private")
    if type(private) is not int or private not in BUILDS_BY_PRIVATE:
        raise ValueError("Build inválida")
    report = record.get("probe")
    kind, field = CASES[record["case"]]
    if (not isinstance(report, dict) or report.get("build") != BUILDS_BY_PRIVATE[private]
            or report.get("kind") != kind or type(report.get("id")) is not int
            or not 0 <= report["id"] <= 0xffffffff or field not in report
            or not isinstance(report.get("controls"), dict)
            or report.get("evidence") != "observacao_bruta_sem_enderecamento_comprovado"):
        raise ValueError("Sondagem ausente ou incompatível")
    if kind == "player" and report.get("role") not in ("jogador", "jogador-tecnico"):
        raise ValueError("Carreira inválida")
    if record["case"] == "hybrid-medical" and report.get("role") != "jogador-tecnico":
        raise ValueError("Caso médico exige jogador-técnico")
    if record["case"] == "medical-control" and report.get("role") != "jogador":
        raise ValueError("Controle médico exige jogador comum")
    try:
        stamp = datetime.fromisoformat(record["captured_at"])
        if stamp.utcoffset() is None:
            raise ValueError("Data sem fuso")
        if report.get("game_date") is not None:
            date.fromisoformat(report["game_date"])
    except (KeyError, ValueError, TypeError) as exc:
        raise ValueError("Data de captura inválida") from exc
    return stamp


def _record(source, index, *, private, case, key, experiment, stage, observed,
            origin):
    _validate_request(case, experiment, stage, observed)
    if index.snapshot is None or index.snapshot.build.name != BUILDS_BY_PRIVATE.get(private):
        raise LoadError("Build esperada difere da captura")
    record = {"schema": SCHEMA, "source": origin, "private": private,
              "case": case, "experiment": experiment, "stage": stage,
              "observed": observed.strip(),
              "captured_at": datetime.now(timezone.utc).isoformat(),
              "probe": probe(source, index, CASES[case][0], key)}
    _validate(record)
    return record


def collect_fixture(source, index, **kwargs):
    """Caminho explícito para testes; não emite selo de execução real."""
    return _record(source, index, origin="fixture", **kwargs)


def collect_windows(*, private, **kwargs):
    """Origem Windows significa uso do adaptador de leitura, não autenticação do JSON."""
    if os.name != "nt":
        raise LoadError("Coleta em partida requer Windows e FM 2008 aberto")
    from src.fm2008.windows import game
    with game() as (source, version, detected):
        if detected != private:
            raise LoadError(f"Build esperada {private}; detectada {detected}")
        identify(version, detected)
        snapshot = load(source, version, detected, include_nations=True)
        index = build_index(source, snapshot)
        return _record(source, index, private=detected, origin="windows_read_only", **kwargs)


def compare(before, after):
    a, b = _validate(before), _validate(after)
    if before["stage"] != "before" or after["stage"] != "after" or a >= b:
        raise ValueError("Ordem temporal ou etapa inválida")
    for key in ("source", "private", "case", "experiment"):
        if before[key] != after[key]:
            raise ValueError(f"Capturas incompatíveis: {key}")
    p, q = before["probe"], after["probe"]
    for key in ("kind", "id", "role"):
        if p.get(key) != q.get(key):
            raise ValueError(f"Entidade ou carreira mudou: {key}")
    if p.get("game_date") and q.get("game_date") and p["game_date"] > q["game_date"]:
        raise ValueError("Data da partida retrocedeu; use outro experimento")
    field = CASES[before["case"]][1]
    changes = {k: {"before": p.get(k), "after": q.get(k)}
               for k in sorted(set(p) | set(q)) if p.get(k) != q.get(k)}
    return {"schema": SCHEMA, "status": "revisao_manual_necessaria",
            "origin_reported": before["source"], "private": before["private"],
            "case": before["case"], "experiment": before["experiment"], "id": p["id"],
            "candidate": {"field": field, "before": p[field], "after": q[field]},
            "observations": {"before": before["observed"], "after": after["observed"]},
            "controls": {"before": p["controls"], "after": q["controls"]},
            "changes": changes, "homologated": False,
            "note": "Correlação e origem declarada não provam endereço ou significado."}


def _save(data, output):
    # Criação exclusiva: nunca substitui uma evidência anterior.
    with Path(output).open("x", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2, allow_nan=False)
        file.write("\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    get = sub.add_parser("capture")
    get.add_argument("case", choices=CASES)
    get.add_argument("key", type=int)
    get.add_argument("--build", type=int, required=True, choices=BUILDS_BY_PRIVATE)
    get.add_argument("--experiment", required=True)
    get.add_argument("--stage", choices=("before", "after"), required=True)
    get.add_argument("--observed", required=True)
    get.add_argument("--output", required=True, type=Path)
    diff = sub.add_parser("compare")
    diff.add_argument("before", type=Path)
    diff.add_argument("after", type=Path)
    diff.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "capture":
            if args.output.exists():
                raise FileExistsError("Arquivo de evidência já existe")
            result = collect_windows(private=args.build, case=args.case, key=args.key,
                                     experiment=args.experiment, stage=args.stage,
                                     observed=args.observed)
        else:
            if args.output.exists():
                raise FileExistsError("Arquivo de evidência já existe")
            result = compare(json.loads(args.before.read_text(encoding="utf8")),
                             json.loads(args.after.read_text(encoding="utf8")))
        _save(result, args.output)
    except (LoadError, OSError, ValueError) as exc:
        parser.exit(1, f"Coleta não concluída: {exc}\n")
    print(f"Evidência gravada em {args.output} (não homologada)")


if __name__ == "__main__":
    main()

"""Confere a estrutura da matriz sem dependências externas."""

import csv
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]


def index(name):
    with (root / "docs/indices" / (name + ".csv")).open(
        encoding="utf-8", newline=""
    ) as f:
        return list(csv.DictReader(f))


methods = {row["rid"] for row in index("metodos")}
keys = {row["chave"] for row in index("idiomas")}
allowed = {"RID:" + m for m in methods} | {"XML:" + k for k in keys}
for name, count in {
    "metodos": 1375,
    "idiomas": 550,
    "eventos": 199,
    "propriedades": 301,
    "campos_ui": 674,
    "recursos": 21,
    "barra": 19,
    "atalhos": 24,
    "preferred-moves": 48,
    "player": 154,
    "atributos": 54,
    "posicoes": 25,
    "auditoria": 284,
    "personalidade": 8,
    "contratos": 22,
    "insatisfacao": 64,
}.items():
    rows = index(name)
    if len(rows) != count or any(None in row or None in row.values() for row in rows):
        raise SystemExit(f"Índice incompleto {name}")
    for row in rows:
        for field, value in row.items():
            if field.endswith("_em") or field in (
                "rid",
                "inicializador",
                "carga",
                "salva",
                "getter",
                "setter",
                "atalhos",
                "usos",
                "leitura",
                "escrita",
            ):
                if value != "-" and not set(value.split()) <= methods:
                    raise SystemExit(f"RID não encontrado em {name} {field} {value}")
if len(methods) != 1375 or len(keys) != 550:
    raise SystemExit("Referências duplicadas")
seen = set()
with (root / "docs/matriz.csv").open(encoding="utf-8", newline="") as f:
    reader = csv.reader(f)
    if (
        next(reader, [])
        != "id funcionalidade origem referencias cenario estado implementacao teste".split()
    ):
        raise SystemExit("Cabeçalho inválido")
    for line, row in enumerate(reader, 2):
        if len(row) != 8 or not all(v.strip() for v in row):
            raise SystemExit(f"Linha {line} incompleta")
        key, name, origin, refs, case, status, code, test = row
        prefix = "EXT" if origin == "extensao" else "FM"
        if key in seen or not re.fullmatch(prefix + r"-[0-9]{3,}", key):
            raise SystemExit(f"ID inválido ou duplicado na linha {line}")
        seen.add(key)
        if origin not in ("interface", "estatica", "original", "extensao"):
            raise SystemExit(f"{key} origem inválida")
        if status not in ("pendente", "observado", "implementado", "homologado"):
            raise SystemExit(f"{key} estado inválido")
        if origin == "estatica" and (
            not set(refs.split()) <= allowed or "RID:" not in refs
        ):
            raise SystemExit(f"{key} referência estática inválida")
        if (origin == "interface" and (refs == "-" or status != "pendente")) or (
            origin == "estatica" and status not in ("pendente", "implementado")
        ):
            raise SystemExit(f"{key} revisar evidência de interface")
        for path in (code, test):
            if path == "-" and status in ("pendente", "observado"):
                continue
            target = (root / path).resolve()
            if not target.is_relative_to(root) or not target.is_file():
                raise SystemExit(f"{key} vínculo inválido {path}")
if not seen:
    raise SystemExit("Matriz vazia")
print(f"{len(seen)} itens válidos")

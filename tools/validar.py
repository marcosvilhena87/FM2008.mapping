"""Confere a estrutura da matriz sem dependências externas."""
import csv
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
seen = set()
with (root / "docs/matriz.csv").open(encoding="utf-8", newline="") as f:
    reader = csv.reader(f)
    if next(reader, []) != "id funcionalidade origem chaves cenario estado implementacao teste".split():
        raise SystemExit("Cabeçalho inválido")
    for line, row in enumerate(reader, 2):
        if len(row) != 8 or not all(v.strip() for v in row):
            raise SystemExit(f"Linha {line} incompleta")
        key, name, origin, refs, case, status, code, test = row
        prefix = "EXT" if origin == "extensao" else "FM"
        if key in seen or not re.fullmatch(prefix + r"-[0-9]{3,}", key):
            raise SystemExit(f"ID inválido ou duplicado na linha {line}")
        seen.add(key)
        if origin not in ("interface", "original", "extensao"):
            raise SystemExit(f"{key} origem inválida")
        if status not in ("pendente", "observado", "implementado", "homologado"):
            raise SystemExit(f"{key} estado inválido")
        if origin == "interface" and (refs == "-" or status != "pendente"):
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

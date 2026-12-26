"""Confronta a revisão funcional com a matriz e, opcionalmente, com o CIL original."""

import argparse
import ast
import csv
import hashlib
from collections import Counter, defaultdict
from functools import lru_cache
from graphlib import TopologicalSorter
from pathlib import Path
import xml.etree.ElementTree as ET

from tools.cil import CILReader

ROOT = Path(__file__).resolve().parents[1]
HASHES = {
    "FMRTE.exe": "e7ba25394eb1f69fc73814a4cbe198a45a5681670f7472a07d9ba9f2a0b3fb07",
    "Languages/english.xml": "1b04d77083a38a27c092c01ec50a932c1da494d626924820e87c8e1ba349e98e",
    "Languages/portugues.xml": "af8b536a33d1afb19589469d159ce44b34576124df524c0b454baf10315117aa",
    "config.xml": "48c4d6399a57b77ac9455b63eb7e765e69c9e70d8c5b19aeea7d19dacd664d18",
}


def rows(name):
    with (ROOT / "docs" / (name + ".csv")).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def require(condition, label):
    if not condition:
        raise ValueError(label)


@lru_cache(None)
def definitions(path):
    tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
    names = set()
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            names.add(node.name)
            names.update(node.name + "." + m.name for m in node.body
                         if isinstance(m, ast.FunctionDef))
        elif isinstance(node, ast.FunctionDef):
            names.add(node.name)
    return names


def review(matrix, coverage):
    ids = [f"FM-{i:03}" for i in range(1, 60)]
    for data in (matrix, coverage):
        require([r["id"] for r in data] == ids, "Sequência FM-001 a FM-059")
    stages = {r["id"]: r["etapa"] for r in coverage}
    graph = {}
    methods = {r["rid"] for r in rows("indices/metodos")}
    keys = {r["chave"] for r in rows("indices/idiomas")}
    refs = defaultdict(list)
    for m, r in zip(matrix, coverage):
        key = r["id"]
        require(m["funcionalidade"] == r["funcionalidade"], key)
        require(stages[key] in set("ABCD") and r["lacuna"].strip() and r["aceite"].strip(), key)
        graph[key] = [] if r["depende"] == "-" else r["depende"].split()
        for dep in graph[key]:
            require(dep in stages and stages[dep] <= stages[key], key + " depende de " + dep)
        for ref in m["referencias"].split():
            kind, value = ref.split(":")
            if kind == "RID":
                require(value in methods, ref)
                refs[value].append(key)
            else:
                require(kind == "XML" and value in keys, ref)
        if m["estado"] == "pendente":
            require(r["alcance"] == "ausente" and r["simbolo"] == r["teste"] == "-", key)
        else:
            require(r["alcance"] in {"consulta", "prévia", "parcial"}, key)
            require(r["simbolo"] in definitions(m["implementacao"]), key + " símbolo")
            require(r["teste"].startswith("test_") and any(
                n.endswith("." + r["teste"]) for n in definitions(m["teste"])), key + " teste")
    tuple(TopologicalSorter(graph).static_order())
    return refs


def event_map(refs):
    # Associações editoriais dos candidatos sem RID explícito na matriz.
    groups = {
        1: [140, 141], 3: [96, 98, 99, 101, 102, 103], 5: [374, 375],
        19: range(156, 160), 20: range(148, 156), 21: [37, 38, 60, 61],
        22: range(143, 147), 25: [86, 160, 161, 162, 163],
        29: [400, 404, 405, 406], 30: [401, 402], 34: [403],
        35: [1115, 1116], 39: [277, 278], 43: [543, 544, 548, 558, 559],
        44: [241, 242, 245, 246, 247, 249, 251], 45: [187, 188, 208],
        48: [566], 49: [567, 568, 569, 571, 574, 575], 51: [214, 225, 226, 227],
    }
    extra = {str(i): f"FM-{k:03}" for k, values in groups.items() for i in values}
    for e in rows("indices/eventos"):
        rid = e["rid"]
        if e["corpo"] == "vazio":
            kind, ids = "vazio", "-"
        elif rid in refs:
            kind, ids = "direta", " ".join(refs[rid])
        elif rid == "87":
            kind, ids = "sem vínculo", "-"
        else:
            kind, ids = "contextual", extra[rid]
        yield dict(rid=rid, tipo=e["tipo"], metodo=e["metodo"], evidencia=kind, itens=ids)


def verify_binary(path):
    require(hashlib.sha256(path.read_bytes()).hexdigest() == HASHES["FMRTE.exe"], str(path))
    reader = CILReader.from_file(path)
    tables = reader.tables
    methods, ui, empty = {}, set(), set()
    delegates, calls = defaultdict(set), defaultdict(set)
    writes = Counter()
    for cls in tables.rows("TypeDef"):
        owner = tables.resolve(cls, "TypeName")
        for m in tables.members(cls, "MethodList"):
            rid = m.rid
            body = reader.method(rid)
            if not body:
                continue
            ops = body.instructions
            name = tables.resolve(m, "Name")
            methods[rid] = (owner, name, len(ops))
            if name == "InitializeComponent":
                ui.add(owner)
            if len(ops) == 1 and ops[0].opcode == "ret":
                empty.add(rid)
            for i, op in enumerate(ops):
                if op.opcode not in ("ldftn", "ldvirtftn", "call", "callvirt", "newobj"):
                    continue
                if op.token >> 24 != 6:
                    continue
                target = op.token & 0xffffff
                index = delegates if op.opcode.startswith("ld") else calls
                index[target].add(rid)
                if 602 <= target <= 605 and op.opcode in ("call", "callvirt"):
                    writes[str(rid), op.operand.split("::save")[1], ops[i+1].opcode] += 1

    expected = rows("indices/metodos")
    require(len(methods) == len(expected) == len({m["rid"] for m in expected}), "Métodos")
    for m in expected:
        rid = int(m["rid"])
        require(methods[rid] == (m["tipo"], m["metodo"], int(m["instrucoes"])), m["rid"])
        for index, column in [(delegates, "delegados_em"), (calls, "chamadas_em")]:
            sources = " ".join(map(str, sorted(index[rid]))) or "-"
            require(sources == m[column], f"{column} {rid}")
    candidates = [(str(i), c, n, "vazio" if i in empty else "corpo")
                  for i, (c, n, _) in methods.items()
                  if c in ui and (delegates.get(i) or "Click" in n.split("_")[-1])]
    require(candidates == [(e["rid"], e["tipo"], e["metodo"], e["corpo"])
                           for e in rows("indices/eventos")], "Eventos")
    expected = Counter((r["salva"], r["tipo_gravado"], r["retorno"])
                       for r in rows("indices/auditoria") if r["tipo_gravado"] != "-")
    require(writes == expected, f"Escritas {writes - expected} / {expected - writes}")
    return len(methods), len(candidates), sum(writes.values())


def verify_original(folder):
    result = verify_binary(folder / "FMRTE.exe")
    for name, digest in HASHES.items():
        if name == "FMRTE.exe":
            continue
        data = (folder / name).read_bytes()
        require(hashlib.sha256(data).hexdigest() == digest, name)
        if name.startswith("Languages"):
            keys = [e.attrib["key"] or "(vazia)" for e in ET.fromstring(data).iter("DictionaryEntry")]
            column = "ingles" if "english" in name else "portugues"
            require(sorted(keys) == sorted(r["chave"] for r in rows("indices/idiomas")
                                           if r[column] == "1"), name)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original", type=Path, help="Pasta original com EXE e XML")
    parser.add_argument("--gerar-eventos", action="store_true")
    args = parser.parse_args()
    coverage = rows("cobertura")
    refs = review(rows("matriz"), coverage)
    events = list(event_map(refs))
    if args.gerar_eventos:
        with (ROOT / "docs/eventos-cobertura.csv").open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, events[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(events)
    require(events == rows("eventos-cobertura"), "Mapa de eventos desatualizado")
    print(len(refs), "RIDs", dict(Counter(r["alcance"] for r in coverage)))
    print(len(events), "candidatos", dict(Counter(e["evidencia"] for e in events)))
    if args.original:
        print("Métodos com corpo, candidatos e chamadas de escrita", verify_original(args.original))


if __name__ == "__main__":
    main()

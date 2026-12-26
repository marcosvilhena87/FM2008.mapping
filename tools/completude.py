"""Reproduz o cruzamento da fase 14 sem executar o editor."""
import argparse
from collections import Counter
from graphlib import TopologicalSorter
from pathlib import Path

from tools.auditoria_global import ROOT, require, review, rows, verify_original
from tools.cil import CILReader
from src.fm2008.session import NODES, PANELS
from src.fm2008.loader import BUILDS

REPORT = ROOT / "docs" / "revisao-59.md"

# Caminho disponível para a ação central, não para todos os campos da entidade.
ROUTES = {
    "Consulta e navegação": (1, 2, 3, 4, 15, 17, 18, 19, 20, 21, 26, 27, 52, 57),
    "Janela": (22, 23),
    "Configuração": (24, 25),
    "Plano por painel": (5, 9, 10, 16, 30, 34, 35, 45, 48, 49, 56, 59),
    "Plano parcial ou composto": (12, 13, 29, 36, 44, 46, 47),
    "Só via lote ou cópia para parte dos dados": (6, 14, 28, 31, 32, 33, 37, 38),
    "Lote dedicado": (53, 54, 55, 58),
    "Prévia sem plano próprio": (7, 8, 11, 39, 40, 41, 42, 43, 50, 51),
}


def inspect_cil(path):
    reader = CILReader.from_file(path)
    hits = []
    writes = Counter()
    for method in rows("indices/metodos"):
        rid = int(method["rid"])
        for op in reader.method(rid).instructions:
            if op.token == 0x06000057 or "button1_Click" in str(op.operand):
                hits.append((rid, op.offset))
            if op.opcode in ("call", "callvirt") and op.token in range(0x06000000 + 602, 0x06000000 + 606):
                writes[str(rid)] += 1
    require(not hits, f"Reavaliar RID 87: {hits}")
    expected = Counter(r["salva"] for r in rows("indices/auditoria") if r["retorno"] == "pop")
    require(writes == expected, "Chamadas de gravação")
    for rid, size in ((87, 68), (132, 105)):
        ops = reader.method(rid).instructions
        body = "\n".join(map(str, ops))
        require(len(ops) == size and "loadFMProcess" in body, str(rid))
        for name in ("initLoadingBar", "add_ScanProgressChanged", "scanProgressBarDisable"):
            require((name in body) == (rid == 132), name)


def report():
    matrix, coverage = rows("matriz"), rows("cobertura")
    review(matrix, coverage)
    routes = {f"FM-{i:03}": label for label, ids in ROUTES.items() for i in ids}
    require(sum(map(len, ROUTES.values())) == len(routes) == 59, "Rotas")
    graph = {r["id"]: [] if r["depende"] == "-" else r["depende"].split() for r in coverage}
    sorter = TopologicalSorter(graph)
    sorter.prepare()
    levels = []
    while sorter.is_active():
        ready = sorted(sorter.get_ready())
        levels.append(", ".join(k[-3:] for k in ready))
        sorter.done(*ready)
    nodes = set().union(*NODES.values())
    require(set(PANELS) <= nodes, "Painel sem nó")
    methods = {r["rid"]: r for r in rows("indices/metodos")}
    writes = Counter(r["salva"] for r in rows("indices/auditoria") if r["retorno"] == "pop")
    lines = ["# Revisão das 59 funcionalidades", "",
             "Gerada por `python -m tools.completude --gerar`. Veja o [plano](completude.md).", "",
             "A classe histórica descreve o teste principal. A rota considera também a sessão e os lotes. "
             "Planos compostos exigem integrar a prévia aos campos aceitos. Nenhuma rota prova persistência em disco.", "",
             "| Rota | Itens |", "|---|---:|"]
    lines.extend(f"| {label} | {len(ids)} |" for label, ids in ROUTES.items())
    lines += ["", f"Builds previstas: {', '.join(f'{v}/{p}' for v,p in BUILDS)}.", "",
              f"Dos {len(nodes)} nós distintos, {len(PANELS)} despacham planos individuais. "
              "Os demais podem servir à leitura, seleção ou operação coletiva.", "",
              "Sem despacho individual: " + ", ".join(sorted(nodes - set(PANELS))) + ".", "",
              "Ordem possível pelas dependências declaradas, sem impor prioridade entre itens independentes.", "",
              *[f"{i}. {group}" for i, group in enumerate(levels, 1)], "",
              "As contagens abaixo incluem apenas chamadas diretas aos RIDs 602–605 nos métodos citados. "
              "O mesmo método pode atender a várias funções. Zero não exclui chamadas indiretas. "
              "O teste indicado é uma âncora, não prova de todos os critérios.", ""]
    for m, r in zip(matrix, coverage):
        ids = [x[4:] for x in m["referencias"].split() if x.startswith("RID:")]
        detail = ", ".join(f"{i} {methods[i]['tipo']}.{methods[i]['metodo']}" for i in ids)
        lines += [f"## {r['id']} · {r['funcionalidade']}", "",
                  f"**{r['alcance']}** · {routes[r['id']]} · Dependências {r['depende']}", "",
                  f"- Original — {detail}. Chamadas diretas de escrita no recorte: {sum(writes[i] for i in set(ids))}.",
                  f"- Atual — [`{r['simbolo']}`](../{m['implementacao']}) · [`{r['teste']}`](../{m['teste']})",
                  f"- Revisão — {r['lacuna']}", f"- Aceite — {r['aceite']}", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original", type=Path)
    parser.add_argument("--gerar", action="store_true")
    args = parser.parse_args()
    if args.original:
        print(verify_original(args.original))
        inspect_cil(args.original / "FMRTE.exe")
    output = report()
    if args.gerar:
        REPORT.write_text(output, encoding="utf-8")
    require(REPORT.read_text(encoding="utf-8") == output, "Revisão desatualizada")
    print("59 itens conferidos")

"""Extrai índices estáticos da revisão documentada, sem executar o editor."""

from pathlib import Path
import csv
import hashlib
import sys
import xml.etree.ElementTree as ET

import dnfile
from dncil.cil.body.reader import read_method_body_from_bytes

source = Path(sys.argv[1])
out = Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
for name, expected in {
    "FMRTE.exe": "2b156045198cc43e6314301a3799ef6d15756a7d",
    "Languages/english.xml": "b0824c3895cd0bb4393ec82eb2a150e3692af5bb",
    "Languages/portugues.xml": "1e190b3f6695b92e91a701f1b3c59530fda083bc",
    "config.xml": "0592c3e7f58922f64d6c48205ade2f524d731505",
}.items():
    data = (source / name).read_bytes()
    if hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() != expected:
        raise SystemExit(f"Revisão diferente em {name}")

pe = dnfile.dnPE(str(source / "FMRTE.exe"))
t = pe.net.mdtables
owner = {
    id(m.row): str(c.TypeName) for c in t.TypeDef for m in c.MethodList + c.FieldList
}


def token(v):
    if not hasattr(v, "value"):
        return str(v or "")
    n = v.value >> 24
    i = v.value & 0xFFFFFF
    if n == 112:
        return repr(pe.net.user_strings.get(i).value)
    r = t.tables[n].rows[i - 1]
    return (
        owner.get(id(r), "") + "." + str(getattr(r, "Name", getattr(r, "TypeName", "")))
    )


D = {}
refs, calls = {}, {}
for i, m in enumerate(t.MethodDef, 1):
    if not m.Rva:
        continue
    b = read_method_body_from_bytes(pe.get_data(m.Rva))
    for x in b.instructions:
        op = x.opcode.name
        if (
            op in ("ldftn", "ldvirtftn", "call", "callvirt", "newobj")
            and x.operand.value >> 24 == 6
        ):
            index = refs if op.startswith("ld") else calls
            index.setdefault(x.operand.value & 0xFFFFFF, set()).add(i)
    D[i] = (
        owner[id(m)],
        str(m.Name),
        [(x.opcode.name, token(x.operand)) for x in b.instructions],
    )


def table(name, header, rows):
    with (out / (name + ".csv")).open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header.split())
        writer.writerows(rows)


def compact(values):
    return " ".join(dict.fromkeys(values)) or "-"


def sources(opcodes):
    result = {}
    for rid, (cls, method, body) in D.items():
        for op, value in body:
            if op in opcodes:
                result.setdefault(value, set()).add(rid)
    return result


def ids(index, key):
    return compact(str(x) for x in sorted(index.get(key, [])))


strings = sources({"ldstr"})
fields = sources({"ldfld", "ldflda", "stfld"})
ui = {c for c, m, b in D.values() if m == "InitializeComponent"}
events, methods, controls, props = [], [], [], []
for rid, (c, m, b) in D.items():
    key = rid
    methods.append([rid, c, m, len(b), ids(refs, key), ids(calls, key)])
    if c in ui and (key in refs or "Click" in m.split("_")[-1]):
        events.append(
            [
                rid,
                c,
                m,
                ids(refs, key),
                "vazio" if len(b) == 1 and b[0][0] == "ret" else "corpo",
                compact(
                    v
                    for o, v in b
                    if o in ("call", "callvirt", "newobj") and not v.startswith(".")
                ),
                compact(
                    v.split(".", 1)[1]
                    for o, v in b
                    if o == "ldfld" and v.startswith(c + ".")
                ),
            ]
        )
    if m == "InitializeComponent":
        for field in dict.fromkeys(
            v for o, v in b if o == "stfld" and v.startswith(c + ".")
        ):
            controls.append([c, field.split(".", 1)[1], rid, ids(fields, field)])
for row in t.TypeDef:
    c = str(row.TypeName)
    access = {str(x.row.Name): x.row_index for x in row.MethodList}
    for prop in sorted({m[4:] for m in access if m.startswith(("get_", "set_"))}):
        props.append(
            [
                c,
                prop,
                access.get("get_" + prop, "-"),
                access.get("set_" + prop, "-"),
                ids(strings, repr(prop)),
            ]
        )
table("metodos", "rid tipo metodo instrucoes delegados_em chamadas_em", methods)
table(
    "eventos",
    "rid tipo metodo delegados_em corpo chamadas_internas campos_lidos",
    events,
)
table("campos_ui", "tipo campo inicializador usos", controls)
table("propriedades", "tipo propriedade leitura escrita literal_em", props)


def language(name):
    items = ET.parse(source / "Languages" / (name + ".xml")).iter("DictionaryEntry")
    keys = [x.attrib["key"] for x in items]
    if len(keys) != len(set(keys)):
        raise ValueError("Chave duplicada")
    return set(keys)


en, pt = language("english"), language("portugues")
names = {x[1] for x in controls}
table(
    "idiomas",
    "chave ingles portugues literal_em campo_homonimo",
    (
        [
            k or "(vazia)",
            int(k in en),
            int(k in pt),
            ids(strings, repr(k)) if k else "-",
            int(k in names),
        ]
        for k in sorted(en | pt)
    ),
)
table("recursos", "recurso", ([str(x.Name)] for x in t.ManifestResource))

table(
    "barra",
    "arquivo literal_em",
    (
        [
            p.name,
            ids(
                strings,
                repr(chr(92) + "images" + chr(92) + "toolbar" + chr(92) + p.name),
            ),
        ]
        for p in sorted((source / "images" / "toolbar").iterdir())
        if p.is_file()
    ),
)

shortcuts = []
for rid in range(22, 31):
    _, method, body = D[rid]
    mask = next(int(v) for op, v in body if op.startswith("ldc"))
    shortcuts.append(
        [
            rid,
            method,
            "marcar",
            compact(str(4000 + i) for i in range(64) if mask & (1 << i)),
        ]
    )
for rid in range(379, 394):
    _, method, body = D[rid]
    shortcuts.append(
        [
            rid,
            method,
            "valor 20",
            compact(
                v.split(".")[1]
                for op, v in body
                if op == "ldfld" and v.startswith("playersPositions.txt")
            ),
        ]
    )
table("atalhos", "rid metodo efeito alvos", shortcuts)


def player_layout(player_rid, staff_rid):
    """Constantes de Players e subconjunto da pessoa usado pelo jogador-técnico."""
    result = {}
    for rid in (player_rid, staff_rid):
        body = D[rid][2]
        for i, (op, name) in enumerate(body):
            if op != "stsfld":
                continue
            field = name.split(".")[-1]
            if rid == staff_rid and not (
                field.startswith("OffsetPlayer")
                or field
                in {
                    "OffsetCoachID",
                    "OffsetCoachFirstNamePTR",
                    "OffsetCoachLastNamePTR",
                    "OffsetCoachCommonNamePTR",
                    "OffsetCoachNationPTR",
                    "OffsetCoachPersonalityPTR",
                    "OffsetCoachContractPTR",
                    "OffsetCoachRelationsPTR",
                }
            ):
                continue
            code, value = body[i - 1]
            if not code.startswith("ldc.i4"):
                raise ValueError(name)
            result[name] = int(value or code.split(".")[-1])
    return result


layouts = [
    player_layout(p, s) for p, s in ((756, 1173), (755, 1172), (754, 1171), (754, 1170))
]
table(
    "player",
    "campo v8_0_0 v8_0_1 v8_0_2v1 v8_0_2v2",
    ([name, *(layout[name] for layout in layouts)] for name in sorted(layouts[0])),
)


def attribute_rows():
    """Cruza controles, bindings, acessores e campos lidos/gravados."""
    init = D[1112][2]
    groups = {
        init[i - 1][1]: init[i - 4][1].split(".")[-1]
        for i, (_, v) in enumerate(init)
        if v == ".Add" and ".txtPlayer" in init[i - 1][1]
    }
    ui = D[1133][2]
    bindings = {
        v.strip("'"): ui[i - 5][1]
        for i, (op, v) in enumerate(ui)
        if op == "ldstr" and v != "'Text'"
    }
    load, save = D[958][2], D[959][2]
    loaded = {load[i + 3][1]: v for i, (op, v) in enumerate(load) if op == "ldsfld"}
    saved = {save[i + 3][1]: v for i, (op, v) in enumerate(save) if op == "ldsfld"}
    if len(loaded) != 54 or loaded != saved or len(bindings) != 54:
        raise ValueError("Mapa de atributos divergente")
    for rid in range(846, 954, 2):
        _, getter, g = D[rid]
        _, setter, s = D[rid + 1]
        name = getter[4:]
        field = g[1][1]
        if (
            setter != "set_" + name
            or s[-2][1] != field
            or g[4][0] != "div"
            or s[4][0] != "mul"
            or g[3][1] != s[3][1]
            or g[3][1] != "Config.get_AttributesRangeMultiplier"
        ):
            raise ValueError(name)
        offset = loaded[field]
        control = bindings[name]
        yield [
            name,
            groups[control],
            control.split(".")[-1],
            rid,
            rid + 1,
            *(layout[offset] for layout in layouts),
        ]


table(
    "atributos",
    "atributo grupo controle leitura escrita v8_0_0 v8_0_1 v8_0_2v1 v8_0_2v2",
    sorted(attribute_rows(), key=lambda row: row[5]),
)


def position_rows():
    """Cruza os campos do objeto Positions com a tela e seus quinze botões."""
    init, ui, read, save = (D[rid][2] for rid in (371, 394, 844, 845))
    controls = {
        v.strip("'"): ui[i - 5][1]
        for i, (op, v) in enumerate(ui)
        if op == "ldstr" and v != "'Text'"
    }
    validated = {
        init[i - 2][1]
        for i, (op, v) in enumerate(init)
        if op == "ldftn" and v == "playersPositions.txt_validatedEvent"
    }
    loaded = {read[i + 3][1]: v for i, (op, v) in enumerate(read) if op == "ldsfld"}
    saved = {save[i + 3][1]: v for i, (op, v) in enumerate(save) if op == "ldsfld"}
    if (
        len(loaded) != 25
        or loaded.keys() != saved.keys()
        or set(loaded.values()) != set(saved.values())
        or len(controls) != 25
        or set(controls.values()) != validated
    ):
        raise ValueError("Mapa de posições divergente")
    buttons = {}
    for rid in range(379, 394):
        cls, method, body = D[rid]
        targets = [body[i - 2][1] for i, (_, v) in enumerate(body) if v == ".set_Text"]
        if (
            ("ldftn", cls + "." + method) not in init
            or not targets
            or [v for op, v in body if op == "ldstr"] != ["'20'"] * len(targets)
            or [
                body[i - 1][1]
                for i, (_, v) in enumerate(body)
                if v == ".get_DataBindings"
            ]
            != targets
            or not set(targets) <= validated
        ):
            raise ValueError(method)
        for target in targets:
            buttons.setdefault(target, []).append(str(rid))
    for rid in range(792, 842, 2):
        _, getter, g = D[rid]
        _, setter, s = D[rid + 1]
        name = getter[4:]
        if setter != "set_" + name or len(g) != 3 or len(s) != 4 or g[1][1] != s[2][1]:
            raise ValueError(name)
        offset = loaded[g[1][1]]
        ctrl = controls[name]
        yield [
            name,
            ctrl.split(".")[-1],
            rid,
            rid + 1,
            " ".join(buttons.get(ctrl, [])) or "-",
            *(layout[offset] for layout in layouts),
            *(layout[saved[g[1][1]]] for layout in layouts),
        ]


table(
    "posicoes",
    "posicao controle leitura escrita atalhos v8_0_0 v8_0_1 v8_0_2v1 v8_0_2v2 grava_800 grava_801 grava_802v1 grava_802v2",
    sorted(position_rows(), key=lambda row: row[5]),
)


def audit_rows():
    pairs = [
        (326, 327),
        (356, 357),
        (363, 364),
        (540, 541),
        (672, 673),
        (715, 716),
        (747, 749),
        (844, 845),
        (958, 959),
        (1024, 1023),
        (1053, 1054),
        (1059, 1060),
        (1075, 1076),
        (1232, 1233),
        (1315, 1316),
        (1331, 1332),
    ]

    def field(v):
        if v == "LoanContract.get_AgreedPrice":
            return D[359][2][1][1]
        return v.replace(".get_", ".").replace(".set_", ".")

    def key(op):
        return op[1] or ("0" if op[0] == "ldarg.0" else op[0].split(".")[-1])

    for load, save in pairs:
        reads = {}
        b = D[load][2]
        for j, (_, v) in enumerate(b):
            if not v.startswith("ScanFunctions.read"):
                continue
            k = key(b[j - 2])
            o, f = b[j + 1]
            if load == 326 and o == "ldc.i4.1":
                o, f = b[j + 4]
            if o != "stfld" and ".set_" not in f:
                continue
            if (
                load == 747
                and f == "Player.nationPointer"
                and k == "Players.OffsetPlayerID"
            ):
                continue
            reads[k] = (field(f), v.split("read")[-1])
        if load == 747:
            for rid, f in zip((761, 762, 763), ("first", "second", "common")):
                helper = D[rid][2]
                assert helper[9][1] == "ScanFunctions.read32BitsValue"
                reads[helper[5][1]] = ("Player." + f + "NamePointer", "32BitsValue")
        b = D[save][2]
        seen = set()
        for j, (_, v) in enumerate(b):
            if not v.startswith("ScanFunctions.save"):
                continue
            k = key(b[j - 4])
            f = field(b[j - 1][1])
            w = v.split("save")[-1]
            r, t = reads.get(k, ("-", "-"))
            seen.add(k)
            status = "simetrico" if (r, t) == (f, w) else "divergente"
            if ("stfld", f) in b[:j]:
                status = "rele_antes"
            yield load, save, k, r, t, f, w, b[j + 1][0], status
        for k, (r, t) in reads.items():
            if k not in seen:
                yield load, save, k, r, t, "-", "-", "-", "sem_gravacao_direta"


audit = list(audit_rows())
if sum(row[5] != "-" for row in audit) != sum(
    v.startswith("ScanFunctions.save") for _, _, b in D.values() for _, v in b
):
    raise ValueError("Gravação sem auditoria")
table(
    "auditoria",
    "carga salva offset lido tipo_lido gravado tipo_gravado retorno resultado",
    audit,
)


def personality_rows():
    load, save = D[672][2], D[673][2]
    for rid in range(656, 672, 2):
        _, getter, g = D[rid]
        _, setter, s = D[rid + 1]
        name = getter[4:]
        field = g[1][1]
        if (
            setter != "set_" + name
            or s[2][1] != field
            or field != "Personality._" + name
        ):
            raise ValueError(name)
        r = load.index(("stfld", field))
        w = save.index(("ldfld", field))
        offset = load[r - 3][1]
        if (
            load[r - 1][1] != "ScanFunctions.readByteValue"
            or save[w + 1][1] != "ScanFunctions.saveByteValue"
            or save[w - 3][1] != offset
        ):
            raise ValueError(offset)
        controls = []
        for bind, init, validation in [(422, 397, 407), (263, 238, 248)]:
            b = D[bind][2]
            j = b.index(("ldstr", repr(name)))
            ctrl = b[j - 6][1]
            events = D[init][2]
            label = "l" + str(124 + (rid - 656) // 2)
            positions = {
                v.split(".")[-1]: events[k + 2][1]
                for k, (_, v) in enumerate(events[:-4])
                if events[k + 4][1] == ".set_Location"
            }
            if positions[label] != positions[ctrl.split(".")[-1]]:
                raise ValueError(label)
            if (
                not ctrl.endswith(".txtPer" + name)
                or not b[j - 1][1].endswith(".Personality")
                or not any(
                    v == ctrl
                    and events[k + 2]
                    == ("ldftn", D[validation][0] + "." + D[validation][1])
                    for k, (_, v) in enumerate(events)
                )
            ):
                raise ValueError(ctrl)
            controls.append(ctrl)
        yield [
            name,
            rid,
            rid + 1,
            *controls,
            label,
            offset,
            *(layout[offset] for layout in layouts),
        ]


table(
    "personalidade",
    "campo getter setter jogador treinador rotulo simbolo v8_0_0 v8_0_1 v8_0_2v1 v8_0_2v2",
    personality_rows(),
)


def contract_rows():
    for rid in (*range(328, 354, 2), 359):
        _, name, g = D[rid]
        _, setter, s = D[rid + 1]
        if (
            setter != "set_" + name[4:]
            or g[1][1] != s[2][1]
            or g[1][1].split(".")[-1].lower() != name[4:].lower()
        ):
            raise ValueError(name)
    for rid in (279, 281):
        calls = [
            v for op, v in D[rid][2] if op == "call" and v.startswith("Common.poundTo")
        ]
        if any(
            calls.count("Common.poundTo" + currency) != 6
            for currency in ("Euro", "Dollar")
        ):
            raise ValueError("Conversões divergentes")
    b = D[365][2]
    if sum(v == "Contracts.loadOffsets_8_0_2v2" for _, v in D[366][2]) != 4:
        raise ValueError("Despacho inesperado")
    offsets = {
        v: int(b[j - 1][1] or b[j - 1][0].split(".")[-1])
        for j, (op, v) in enumerate(b)
        if op == "stsfld"
    }
    if offsets["Contracts.OffsetPlayerContract"] != 396 or any(
        l["Persons.OffsetCoachContractPTR"] != 160 for l in layouts
    ):
        raise ValueError("Base contratual divergente")
    for rid in (363, 364):
        flags = t.MethodDef.rows[rid - 1].Flags
        if not flags.mdVirtual or not flags.mdReuseSlot:
            raise ValueError(rid)
    for row in audit:
        load, save, key, field, kind, target, write, ret, status = row
        if load not in (356, 363):
            continue
        if status not in ("simetrico", "sem_gravacao_direta"):
            raise ValueError(key)
        yield [load, save, key, field, kind, target, *([offsets[key]] * 4)]


table(
    "contratos",
    "carga salva simbolo campo tipo gravado v8_0_0 v8_0_1 v8_0_2v1 v8_0_2v2",
    contract_rows(),
)


def reason_rows():
    keys = [v.strip("'") for o, v in D[269][2] if o == "ldstr"]
    if keys != list(map(str, range(2000, 2064))):
        raise ValueError("Ordem dos motivos alterada")
    langs = [
        {
            e.get("key"): e.text
            for e in ET.parse(source / "Languages" / (name + ".xml")).iter(
                "DictionaryEntry"
            )
        }
        for name in ("english", "portugues")
    ]
    for bit, key in enumerate(keys):
        yield [bit, key, hex(1 << bit), *(d[key] for d in langs)]


table("insatisfacao", "bit chave mascara ingles portugues", reason_rows())

"""Inventário verificável de símbolos de endereço sem consumo CIL direto."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path

from .auditoria_global import HASHES
from .cil import CILReader


def _constant(ins):
    if ins.opcode in ("ldc.i4", "ldc.i4.s"):
        return ins.operand
    if ins.opcode == "ldc.i4.m1":
        return -1
    if ins.opcode.startswith("ldc.i4.") and ins.opcode[-1:].isdigit():
        return int(ins.opcode[-1])
    return None


def inspect(path):
    """Os hits são referências estáticas de token, não prova de execução."""
    path = Path(path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != HASHES["FMRTE.exe"]:
        raise ValueError("Executável de referência divergente")
    r = CILReader.from_file(path)
    t = r.tables
    definitions, symbols = {}, {}
    for cls in t.rows("TypeDef"):
        name = t.resolve(cls, "TypeName")
        definitions[name] = [t.resolve(f, "Name") for f in t.members(cls, "FieldList")]
        for f in t.members(cls, "FieldList"):
            field = t.resolve(f, "Name")
            if field.startswith("Offset"):
                symbols[f.token] = name + "." + field

    references = defaultdict(list)
    body_count = 0
    fifa_literals = []
    medical = []
    goal_field, goal_accessors = [], []
    for m in t.rows("MethodDef"):
        body = r.method(m.rid)
        if body is None:
            continue
        body_count += 1
        for j, ins in enumerate(body.instructions):
            if ins.token in symbols:
                row = {"rid": m.rid, "il": ins.offset, "op": ins.opcode}
                if ins.opcode == "stsfld" and j:
                    row["constant"] = _constant(body.instructions[j-1])
                references[ins.token].append(row)
                if symbols[ins.token] == "Players.OffsetPlayerBanInjuryPtr":
                    medical.append(row)
            operand = str(ins.operand)
            if operand.endswith("Contract::goalBonus"):
                goal_field.append({"rid": m.rid, "il": ins.offset, "op": ins.opcode})
            if ins.opcode in ("call", "callvirt") and operand.endswith(
                    ("Contract::get_GoalBonus", "Contract::set_GoalBonus")):
                goal_accessors.append({"rid": m.rid, "il": ins.offset, "op": ins.opcode,
                                       "method": operand.split("::")[-1]})
            if ins.opcode == "ldstr":
                literal = str(ins.operand).strip("'")
                if literal in ("l302", "l303") or "fifa" in literal.lower():
                    fifa_literals.append({"rid": m.rid, "il": ins.offset, "literal": literal})

    def accesses(rid):
        return [{"il": i.offset, "method": str(i.operand).split("::")[-1]}
                for i in r.method(rid).instructions
                if i.opcode in ("call", "callvirt")
                and "ScanFunctions::" in str(i.operand)
                and str(i.operand).split("::")[-1].startswith(("read", "save"))]

    unconsumed = {}
    for token, name in sorted(symbols.items(), key=lambda p: p[1]):
        refs = references[token]
        # ldtoken e ldsflda não são inicializações: conservar como usos.
        if not any(ref["op"] != "stsfld" for ref in refs):
            unconsumed[name] = refs

    return {
        "sha256": digest, "method_bodies": body_count,
        "offset_symbols": len(symbols), "without_read_or_other_use": unconsumed,
        "medical_pointer_references": medical,
        "goal_bonus_field_references": goal_field,
        "goal_bonus_accessor_calls": goal_accessors,
        "nation_data_fields": definitions["NationInformation"],
        "nation_offset_fields": definitions["Nations"],
        "nation_ui_fields": definitions["nationsInformation"],
        "fifa_literal_references": fifa_literals,
        "fifa_label_fields": [
            {"type": cls, "field": f} for cls, fields in definitions.items()
            for f in fields if f.lower() in ("l302", "l303") or "fifa" in f.lower()
        ],
        "memory_accesses": {str(rid): accesses(rid) for rid in
                            (356, 357, 540, 541, 747, 749, 958, 959, 1023, 1332)},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect(args.exe), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

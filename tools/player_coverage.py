"""Gera a lista de referências diretas à classe Player a partir do CIL."""
import csv
from collections import defaultdict
from pathlib import Path

from .cil import CILReader


def inventory(path):
    reader = CILReader.from_file(path)
    tables = reader.tables
    owner, = (r for r in tables.rows('TypeDef')
              if tables.resolve(r, 'TypeNamespace') == 'FMRTE.GameClasses'
              and tables.resolve(r, 'TypeName') == 'Player')
    fields = list(tables.members(owner, 'FieldList'))
    methods = list(tables.members(owner, 'MethodList'))
    members = {r.token: r for r in fields + methods}
    uses = defaultdict(set)
    dependencies = defaultdict(set)
    for method in tables.rows('MethodDef'):
        body = reader.method(method.rid)
        if not body:
            continue
        for op in body.instructions:
            if op.token in members:
                uses[op.token].add((method.rid, op.opcode))
            if method.token in members and op.opcode in ('call', 'callvirt', 'newobj'):
                dependencies[method.token].add((op.token, op.operand))
    yield ('tabela', 'rid', 'nome', 'tipo_retorno', 'parametros', 'usos_rid_opcode', 'dependencias')
    for token, row in members.items():
        sig = reader.signatures.read(row)
        yield (row.table, str(row.rid), tables.resolve(row, 'Name'), sig.type_name,
               ' | '.join(sig.parameters),
               ' '.join(f'{rid}:{op}' for rid, op in sorted(uses[token])),
               ' | '.join(f'{ref:08X} {name}' for ref, name in sorted(dependencies[token])))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe')
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    rows = list(inventory(args.exe))
    with args.output.open('w', encoding='utf-8', newline='') as out:
        csv.writer(out, lineterminator='\n').writerows(rows)

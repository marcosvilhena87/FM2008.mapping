import csv
import os
import unittest
from collections import Counter, defaultdict
from pathlib import Path
from struct import pack

from tools.binary_reader import BinaryReader
from tools.cil import CILReader, CILError, OPS


class DecoderTests(unittest.TestCase):
    def decode(self, data):
        reader = object.__new__(CILReader)
        return reader.decode(BinaryReader(data).read_at)

    def test_tiny(self):
        body = self.decode(bytes.fromhex('161fff fe01 2a'))
        self.assertEqual(body.instructions[0].operand, -1)
        self.assertEqual(body.instructions[1].opcode, 'ceq')
        self.assertEqual(body.max_stack, 8)
        self.assertEqual(OPS[0x8d], ('newarr', 'T'))
        self.assertEqual(OPS[0xfe16], ('constrained.', 'T'))

    def test_switch(self):
        code = b'\x45' + pack('<Iii', 2, -13, 0) + b'\x2a'
        body = self.decode(bytes([len(code)*4+2]) + code)
        self.assertEqual(body.instructions[0].operand, (0, 13))
        self.assertIn('IL_000D', str(body.instructions[0]))

    def test_branches(self):
        body = self.decode(bytes.fromhex('222b0038f9ffffff2a'))
        self.assertEqual([i.operand for i in body.instructions], [2, 0, None])

    def test_chained_sections(self):
        header = pack('<HHII', 0x301b, 3, 4, 0)
        small = pack('<IHHBHBI', 0x1081, 2, 0, 1, 1, 1, 0)
        fat = pack('<7I', 0x1c41, 1, 0, 1, 3, 1, 1)
        body = self.decode(header + b'\0\xdc\0\x2a' + small + fat)
        self.assertTrue(body.init_locals)
        self.assertEqual([c.kind for c in body.clauses], ['finally', 'filter'])
        self.assertEqual(body.clauses[1].detail, 1)

    def test_invalid(self):
        for data in ('', '00', '02', '0624', '06fe', '0a2bff', '0620',
                     '1645ffffffff', '162800000000', '0330', '06',
                     '0b30010001000000000000002a00000001030000'):
            with self.subTest(data=data), self.assertRaises(CILError):
                self.decode(bytes.fromhex(data))


@unittest.skipUnless(os.getenv('FMRTE_EXE'), 'Defina FMRTE_EXE')
class ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        reader = CILReader.from_file(os.environ['FMRTE_EXE'])
        cls.bodies = {r.rid: reader.method(r.rid) for r in reader.tables.rows('MethodDef')}

    def test_inventory(self):
        path = Path(__file__).resolve().parents[1] / 'docs/indices/metodos.csv'
        with path.open(encoding='utf-8', newline='') as f:
            rows = {int(r['rid']): r for r in csv.DictReader(f)}
        calls, refs = defaultdict(set), defaultdict(set)
        self.assertEqual(set(rows), {rid for rid, b in self.bodies.items() if b})
        for rid, row in rows.items():
            instructions = self.bodies[rid].instructions
            self.assertEqual(len(instructions), int(row['instrucoes']), rid)
            for i in instructions:
                if i.token and i.token >> 24 == 6:
                    target = i.token & 0xffffff
                    if i.opcode in ('call', 'callvirt', 'newobj'):
                        calls[target].add(rid)
                    elif i.opcode in ('ldftn', 'ldvirtftn'):
                        refs[target].add(rid)
        for rid, row in rows.items():
            for col, index in [('delegados_em', refs), ('chamadas_em', calls)]:
                actual = ' '.join(map(str, sorted(index[rid]))) or '-'
                self.assertEqual(row[col], actual, (rid, col))

    def test_headers(self):
        bodies = [b for b in self.bodies.values() if b]
        self.assertEqual(Counter(b.header_size for b in bodies), {1: 862, 12: 513})
        self.assertEqual(sum(len(b.instructions) for b in bodies), 76520)
        self.assertEqual(Counter(c.kind for b in bodies for c in b.clauses),
                         {'catch': 31, 'finally': 23})
        self.assertEqual(self.bodies[1320].locals, ('int32',))

    def test_relations(self):
        self.assertIn('ldc.i4.8', [i.opcode for i in self.bodies[1320].instructions])
        for rid, action in [(1331, 'read'), (1332, 'save')]:
            ins = self.bodies[rid].instructions
            self.assertEqual([i.opcode for i in ins if i.opcode.startswith('ldc')],
                             ['ldc.i4.4', 'ldc.i4.6', 'ldc.i4.7'])
            self.assertEqual([i.operand.split('::')[-1] for i in ins if i.opcode == 'call'],
                             [action + 'ByteValue']*3 + [action + '32BitsValue'])

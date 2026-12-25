"""FM-008 e FM-043. Memória artificial e conferência opcional do CIL original."""
import os
from dataclasses import replace
from unittest import TestCase, skipUnless
from unittest.mock import patch

from test_player import PlayerMatch, CASES
from src.fm2008 import Relation, Relations, Player
from src.fm2008.entities import build_index
from src.fm2008.loader import LoadError
from src.fm2008.relations import CODES, validated_value
from src.fm2008.search import Index, Entity


class RelationsTests(TestCase):
    def test_four_builds(self):
        for case in CASES:
            mem = PlayerMatch(case)
            mem.put(0x40000 + 208, 0xB2000)
            mem.write(0xB4000, 'IBBBB', 0x61000, 1, 0xab, 3, 80)
            idx = build_index(mem, mem.snapshot())
            for player_id in (11, 14):
                p = Player.from_id(mem, idx, player_id)
                items = p.relations
                self.assertIsInstance(items, tuple)
                self.assertEqual(items[1].pointer, 0xB4008)
                self.assertEqual(items[0].targets(idx)[0].short, 'CFN')
                self.assertEqual(items[1].targets(idx), ())
                self.assertEqual(items.to_bytes(), mem.read(0xB4000, 16))
                edited = items.preview(0, value=120)
                self.assertEqual(edited[0].value, 100)
                self.assertEqual(items[0].value, 80)
                self.assertEqual(edited.to_bytes()[5], 0xab)
                self.assertEqual([a - 0xB4000 for a, _ in edited.writes()],
                                 [4, 6, 7, 0, 12, 14, 15, 8])
                self.assertEqual(mem.read(0xB4000, 16), items.to_bytes())
            staff = idx.resolve(0x40000, 'comissao')[0]
            self.assertEqual(Relations.from_staff(mem, idx, staff), items)

    def test_invalidated_descriptor(self):
        mem = PlayerMatch()
        with patch('src.fm2008.relations.word', side_effect=[0xB2000, 0]):
            with self.assertRaises(LoadError):
                Relations.read(mem, 0x42000)

    def test_bounds(self):
        self.assertEqual(len(Relations.from_bytes(bytes(199*8))), 199)
        for data in (bytes(7), bytes(1600)):
            with self.assertRaises(ValueError):
                Relations.from_bytes(data)
        with self.assertRaises(ValueError):
            Relation(1, 0, 1, 256)
        with self.assertRaises(ValueError):
            Relation(0, 1, 3, 1).writes()

    def test_choices(self):
        entities = [Entity(kind, i, 0x30000 + i*1024, i, kind)
                    for i, kind in enumerate(('jogador', 'clube', 'nacao', 'comissao'))]
        idx = Index(entities)
        raw = Relation(0, 0, 0, 255, 17)
        for choice, pair in CODES.items():
            target = entities[{1: 1, 2: 2, 3: 0}[pair[0]]]
            item = raw.preview(idx, choice=choice, target=target)
            self.assertEqual(item.choice(idx), choice)
            self.assertEqual(item.targets(idx), (target,))
            self.assertEqual(item.value, 255)
            self.assertEqual(item.unknown5, 17)
        self.assertEqual(raw.preview(idx, choice=1, target=entities[3]).reference,
                         entities[3].ptr)
        with self.assertRaises(ValueError):
            raw.preview(idx, choice=0, target=replace(entities[0]))
        with self.assertRaises(ValueError):
            raw.preview(idx, choice=4, target=entities[0])
        with self.assertRaises(ValueError):
            raw.preview(choice=2)
        with self.assertRaises(ValueError):
            raw.preview(value=90)

    def test_teams_and_unknown(self):
        for role, choice in [('nacao', 4), ('clube', 5)]:
            team = Entity('equipe', 1, 0x50000, 1, 'A', role=role)
            for code in (25, 72):
                item = Relation(team.ptr, 4, code, 0, 255)
                self.assertEqual(item.choice(Index([team])), choice)
                self.assertEqual(item.choice(Index([team, replace(team, slot=2)])), 7)
                self.assertEqual(item.preview().to_bytes(), item.to_bytes())
        for choice in (5, 7):
            with self.assertRaises(ValueError):
                item.preview(choice=choice)

    def test_original_loss(self):
        item = Relation(0x50000, 4, 72, 90, 0xaa)
        for option in (5, 7):
            self.assertEqual(item.preview_original_save(option, '').to_bytes(),
                             bytes.fromhex('00000500 00aa0000'))
        self.assertEqual(item.preview_original_save(4, '256').value, 0)
        self.assertEqual(item.preview_original_save(4, '255').value, 255)
        self.assertEqual(item.preview().to_bytes(), item.to_bytes())

    def test_validation(self):
        self.assertEqual([validated_value(x) for x in ('', 'abc', -5, 0, 70, 200, 2**31)],
                         [1, 1, 1, 1, 70, 100, 1])

    @skipUnless(os.getenv('FMRTE_EXE'), 'Defina FMRTE_EXE')
    def test_original_combo(self):
        from tools.cil import CILReader
        reader = CILReader.from_file(os.environ['FMRTE_EXE'])
        def cases(rid):
            ops = reader.method(rid).instructions
            by_offset = {op.offset: op for op in ops}
            targets = next(op.operand for op in ops if op.opcode == 'switch')
            result = []
            for offset in targets:
                op = by_offset[offset]
                result.append(op.operand if op.operand is not None else int(op.opcode[-1]))
            return result
        pairs = list(zip(cases(554), cases(555)))
        self.assertEqual(pairs[5], (0, 0))
        self.assertEqual({i: pair for i, pair in enumerate(pairs) if i != 5}, CODES)

    def test_differential_and_identity(self):
        for case in CASES:
            mem = PlayerMatch(case)
            idx = build_index(mem, mem.snapshot())
            other = build_index(mem, mem.snapshot())
            for pid in (11, 14):
                p = Player.from_id(mem, idx, pid)
                with self.assertRaises(LoadError):
                    p.preview_relation(other, 0, value=55)
                with self.assertRaises(LoadError):
                    replace(p, relations=None).preview_relation(idx, 0, value=55)
                q = p.preview_relation(idx, 0, value=55)
                self.assertEqual(q.relations.changed_writes(p.relations), ((0xB4007, b'7'),))
                self.assertEqual(p.relations.changed_writes(p.relations), ())
                self.assertEqual(p.relations[0].value, 80)

    def test_invalid_vectors(self):
        a = Relation(0x21000, 1, 3, 50, 42, 0x30000)
        b = replace(a, pointer=a.pointer+8)
        for pair in ((a, a), (b, a), (a, replace(b, pointer=b.pointer+8))):
            with self.assertRaises(ValueError):
                Relations(pair).writes()
        original = Relations([a, b])
        for altered in ([a], [a, replace(b, unknown5=0)], [b, a]):
            with self.assertRaises(ValueError):
                Relations(altered).changed_writes(original)

    def test_all_reserved_values(self):
        for byte in range(256):
            item = Relation(0x62000, 1, 4, 0, byte, 0x30000)
            raw = bytearray(item.to_bytes())
            original = Relations.from_bytes(raw, item.pointer)
            edited = original.preview(0, choice=2, value=100)
            for ptr, data in edited.changed_writes(original):
                start = ptr - item.pointer
                raw[start:start+len(data)] = data
            self.assertEqual(raw[5], byte)
            self.assertEqual(raw, edited.to_bytes())

    def test_changed_payload_and_null_descriptor(self):
        mem = PlayerMatch()
        with patch('src.fm2008.relations.word', side_effect=[0, 0xB2000]):
            with self.assertRaises(LoadError):
                Relations.read(mem, 0x42000)
        read = mem.read
        def changing(addr, size):
            data = read(addr, size)
            if addr == 0xB4000:
                mem.data[addr+5] ^= 1
            return data
        with patch.object(mem, 'read', changing):
            with self.assertRaisesRegex(LoadError, 'Conteúdo'):
                Relations.read(mem, 0x42000)

    def test_target_collision(self):
        player = Entity('jogador', 1, 0x40000, 1, 'A')
        coach = Entity('comissao', 2, player.ptr+236, 2, 'B')
        idx = Index([player, coach])
        rel = Relation(coach.ptr, 3, 1, 20)
        self.assertEqual(len(rel.targets(idx)), 2)
        with self.assertRaisesRegex(ValueError, 'ambígua'):
            rel.preview(idx, target=player)

    def test_original_conversion_matrix(self):
        for code in (25, 72):
            item = Relation(0x40000, 4, code, 91)
            self.assertIsNone(item.original_changes())
            for role, pair in [('nacao', (2, 70)), ('clube', (0, 0))]:
                idx = Index([Entity('equipe', 1, item.reference, 1, 'A', role=role)])
                self.assertEqual(item.original_changes(idx),
                                 {'type1': (4, pair[0]), 'type3': (code, pair[1]),
                                  'value': (91, 0)})
        self.assertEqual(Relation(0x40000, 2, 9, 8).original_changes(), {'value': (8, 0)})
        self.assertEqual(Relation(0x40000, 3, 2, 255).original_changes(), {})


@skipUnless(os.getenv('FMRTE_EXE'), 'Defina FMRTE_EXE')
class RelationEvidenceTests(TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.cil import CILReader
        cls.reader = CILReader.from_file(os.environ['FMRTE_EXE'])

    def test_original_offsets(self):
        for rid, name, expected in ([(i, 'OffsetPlayerPtr', 236) for i in range(754, 757)]
                                    + [(i, 'OffsetClubPtr', 56) for i in range(991, 995)]):
            ops = self.reader.method(rid).instructions
            self.assertEqual([ops[j-1].operand for j, op in enumerate(ops)
                              if op.opcode == 'stsfld' and op.operand.endswith('::'+name)],
                             [expected])

    def test_team_branches(self):
        ops = {op.offset: op for op in self.reader.method(553).instructions}
        for a, b, target, choice in [(0x25B, 0x26A, 0x26E, 5), (0x28A, 0x299, 0x29D, 4)]:
            self.assertEqual((ops[a].operand, ops[b].operand), (72, 25))
            self.assertEqual((ops[a+2].opcode, ops[a+2].operand), ('beq.s', target))
            self.assertEqual(ops[b+2].opcode, 'bne.un.s')
            self.assertEqual(ops[target+6].opcode, f'ldc.i4.{choice}')

    def test_save_paths(self):
        callers = {5: [], 1321: [], 1332: []}
        for row in self.reader.tables.rows('MethodDef'):
            body = self.reader.method(row.rid)
            if body:
                for op in body.instructions:
                    if op.opcode in ('call', 'callvirt') and op.token >> 24 == 6:
                        dest = op.token & 0xffffff
                        if dest in callers:
                            callers[dest].append(row.rid)
        self.assertEqual(callers, {5: [131, 1152], 1321: [], 1332: [557, 1321]})
        for rid in (557, 1155):
            row = self.reader.tables.row('MethodDef', rid)
            self.assertEqual(row.values['Flags'] & 0x140, 0x40)
        ops = self.reader.method(1332).instructions
        self.assertEqual([ops[j+1].opcode for j, op in enumerate(ops)
                          if op.opcode == 'call'], ['pop']*4)

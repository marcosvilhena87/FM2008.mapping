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

"""FM-006, FM-037 e FM-038. Operações locais e confronto com a referência."""
import csv
import os
from contextlib import nullcontext, redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
from unittest import TestCase, skipUnless
from unittest.mock import patch

from test_player import PlayerMatch, CASES
from src.fm2008 import PlayerSnapshot, PreferredMoves
from src.fm2008.__main__ import main
from src.fm2008.entities import build_index
from src.fm2008.preferred_moves import LABELS, PRESETS

INDICES = Path(__file__).resolve().parents[1] / 'docs' / 'indices'


def rows(name):
    with (INDICES / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


class MovesTests(TestCase):
    def test_all_bits(self):
        for bit in range(64):
            raw = (1 << bit).to_bytes(8, 'little')
            m = PreferredMoves.from_bytes(raw)
            self.assertEqual(m.to_bytes(), raw)
            if bit < 48:
                key = str(4000 + bit)
                self.assertEqual(m.keys, (key,))
                self.assertEqual(m.hidden_bits, ())
                self.assertEqual(m.with_move(key, False).mask, 0)
                self.assertEqual(PreferredMoves(0).with_move(int(key)), m)
            else:
                self.assertEqual(m.keys, ())
                self.assertEqual(m.hidden_bits, (bit,))
                self.assertEqual(m.original_panel_mask(), 0)
                self.assertEqual(m.select_all().clear(), m)

    def test_labels(self):
        catalog = rows('preferred-moves')
        self.assertEqual([int(r['bit']) for r in catalog], list(range(48)))
        self.assertEqual(list(LABELS), [str(k) for k in range(4000, 4048)])
        self.assertEqual(list(LABELS.items()), [(r['chave'], r['portugues']) for r in catalog])
        self.assertTrue(all(r['english'] for r in catalog))

    def test_profiles_accumulate(self):
        shortcuts = [row for row in rows('atalhos') if 22 <= int(row['rid']) <= 30]
        self.assertEqual(len(shortcuts), len(PRESETS))
        for row in shortcuts:
            profile = row['metodo'][9:-6].lower()
            moves = PreferredMoves(0).preset(profile)
            self.assertEqual(moves.keys, tuple(row['alvos'].split()))
            original = PreferredMoves((1 << 63) | 1)
            applied = original.preset(profile)
            self.assertEqual(applied.mask, original.mask | moves.mask)
            self.assertEqual(applied.preset(profile), applied)

    def test_batch(self):
        original = PreferredMoves(0xabcd000000000001)
        self.assertEqual(original.select_all().mask, 0xabcdffffffffffff)
        self.assertEqual(original.clear().mask, 0xabcd000000000000)
        self.assertEqual(original.select_all().original_panel_mask(), (1 << 48)-1)
        edited = original.apply('todos', 'limpar', 'messi', 'iker', 'remover-4003', '4000')
        self.assertEqual(edited.keys, ('4000','4007','4012','4020','4021','4041','4046'))
        self.assertEqual(edited.hidden_bits, original.hidden_bits)
        self.assertEqual(original.keys, ('4000',))

    def test_invalid(self):
        for mask in (-1, True, 1 << 64, 1.0):
            with self.assertRaises(ValueError):
                PreferredMoves(mask)
        for action in ('3999', '4048', 'remover-4050', '', 'outro', True):
            with self.assertRaises(ValueError):
                PreferredMoves(0).apply(action)
        with self.assertRaises(ValueError):
            PreferredMoves.from_bytes(bytes(7))
        with self.assertRaises(ValueError):
            PreferredMoves(1).with_move(4000, 1)

    def test_builds(self):
        for case in CASES:
            mem = PlayerMatch(case)
            index = build_index(mem, mem.snapshot())
            for pid, address in [(11, 0x50000+208), (14, 0x42000-84)]:
                mem.write(address, 'Q', 0x8000000000000001)
                for detailed in (False, True):
                    s = PlayerSnapshot.from_id(mem, index, pid, detailed=detailed)
                    edited = s.preview_moves('limpar', 'danialves')
                    self.assertEqual(edited.moves.mask, 0x8000800000000022)
                    self.assertEqual(edited.player.info.move_keys, ('4001','4005','4047'))
                    self.assertIs(s.skills, edited.skills)
                    self.assertIs(s.player.relations, edited.player.relations)
                    self.assertEqual(s.moves.to_bytes(), mem.read(address, 8))
                    self.assertEqual(s.player.info.preferred_moves, 0x8000000000000001)

    def test_cli(self):
        mem = PlayerMatch()
        mem.write(0x42000-84, 'Q', 1 << 63)
        out = StringIO()
        with patch('src.fm2008.__main__.game',
                   return_value=nullcontext((mem, mem.version, mem.private))), redirect_stdout(out):
            main(['--player','14','--movimento','todos','--movimento','limpar',
                  '--movimento','iker'])
        self.assertIn('4041 | Puxa pelos adeptos', out.getvalue())
        self.assertIn('0x8000020000000000', out.getvalue())
        self.assertIn('0x0000020000000000', out.getvalue())
        with patch('src.fm2008.__main__.game') as game, redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit):
                main(['--player','11','--movimento','4048'])
            game.assert_not_called()


@skipUnless(os.getenv('FMRTE_EXE'), 'Defina FMRTE_EXE')
class MovesEvidenceTests(TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.cil import CILReader
        cls.cil = CILReader.from_file(os.environ['FMRTE_EXE'])

    def test_order_profiles_and_handlers(self):
        ops = self.cil.method(17).instructions
        self.assertEqual([op.operand for op in ops if op.opcode == 'ldstr'],
                         [repr(k) for k in LABELS])
        handlers = {op.token for op in self.cil.method(9).instructions if op.opcode == 'ldftn'}
        for rid in range(22, 31):
            self.assertIn(0x06000000 | rid, handlers)
            row = self.cil.tables.row('MethodDef', rid)
            key = self.cil.tables.resolve(row, 'Name')[9:-6].lower()
            ops = self.cil.method(rid).instructions
            self.assertEqual(ops[1].operand, PRESETS[key])
            self.assertEqual([i.token for i in ops if i.opcode == 'call'], [0x06000010])

    def test_panel_and_memory(self):
        for rid, method in [(715, 'read64BitsValue'), (716, 'save64BitsValue')]:
            ops = self.cil.method(rid).instructions
            self.assertEqual(sum(str(i.operand).endswith('::'+method) for i in ops), 2)
        ops = self.cil.method(15).instructions
        self.assertEqual((ops[4].operand, ops[5].opcode), (16, 'add'))
        self.assertEqual([op.token for op in self.cil.method(20).instructions
                          if op.opcode in ('call','callvirt')],
                         [0x06000000 | rid for rid in (15,675,749)])

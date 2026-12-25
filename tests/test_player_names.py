"""FM-028. Escolha por componente, identidade, recarga e plano sem escrita."""

import os
from contextlib import nullcontext, redirect_stdout
from dataclasses import replace
from io import StringIO
from unittest import TestCase, skipUnless
from unittest.mock import patch

from test_player import PlayerMatch, CASES
from src.fm2008 import NameSelection, PlayerNames, PlayerSnapshot
from src.fm2008.__main__ import main
from src.fm2008.entities import build_index
from src.fm2008.loader import LoadError, word


class NameTests(TestCase):
    def setUp(self):
        self.mem = PlayerMatch()
        self.idx = build_index(self.mem, self.mem.snapshot())
        self.shot = PlayerSnapshot.from_id(self.mem, self.idx, 14)

    def test_profiles_and_offsets(self):
        for case in CASES:
            mem = PlayerMatch(case)
            refs = tuple(mem.name(s) for s in ('Éric', 'de Lima', 'Dudu'))
            mem.put(0x51000 + 280, *refs)
            idx = build_index(mem, mem.snapshot())
            donor = idx.at('jogador', 1)
            for pid, base in ((11, 0x50000+280), (14, 0x42000+44)):
                with self.subTest(build=mem.private, pid=pid):
                    shot = PlayerSnapshot.from_id(mem, idx, pid)
                    self.assertEqual(shot.names.pointers, shot.player.identity.name_pointers)
                    self.assertEqual(shot.names.full_name, shot.player.identity.name)
                    for i, key in enumerate(('first', 'last', 'common')):
                        plan = shot.preview_names(mem, idx, **{key: donor})
                        self.assertEqual(plan.before, shot.names)
                        self.assertEqual(plan.changed_writes(),
                                         ((base + 4*i, refs[i].to_bytes(4, 'little')),))
                    plan = shot.preview_names(mem, idx, first=donor, last=donor, common=donor)
                    self.assertEqual(plan.after.full_name, 'Éric de Lima')
                    self.assertEqual(plan.after.common.text, 'Dudu')
                    self.assertEqual(plan.after.pointers, refs)
                    self.assertEqual(len(plan.changed_writes()), 3)
                    self.assertEqual(tuple(word(mem, base+i*4) for i in range(3)),
                                     shot.names.pointers)

    def test_stale_donor_identity(self):
        for case in CASES:
            for offset in (0, 316):
                mem = PlayerMatch(case)
                idx = build_index(mem, mem.snapshot())
                shot = PlayerSnapshot.from_id(mem, idx, 14)
                donor = idx.at("jogador", 1)
                mem.put(donor.ptr + offset, 0)
                with self.assertRaisesRegex(LoadError, "tipo ou a nacionalidade"):
                    shot.preview_names(mem, idx, first=donor)

    def test_selection(self):
        select = NameSelection(self.idx)
        hits = select.search('JOA\u0303', 'first')
        self.assertEqual([e.id for e in hits], [11, 12])
        select.choose(1)
        source = select.confirm()
        self.assertFalse(select.results)
        shot = PlayerSnapshot.from_id(self.mem, self.idx, 11)
        plan = shot.preview_names(self.mem, self.idx, first=source)
        self.assertEqual(plan.before.first.text, plan.after.first.text)
        self.assertNotEqual(plan.before.first.pointer, plan.after.first.pointer)
        self.assertEqual(len(plan.changed_writes()), 1)
        self.assertEqual(len(select.search('da S', 'last')), 2)
        select.choose(0)
        select.cancel()
        with self.assertRaises(ValueError):
            select.confirm()
        self.assertEqual(len(select.search('Jot', 'common')), 1)
        select.choose(0)
        self.assertEqual(select.search('11', 'first'), ())
        with self.assertRaises(ValueError):
            select.confirm()
        self.assertEqual(select.search('Ana', 'first'), ())
        with self.assertRaises(ValueError):
            select.search('nome', 'outro')

    def test_rejected_sources(self):
        donor = self.idx.at('jogador', 1)
        with self.assertRaises(ValueError):
            self.shot.preview_names(self.mem, self.idx, common=donor)
        with self.assertRaises(ValueError):
            self.shot.preview_names(self.mem, self.idx, first=self.shot.player.identity)
        with self.assertRaises(LoadError):
            self.shot.preview_names(self.mem, self.idx, last=replace(donor))
        other = build_index(self.mem, self.mem.snapshot())
        with self.assertRaises(LoadError):
            self.shot.preview_names(self.mem, other)
        self.assertEqual(self.shot.preview_names(self.mem, self.idx).changed_writes(), ())

    def test_changed_pointer_same_text(self):
        self.mem.put(0x50000+280, self.mem.name('João'))
        with self.assertRaisesRegex(LoadError, 'Ponteiro'):
            PlayerSnapshot.from_id(self.mem, self.idx, 11)
        with self.assertRaisesRegex(LoadError, 'Ponteiro'):
            self.shot.preview_names(self.mem, self.idx, first=self.idx.at('jogador', 0))

    def test_slot_changed(self):
        self.mem.put(0x30000, 0x51000)
        with self.assertRaisesRegex(LoadError, 'Posição'):
            self.shot.preview_names(self.mem, self.idx, last=self.idx.at('jogador', 0))

    def test_reload_utf16(self):
        text = 'AĀ' + 'José'*4 + '😀'
        ptr = self.mem.name(text)
        names = PlayerNames.reload(self.mem, ptr, 0, 0)
        self.assertEqual(names.full_name, text)
        self.assertEqual(names.common.text, '')
        self.assertEqual(PlayerNames.reload(self.mem, 0, 0, ptr).full_name, text)
        with self.assertRaises(LoadError):
            PlayerNames.reload(self.mem, 0xffffffff, 0, 0)
        self.mem.put(ptr+36, 0)
        self.assertEqual(PlayerNames.reload(self.mem, ptr, 0, 0).first.text, '')

    def test_reject_changed_target(self):
        self.mem.put(0x42000, 0)
        with self.assertRaisesRegex(LoadError, "tipo"):
            self.shot.preview_names(self.mem, self.idx)

    def test_modified_text(self):
        ptr = self.idx.at("jogador", 0).name_pointers[0]
        self.mem.put(ptr + 128, 0x00620041)
        with self.assertRaisesRegex(LoadError, "Nome mudou"):
            self.shot.preview_names(self.mem, self.idx, first=self.idx.at("jogador", 0))

    def test_cli(self):
        out = StringIO()
        with patch('src.fm2008.__main__.game',
                   return_value=nullcontext((self.mem, self.mem.version, self.mem.private))), redirect_stdout(out):
            main(['--player', '14', '--resumido', '--nome', 'prenome', '11',
                  '--nome', 'apelido', '11'])
        self.assertIn('prenome | João', out.getvalue())
        self.assertIn('apelido | Jota', out.getvalue())
        self.assertEqual(word(self.mem, 0x42000+52), 0)


@skipUnless(os.getenv('FMRTE_EXE'), 'Defina FMRTE_EXE')
class NameEvidenceTests(TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.cil import CILReader
        cls.cil = CILReader.from_file(os.environ['FMRTE_EXE'])

    def test_buttons_and_selection(self):
        for i in range(3):
            ops = self.cil.method(416+i).instructions
            dispatch = next(j for j, op in enumerate(ops) if str(op.operand).endswith('::searchType'))
            self.assertEqual(ops[dispatch-1].opcode, f'ldc.i4.{i+1}')
            calls = [op.token & 0xffffff for op in ops if op.token and op.token >> 24 == 6]
            self.assertIn(726+i*2, calls)
            self.assertIn(748, calls)
            targets = [op.token for op in self.cil.method(777+i).instructions]
            self.assertIn(0x06000000 + 761+i, targets)
            self.assertIn(0x06000000 + 765+i, targets)
        self.assertEqual(sum(op.token == 0x06000000+771 for op in self.cil.method(748).instructions), 3)

    def test_original_addressing(self):
        for rids, expected in [(range(754, 757), (280, 284, 288, 36)),
                               (range(1170, 1174), (44, 48, 52))]:
            for rid in rids:
                ops = self.cil.method(rid).instructions
                offsets = [ops[j-1].operand for j, op in enumerate(ops)
                           if op.opcode == 'stsfld' and 'Name' in op.operand]
                self.assertEqual(tuple(offsets), expected)
        names = [op.operand.split('::')[-1] for op in self.cil.method(749).instructions
                 if op.opcode == 'ldsfld' and 'Name' in op.operand]
        self.assertEqual(names, ['OffsetFirstName', 'OffsetLastName', 'OffsetCommonName'])

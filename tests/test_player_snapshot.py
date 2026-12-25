"""Integração da captura, regressão da API Player e evidência CIL."""
import csv
import os
from dataclasses import FrozenInstanceError, replace
from pathlib import Path
from unittest import TestCase, skipUnless
from unittest.mock import patch

from test_player import PlayerMatch, CASES
from src.fm2008 import Player, PlayerSnapshot
from src.fm2008.entities import build_index
from src.fm2008.loader import LoadError, word
from src.fm2008.search import Index
from tools.player_coverage import inventory


class SnapshotTests(TestCase):
    def setUp(self):
        self.mem = PlayerMatch()
        self.index = build_index(self.mem, self.mem.snapshot())

    def test_four_builds(self):
        for case in CASES:
            mem = PlayerMatch(case)
            mem.write(0xB4000, 'IBBBB', 0x61000, 1, 117, 3, 80)
            idx = build_index(mem, mem.snapshot())
            for pid, ptr, hybrid in [(11, 0x50000, False), (14, 0x42000, True)]:
                with self.subTest(build=mem.private, pid=pid):
                    s = PlayerSnapshot.from_id(mem, idx, pid)
                    p = s.player
                    self.assertEqual(p, Player.from_id(mem, idx, pid))
                    self.assertIs(s.identity.entity, p.identity)
                    self.assertEqual(s.identity.person, ptr if hybrid else ptr + 236)
                    self.assertEqual(s.identity.sports, ptr - 292 if hybrid else ptr)
                    self.assertEqual(s.identity.nation_id, 11)
                    self.assertEqual(s.identity.first_ptr, word(mem, s.identity.person+44))
                    self.assertIs(p.attributes, s.skills.attributes)
                    self.assertIs(p.positions, s.skills.positions)
                    self.assertEqual(s.skills.raw, bytes(range(28, 108)))
                    self.assertEqual(s.skills.pointer, 0xB0000)
                    self.assertEqual(s.contract_clubs[0].id, 77)
                    self.assertEqual(s.loan_clubs, () if hybrid else s.contract_clubs)
                    self.assertEqual(s.relations_ptr, 0xB4000)
                    self.assertEqual(s.relation_targets, (s.contract_clubs, ()))
                    self.assertEqual(p.relations[0].unknown5, 117)
                    self.assertIsNotNone(p.personality)
                    self.assertIsNotNone(p.info)
                    self.assertEqual(s, PlayerSnapshot.read(mem, idx, p.identity))
                    with self.assertRaises(FrozenInstanceError):
                        s.identity.person = 1

    def test_composed_previews_across_builds(self):
        for case in CASES:
            mem = PlayerMatch(case)
            index = build_index(mem, mem.snapshot())
            before = (mem.data.copy(), mem.records.copy())
            for pid in (11, 14):
                with self.subTest(build=mem.private, pid=pid):
                    shot = PlayerSnapshot.from_id(mem, index, pid)
                    changed = shot.preview_moves("todos").preview_status(injured=False)
                    if pid == 14:
                        changed = changed.preview_coach({"CoachTechnical": 18})
                        self.assertEqual(changed.coach.attributes["CoachTechnical"], 90)
                    self.assertEqual(len(changed.moves.keys), 48)
                    self.assertEqual(changed.status_plan(mem, index),
                                     ((0xA0000+20, 2, 0),) if pid == 11 else ())
                    plan = changed.preview_names(mem, index, first=index.at("jogador", 1))
                    self.assertEqual(plan.changed_writes()[0][0], shot.identity.person+44)
                    self.assertIs(changed.player.relations, shot.player.relations)
                    self.assertIs(changed.player.contract, shot.player.contract)
                    self.assertEqual(shot.player, Player.from_id(mem, index, pid))
                    self.assertEqual(shot, PlayerSnapshot.from_id(mem, index, pid))
            self.assertEqual(before, (mem.data, mem.records))

    def test_summary_and_empty(self):
        self.mem.put(0x50000+204, 1)
        s = PlayerSnapshot.from_id(self.mem, self.index, 11, detailed=False)
        self.assertIsNone(s.skills)
        self.assertIsNone(s.relation_targets)
        self.assertIsNone(s.player.relations)
        self.mem.put(0x50000+204, 0)
        self.mem.put(0xB2000+8, 0)
        s = PlayerSnapshot.from_id(self.mem, self.index, 11)
        self.assertIsNone(s.skills)
        self.assertEqual(s.relations_ptr, 0xB4000)
        self.assertEqual(s.relation_targets, ())
        self.mem.put(0x50000+444, 0)
        self.assertIsNone(PlayerSnapshot.from_id(self.mem, self.index, 11).relations_ptr)

    def test_ambiguous_nation(self):
        idx = self.index
        nation = idx.resolve(0x60000, 'nacao')[0]
        extra = replace(nation, slot=999, id=999)
        other = Index(idx.entities + (extra,), snapshot=idx.snapshot)
        s = PlayerSnapshot.from_id(self.mem, other, 11)
        self.assertIsNone(s.player.nation)
        self.assertIsNone(s.identity.nation_id)
        self.assertEqual(s.identity.nations, (nation, extra))

    def test_late_mutations(self):
        # A alteração acontece após a leitura local, sem trocar o ID do jogador.
        for address in (0x50008, 0xA0014, 0xB001C, 0xB0046, 0xB101C,
                        0xB5010, 0xB6038, 0xB4005):
            with self.subTest(address=hex(address)):
                mem = PlayerMatch()
                idx = build_index(mem, mem.snapshot())
                read = mem.read
                changed = False

                def mutate(addr, size):
                    nonlocal changed
                    data = read(addr, size)
                    if addr == 0xB4000 and not changed:
                        changed = True
                        if address in mem.data:
                            mem.data[address] ^= 1
                        else:
                            raw = mem.records[address]
                            mem.records[address] = bytes([raw[0] ^ 1]) + raw[1:]
                    return data

                with patch.object(mem, 'read', mutate), self.assertRaises(LoadError):
                    PlayerSnapshot.from_id(mem, idx, 11)
                self.assertTrue(changed)

    def test_changed_skills_pointer(self):
        read = self.mem.read
        def mutate(addr, size):
            data = read(addr, size)
            if addr == 0xB001C:
                self.mem.put(0x50000+204, 0)
            return data
        with patch.object(self.mem, 'read', mutate), self.assertRaises(LoadError):
            Player.from_id(self.mem, self.index, 11)

    def test_status_setters(self):
        p = Player.from_id(self.mem, self.index, 11)
        q = p.preview_status(injured=False, banned=True)
        self.assertEqual((q.injury, q.suspension), (0, 0))
        self.assertEqual(p.injury, 2)
        self.assertEqual(q.preview_status(injured=True).injury, 0)
        self.assertEqual(replace(p, suspension=3).preview_status(banned=False).suspension, 0)
        hybrid = Player.from_id(self.mem, self.index, 14)
        self.assertIsNone(hybrid.preview_status(injured=False).injury)
        with self.assertRaises(ValueError):
            p.preview_status(banned=1)


class EvidenceTests(TestCase):
    def test_members(self):
        path = Path(__file__).resolve().parents[1] / 'docs/indices/player-coverage.csv'
        with path.open(encoding='utf-8', newline='') as f:
            rows = list(csv.reader(f))
        self.assertEqual(len(rows), 54)
        for table, start, end in [('Field', 725, 745), ('MethodDef', 717, 750)]:
            self.assertEqual([int(r[1]) for r in rows if r[0] == table], list(range(start, end)))
        self.assertEqual(next(r[5] for r in rows if r[2] == 'nationID'), '733:ldfld 734:stfld')

    @skipUnless(os.getenv('FMRTE_EXE'), 'Defina FMRTE_EXE')
    def test_original(self):
        path = Path(__file__).resolve().parents[1] / 'docs/indices/player-coverage.csv'
        with path.open(encoding='utf-8', newline='') as f:
            self.assertEqual(list(csv.reader(f)), [list(r) for r in inventory(os.environ['FMRTE_EXE'])])

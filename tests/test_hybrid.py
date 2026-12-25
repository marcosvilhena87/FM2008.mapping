"""FM-047. Duas carreiras da mesma pessoa."""

import os
from contextlib import nullcontext, redirect_stdout
from io import StringIO
from unittest import TestCase, skipUnless
from unittest.mock import patch

from test_player import CASES, PlayerMatch
from src.fm2008 import CoachAttributes, Player, PlayerSnapshot
from src.fm2008.__main__ import main
from src.fm2008.coach import COACH_FIELDS, OFFSETS, SCALED
from src.fm2008.entities import build_index
from src.fm2008.loader import LoadError

P = 0x42000
A = 0xC0000


class HybridTests(TestCase):
    def prepare(self, case=CASES[-1]):
        self.mem = PlayerMatch(case)
        self.index = build_index(self.mem, self.mem.snapshot())

    def shot(self, pid=14, detailed=True):
        return PlayerSnapshot.from_id(self.mem, self.index, pid, detailed=detailed)

    def test_legacy_player_ignores_coach_memory(self):
        for case in CASES:
            self.prepare(case)
            expected = self.shot().player
            self.mem.put(P-16, 1)
            with patch.object(self.mem, "read", wraps=self.mem.read) as calls:
                self.assertEqual(Player.from_id(self.mem, self.index, 14), expected)
                self.assertFalse(any(c.args[0] in (P-44, P-16) for c in calls.call_args_list))
            with self.assertRaises(LoadError):
                self.shot()

    def test_careers(self):
        for case in CASES:
            self.prepare(case)
            self.mem.put(P-8, 1)
            shot = self.shot()
            coach = shot.coach
            self.assertEqual((shot.identity.person, shot.identity.sports), (P, P-292))
            self.assertEqual((coach.home_rep, coach.current_rep, coach.world_rep),
                             (1111, 2222, 3333))
            self.assertEqual((coach.ca, coach.pa, coach.pointer), (97, -7, A))
            info = shot.player.info
            self.assertEqual((info.home_rep, info.current_rep, info.world_rep, info.ca, info.pa),
                             (222, 333, 444, 161, -9))
            self.assertEqual(coach.attributes.block, bytes(range(1, 41)))
            self.assertEqual(shot.skills.pointer, 0xB0000)
            self.assertIsNone(self.shot(11).coach)
            self.assertIsNone(self.shot(detailed=False).coach)
            self.assertIsNone(shot.status.block)
            self.assertEqual(shot, PlayerSnapshot.read(self.mem, self.index, shot.identity.entity))

    def test_every_field(self):
        self.prepare()
        shot = self.shot()
        original = shot.coach.attributes.block
        for scale in (20, 100):
            for i, key in enumerate(COACH_FIELDS):
                preview = shot.preview_coach({key: 19}, scale)
                factor = 5 if scale == 20 and (i == 13 or i >= 26) else 1
                expected = original[:i] + bytes([19*factor]) + original[i+1:]
                self.assertEqual(preview.coach.attributes.block, expected)
                self.assertEqual(preview.coach.attributes.display(scale)[key], 19)
                self.assertIs(shot.player, preview.player)
                self.assertIs(shot.skills, preview.skills)
        self.assertEqual(original, self.mem.read(A+28, 40))
        self.assertEqual(shot.coach.attributes.display()["CoachJudgingCA"], 5)
        self.assertEqual(shot.coach.attributes.display()["CoachTechnique"], 3)
        self.assertEqual(shot.coach.attributes.display()["CoachTechnical"], 7)

    def test_invalid_and_limits(self):
        attrs = CoachAttributes(bytes(40))
        with self.assertRaises(ValueError):
            CoachAttributes(bytes(39))
        with self.assertRaises(KeyError):
            attrs.with_values({"CA": 10})
        with self.assertRaises(TypeError):
            attrs.with_values({"CoachTechnique": True})
        edited = attrs.with_values({"CoachTechnique": 0, "CoachTechnical": 21})
        self.assertEqual((edited["CoachTechnique"], edited["CoachTechnical"]), (1, 100))

    def test_missing_blocks(self):
        self.prepare()
        self.mem.put(P-16, 0)
        shot = self.shot()
        self.assertIsNone(shot.coach.attributes)
        self.assertEqual(shot.coach.ca, 97)
        for s in (shot, self.shot(11), self.shot(detailed=False)):
            with self.assertRaises(LoadError):
                s.preview_coach({"CoachFitness": 11})
        self.mem.put(P-16, A)
        self.mem.put(P-88, 0)
        shot = self.shot()
        self.assertIsNone(shot.skills)
        self.assertEqual(shot.coach.pointer, A)

    def test_corrupt_links(self):
        self.prepare()
        for ptr in (1, 0xfffffff0, P-44, 0xB0000, 0xB0010, 0xB1000):
            self.mem.put(P-16, ptr)
            with self.assertRaises(LoadError):
                self.shot()

    def test_late_change(self):
        for address in (P-16, P-44, A+28):
            self.prepare()
            original = self.mem.read
            def mutate(addr, size):
                data = original(addr, size)
                if addr == address:
                    if addr == P-16:
                        self.mem.put(addr, A+256)
                    else:
                        self.mem.data[addr] ^= 1
                return data
            with patch.object(self.mem, "read", side_effect=mutate), self.assertRaises(LoadError):
                self.shot()

    def test_cli(self):
        self.prepare()
        out = StringIO()
        with patch("src.fm2008.__main__.game",
                   return_value=nullcontext((self.mem, self.mem.version, self.mem.private))), redirect_stdout(out):
            main(["--player", "14", "--atributo-tecnico", "CoachTechnical", "18"])
        self.assertIn("Carreira técnica | CA 97 | PA -7", out.getvalue())
        self.assertIn("CoachTechnical 7 → 18", out.getvalue())
        self.assertEqual(self.mem.read(A+66, 1), bytes([39]))


@skipUnless(os.getenv("FMRTE_EXE"), "Defina FMRTE_EXE")
class OriginalTests(TestCase):
    def test_cil(self):
        from tools.cil import CILReader
        cil = CILReader.from_file(os.environ["FMRTE_EXE"])

        def operands(rid, code):
            return [x.operand for x in cil.method(rid).instructions if x.opcode == code]

        self.assertEqual(operands(1232, "switch")[0][1], 0x27)
        self.assertEqual(operands(1233, "switch")[0][1], 0x2c4)
        self.assertEqual(cil.method(1233).instructions[-1].offset, 0x2c4)
        self.assertEqual(operands(1232, "ldc.i4.s")[0], 16)
        for rid in range(1170, 1174):
            ops = cil.method(rid).instructions
            offsets = {op.operand.split("::")[-1]: ops[i-1].operand
                       for i, op in enumerate(ops) if op.opcode == "stsfld"}
            self.assertEqual([offsets["OffsetCoach"+k] for k in
                              ("HomeRep", "CurRep", "WorldRep", "CA", "PA", "AttributesPTR")],
                             [-44, -42, -40, -38, -36, -8])
            for key, offset in OFFSETS.items():
                self.assertEqual(offsets["Offset"+key], offset)
        self.assertEqual([s.strip("'") for s in operands(205, "ldstr")[1::2]], list(COACH_FIELDS))
        for rid in (1315, 1316):
            self.assertEqual([s.split("::Offset")[-1] for s in operands(rid, "ldsfld")],
                             list(COACH_FIELDS))
        read = operands(1315, "stfld")[1:]
        self.assertEqual(read, operands(1316, "ldfld")[1::2])
        for i, key in enumerate(COACH_FIELDS):
            rid = 1234 + i*2
            self.assertEqual(operands(rid, "ldfld"), [read[i]])
            self.assertEqual(operands(rid+1, "stfld"), [read[i]])
            for method, code in ((rid, "div"), (rid+1, "mul")):
                self.assertEqual(bool(operands(method, code)), key in SCALED)

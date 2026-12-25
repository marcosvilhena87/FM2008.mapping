"""FM-032 e FM-033 em memória simulada e no CIL original."""

import os
from contextlib import nullcontext, redirect_stdout
from dataclasses import replace
from io import StringIO
from unittest import TestCase, skipUnless
from unittest.mock import patch

from test_player import CASES, PlayerMatch
from src.fm2008 import PlayerSnapshot
from src.fm2008.__main__ import main
from src.fm2008.entities import build_index
from src.fm2008.loader import LoadError, word

BLOCK = 0xA0000
PTR = 0x50000 + 48


class StatusTests(TestCase):
    def prepare(self, case=CASES[-1]):
        self.mem = PlayerMatch(case)
        self.mem.write(BLOCK + 32, "B", 255)
        self.idx = build_index(self.mem, self.mem.snapshot())

    def shot(self, pid=11, detailed=True):
        return PlayerSnapshot.from_id(self.mem, self.idx, pid, detailed=detailed)

    def test_independent_and_combined(self):
        for case in CASES:
            self.prepare(case)
            before = self.mem.data.copy()
            shot = self.shot()
            self.assertEqual(shot.status, self.shot(detailed=False).status)
            for injury, ban in ((True, False), (False, True), (True, True), (False, False)):
                preview = shot.preview_status(injured=not injury, banned=not ban)
                expected = ((BLOCK+32, 255, 0),) * ban + ((BLOCK+20, 2, 0),) * injury
                self.assertEqual(preview.status_plan(self.mem, self.idx), expected)
                self.assertEqual(preview.preview_status(injured=True, banned=True), preview)
            self.assertEqual(before, self.mem.data)
            self.assertEqual((shot.player.injury, shot.player.suspension), (2, 255))

    def test_full_byte_domain(self):
        self.prepare()
        player = self.shot().player
        for raw in range(256):
            p = replace(player, injury=raw, suspension=raw)
            self.assertEqual((p.is_injured, p.is_banned), (raw != 0, raw != 0))
            self.assertEqual(p.preview_status(injured=True, banned=True), p)
            self.assertEqual(p.preview_status(injured=False, banned=False),
                             replace(p, injury=0, suspension=0))

    def test_invalid_marker_does_not_read_byte(self):
        for bad, good in ((20, 32), (32, 20)):
            self.prepare()
            self.mem.put(BLOCK+bad-8, 99)
            with patch.object(self.mem, "read", wraps=self.mem.read) as read:
                shot = self.shot().preview_status(injured=False, banned=False)
                plan = shot.status_plan(self.mem, self.idx)
                self.assertEqual([row[0] for row in plan], [BLOCK+good])
                self.assertFalse(any(c.args[0] == BLOCK+bad for c in read.call_args_list))
                flag = shot.status.injury if bad == 20 else shot.status.suspension
                self.assertEqual((flag.marker, flag.active), (99, None))

    def test_hybrid_and_null(self):
        for case in CASES:
            self.prepare(case)
            surname = word(self.mem, 0x42000+48)
            for offset in (12, 24):
                self.mem.put(surname+offset, word(self.mem, BLOCK+offset))
                self.mem.write(surname+offset+8, "B", 1)
            self.mem.put(PTR, 0)
            for pid, block in ((14, None), (11, 0)):
                shot = self.shot(pid).preview_status(injured=False, banned=False)
                self.assertEqual((shot.status.block, shot.player.injury, shot.player.suspension),
                                 (block, None, None))
                self.assertEqual(shot.status_plan(self.mem, self.idx), ())

    def test_bad_address(self):
        for ptr in (0xffff, 0xfffffff0):
            self.prepare()
            self.mem.put(PTR, ptr)
            with self.assertRaises(LoadError):
                self.shot()

    def test_stale_capture(self):
        for offset in (12, 20, 24, 32, None):
            self.prepare()
            shot = self.shot().preview_status(injured=False)
            if offset is None:
                for i in (12, 20, 24, 32):
                    size = 4 if i in (12, 24) else 1
                    self.mem.write(BLOCK+256+i, f"{size}s", self.mem.read(BLOCK+i, size))
                self.mem.put(PTR, BLOCK+256)
            elif offset in (12, 24):
                self.mem.put(BLOCK+offset, 0)
            else:
                self.mem.write(BLOCK+offset, "B", 3)
            with self.assertRaisesRegex(LoadError, "estados mudaram"):
                shot.status_plan(self.mem, self.idx)

    def test_cli(self):
        self.prepare()
        out = StringIO()
        with patch("src.fm2008.__main__.game",
                   return_value=nullcontext((self.mem, self.mem.version, self.mem.private))), redirect_stdout(out):
            main(["--player", "11", "--resumido", "--remover-lesao", "--remover-suspensao"])
        self.assertIn("Lesão | 2 → 0", out.getvalue())
        self.assertIn("Suspensão | 255 → 0", out.getvalue())
        self.assertEqual(self.mem.read(BLOCK+32, 1), b"\xff")


@skipUnless(os.getenv("FMRTE_EXE"), "Defina FMRTE_EXE")
class StatusEvidenceTests(TestCase):
    def test_original(self):
        from tools.cil import CILReader
        cil = CILReader.from_file(os.environ["FMRTE_EXE"])
        for caller, target in ((422, 717), (422, 719), (424, 720), (425, 718),
                               (423, 749), (1144, 718), (1145, 720)):
            self.assertIn(0x06000000+target, [op.token for op in cil.method(caller).instructions])
        for rid in (718, 720):
            ops = cil.method(rid).instructions
            self.assertEqual([op.opcode for op in ops], [
                "ldarg.0", "ldfld", "brfalse.s", "ldarg.1", "brtrue.s",
                "ldarg.0", "ldc.i4.0", "stfld", "ret"])
            self.assertEqual(ops[1].token, ops[7].token)
        for rid, call, offsets in ((747, "readByteValue", [49, 88]),
                                   (749, "saveByteValue", [52, 92])):
            ops = cil.method(rid).instructions
            self.assertEqual([op.offset for op in ops if str(op.operand).endswith("::"+call)
                              and op.offset < 98], offsets)

from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import test_editing as fixture
from src.fm2008.loader import LoadError
from tools import mac_mad as pilot


class Pilot(TestCase):
    def setUp(self):
        self.t = fixture.EditingTests()
        self.t.prepare(next(c for c in fixture.CASES if c[1] == 52395))
        self.t.mem.write(0xB0030, "BB", 13, 17)
        self.events = []

    def record(self, event, **data):
        self.events.append((event, data))

    def test_roundtrip(self):
        for side, addr, old in (("MAC", 0xB0030, 13), ("MAD", 0xB0031, 17)):
            initial = self.t.mem.data.copy()
            before = pilot.capture(self.t.open(), 11)
            after, receipt = pilot.transition(self.t.open(), before, side, 19, lambda: True, self.record)
            self.assertEqual(self.t.calls[-1], (addr, bytes([19])))
            pilot.check_reload(self.t.open(), after, receipt)
            restored, undo = pilot.transition(self.t.open(), after, side, old, lambda: True, self.record)
            self.assertEqual(restored, before)
            pilot.check_reload(self.t.open(), before, undo)
            self.assertEqual(self.t.mem.data, initial)
        self.assertEqual(len(self.t.calls), 4)

    def test_cancel_and_conflict(self):
        state = pilot.capture(self.t.open(), 11)
        with self.assertRaisesRegex(LoadError, "cancelada"):
            pilot.transition(self.t.open(), state, "MAC", 15, lambda: False, self.record)
        def change():
            self.t.mem.write(0xB0031, "B", 12)
            return True
        with self.assertRaisesRegex(LoadError, "incerto"):
            pilot.transition(self.t.open(), state, "MAC", 15, change, self.record)
        self.assertEqual(self.t.calls, [])

    def test_reject_wrong_build_and_identity(self):
        ident, raw = pilot.capture(self.t.open(), 11)
        with self.assertRaises(LoadError):
            pilot.transition(self.t.open(), (ident[:2]+("Outro", "jogador"), raw),
                             "MAC", 9, lambda: True, self.record)
        for case in fixture.CASES:
            if case[1] != 52395:
                self.t.prepare(case)
                with self.assertRaisesRegex(LoadError, "52395"):
                    pilot.capture(self.t.open(), 11)

    def test_reload_neighbor(self):
        before = pilot.capture(self.t.open(), 11)
        after, receipt = pilot.transition(self.t.open(), before, "MAD", 7, lambda: True, self.record)
        self.t.mem.write(0xB006B, "B", 9)
        with self.assertRaises(LoadError):
            pilot.check_reload(self.t.open(), after, receipt)

    def test_operator_flow(self):
        with TemporaryDirectory() as d:
            source = Path(d) / "origem.fm"
            source.write_bytes(b"original")
            copy = Path(d) / "piloto.fm"
            pids = [1]
            def answer(text, token):
                if token == "FECHADO":
                    copy.write_bytes(copy.read_bytes()+b"save")
                if token == "REABERTO":
                    pids.append(pids[-1]+1)
                return True
            with patch.object(pilot, 'os') as platform, patch.object(pilot, 'ask', answer), \
                    patch.object(pilot, 'find_game', lambda: pids[-1]), \
                    patch.object(pilot, 'edit_game', lambda **kw: nullcontext(self.t.open())), \
                    patch("builtins.input", side_effect=["11", "11"]):
                platform.name = "nt"
                pilot.run(source, "MAC", copy.with_suffix(".jsonl"), self.record)
            self.assertEqual(source.read_bytes(), b"original")
            self.assertEqual(self.events[-1][0], "ciclo_concluido")
            self.assertEqual(len(self.t.calls), 2)
            with self.assertRaises(FileExistsError):
                pilot.duplicate(source, copy)

    def linked(self):
        from src.fm2008.entities import build_index
        from src.fm2008.hybrid import SIGNATURE
        m = self.t.mem
        base = 0x42000 - 292
        m.put(0x30004, base)
        for offset, tag in SIGNATURE:
            m.put(base + offset, tag)
        m.put(base + 48, 0)
        self.t.index = build_index(m, m.snapshot())
        self.assertIn(base, self.t.index.hybrid_players)
        return base

    def test_linked_neighbor(self):
        self.linked()
        s = self.t.open()
        before = pilot.capture(s, 11)
        pilot.transition(s, before, "MAC", 14, lambda: True, self.record)
        self.assertEqual(self.t.calls, [(0xB0030, bytes([14]))])
        with self.assertRaises(LoadError):
            s.prepare("posicoes", 14, NewPosAtcMidCenter=14)

    def test_link_changed(self):
        base = self.linked()
        s = self.t.open()
        plan = s.prepare("posicoes", 11, NewPosAtcMidCenter=14)
        self.t.mem.put(base+232, 0)
        self.assertFalse(s.save(plan).ok)
        self.assertEqual(self.t.calls, [])

    def test_preflight_read_only(self):
        self.linked()
        with patch.object(pilot, "edit_game", return_value=nullcontext(self.t.open())) as op:
            pilot.preflight(11, "MAC")
            op.assert_called_once_with(writable=False)
        self.assertFalse(self.t.calls)

    def test_unknown_neighbor(self):
        self.t.mem.put(0x51000, 0xdeadbeef)
        with self.assertRaisesRegex(LoadError, "slot 1"):
            self.t.open().prepare("posicoes", 11, NewPosAtcMidCenter=14)
        self.assertFalse(self.t.calls)

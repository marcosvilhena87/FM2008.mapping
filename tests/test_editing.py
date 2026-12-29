"""FM-016. Ciclo de edição sobre partidas sintéticas e falhas de persistência."""

from dataclasses import replace
import json
from struct import pack
from unittest import TestCase

import test_league as fixture
from test_club import C, T, F
from test_nation import BR, CASES
from src.fm2008 import EditSession
from src.fm2008.entities import build_index
from src.fm2008.loader import LoadError


class EditingTests(TestCase):
    def setUp(self):
        self.prepare()

    def prepare(self, case=CASES[-1]):
        f = fixture.LeagueTests()
        f.prepare(case)
        self.mem = f.m
        self.index = f.index
        self.calls = []
        self.session = self.open()

    def write(self, address, data):
        self.calls.append((address, data))
        self.mem.data.update(enumerate(data, address))
        return len(data)

    def open(self, writer=None):
        return EditSession(self.mem, self.index, self.mem.version, self.mem.private,
                           writer=writer or self.write)

    def test_roundtrip_four_builds(self):
        # Endereços e bytes esperados independem das tabelas do serviço.
        for case in CASES:
            self.prepare(case)
            for panel, key, values, writes in [
                ("jogador", 11, dict(fitness=9999, ca=162),
                 [(0x50008, pack("<h", 9999)), (0x50014, b"\xa2\0")]),
                ("jogador", 14, dict(pa=160), [(0x42000-270, b"\xa0\0")]),
                ("posicoes", 11, dict(NewPosAtcMidCenter=20, NewPosAtcMidRight=3),
                 [(0xB0030, b"\x14"), (0xB0031, b"\x03")]),
                ("atributos", 11, dict(Crossing=99), [(0xB0035, b"c")]),
                ("comissao", 13, dict(CoachTechnique=20), [(0xC101E, b"\x14")]),
                ("comissao", 14, dict(CoachAttackTrend=9), [(0xC001C, b"\t")]),
                ("comissao", 15, dict(CoachAttackTrend=9), [(0xC201C, b"\t")]),
                ("clube", 77, dict(morale=12, facilities=13),
                 [(C+232, b"\x0c\0"), (C+235, b"\r")]),
                ("financas", 77, dict(cash=-270000), [(F+4, pack("<i", -270000))]),
                ("equipe", 501, dict(reputation=7200), [(T+112, pack("<h", 7200))]),
                ("nacao", 11, dict(development=1, eu_member=2),
                 [(BR+244, b"\1"), (BR+245, b"\2")]),
                ("classificacao", 11, dict(slot=0, points=-3, draws=4),
                 [(fixture.TABLE+30, b"\xfd\xff"), (fixture.TABLE+23, b"\4")]),
            ]:
                with self.subTest(build=case[1], panel=panel, key=key):
                    self.calls.clear()
                    s = self.session
                    before = self.mem.data.copy()
                    plan = s.prepare(panel, key, **values)
                    self.assertEqual(self.mem.data, before)
                    result = s.save(plan)
                    self.assertTrue(result.ok, result)
                    self.assertEqual(self.calls, writes)
                    expected = before.copy()
                    for address, data in writes:
                        expected.update(enumerate(data, address))
                    self.assertEqual(self.mem.data, expected)
                    self.index = build_index(self.mem, self.mem.snapshot())
                    fresh = self.open()
                    self.assertEqual(fresh.verify(result.receipt()), ())
                    self.assertTrue(s.save(s.restore_plan(result)).ok)
                    self.assertEqual(self.mem.data, before)
                    self.assertEqual(len(fresh.verify(result.receipt())), len(writes))

    def test_invalid(self):
        for panel, key, fields in [
            ("clube", 77, dict(morale=True)), ("clube", 77, dict(morale=21)),
            ("clube", 77, dict(morale=15)), ("financas", 77, dict(wage_used=12)),
            ("jogador", 11, dict(injury=0)), ("jogador", 11, dict(ca=0)),
            ("jogador", 11, dict(slot=0, ca=1)), ("atributos", 11, {"-": 1}),
            ("comissao", 14, dict(ca=123)), ("nacao", 11, dict(ranking=40)),
            ("classificacao", 11, dict(slot=0, points=32768)),
            ("classificacao", 11, dict(slot=0, raw_position=3)),
            ("classificacao", 11, dict(slot=-1, points=1)),
        ]:
            with self.subTest(panel=panel, fields=fields), self.assertRaises(ValueError):
                self.session.prepare(panel, key, **fields)
        for version, private in [("8.0.2", 52395), ("8.0.2", 0)]:
            with self.assertRaises(LoadError):
                EditSession(self.mem, self.index, version, private)
        self.assertFalse(self.calls)

    def test_scope(self):
        s = self.session
        p = s.prepare("clube", 77, morale=19)
        with self.assertRaises(LoadError):
            s.prepare("clube", 77, youth=15)
        with self.assertRaises(LoadError):
            self.open().save(p)
        with self.assertRaises(LoadError):
            s.save(replace(p))
        s.cancel(p)
        with self.assertRaises(LoadError):
            s.save(p)
        s.close()
        with self.assertRaises(LoadError):
            s.prepare("clube", 77, youth=15)
        read = EditSession(self.mem, self.index, self.mem.version, self.mem.private)
        with self.assertRaises(LoadError):
            read.save(read.prepare("clube", 77, morale=19))
        self.assertFalse(self.calls)

    def test_preflight(self):
        for mutate in (lambda: self.mem.put(C+20, 78),
                       lambda: self.mem.write(C+235, "B", 10),
                       lambda: self.mem.put(C+284, 0),
                       lambda: self.mem.put(self.mem.player_addr+4, 1)):
            self.prepare()
            plan = self.session.prepare("clube", 77, morale=18, facilities=14)
            mutate()
            self.assertFalse(self.session.save(plan).ok)
            self.assertFalse(self.calls)

    def test_partial(self):
        def fail(address, data):
            if self.calls:
                raise OSError("falha sintética")
            return self.write(address, data)

        s = self.open(fail)
        p = s.prepare("clube", 77, morale=18, facilities=14, youth=10)
        r = s.save(p)
        self.assertFalse(r.ok)
        self.assertEqual((r.confirmed, r.attempted), (("morale",), "facilities"))
        self.assertEqual(len(self.calls), 1)
        with self.assertRaises(LoadError):
            r.receipt()
        with self.assertRaises(LoadError):
            s.save(p)

    def test_unreliable_writer(self):
        def neighbor(address, data):
            self.mem.write(C+235, "B", 14)
            return self.write(address, data)

        for writer in (lambda a, b: len(b), lambda a, b: self.write(a, b[:1]), neighbor,
                       lambda a, b: True):
            self.prepare()
            s = self.open(writer)
            p = s.prepare("clube", 77, morale=18, youth=20)
            result = s.save(p)
            self.assertFalse(result.ok)
            self.assertEqual(result.attempted, "morale")
            self.assertEqual(result.confirmed, ())

    def test_receipt_and_restore_conflict(self):
        s = self.session
        r = s.save(s.prepare("clube", 77, morale=18))
        data = json.loads(r.receipt())
        for change in [dict(build="unknown"), dict(identity=[]), dict(changes=[])]:
            with self.assertRaises((LoadError, ValueError)):
                s.verify(json.dumps(dict(data, **change)))
        self.mem.write(C+232, "h", 12)
        with self.assertRaises(LoadError):
            s.restore_plan(r)
        self.assertEqual(s.verify(r.receipt())[0].after, 12)

    def test_restore_only_confirmed_prefix(self):
        def fail_once(address, data):
            if address == C+235:
                raise OSError("falha antes de gravar")
            return self.write(address, data)

        s = self.open(fail_once)
        before = self.mem.data.copy()
        failure = s.save(s.prepare("clube", 77, morale=18, facilities=14))
        self.assertFalse(failure.ok)
        self.assertTrue(s.save(s.restore_plan(failure)).ok)
        self.assertEqual(self.mem.data, before)

    def test_no_blind_undo_after_short_write(self):
        def short(address, data):
            return self.write(address, data[:1] if self.calls else data)

        s = self.open(short)
        result = s.save(s.prepare("clube", 77, morale=18, maximum=12345))
        self.assertEqual(result.confirmed, ("morale",))
        with self.assertRaises(LoadError):
            s.restore_plan(result)

    def test_windows_context_with_simulated_game(self):
        import ctypes
        from contextlib import nullcontext
        from unittest.mock import patch
        from src.fm2008 import windows

        def query(handle, address, output, size):
            region = ctypes.cast(output, ctypes.POINTER(windows.Region)).contents
            region.base, region.size = C, 4096
            region.state, region.kind, region.protect = 0x1000, 0x20000, 4
            return size

        def transfer(handle, address, buf, size, output):
            count = ctypes.cast(output, ctypes.POINTER(windows.SIZE))
            count.contents.value = self.write(address, bytes(buf))
            return True

        self.mem.handle, self.mem._query = 1, query
        connection = self.mem, self.mem.version, self.mem.private, None
        with patch.object(windows, "_connection", return_value=nullcontext(connection)) as connect, \
                patch.object(windows, "bind", return_value=transfer) as bind:
            with windows.edit_game() as view:
                connect.assert_called_with(False)
                bind.assert_not_called()
                with self.assertRaises(LoadError):
                    view.save(view.prepare("clube", 77, morale=18))
            with windows.edit_game(writable=True) as s:
                connect.assert_called_with(True)
                r = s.save(s.prepare("clube", 77, morale=18))
                self.assertTrue(r.ok, r)
                self.assertEqual(self.calls, [(C+232, b"\x12\0")])
            with self.assertRaises(LoadError):
                s.verify(r.receipt())
            with windows.edit_game() as view:
                self.assertEqual(view.verify(r.receipt()), ())
            with self.assertRaises(TypeError), windows.edit_game(writable=1):
                self.fail()

    def test_reject_unsafe_regions(self):
        import ctypes
        from src.fm2008 import windows

        def query(handle, address, output, size):
            region = ctypes.cast(output, ctypes.POINTER(windows.Region)).contents
            region.base, region.size = C, 4096
            region.state, region.kind, region.protect = 0x1000, 0x20000, 4
            setattr(region, field, value)
            return size

        self.mem.handle, self.mem._query = 1, query
        for field, value in [("state", 0), ("kind", 0x1000000), ("protect", 0x40),
                             ("protect", 2), ("protect", 0x104), ("size", 1)]:
            with self.assertRaises(LoadError):
                windows._check_region(self.mem, C, 2)

    def test_receipt_strict_types_and_duplicate_keys(self):
        s = self.session
        receipt = s.save(s.prepare("clube", 77, morale=18)).receipt()
        data = json.loads(receipt)
        calls = self.calls.copy()
        for invalid in (receipt.replace('"after":', '"after": 17, "after":'),
                        receipt.replace('"key":', '"key": 1, "key":'),
                        json.dumps(dict(data, identity=[77.0 if v == 77 else v for v in data["identity"]])),
                        receipt.replace('"before": ' + str(data["changes"][0]["before"]),
                                        '"before": 65536')):
            with self.assertRaises((LoadError, ValueError)):
                s.verify(invalid)
        self.assertEqual(self.calls, calls)

    def test_failed_preflight_preserves_previous_restore(self):
        s = self.session
        result = s.save(s.prepare("clube", 77, morale=18))
        plan = s.prepare("clube", 77, morale=19)
        self.mem.write(C+232, "h", 17)
        self.assertFalse(s.save(plan).ok)
        self.assertEqual(len(self.calls), 1)
        self.mem.write(C+232, "h", 18)
        self.assertTrue(s.save(s.restore_plan(result)).ok)

    def test_finance_owner_52395(self):
        self.prepare(next(case for case in CASES if case[1] == 52395))
        s = self.session
        for owner in (0, C + 100):
            self.mem.put(F + 8, owner)
            with self.assertRaisesRegex(LoadError, "Proprietário financeiro"):
                s.prepare("financas", 77, cash=123)
        self.mem.put(F + 8, C)
        plan = s.prepare("financas", 77, cash=123)
        self.mem.put(F + 8, C + 100)
        self.assertFalse(s.save(plan).ok)
        self.assertEqual(self.calls, [])

    def test_every_allowed_field_in_four_builds(self):
        from src.fm2008.panels import resolve
        panels = (("jogador", 11), ("atributos", 11), ("posicoes", 11), ("comissao", 13),
                  ("clube", 77), ("equipe", 501), ("financas", 77), ("nacao", 11),
                  ("classificacao", 11))
        for case in CASES:
            self.prepare(case)
            before = self.mem.data.copy()
            total = 0
            for panel, key in panels:
                slot = 0 if panel == "classificacao" else None
                view = resolve(self.mem, self.index, panel, key, slot)
                for field, (offset, fmt, (low, high)) in view.layout.items():
                    with self.subTest(build=case[1], panel=panel, field=field):
                        total += 1
                        s = self.session
                        for invalid in (low - 1, high + 1):
                            with self.assertRaises(ValueError):
                                s.prepare(panel, key, slot=slot, **{field: invalid})
                        for value in (low, high):
                            if value == view.get(field):
                                continue
                            self.calls.clear()
                            result = s.save(s.prepare(panel, key, slot=slot, **{field: value}))
                            self.assertTrue(result.ok, result)
                            raw = pack("<" + fmt, value)
                            address = view.base + offset
                            self.assertEqual(self.calls, [(address, raw)])
                            expected = before.copy()
                            expected.update(enumerate(raw, address))
                            self.assertEqual(expected, self.mem.data)
                            self.assertEqual(self.open().verify(result.receipt()), ())
                            self.assertTrue(s.save(s.restore_plan(result)).ok)
                            self.assertEqual(before, self.mem.data)
            self.assertEqual(total, 158)

    def test_reopened_session_resolves_new_table_address(self):
        from test_league import P, TABLE
        s = self.session
        result = s.save(s.prepare("classificacao", 11, slot=0, points=-12))
        pending = s.prepare("classificacao", 11, slot=0, points=-11)
        new = TABLE + 0x1000
        self.mem.put(P + 52, new)
        self.mem.data.update(enumerate(self.mem.read(TABLE-4, 1), new-4))
        self.mem.data.update(enumerate(self.mem.read(TABLE, 240), new))
        self.assertFalse(s.save(pending).ok)
        self.index = build_index(self.mem, self.mem.snapshot())
        self.assertEqual(self.open().verify(result.receipt()), ())
        self.mem.write(new, "I", 0)
        with self.assertRaises(LoadError):
            self.open().verify(result.receipt())

"""Três jogadores, dois destinos e um elenco com lacuna e repetição."""
import os
from unittest import TestCase, skipUnless
from unittest.mock import patch

import test_session
from test_club import T
from src.fm2008 import EditorSession, CLONE_GROUPS
from src.fm2008.entities import build_index
from src.fm2008.loader import LoadError, word
from src.fm2008.player import LAYOUTS

A, B, C = 0x50000, 0x51000, 0x58000


class BatchTests(TestCase):
    def builds(self):
        fixture = test_session.SessionTests()
        for original in fixture.builds():
            m = self.m = fixture.mem
            layout = LAYOUTS[original._snapshot.build.name]
            self.calls = fixture.calls
            for slot in original._snapshot.staff_indices:
                m.put(original._snapshot.persons[slot]+160, 0)
            m.put(m.player_addr+4, 4)
            m.put(0x30000, A, B, C, 0)
            for addr, value in list(m.data.items()):
                if B <= addr < B+500:
                    m.data[C+addr-B] = value
            for addr, value in list(m.records.items()):
                if B <= addr < B+500:
                    m.records[C+addr-B] = value
            m.put(C+256, 16)
            for i, p in enumerate((B, C)):
                base = 0x110000 + i*0x10000
                m.put(p+layout.skills, base)
                m.write(base+28, "80B", *([i+1]*80))
                m.put(p+440, base+512)
                m.write(base+540, "8B", *([19-i]*8))
                m.put(p+48, base+1024)
                m.put(base+1036, layout.injury_tag)
                m.put(base+1048, layout.suspension_tag)
                m.write(base+1044, "B", 3)
                m.write(base+1056, "B", 5)
                m.write(p+28, "hh", 60+i, 170+i)
                m.write(p+36, "ii", 20+i, 30+i)
                m.write(p+308, "hh", 1+i, 1990)
                m.write(p+327, "4B", 1, 2, 6, 4)
                m.write(p+316, "I", 0x62000)
                m.write(p+280, "III", m.name("Pedro"), m.name("Lima"), 0)
                m.write(p+8, "h", 6000+i)
            m.write(0xA0000+32, "B", 2)
            idx = build_index(m, m.snapshot())
            s = EditorSession(m, idx, m.version, m.private, writer=fixture.write)
            yield s

    def center(self, s, order=(1, 2)):
        for key in (11, 12, 16):
            s.search(key, "jogador")
            s.add(0)
        s.open_item(0)
        s.section("cloneCenter")
        s.select_source()
        s.add_targets(*order)

    def squad(self, s):
        s.search(501, "equipe")
        s.add(0)
        s.open_item(0)
        s.section("clubPlayers")
        s.roster()

    def test_targets(self):
        for s in self.builds():
            self.center(s)
            self.assertEqual(len(s.add_targets(1, 2)), 2)
            self.assertEqual(s.remove_target(0).id, 12)
            with self.assertRaises(ValueError):
                s.add_targets(1, 0)
            self.assertEqual([e.id for e in s.clone_list[1]], [16])
            s.open_item(1)
            with self.assertRaises(LoadError):
                s.prepare_clone()
            s.select_source()
            self.assertFalse(s.clone_list[1])
            s.add_targets(2)
            s.reload()
            self.assertEqual(s.clone_list, (None, ()))

    def test_exclusions(self):
        for s in self.builds():
            self.center(s)
            with self.assertRaises(ValueError):
                s.prepare_clone(exclude=("unknown",))
            for key in CLONE_GROUPS:
                plan = s.prepare_clone(exclude=(key,))
                for player in (12, 16):
                    groups = {c.group for c in plan.changes if c.player == player}
                    self.assertEqual(groups, set(CLONE_GROUPS)-{key})
                s.cancel(plan)
            plan = s.prepare_clone(exclude=CLONE_GROUPS)
            self.assertFalse(plan.changes)
            self.assertTrue(s.save(plan).ok)
            self.assertFalse(self.calls)

    def test_clone_restore(self):
        for s in self.builds():
            for order in ((1, 2), (2, 1)):
                self.center(s, order)
                before = self.m.data.copy()
                plan = s.prepare_clone()
                result = s.save(plan)
                self.assertTrue(result.ok, result.error)
                self.assertFalse(s.items)
                self.assertEqual(s.verify_batch(result.receipt()), ())
                self.assertEqual(len(s.search("João", "jogador")), 3)
                for p in (B, C):
                    for off, size in ((28, 4), (36, 8), (308, 4), (327, 4)):
                        self.assertEqual(self.m.read(p+off, size), self.m.read(A+off, size))
                    for off in (280, 284, 288, 316):
                        self.assertEqual(word(self.m, p+off), word(self.m, A+off))
                    self.assertEqual(word(self.m, p+396), 0)
                for i in (0, 1):
                    base = 0x110000 + i*0x10000
                    self.assertEqual(self.m.read(base+28, 42), self.m.read(0xB0000+28, 42))
                    self.assertEqual(self.m.read(base+71, 37), self.m.read(0xB0000+71, 37))
                    self.assertEqual(self.m.data[base+70], i+1)
                    self.assertEqual(self.m.read(base+540, 8), bytes(range(1, 9)))
                for addr in before:
                    if A <= addr < A+500 or addr < A or 0xA0000 <= addr < 0x110000:
                        self.assertEqual(self.m.data[addr], before[addr])
                undo = s.save(s.restore_plan(result))
                self.assertTrue(undo.ok, undo.error)
                self.assertEqual(self.m.data, before)
                self.assertEqual(len(s.search("Pedro", "jogador")), 2)

    def test_squad(self):
        for s in self.builds():
            self.squad(s)
            for action in ("recover", "heal", "unban", "inspire"):
                before = self.m.data.copy()
                plan = s.prepare_squad(action)
                self.assertEqual([r.player for r in plan.rows], [11, None, None, 12])
                self.assertTrue(plan.rows[1].warning and plan.rows[2].warning)
                result = s.save(plan)
                self.assertTrue(result.ok, result.error)
                if action in ("heal", "unban"):
                    off = 20 if action == "heal" else 32
                    self.assertEqual(self.m.data[0xA0000+off], 0)
                    self.assertEqual(self.m.data[0x110400+off], 0)
                    self.assertEqual(len(result.confirmed), 2)
                else:
                    for p in (A, B):
                        self.assertEqual(self.m.read(p+8, 4), b"\x10\x27"*2)
                    if action == "inspire":
                        self.assertTrue(plan.rows[-1].warning)
                        self.assertEqual(self.m.read(0xB5000+40, 8), bytes(8))
                        self.assertEqual(self.m.data[0xB5000+48], 100)
                        self.assertEqual(self.m.data[B+72], 100)
                self.assertTrue(s.save(s.restore_plan(result)).ok)
                self.assertEqual(before, self.m.data)

    def test_stale_and_shared(self):
        for s in self.builds():
            self.center(s)
            plan = s.prepare_clone()
            self.m.write(A+28, "h", 85)
            self.assertFalse(s.save(plan).ok)
            self.m.put(C+440, 0x110200)
            with self.assertRaises(LoadError):
                s.prepare_clone()
            self.assertFalse(self.calls)

    def test_partial(self):
        for s in self.builds():
            self.squad(s)
            before = self.m.data.copy()
            plan = s.prepare_squad("recover")
            write = s._edit._writer

            def fail(addr, data):
                if len(self.calls) == 2:
                    return 0
                return write(addr, data)

            with patch.object(s._edit, "_writer", fail):
                result = s.save(plan)
            self.assertFalse(result.ok)
            self.assertEqual(result.attempted.player, 12)
            self.assertEqual(len(result.confirmed), 2)
            self.assertTrue(s.save(s.restore_plan(result)).ok)
            self.assertEqual(before, self.m.data)

    def test_extra_and_receipt(self):
        for s in self.builds():
            self.center(s, (1,))
            self.m.write(B+208, "Q", 0)
            plan = s.prepare_clone(exclude=CLONE_GROUPS, extra_info=True)
            self.assertEqual({c.field for c in plan.changes}, {"fitness", "preferred_moves"})
            result = s.save(plan)
            self.assertTrue(result.ok, result.error)
            receipt = result.receipt()
            s.reload()
            self.assertEqual(s.verify_batch(receipt), ())
            self.m.write(B+8, "h", 9000)
            diff, = s.verify_batch(receipt)
            self.assertEqual((diff.player, diff.field, diff.after), (12, "fitness", 9000))

    def test_marker_and_roster(self):
        for s in self.builds():
            self.squad(s)
            self.m.put(0xA0000+12, 0)
            plan = s.prepare_squad("heal")
            self.assertTrue(plan.rows[0].warning)
            self.assertEqual([c.player for c in plan.changes], [12])
            self.m.put(0xD1000, B, 0, A, A)
            self.assertFalse(s.save(plan).ok)
            self.assertFalse(self.calls)
            with self.assertRaises(LoadError):
                s.prepare_squad("recover")

    def test_external_alias_and_neighbour(self):
        for s in self.builds():
            self.squad(s)
            self.m.put(C+48, 0xA0000)
            with self.assertRaises(LoadError):
                s.prepare_squad("heal")
            self.assertFalse(self.calls)
            plan = s.prepare_squad("recover")
            write = s._edit._writer

            def neighbour(addr, data):
                self.m.write(A+12, "h", 500)
                return write(addr, data)

            with patch.object(s._edit, "_writer", neighbour):
                result = s.save(plan)
            self.assertFalse(result.ok)
            self.assertFalse(result.confirmed)
            with self.assertRaises(LoadError):
                result.receipt()

    @skipUnless(os.getenv("FMRTE_EXE"), "Defina FMRTE_EXE")
    def test_original(self):
        from tools.cil import CILReader
        cil = CILReader.from_file(os.environ["FMRTE_EXE"])
        def calls(rid):
            return [str(i.operand).split("::")[-1] for i in cil.method(rid).instructions
                    if i.opcode in ("call", "callvirt")]
        self.assertIn("fillChkSettings", calls(1080))
        self.assertEqual(calls(1081).count("Add"), len(CLONE_GROUPS))
        self.assertIn("getPlayerPtrAtIndex", calls(1083))
        self.assertIn("Contains", calls(1084))
        self.assertIn("RemoveAt", calls(1086))
        switches = [i.operand for i in cil.method(1085).instructions if i.opcode == "switch"]
        self.assertEqual([len(x) for x in switches], [15])
        # Conferir cada destino do switch, inclusive os pares de campos.
        labels = switches[0]
        body = cil.method(1085).instructions
        operations = []
        for start, end in zip(labels, (*labels[1:], 0x2e2)):
            operations.append(tuple(str(i.operand).split("::")[-1] for i in body
                                    if start <= i.offset < end and
                                    (i.opcode == "stfld" or (i.opcode.startswith("call")
                                     and "::set_" in str(i.operand)))))
        self.assertEqual(operations, [
            ("set_FirstNamePointer", "set_SecondNamePointer"), ("set_CommonNamePointer",),
            ("set_NationID", "set_NationPointer"), ("set_DiaMesNasc", "set_AnoNasc"),
            ("Personality",), ("Attributes",), ("Positions",), ("set_Value",),
            ("set_AskValue",), ("set_IntCaps",), ("set_IntGoals",), ("set_SubCaps",),
            ("set_SubGoals",), ("set_Altura",), ("set_Peso",)])
        self.assertIn("get_CheckedIndices", calls(1085))
        for rid in (1085, 1144, 1145, 1146):
            self.assertIn("savePlayer", calls(rid))
        for rid in (1144, 1145, 1146):
            self.assertIn("sub", [i.opcode for i in cil.method(rid).instructions])
        self.assertIn("set_IsInjured", calls(1144))
        self.assertIn("set_IsBaned", calls(1145))
        self.assertEqual([x for x in calls(1146) if x.startswith("set_")],
                         ["set_Happiness", "set_Unhappy", "set_Fitness", "set_Morale", "set_MatchEx"])

    def test_each_group_isolated(self):
        from struct import pack
        for s in self.builds():
            fields = {
                "names": (B+280, pack("<II", word(self.m, A+280), word(self.m, A+284))),
                "common": (B+288, pack("<I", word(self.m, A+288))),
                "nation": (B+316, pack("<I", 0x60000)),
                "birth": (B+308, pack("<hh", 120, 1985)),
                "personality": (0x11021C, bytes(range(1, 9))),
                "attributes": (0x110035, bytes(range(53, 70))+b"\x01"+bytes(range(71, 108))),
                "positions": (0x11001C, bytes(range(28, 53))),
                "value": (B+36, pack("<i", 20000)),
                "asking_price": (B+40, pack("<i", 30000)),
                "caps": (B+327, b"\x16"), "goals": (B+329, b"\x03"),
                "youth_caps": (B+328, b"\x0a"), "youth_goals": (B+330, b"\x01"),
                "height": (B+30, pack("<h", 181)), "weight": (B+28, pack("<h", 76)),
            }
            self.assertEqual(tuple(fields), CLONE_GROUPS)
            before = self.m.data.copy()
            for k, (address, raw) in fields.items():
                with self.subTest(build=self.m.private, group=k):
                    s.clear()
                    s.clear_clone()
                    self.center(s, (1,))
                    plan = s.prepare_clone(exclude=set(fields)-{k})
                    result = s.save(plan)
                    self.assertTrue(result.ok, result.error)
                    expected = before.copy()
                    expected.update(enumerate(raw, address))
                    self.assertEqual(self.m.data, expected)
                    self.assertEqual(s.verify_batch(result.receipt()), ())
                    m = self.m
                    fresh = EditorSession(m, build_index(m, m.snapshot()), m.version, m.private)
                    self.assertEqual(fresh.verify_batch(result.receipt()), ())
                    restored = s.save(s.restore_plan(result))
                    self.assertTrue(restored.ok, restored.error)
                    self.assertEqual(before, self.m.data)
                    fresh = EditorSession(m, build_index(m, m.snapshot()), m.version, m.private)
                    self.assertEqual(fresh.verify_batch(restored.receipt()), ())
                    self.assertTrue(fresh.verify_batch(result.receipt()))

    def test_receipt_reopened_and_read_only(self):
        for s in self.builds():
            self.squad(s)
            result = s.save(s.prepare_squad("inspire"))
            m = self.m
            other = EditorSession(m, build_index(m, m.snapshot()), m.version, m.private)
            self.assertEqual(other.verify_batch(result.receipt()), ())
            self.squad(other)
            plan = other.prepare_squad("heal")
            with self.assertRaises(LoadError):
                other.save(plan)
            with self.assertRaises(LoadError):
                s.save(plan)
            other.cancel(plan)
            with self.assertRaises(LoadError):
                other.restore_plan(result)
            self.assertTrue(s.save(s.restore_plan(result)).ok)

    def test_single_and_empty(self):
        for s in self.builds():
            self.m.write(T+184, "B", 1)
            self.squad(s)
            result = s.save(s.prepare_squad("recover"))
            self.assertTrue(result.ok)
            self.assertEqual({c.player for c in result.confirmed}, {11})
            self.m.write(T+184, "B", 0)
            s.roster()
            plan = s.prepare_squad("inspire")
            self.assertEqual(plan.rows, ())
            self.assertEqual(plan.changes, ())
            s.cancel(plan)

    def test_staff_contract_and_offset_alias(self):
        for s in self.builds():
            self.squad(s)
            self.m.put(0x40000+160, 0xB3000)
            with self.assertRaisesRegex(LoadError, "compartilhado"):
                s.prepare_squad("inspire")
            s.clear()
            self.center(s)
            self.m.put(B+LAYOUTS[s._snapshot.build.name].skills, 0xB0001)
            self.m.write(0xB0000+108, "B", 1)
            with self.assertRaisesRegex(LoadError, "origem"):
                s.prepare_clone()
            self.assertFalse(self.calls)

    def test_shifted_external_block(self):
        for s in self.builds():
            self.center(s, (1,))
            off = LAYOUTS[s._snapshot.build.name].skills
            self.m.put(C+off, 0x110001)
            with self.assertRaises(LoadError):
                s.prepare_clone(exclude=set(CLONE_GROUPS)-{"attributes"})
            self.assertFalse(self.calls)

    def test_external_slot_replaced(self):
        for s in self.builds():
            self.center(s, (1,))
            plan = s.prepare_clone(exclude=set(CLONE_GROUPS)-{"personality"})
            self.m.put(0x30008, 0x59000)
            result = s.save(plan)
            self.assertFalse(result.ok)
            self.assertFalse(self.calls)

    def test_alias_after_first_write(self):
        for s in self.builds():
            self.squad(s)
            plan = s.prepare_squad("heal")
            write = s._edit._writer

            def redirect(addr, raw):
                count = write(addr, raw)
                self.m.put(C+48, 0x110400)
                return count

            with patch.object(s._edit, "_writer", redirect):
                result = s.save(plan)
            self.assertFalse(result.ok)
            self.assertEqual(len(self.calls), 1)
            self.assertEqual(self.m.data[0x110400+20], 3)

    def test_receipt_rejects_bad_values(self):
        import json
        for s in self.builds():
            self.squad(s)
            result = s.save(s.prepare_squad("recover"))
            for key, value in (("before", True), ("before", 65536), ("after", "10000"),
                               ("after", None), ("player", -1)):
                doc = json.loads(result.receipt())
                doc["batch"][0][key] = value
                with self.assertRaises(ValueError):
                    s.verify_batch(json.dumps(doc))

    def test_clone_partial_identity_restore(self):
        for s in self.builds():
            self.center(s)
            before = self.m.data.copy()
            plan = s.prepare_clone(exclude=set(CLONE_GROUPS)-{"names"})
            real = s._edit._writer

            def fail_third(addr, raw):
                return 0 if len(self.calls) == 2 else real(addr, raw)

            with patch.object(s._edit, "_writer", fail_third):
                result = s.save(plan)
            self.assertFalse(result.ok)
            self.assertEqual([c.player for c in result.confirmed], [12, 12])
            self.assertEqual(result.attempted.player, 16)
            self.assertEqual([e.id for e in s.search("Pedro", "jogador")], [16])
            self.assertTrue(s.save(s.restore_plan(result)).ok)
            self.assertEqual(self.m.data, before)
            self.assertEqual(len(s.search("Pedro", "jogador")), 2)

    def test_short_write_is_not_restorable(self):
        for s in self.builds():
            self.squad(s)
            plan = s.prepare_squad("recover")
            real = s._edit._writer

            def short(addr, raw):
                return real(addr, raw[:1] if self.calls else raw)

            with patch.object(s._edit, "_writer", short):
                result = s.save(plan)
            self.assertFalse(result.ok)
            self.assertEqual(len(result.confirmed), 1)
            with self.assertRaises(LoadError):
                result.receipt()
            with self.assertRaises(LoadError):
                s.restore_plan(result)
            self.assertEqual(len(self.calls), 2)

from contextlib import nullcontext
from unittest import TestCase
from unittest.mock import patch

import os
from unittest import skipUnless

import test_league as fixture
from test_club import T
from test_nation import CASES
from src.fm2008 import EditorSession, windows
from src.fm2008.loader import LoadError
from src.fm2008.player import LAYOUTS


class SessionTests(TestCase):
    def builds(self):
        for case in CASES:
            f = fixture.LeagueTests()
            f.prepare(case)
            m = self.mem = f.m
            self.calls = []
            # Dois homônimos com identidade, nome e bloco esportivo próprios.
            for addr, value in list(m.data.items()):
                if 0x50000 <= addr < 0x50000 + 500:
                    m.data[addr+0x1000] = value
            for offset in (0, 48, 200, 204, 440, 444):
                if 0x50000+offset in m.records:
                    m.records[0x51000+offset] = m.records[0x50000+offset]
            m.put(0x51000+396, 0)
            # O teste de edição pressupõe que ambos os homônimos têm
            # um bloco próprio, não um alias de habilidades.
            layout = LAYOUTS[f.index.snapshot.build.name]
            m.put(0x51000+layout.skills, 0xC4000)
            m.write(0xC4000+28, "80B", *range(28, 108))
            m.write(T+184, "B", 4)
            m.put(0xD1000, 0x50000, 0, 0x50000, 0x51000)
            yield EditorSession(m, f.index, m.version, m.private, writer=self.write)

    def write(self, address, data):
        self.calls.append((address, data))
        self.mem.data.update(enumerate(data, address))
        return len(data)

    def test_shared_list(self):
        for s in self.builds():
            self.assertEqual([e.id for e in s.search("João", "jogador")], [11, 12])
            with self.assertRaises(IndexError):
                s.add(0, True)
            self.assertFalse(s.items)
            s.add(0, 1, 0)
            self.assertIsNone(s.active)
            s.open_item(0)
            s.section("playerAttributes")
            s.open_item(1)
            self.assertEqual(s.active.node, "playerAttributes")
            self.assertEqual(s.active.entity.id, 12)
            s.open_item(2)
            self.assertEqual(s.active.entity.id, 11)
            s.search("Brasil", "nacao")
            self.assertEqual(len(s.items), 3)
            s.clear()
            self.assertEqual((s.results, s.items), ((), ()))
            self.assertEqual(s.active.entity.id, 11)

    def test_roster(self):
        for s in self.builds():
            s.search(501, "equipe")
            s.add(0)
            s.open_item(0)
            s.section("clubPlayers")
            self.assertEqual(len(s.roster().warnings), 4)
            self.assertEqual(s.add_roster(1)[0].id, 12)
            with self.assertRaises(IndexError):
                s.add_roster(2)
            self.assertEqual([e.id for e in s.add_roster()], [11, 12])
            s.follow("nacao")
            s.follow("equipe:503")
            self.assertEqual([e.id for e in s.add_roster()], [11, 12])
            self.assertEqual([e.id for e in s.items], [501, 12, 11, 12, 11, 12])
            self.assertFalse(self.calls)

    def test_history(self):
        for s in self.builds():
            s.open_current()
            self.assertIsNone(s.step(-1))
            s.step(1)
            s.section("cloneCenter")
            self.assertIsNone(s.step(1))
            s.back()
            self.assertEqual(s.active.node, "playerAttributes")
            s.forward()
            s.back()
            s.follow("clube")
            self.assertIsNone(s.forward())
            self.assertEqual(s.active.node, "clubDetails")
            s.back()
            self.assertEqual(s.active.node, "playerAttributes")
            s.reload()
            self.assertFalse(s.history)
            self.assertIsNone(s.active)
            self.mem.put(self.mem.screen, 0)
            self.assertIsNone(s.open_current())

    def test_links(self):
        for s in self.builds():
            s.open_current()
            s.follow("clube")
            s.follow("liga:501")
            s.follow("equipe:1")
            self.assertEqual(s.active.team.id, 503)
            self.assertEqual(s.active.entity.kind, "nacao")
            before = s.history
            with self.assertRaises(ValueError):
                s.follow("clube")
            self.assertEqual(s.history, before)
            s.search("Ana", "comissao")
            s.add(0, 1, 2)
            for i, size in enumerate((4, 7, 3)):
                s.open_item(i)
                self.assertEqual(len(s.active.nodes), size)
                self.assertEqual(s.links()["clube"].id, 77)
                s.section("staffAttributes")
                self.assertEqual(s.card().identity.id, 13+i)

    def test_isolation(self):
        for s in self.builds():
            s.search("João", "jogador")
            s.add(0, 1)
            s.open_item(0)
            s.open_item(1)
            s.back()
            with self.assertRaises(LoadError):
                s.prepare("clube", morale=15)
            plan = s.prepare("jogador", fitness=9000)
            for move in (s.reload, s.forward, lambda: s.open_item(1), lambda: s.step(1)):
                with self.assertRaises(LoadError):
                    move()
            s.cancel(plan)
            self.assertFalse(self.calls)
            result = s.save(s.prepare("jogador", fitness=9000))
            self.assertTrue(result.ok, result)
            self.assertEqual(self.calls, [(0x50008, b"\x28\x23")])
            self.assertEqual(s.forward().player.info.fitness, 9700)
            with self.assertRaises(LoadError):
                s.restore_plan(result)
            self.assertEqual(s.back().player.info.fitness, 9000)
            self.assertTrue(s.save(s.restore_plan(result)).ok)
            self.assertEqual(s.card().player.info.fitness, 9700)
            s.reload()
            self.assertEqual(s.verify(result.receipt())[0].after, 9700)
            self.assertFalse(s.items)

    def test_invalidated(self):
        for s in self.builds():
            s.open_current()
            plan = s.prepare("jogador", fitness=9000)
            self.mem.put(self.mem.player_addr+4, 2)
            with self.assertRaises(LoadError):
                s.save(plan)
            self.mem.put(self.mem.player_addr+4, 3)
            with self.assertRaises(LoadError):
                s.search("João")
            self.assertFalse(self.calls)

    def test_windows_read_only(self):
        for _ in self.builds():
            m = self.mem
            with patch.object(windows, "_connection", return_value=nullcontext(
                    (m, m.version, m.private, None))) as connection:
                with windows.editor_game() as s:
                    connection.assert_called_once_with(False)
                    s.open_current()
                    plan = s.prepare("jogador", fitness=9000)
                    with self.assertRaises(LoadError):
                        s.save(plan)
                    s.cancel(plan)
                with self.assertRaises(LoadError):
                    s.open_current()

    def test_stale_grid(self):
        for s in self.builds():
            s.search(501, "equipe")
            s.add(0)
            s.open_item(0)
            s.section("clubPlayers")
            s.roster()
            self.mem.put(0xD1000, 0x51000, 0, 0, 0x50000)
            for row in (0, None):
                with self.assertRaises(LoadError):
                    s.add_roster(row)
            self.assertEqual(len(s.items), 1)
            s.roster()
            self.assertEqual(s.add_roster(0)[0].id, 12)

    def test_team_boundary_and_stale_history(self):
        for s in self.builds():
            s.search(77, "clube")
            s.add(0)
            s.open_item(0)
            with self.assertRaises(LoadError):
                s.prepare("equipe", reputation=2500)
            s.follow("equipe:501")
            result = s.save(s.prepare("equipe", reputation=2500))
            self.assertTrue(result.ok, result)
            s.follow("equipe:502")
            with self.assertRaises(LoadError):
                s.restore_plan(result)
            s.back()
            self.assertTrue(s.save(s.restore_plan(result)).ok)
            s.open_current()
            s.back()
            before = s.active
            self.mem.put(0x30000, 0x51000)
            with self.assertRaises(LoadError):
                s.forward()
            self.assertEqual(s.active, before)

    @skipUnless(os.getenv("FMRTE_EXE"), "Defina FMRTE_EXE")
    def test_original(self):
        from tools.cil import CILReader
        from src.fm2008.session import NODES
        cil = CILReader.from_file(os.environ["FMRTE_EXE"])
        names = {n for group in NODES.values() for n in group}
        def labels(rid):
            return [str(i.operand).strip("'") for i in cil.method(rid).instructions
                    if i.opcode == "ldstr" and str(i.operand).strip("'") in names]
        order = ("tecnico", "treinador-humano", "jogador-tecnico", "jogador",
                 "nacao", "clube", "nacao", "liga")
        self.assertEqual(labels(110), [n for kind in order for n in NODES[kind]])
        self.assertEqual(set(labels(116)), names)
        for rid, call in [(108, "Add"), (109, "get_Name"), (166, "Clear"),
                          (167, "fillTreeView"), (170, "get_NextNode"), (171, "get_PrevNode"),
                          (1090, "set_Clickable"), (1091, "set_Index"), (1092, "set_Index"),
                          (1142, "Add"), (1143, "Add")]:
            calls = [str(i.operand).split("::")[-1] for i in cil.method(rid).instructions
                     if i.opcode in ("call", "callvirt")]
            self.assertIn(call, calls)
            if rid == 166:
                self.assertEqual(calls.count(call), 2)

    def test_panel_routing(self):
        cases = (
            ("jogador", 11, "playerDetails", "jogador", dict(fitness=9999)),
            ("jogador", 11, "playerAttributes", "atributos", dict(Crossing=99)),
            ("jogador", 11, "playerPositions", "posicoes", dict(NewPosAtcMidCenter=20)),
            ("comissao", 14, "playerAndStaffDetails", "jogador", dict(pa=160)),
            ("comissao", 14, "staffAttributes", "comissao", dict(CoachAttackTrend=9)),
            ("clube", 77, "clubDetails", "clube", dict(morale=12)),
            ("clube", 77, "clubDetails", "financas", dict(cash=-270000)),
            ("equipe", 501, "clubDetails", "equipe", dict(reputation=7200)),
            ("nacao", 11, "nationDetails", "nacao", dict(development=1)),
            ("liga", 11, "leagueStandings", "classificacao", dict(slot=0, points=-3)),
        )
        for s in self.builds():
            before = self.mem.data.copy()
            for kind, key, node, panel, values in cases:
                with self.subTest(build=self.mem.private, node=node, panel=panel):
                    s.clear()
                    s.search(key, kind)
                    s.add(0)
                    s.open_item(0)
                    s.section(node)
                    plan = s.prepare(panel, **values)
                    self.assertEqual(plan.key, key)
                    result = s.save(plan)
                    self.assertTrue(result.ok, result)
                    self.assertEqual(s.verify(result.receipt()), ())
                    self.assertTrue(s.save(s.restore_plan(result)).ok)
                    self.assertEqual(self.mem.data, before)

    def test_current_team_context(self):
        for s in self.builds():
            for ptr, team, owner in ((T, 501, "clube"), (fixture.SENIOR, 503, "nacao")):
                self.mem.put(self.mem.screen, ptr)
                s.open_current()
                self.assertEqual(s.active.entity.kind, owner)
                self.assertEqual(s.active.team.id, team)
                s.section("clubPlayers")
                self.assertEqual(s.add_roster(0)[0].id, 11)

    def swap_rows(self):
        m = self.mem.data
        a = fixture.TABLE
        for i in range(80):
            m[a+i], m[a+80+i] = m[a+80+i], m[a+i]

    def test_changed_standing_before_click(self):
        for s in self.builds():
            self.mem.put(self.mem.screen, fixture.L)
            s.open_current()
            self.assertEqual(s.links()["equipe:0"].id, 501)
            history = s.history
            self.swap_rows()
            with self.assertRaises(LoadError):
                s.follow("equipe:0")
            self.assertEqual(s.history, history)
            self.assertEqual(s.links()["equipe:0"].id, 503)
            s.follow("equipe:0")
            self.assertEqual(s.active.team.id, 503)

    def test_changed_standing_before_plan(self):
        for s in self.builds():
            s.search(11, "liga")
            s.add(0)
            s.open_item(0)
            self.swap_rows()
            with self.assertRaises(LoadError):
                s.prepare("classificacao", slot=0, points=-3)
            self.assertFalse(self.calls)
            self.assertEqual(s.card().standings[0].team.id, 503)
            plan = s.prepare("classificacao", slot=0, points=-3)
            self.swap_rows()
            self.assertFalse(s.save(plan).ok)
            self.assertFalse(self.calls)

    def test_change_during_prepare(self):
        for s in self.builds():
            self.mem.put(self.mem.screen, fixture.L)
            s.open_current()
            prepare = s._edit.prepare

            def changed(*args, **kwargs):
                self.swap_rows()
                return prepare(*args, **kwargs)

            with patch.object(s._edit, "prepare", side_effect=changed):
                with self.assertRaises(LoadError):
                    s.prepare("classificacao", slot=0, points=-3)
            self.assertFalse(self.calls)
            s.card()
            s.cancel(s.prepare("classificacao", slot=0, points=-3))

    def test_list_changes_do_not_retarget_pending_plan(self):
        for s in self.builds():
            s.open_current()
            plan = s.prepare("jogador", fitness=9000)
            s.clear()
            s.search(12, "jogador")
            s.add(0)
            with self.assertRaises(LoadError):
                s.open_item(0)
            result = s.save(plan)
            self.assertTrue(result.ok, result)
            self.assertEqual(s.open_item(0).player.info.fitness, 9700)
            self.assertEqual(s.back().player.info.fitness, 9000)
            s.reload()
            s.open_current()
            with self.assertRaises(LoadError):
                s.restore_plan(result)
            self.assertEqual(len(self.calls), 1)

    def test_failed_reload_closes_session(self):
        for s in self.builds():
            s.open_current()
            with patch("src.fm2008.session.build_index", side_effect=LoadError("falha")):
                with self.assertRaises(LoadError):
                    s.reload()
            for action in (s.card, s.back, s.reload, s.open_current):
                with self.assertRaises(LoadError):
                    action()
            self.assertFalse(self.calls)

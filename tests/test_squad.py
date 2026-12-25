"""Seleção por clube/equipe e isolamento das operações coletivas."""

import os
from contextlib import nullcontext, redirect_stdout
from io import StringIO
from unittest import TestCase, skipUnless
from unittest.mock import patch

from test_player import CASES, PlayerMatch
from src.fm2008 import SquadSnapshot, list_teams
from src.fm2008.__main__ import main
from src.fm2008.entities import build_index
from src.fm2008.loader import LoadError

CLUB, TEAM, OTHER, PLAYER = 0x61000, 0x53000, 0x55000, 0x50000
TEAMS, ROSTER = 0xD0000, 0xD1000


class SquadTests(TestCase):
    def prepare(self, case=CASES[-1], slots=(PLAYER,)):
        m = self.mem = PlayerMatch(case)
        m.put(CLUB+104, TEAMS)
        m.write(CLUB+108, "B", 2)
        m.put(TEAMS, OTHER, TEAM)
        m.write(OTHER+60, "B", 10)
        m.write(OTHER+184, "B", 1)
        m.put(OTHER+180, 0xD2000)
        m.put(0xD2000, 0x51000)
        m.write(TEAM+60, "B", 0)
        m.write(TEAM+184, "B", len(slots))
        m.put(TEAM+180, ROSTER)
        m.put(ROSTER, *slots)
        m.write(0xA0000+32, "B", 7)
        self.index = build_index(m, m.snapshot())

    def read(self, team=501):
        return SquadSnapshot.read(self.mem, self.index, 77, team)

    def test_four_builds_and_singleton(self):
        for case in CASES:
            self.prepare(case)
            options = list_teams(self.mem, self.index, 77)
            self.assertEqual([(x.team.id, x.slot, x.language_key) for x in options],
                             [(502, 0, 8001), (501, 1, None)])
            with patch.object(self.mem, "read", wraps=self.mem.read) as calls:
                squad = self.read()
                self.assertFalse(any(c.args[0] in (OTHER+180, 0xD2000, 0x51000)
                                     for c in calls.call_args_list))
            p, = squad.players
            self.assertEqual(p.identity.id, 11)
            healed = squad.preview("heal")[0].player
            unbanned = squad.preview("unban")[0].player
            self.assertEqual((healed.injury, healed.suspension), (0, 7))
            self.assertEqual((unbanned.injury, unbanned.suspension), (2, 0))
            self.assertIs(healed.info, p.info)
            for action in ("recover", "inspire"):
                q = squad.preview(action)[0].player
                self.assertEqual((q.info.fitness, q.info.match_experience), (10000, 10000))
                self.assertEqual(q.info.jadedness, 17)
                self.assertEqual((q.injury, q.suspension), (2, 7))
                self.assertIs(q.loan, p.loan)
                if action == "recover":
                    self.assertEqual(q.info.morale, 89)
                    self.assertIs(q.contract, p.contract)
                else:
                    self.assertEqual((q.info.morale, q.contract.happiness, q.contract.unhappy),
                                     (100, 100, 0))
            self.assertEqual(self.read(), squad)

    def test_two_players_with_gap(self):
        self.prepare(slots=(PLAYER, 0, 0x51000))
        m = self.mem
        for addr, value in list(m.data.items()):
            if PLAYER <= addr < PLAYER+500:
                m.data[addr+0x1000] = value
        for offset in (0, 204, 440, 444):
            m.records[0x51000+offset] = m.records[PLAYER+offset]
        m.put(0x51000+396, 0)
        m.put(0x51000+48, 0xD3000)
        for offset in (12, 24):
            m.records[0xD3000+offset] = m.records[0xA0000+offset]
        m.write(0xD3000+20, "B", 0)
        m.write(0xD3000+32, "B", 5)
        squad = self.read()
        self.assertEqual([p.identity.id if p else None for p in squad.players], [11, None, 12])
        first, gap, last = squad.preview("heal")
        self.assertEqual((first.player.injury, last.player.injury), (0, 0))
        self.assertEqual(last.player, squad.players[-1])
        self.assertTrue(gap.warning)
        first, gap, last = squad.preview("unban")
        self.assertEqual((first.player.suspension, last.player.suspension), (0, 0))
        self.assertEqual(first.player.injury, 2)
        first, gap, last = squad.preview("inspire")
        self.assertIsNone(first.warning)
        self.assertTrue(last.warning)
        self.assertEqual(last.player.info.morale, 100)
        self.assertEqual(self.read(), squad)

    def test_gaps_and_duplicates(self):
        self.prepare(slots=(0, 0x42000, 0xdeadbeef, PLAYER, PLAYER))
        results = self.read().preview("heal")
        self.assertEqual([x.slot for x in results], list(range(5)))
        self.assertEqual([x.slot for x in results if x.warning], [0, 1, 2, 4])
        self.assertEqual(results[3].player.injury, 0)

    def test_limits(self):
        for n in (0, 199):
            self.prepare(slots=(0,)*n)
            self.assertEqual(len(self.read().preview("inspire")), n)
        for addr in (TEAM+184, CLUB+108):
            self.prepare()
            self.mem.write(addr, "B", 200)
            with self.assertRaises(LoadError):
                self.read()
        self.prepare()
        self.mem.write(CLUB+108, "B", 0)
        self.assertEqual(list_teams(self.mem, self.index, 77), ())

    def test_no_contract_and_unknown_flag(self):
        self.prepare()
        self.mem.put(PLAYER+396, 0)
        self.mem.put(0xA0000+12, 0)
        squad = self.read()
        self.assertIsNone(squad.preview("heal")[0].player.injury)
        self.assertTrue(squad.preview("heal")[0].warning)
        self.assertEqual(squad.preview("unban")[0].player.suspension, 0)
        partial = squad.preview("inspire")[0]
        self.assertTrue(partial.warning)
        self.assertEqual(partial.player.info.morale, 100)

    def test_invalid_selection(self):
        self.prepare()
        for team in (77, 503, 0, None):
            with self.assertRaises(LoadError):
                self.read(team)
        for addr, value in ((TEAM+56, 0x60000), (TEAM+20, 502), (TEAM+180, 0),
                            (CLUB+104, 0), (TEAMS, TEAM), (TEAMS, 0x56000),
                            (0x31000, OTHER), (CLUB+20, 78), (0x30000, 0x51000)):
            self.prepare()
            self.mem.put(addr, value)
            with self.assertRaises(LoadError):
                self.read()
        self.prepare()
        self.mem.put(OTHER+20, 501)
        self.index = build_index(self.mem, self.mem.snapshot())
        with self.assertRaises(LoadError):
            self.read()

    def test_roster_changes_during_read(self):
        self.prepare()
        original = self.mem.read
        def change(addr, size):
            if addr == PLAYER+48:
                self.mem.put(ROSTER, 0)
            return original(addr, size)
        with patch.object(self.mem, "read", side_effect=change), self.assertRaises(LoadError):
            self.read()

    def test_cli(self):
        self.prepare()
        out = StringIO()
        with patch("src.fm2008.__main__.game",
                   return_value=nullcontext((self.mem, self.mem.version, self.mem.private))), redirect_stdout(out):
            main(["--elenco", "77", "--equipe", "501", "--operacao", "inspirar"])
        self.assertIn("Clube 77 | Equipe 501", out.getvalue())
        self.assertIn("fitness 9700 → 10000", out.getvalue())
        self.assertIn("Jogadores com mudanças na prévia | 1", out.getvalue())


@skipUnless(os.getenv("FMRTE_EXE"), "Defina FMRTE_EXE")
class SquadEvidence(TestCase):
    def test_cil(self):
        from tools.cil import CILReader
        cil = CILReader.from_file(os.environ["FMRTE_EXE"])
        for rid in range(991, 995):
            ops = cil.method(rid).instructions
            offsets = {x.operand.split("::")[-1]: ops[i-1].operand
                       for i, x in enumerate(ops) if x.opcode == "stsfld"}
            self.assertEqual([offsets["OffsetTeams"+key] for key in (
                "TeamsListPtr", "TotalTeams", "TeamType", "PlayerListPtr", "TeamTotalPlayers")],
                [104, 108, 60, 180, 184])
        for rid, targets in ((1053, [1077]), (1078, [787]), (1144, [718, 749]),
                             (1145, [720, 749]), (1146, [345, 343, 677, 697, 679, 749])):
            ops = cil.method(rid).instructions
            calls = [op.token for op in ops]
            for target in targets:
                self.assertIn(0x06000000+target, calls)
            if rid in (1053, 1078):
                self.assertIn(200, [op.operand for op in ops if op.opcode == "ldc.i4"])
            else:
                self.assertTrue(any(str(op.operand).endswith("::get_SelectedIndex") for op in ops))
                self.assertEqual([op.opcode for op in ops[-6:-2]],
                                 ["ldlen", "conv.i4", "ldc.i4.1", "sub"])
        self.assertEqual([op.operand for op in ops if op.opcode in ("ldc.i4", "ldc.i4.s")],
                         [100, 10000, 100, 10000])

from unittest import TestCase
from unittest.mock import patch

from test_nation import NationFixture, SQUAD, SENIOR, CASES
from src.fm2008.entities import build_index
from src.fm2008.loader import LoadError
from src.fm2008.nation import NationSnapshot
from src.fm2008.squad import SquadSnapshot
from src.fm2008.player import Player
from tools.index_probe import report

BASE = 0x42000 - 292


class HybridTests(NationFixture, TestCase):
    def setUp(self):
        self.prepare(CASES[2])
        self.m.put(0x30000, BASE)
        self.m.put(BASE, 0x15ea0d4, 0x15ea338)
        self.m.put(BASE+232, 0x15e9fc4, 0x15ea32c)
        self.m.put(BASE+328, 0x15e9c64, 0x15ea324)
        self.m.put(SQUAD, BASE)
        self.m.put(0xd1000, BASE)
        self.index = self.capture()

    def capture(self):
        return build_index(self.m, self.m.snapshot())

    def test_shared_identity(self):
        idx = self.index
        self.assertIn(BASE, idx.hybrid_players, idx.issues)
        staff = idx.hybrid_players[BASE].checked(self.m, idx)
        self.assertIs(Player._identify(idx, 14), staff)
        self.assertEqual(idx.resolve(BASE, "jogador"), ())
        self.assertEqual(idx.unmapped_players, ())
        squad = SquadSnapshot.read(self.m, idx, 77, 501)
        self.assertIn("jogador-técnico", squad.warnings[0])
        self.assertFalse(squad.selection())
        team = NationSnapshot.from_team_id(self.m, idx, 503).selected
        self.assertIsNone(team.roster[0].player)
        self.assertIn("jogador-técnico", team.roster[0].warning)
        data = report(idx, self.m)
        self.assertEqual({x["owner_kind"] for x in data["hybrids"][0]["teams"]}, {"clube","nacao"})

    def test_no_team(self):
        self.m.put(SQUAD, 0)
        self.m.put(0xd1000, 0)
        self.assertEqual(report(self.index, self.m)["hybrids"][0]["teams"], [])

    def test_duplicate_and_signature(self):
        self.m.put(0x30004, BASE)
        idx = self.capture()
        self.assertFalse(idx.hybrid_players)
        self.assertEqual(len(idx.unmapped_players), 2)
        self.m.put(0x30004, 0x51000)
        self.m.put(BASE+232, 0)
        idx = self.capture()
        self.assertFalse(idx.hybrid_players)
        self.assertEqual(idx.unmapped_players[0].slot, 0)

    def test_changed_slot(self):
        link = self.index.hybrid_players[BASE]
        self.m.put(0x30000, 0)
        self.assertRaises(LoadError, link.checked, self.m, self.index)

    def test_race(self):
        original = self.m.read
        def changing(addr, size):
            data = original(addr, size)
            if addr == BASE+232:
                self.m.put(addr, 0)
            return data
        with patch.object(self.m, "read", changing):
            self.assertFalse(self.capture().hybrid_players)

    def test_nine_independent_players(self):
        m = self.m
        slots = [42, 221, 234, 413, 541, 2248, 2283, 2336, 3033]
        players = [0] * 3035
        persons = []
        for i, slot in enumerate(slots):
            p = 0x120000 + 1024*i
            players[slot] = p
            persons.append(p+292)
            m.put(p, 0x15ea0d4, 0x15ea338)
            m.put(p+232, 0x15e9fc4, 0x15ea32c)
            m.put(p+292, 0x15e9cdc)
            m.put(p+328, 0x15e9c64, 0x15ea324)
            m.put(p+312, 100+i)
            m.put(p+336, m.name("Teste "+str(i)), 0, 0)
            m.put(p+372, 0x60000)
        m.put(m.player_addr, 0x150000, len(players))
        m.put(0x150000, *players)
        m.put(0x22008, len(persons)+1)
        m.put(0x33000, *persons, 0)
        idx = self.capture()
        self.assertEqual([link.slot for link in idx.hybrid_players.values()], slots)
        self.assertFalse(idx.unmapped_players)
        self.assertEqual(len({link.staff.id for link in idx.hybrid_players.values()}), 9)

    def test_duplicate_person_and_player_id(self):
        self.m.put(0x33000, 0x42000)
        self.assertFalse(self.capture().hybrid_players)
        self.m.put(0x33000, 0)
        self.m.put(0x42000+20, 12)
        self.assertFalse(self.capture().hybrid_players)

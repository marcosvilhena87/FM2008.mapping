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
        self.m.put(BASE+48, 0)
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

    def test_native_technical_block(self):
        from src.fm2008.player import PlayerSnapshot
        from src.fm2008.staff import StaffSnapshot
        from struct import unpack
        # Valores sintéticos exceto o último Int16 e os bytes vizinhos relatados.
        self.m.write(BASE+240, "9h", 6000, 5100, 3000, 99, 140, 1042, 1042, 0, 15136)
        self.assertEqual(unpack("<5h", self.m.read(BASE+248, 10)), (140, 1042, 1042, 0, 15136))
        player = PlayerSnapshot.from_id(self.m, self.index, 14)
        staff = StaffSnapshot.from_id(self.m, self.index, 14)
        c = staff.career
        self.assertEqual(c, player.coach)
        self.assertEqual((c.home_rep, c.current_rep, c.world_rep, c.ca, c.pa),
                         (6000, 5100, 3000, 99, 140))
        self.assertEqual(c.pointer, 0xc0000)
        self.assertEqual(player.player.info.ca, 161)
        self.m.put(BASE+232, 0)
        for api in (PlayerSnapshot, StaffSnapshot):
            self.assertRaises(LoadError, api.from_id, self.m, self.index, 14)

    def test_career_probe(self):
        from tools.hybrid_career_probe import report
        self.m.write(BASE+240, "5h", 6000, 5100, 3000, 99, 140)
        result = report(self.m, self.index)
        self.assertEqual(result["errors"], 0)
        self.assertEqual(result["hybrids"][0]["coach_pa"], 140)
        self.assertEqual(result["hybrids"][0]["shared_differences"], [])
        self.m.put(BASE+232, 0)
        self.assertEqual(report(self.m, self.index)["errors"], 1)

    def test_short_and_unbound(self):
        entity = self.index.hybrid_players[BASE].staff
        self.m.put(BASE+232, 0)
        for idx in (self.index, self.capture()):
            staff = idx.at("comissao", entity.slot)
            self.assertRaises(LoadError, Player.read, self.m, idx, staff, detailed=False)

    def test_read_only(self):
        from src.fm2008.panels import resolve
        from src.fm2008.batch import compile_batch
        from types import SimpleNamespace
        self.m.write(BASE+240, "5h", 6000, 5100, 3000, 99, 140)
        for panel in ("jogador", "posicoes", "atributos", "comissao"):
            with self.assertRaisesRegex(LoadError, "somente para leitura"):
                resolve(self.m, self.index, panel, 14, None)
        self.m.put(0x30004, 0x50000)
        self.index = self.capture()
        editor = SimpleNamespace(_source=self.m, _index=self.index, _snapshot=self.index.snapshot)
        hybrid = self.index.hybrid_players[BASE].staff
        normal = self.index.at("jogador", 1)
        for donor, target in ((hybrid, normal), (normal, hybrid)):
            with self.assertRaisesRegex(LoadError, "Jogador inválido"):
                compile_batch(editor, "clone", source=donor, targets=(target,))

    def test_candidate_only(self):
        from tools.hybrid_career_probe import report
        self.m.write(BASE+240, "5h", 6000, 5100, 3000, 99, 140)
        for ptr, state in ((0, "nulo"), (BASE+520, "sobreposicao_conhecida"),
                           (BASE+1, "invalido"), (0x160000, "candidato_nao_comprovado")):
            self.m.put(BASE+48, ptr)
            self.m.put(0x16000c, 0x015e9848)
            self.m.put(0x160018, 0x015e9884)
            data = report(self.m, self.index)
            self.assertEqual(data["distinct_home_current"], 1, data)
            row = data["hybrids"][0]
            self.assertEqual(row["loan"], "indeterminado")
            candidate = row["medical_candidate"]
            self.assertEqual(candidate["pointer_state"], state)
        for key in ("injury_marker", "suspension_marker"):
            self.assertTrue(candidate[key]["native_matches"])
            self.assertFalse(candidate[key]["matches"])

    def test_medical_controls(self):
        from tools.hybrid_medical_probe import report
        self.m.put(0x30004, 0x50000)
        self.m.write(BASE+240, "5h", 6000, 5100, 3000, 99, 140)
        self.m.put(BASE+48, 0x160000)
        for addr, a, b in ((0x160000, 2, 0), (0xa0000, 0, 1)):
            self.m.put(addr+12, 0x015e9848)
            self.m.put(addr+24, 0x015e9884)
            self.m.write(addr+20, "B", a)
            self.m.write(addr+32, "B", b)
        idx = self.capture()
        before = self.m.data.copy()
        data = report(self.m, idx, [11])
        self.assertEqual(data["pairs_20_32"], {"0/1": 1}, data)
        self.assertEqual(data["hybrids"][0]["raw_20"], 2)
        self.assertEqual(self.m.data, before)
        self.m.put(0x160018, 0)
        self.assertEqual(report(self.m, idx)["hybrids"][0]["error"], "marcadores_divergentes")
        self.assertRaises(LoadError, report, self.m, idx, [14])

    def test_medical_elements(self):
        from tools.hybrid_medical_probe import check_list
        m = self.m
        block = 0x160000
        check_list(m, block, 20, 0)
        self.assertRaises(LoadError, check_list, m, block, 20, 128)
        for off, tag in ((20, 0x129acb8), (32, 0x15caefc)):
            m.put(block+off-4, 0x170000)
            m.put(0x170000, 0x180000, 0x190000)
            m.put(0x180000, tag)
            m.put(0x190000, tag+12)
            check_list(m, block, off, 2)
            m.put(0x190000, 0)
            self.assertRaises(LoadError, check_list, m, block, off, 2)
            m.put(0x170000, 0)
            self.assertRaises(LoadError, check_list, m, block, off, 1)

    def test_native_counts_read_only(self):
        from src.fm2008.medical import MedicalCounts
        from src.fm2008.player import PlayerSnapshot
        self.m.put(0x30004, 0x50000)
        self.m.write(BASE+240, "5h", 6000, 5100, 3000, 99, 140)
        self.m.put(BASE+48, 0x160000)
        idx = self.capture()
        for addr, key in ((0x160000, 14), (0xa0000, 11)):
            self.m.put(addr+12, 0x015e9848, 0x170000, 1, 0x015e9884, 0x180000, 1)
            self.m.write(addr+20, "B", 1)
            self.m.write(addr+32, "B", 1)
            self.m.put(0x170000, 0x190000)
            self.m.put(0x180000, 0x1a0000)
            self.m.put(0x190000, 0x129acb8)
            self.m.put(0x1a0000, 0x15caefc)
            self.assertEqual(MedicalCounts.from_id(self.m, idx, key), MedicalCounts(1, 1))
            shot = PlayerSnapshot.from_id(self.m, idx, key)
            preview = shot.preview_status(injured=False, banned=False)
            self.assertFalse(preview.status_plan(self.m, idx))
            self.m.put(0x190000, 0)
            self.assertRaises(LoadError, MedicalCounts.from_id, self.m, idx, key)

    def test_injury_api_linked_empty(self):
        from src.fm2008.injury import PlayerInjurySnapshot
        self.m.write(BASE+240, "5h", 6000, 5100, 3000, 99, 140)
        self.m.put(BASE+48, 0x160000)
        self.m.put(0x16000c, 0x015e9848)
        self.m.put(0x160018, 0x015e9884)
        self.m.write(0x160014, "B", 0)
        self.m.write(0x160020, "B", 0)
        row = PlayerInjurySnapshot.from_id(self.m, self.index, 14)
        self.assertEqual(row.injuries, ())
        self.m.put(BASE+232, 0)
        self.assertRaises(LoadError, PlayerInjurySnapshot.from_id, self.m, self.index, 14)

"""FM-009 e FM-059. País, seleção, vínculos, indicadores e painel."""
import os
from contextlib import nullcontext, redirect_stdout
from io import StringIO
from unittest import TestCase, skipUnless
from unittest.mock import patch

from test_club import ClubFixture, C, T, S
from test_search import CASES, TYPES
from src.fm2008 import NationSnapshot, PlayerSnapshot, StaffSnapshot
from src.fm2008.__main__ import main
from src.fm2008.entities import build_index, current_entity, PROFILES
from src.fm2008.loader import BUILDS, LoadError
from src.fm2008.nation import INDICATORS

BR, CL = 0x60000, 0x62000
SENIOR, YOUTH, VECTOR, SQUAD = 0x56000, 0xE0000, 0xE1000, 0xE2000


class NationFixture(ClubFixture):
    def prepare(self, case=CASES[-1]):
        super().prepare(case)
        m = self.m
        m.put(0x20008, 6)
        m.put(0x31000 + 16, YOUTH, 0)
        m.put(YOUTH, TYPES[m.private][1])
        m.put(YOUTH + 20, 505)
        m.put(YOUTH + 56, BR)
        m.put(YOUTH + 84, 0)
        m.write(YOUTH + 60, "B", 18)
        m.put(YOUTH + 108, 0)
        m.write(YOUTH + 184, "B", 0)
        m.write(SENIOR + 60, "B", 0)
        m.put(SENIOR + 108, S)
        m.put(SENIOR + 180, SQUAD)
        m.write(SENIOR + 184, "B", 5)
        m.put(SQUAD, 0x50000, 0, 0x50000, 0x42000, 0x51000)
        m.put(BR + 104, VECTOR)
        m.put(VECTOR, YOUTH, SENIOR)
        m.write(BR + 108, "B", 2)
        m.write(CL + 108, "B", 0)
        for country in (BR, CL):
            m.write(country + 244, "6B", 2, 1, 4, 18, 99, 15)
            m.write(country + 268, "h", 9123)
        self.index = build_index(m, m.snapshot())

    def country(self):
        return NationSnapshot.from_id(self.m, self.index, 11)


class NationTests(NationFixture, TestCase):
    def test_four_builds(self):
        for case in CASES:
            with self.subTest(build=case[1]):
                self.prepare(case)
                m = self.m
                shot = self.country()
                self.assertEqual(shot.build, BUILDS[case[:2]].name)
                self.assertEqual((shot.nation.name, shot.nation.id), ("Brasil", 11))
                self.assertEqual((shot.development, shot.eu_member, shot.importance,
                                  shot.league_standard, shot.economic_factor, shot.reputation),
                                 (2, 1, 4, 18, 15, 9123))
                youth, senior = shot.teams
                self.assertIsNone(shot.selected)
                self.assertEqual((youth.entity.id, youth.slot, youth.team_type), (505, 0, 18))
                self.assertIsNone(youth.stadium)
                self.assertEqual(senior.stadium, self.read().team(501).stadium)
                self.assertEqual(senior.stadium.preview(length=110).length, 110)
                self.assertEqual(senior.stadium.length, 105)
                self.assertEqual([s.player.id if s.player else None for s in senior.roster],
                                 [11, None, None, None, 12])
                self.assertTrue(all(s.warning for s in senior.roster[1:4]))
                for team in (youth, senior):
                    via_team = NationSnapshot.from_team_id(m, self.index, team.entity.id)
                    self.assertEqual(via_team.selected, team)
                    self.assertEqual(via_team.nation, shot.nation)
                for ptr in (BR, SENIOR):
                    m.put(m.screen, ptr)
                    self.assertIs(current_entity(m, self.index.snapshot, self.index), shot.nation)

    def test_cross_links(self):
        for case in CASES:
            with self.subTest(build=case[1]):
                self.prepare(case)
                m = self.m
                country = self.country()
                player = PlayerSnapshot.from_id(m, self.index, 11)
                self.assertIs(player.player.nation, country.nation)
                self.assertIs(country.teams[1].roster[0].player, player.player.identity)
                linked = [player.player.identity, self.read().club]
                for pid in (13, 14, 15):
                    staff = StaffSnapshot.from_id(m, self.index, pid)
                    self.assertEqual(staff.nations, (country.nation,))
                    linked.append(staff.identity)
                for entity in linked:
                    self.assertEqual(NationSnapshot.read(m, self.index, entity), country)
                m.write(0xB4000, "IBxBBIBxBB", BR, 2, 70, 80, SENIOR, 4, 25, 90)
                targets = ((country.nation,), (country.teams[1].entity,))
                self.assertEqual(PlayerSnapshot.from_id(m, self.index, 11).relation_targets, targets)
                self.assertEqual(StaffSnapshot.from_id(m, self.index, 14).relation_targets, targets)

    def test_optional_vector_and_independent_teams(self):
        self.prepare()
        chile = NationSnapshot.from_id(self.m, self.index, 17)
        self.assertEqual((chile.nation.name, chile.teams), ("Chile", ()))
        self.m.zone = self.m.zone[:-8]
        self.index = build_index(self.m, self.m.snapshot())
        self.assertFalse(self.index.snapshot.nations_vector)
        self.m.write(BR + 108, "B", 0)
        shot = NationSnapshot.from_team_id(self.m, self.index, 503)
        self.assertIsNone(shot.selected.slot)
        self.assertEqual(shot.selected.stadium.ptr, S)
        with self.assertRaises(LoadError):
            NationSnapshot.from_id(self.m, self.index, 17)

    def test_preview_ranges_and_preservation(self):
        self.prepare()
        self.m.write(BR + 244, "B", 0)
        self.m.write(BR + 268, "h", -123)
        before = self.m.data.copy(), self.m.records.copy()
        shot = self.country()
        self.assertEqual((shot.development, shot.reputation), (0, -123))
        self.assertEqual(shot.preview(importance=3).development, 0)
        for name, (_, _, (low, high)) in INDICATORS.items():
            for value in (low, high):
                self.assertEqual(getattr(shot.preview(**{name: value}), name), value)
            for bad in (low - 1, high + 1, False, 1.0):
                with self.assertRaises(ValueError):
                    shot.preview(**{name: bad})
        with self.assertRaises(ValueError):
            shot.preview(nation=77)
        self.assertEqual(self.country(), shot)
        self.assertEqual((self.m.data, self.m.records), before)

    def test_panel_roundtrip(self):
        self.prepare()
        shot = self.country()
        self.assertEqual(shot.panel_indices, (1, 0, 3))
        for d in range(-1, 3):
            for eu in range(-1, 2):
                for importance in range(-1, 4):
                    copy = shot.preview_panel(development=d, eu_member=eu, importance=importance)
                    self.assertEqual(copy.panel_indices, (d, eu, importance))
                    self.assertEqual((copy.development, copy.eu_member, copy.importance),
                                     (d + 1, eu + 1, importance + 1))
                    self.assertEqual(copy.reputation, shot.reputation)
        with self.assertRaises(ValueError):
            shot.preview_panel(development=0, eu_member=2, importance=0)

    def test_invalid_identity_or_vectors(self):
        self.prepare()
        for key in (True, -1, 11.0, 2**32, "11"):
            with self.assertRaises(LoadError):
                NationSnapshot.from_id(self.m, self.index, key)
        with self.assertRaises(LoadError):
            NationSnapshot.from_team_id(self.m, self.index, 501)
        old = self.country().nation
        self.prepare()
        with self.assertRaises(LoadError):
            NationSnapshot.read(self.m, self.index, old)
        for addr, value in ((BR + 20, 99), (BR + 40, 0), (0x34000, CL), (VECTOR, SENIOR),
                            (VECTOR, T), (VECTOR, 0), (0x31000 + 8, YOUTH),
                            (SENIOR + 56, C), (SENIOR + 20, 99), (SENIOR, 22848852),
                            (0x30000, 0), (0x50000 + 256, 77), (0x50000, 0)):
            with self.subTest(addr=addr):
                self.prepare()
                self.m.put(addr, value)
                with self.assertRaises(LoadError):
                    self.country()

    def test_stale_sources_and_duplicate_id(self):
        for kind, pid, address in (("jogador", 11, 0x50000 + 316), ("clube", 77, C + 220),
                                   ("comissao", 13, 0x40000 + 80)):
            self.prepare()
            entity, = self.index.search(pid, kind)
            self.m.put(address, CL)
            with self.assertRaises(LoadError):
                NationSnapshot.read(self.m, self.index, entity)
        self.prepare()
        self.m.put(CL + 20, 11)
        self.index = build_index(self.m, self.m.snapshot())
        with self.assertRaises(LoadError):
            self.country()
        self.assertEqual(NationSnapshot.from_team_id(self.m, self.index, 503).nation.ptr, BR)

    def test_roster_limit_and_revalidation(self):
        self.prepare()
        self.m.write(SENIOR + 184, "B", 200)
        with self.assertRaises(LoadError):
            self.country()
        self.prepare()
        read = self.m.read

        def mutate(addr, size):
            value = read(addr, size)
            if addr == BR + 268:
                self.m.write(addr, "h", 123)
            return value

        with patch.object(self.m, "read", mutate), self.assertRaises(LoadError):
            self.country()

    def test_national_id_collision(self):
        for case in CASES:
            with self.subTest(build=case[1]):
                self.prepare(case)
                self.m.put(T + 20, 503)
                self.index = build_index(self.m, self.m.snapshot())
                self.assertEqual(len(self.index.search(503, "equipe")), 2)
                shot = NationSnapshot.from_team_id(self.m, self.index, 503)
                self.assertEqual(shot.selected.entity.ptr, SENIOR)
                self.assertEqual(self.read().team(503).choice.team.ptr, T)
                self.m.put(YOUTH + 20, 503)
                self.index = build_index(self.m, self.m.snapshot())
                with self.assertRaises(LoadError):
                    NationSnapshot.from_team_id(self.m, self.index, 503)

    def test_first_national_slot(self):
        self.prepare()
        self.m.put(0x34004, BR)
        self.index = build_index(self.m, self.m.snapshot())
        self.assertEqual(self.country().nation.slot, 0)
        self.m.put(0x34000, CL)
        with self.assertRaises(LoadError):
            self.country()

    def test_country_discovered_only_by_link(self):
        for case in CASES:
            for addr in (C + 220, 0x40000 + 80, 0x50000 + 316):
                with self.subTest(build=case[1], address=addr):
                    self.prepare(case)
                    self.m.zone = self.m.zone[:-8]
                    self.m.put(addr, CL)
                    self.index = build_index(self.m, self.m.snapshot())
                    self.assertEqual(NationSnapshot.from_id(self.m, self.index, 17).nation.ptr, CL)
                    # A convocação brasileira continua válida com outra nacionalidade primária.
                    self.assertEqual(self.country().teams[1].roster[0].player.id, 11)
                    self.m.put(addr, BR)
                    with self.assertRaises(LoadError):
                        NationSnapshot.from_id(self.m, self.index, 17)

    def test_stale_names(self):
        for kind, value, address in (("jogador", 11, 0x50000 + 280),
                                     ("comissao", 13, 0x40000 + 44),
                                     ("comissao", 14, 0x42000 + 44),
                                     ("comissao", 15, 0x43000 + 44),
                                     ("clube", 77, C + 40)):
            with self.subTest(kind=kind, value=value):
                self.prepare()
                person, = self.index.search(value, kind)
                self.m.put(address, self.m.name("Alterado", kind != "clube"))
                with self.assertRaises(LoadError):
                    NationSnapshot.read(self.m, self.index, person)
                if kind == "jogador":
                    with self.assertRaises(LoadError):
                        self.country()
                    with self.assertRaises(LoadError):
                        PlayerSnapshot.from_id(self.m, self.index, value)
                elif kind == "comissao":
                    with self.assertRaises(LoadError):
                        StaffSnapshot.from_id(self.m, self.index, value)
                else:
                    with self.assertRaises(LoadError):
                        self.read()

    def test_name_change_during_roster_capture(self):
        self.prepare()
        m = self.m
        read = m.read
        first = self.index.search(11, "jogador")[0].name_pointers[0]

        def mutate(addr, size):
            data = read(addr, size)
            if addr == BR + 268:
                m.records[first + 128] = "Lu".encode("utf-16-le")
            return data

        with patch.object(m, "read", mutate), self.assertRaises(LoadError):
            self.country()

    def test_cli(self):
        self.prepare()
        for option, key in (("--nacao", 11), ("--selecao", 503)):
            out = StringIO()
            with patch("src.fm2008.__main__.game", return_value=nullcontext(
                    (self.m, self.m.version, self.m.private))), redirect_stdout(out):
                main([option, str(key)])
            for label in ("País 11 | Brasil", "Reputação 9123", "Importância 4",
                          "Seleção 503", "Estádio do Norte", "Sem estádio", "105 × 68"):
                self.assertIn(label, out.getvalue())
            self.assertEqual("Selecionada" in out.getvalue(), option == "--selecao")


@skipUnless(os.getenv("FMRTE_EXE"), "Defina FMRTE_EXE")
class NationEvidence(TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.cil import CILReader
        cls.cil = CILReader.from_file(os.environ["FMRTE_EXE"])

    def ops(self, rid):
        return self.cil.method(rid).instructions

    def names(self, rid):
        return [str(op.operand).split("::")[-1] for op in self.ops(rid)]

    def test_dispatch_and_offsets(self):
        init = self.ops(504)
        fields = {op.operand.split("::")[-1]: init[i-1].operand
                  for i, op in enumerate(init) if op.opcode == "stsfld"}
        self.assertEqual(fields["OffsetNationID"], 20)
        self.assertEqual(fields["OffsetNationName"], 40)
        dispatch = self.ops(505)
        targets, = (op.operand for op in dispatch if op.opcode == "switch")
        for case, rid, offset in zip(CASES, (993, 994, 992, 991), targets):
            build = BUILDS[case[:2]]
            block = [op for op in dispatch if op.offset >= offset]
            self.assertEqual(block[0].token, 0x06000000 + 504)
            self.assertEqual((block[3].operand, block[1].operand),
                             (build.leagues[0] + 56, build.leagues[1] + 420))
            ops = self.ops(rid)
            self.assertIn(0x06000000 + 504, [op.token for op in ops])
            tags = {op.operand.split("::")[-1]: ops[i-1].operand
                    for i, op in enumerate(ops) if op.opcode == "stsfld"}
            self.assertEqual(tags["OffsetNation"], PROFILES[build.name][1])
            self.assertEqual([tags[k] for k in ("OffsetClubPtr", "OffsetTeamStadiumPtr",
                                               "OffsetTeamsTeamsListPtr", "OffsetTeamsTotalTeams",
                                               "OffsetTeamsPlayerListPtr", "OffsetTeamsTeamTotalPlayers")],
                             [56, 108, 104, 108, 180, 184])
        load, save = self.names(540), self.names(541)
        for key, suffix in (("development", "Development"), ("eu_member", "EUMember"),
                            ("importance", "Importance"), ("league_standard", "LeagueStandard"),
                            ("economic_factor", "EconomicFactor"), ("reputation", "Rep")):
            name = "OffsetNation" + suffix
            offset, fmt, _ = INDICATORS[key]
            self.assertEqual(fields[name], offset)
            width = {"B": "ByteValue", "h": "16BitsValue"}[fmt]
            self.assertEqual(load[load.index(name)+2], "read"+width)
            self.assertEqual(save[save.index(name)+4], "save"+width)
        self.assertEqual(sum(n.startswith("OffsetNation") for n in save), 6)

    def test_team_panel_and_save(self):
        for rid, expected in ((487, [984, 1004]), (488, [982, 1004]),
                              (518, [1000, 519]), (519, [539, 1074, 1077]),
                              (520, [541, 1076]), (1161, [999, 518]), (1162, [520])):
            calls = [op.token for op in self.ops(rid)]
            for target in expected:
                self.assertIn(0x06000000 + target, calls)
        self.assertEqual([op.operand for op in self.ops(1159) if op.opcode == "ldstr"],
                         [repr(f"{i:04d}") for i in range(25, 34)])
        self.assertEqual(self.names(1161).count("set_SelectedIndex"), 3)
        self.assertEqual(self.names(1162).count("get_SelectedIndex"), 3)
        for rid, opcode in ((1161, "sub"), (1162, "add")):
            self.assertEqual(sum(op.opcode == opcode for op in self.ops(rid)), 3)
        self.assertIn("get_NationName", self.names(1161))
        self.assertNotIn("get_NationID", self.names(1161))

    def test_first_match_in_original_lists(self):
        # Ambos retornam no primeiro acerto, antes de incrementar a posição.
        for rid, lookup in ((515, "getNationPtrAtIndex"), (984, "getClubIdAtIndex")):
            ops = self.ops(rid)
            start = self.names(rid).index(lookup)
            branch = ops[start + 2]
            self.assertEqual(branch.opcode, "bne.un.s")
            target = next(i for i, op in enumerate(ops) if op.offset == branch.operand)
            self.assertEqual(ops[target - 1].opcode, "ret")
            self.assertEqual(ops[target + 2].opcode, "add")
        calls = self.names(487)
        self.assertLess(calls.index("searchTeamByID"), calls.index("isTeamANation"))

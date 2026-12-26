"""FM-056. Classificação, caminhos de consulta e simulação dos RIDs 306/327."""
import os
from contextlib import nullcontext, redirect_stdout
from io import StringIO
from struct import pack_into
from unittest import TestCase, skipUnless
from unittest.mock import patch

from test_club import C, T, B, U
from test_nation import NationFixture, CASES, BR, SENIOR
from src.fm2008 import LeagueSnapshot
from src.fm2008.__main__ import main
from src.fm2008.entities import build_index, current_entity
from src.fm2008.league import STRIDE, STATS
from src.fm2008.loader import BUILDS, LoadError

L, A, P, TABLE = 0x54000, 0xF0000, 0xF1000, 0xF2000


# Referência independente do mapa usado pela implementação.
EXPECTED_FIELDS = (("played", 21), ("wins", 22), ("draws", 23), ("losses", 24),
                   ("goals_for", 26), ("goals_against", 28), ("points", 30))


def record(team, position, played, wins, draws, losses, scored, allowed, points):
    data = bytearray([0xa5] * 80)
    pack_into("<IB", data, 0, team, position)
    pack_into("<4B", data, 21, played, wins, draws, losses)
    data[26], data[28] = scored, allowed
    pack_into("<h", data, 30, points)
    return bytes(data)


class LeagueTests(NationFixture, TestCase):
    def prepare(self, case=CASES[-1]):
        super().prepare(case)
        m = self.m
        m.put(L + 208, A)
        m.put(A, P)
        m.put(P + 52, TABLE)
        m.put(SENIOR + 84, L)
        self.rows = (record(T, 1, 12, 5, 3, 4, 21, 15, 15),
                     record(SENIOR, 0, 12, 8, 3, 1, 202, 19, 300),
                     record(B, 2, 12, 1, 2, 9, 3, 180, -7))
        self.table(self.rows)
        self.index = build_index(m, m.snapshot())

    def table(self, rows):
        self.m.write(TABLE - 4, "B", len(rows))
        self.m.data.update(enumerate(b"".join(rows), TABLE))

    def capture(self):
        return LeagueSnapshot.from_id(self.m, self.index, 11)

    def test_all_builds_and_links(self):
        for case in CASES:
            with self.subTest(build=case[1]):
                self.prepare(case)
                self.m.put(self.m.screen, L)
                shot = self.capture()
                self.assertEqual(shot.build, BUILDS[case[:2]].name)
                self.assertEqual(shot.league.name, "Liga A")
                self.assertIs(shot.league, current_entity(self.m, self.index.snapshot, self.index))
                self.assertEqual(self.index.search("Lig", "liga"), (shot.league,))
                self.assertEqual(shot.table_ptr, TABLE)
                first, second, last = shot.standings
                self.assertEqual([s.pointer for s in shot.standings], [TABLE, TABLE+80, TABLE+160])
                self.assertEqual([s.position for s in shot.standings], [2, 1, 3])
                self.assertEqual([s.points for s in shot.standings], [15, 300, -7])
                self.assertEqual((first.played, first.wins, first.draws, first.losses,
                                  first.goals_for, first.goals_against), (12, 5, 3, 4, 21, 15))
                self.assertEqual((second.goal_difference, last.goal_difference), (183, -177))
                self.assertTrue(all(s.games_consistent and not s.warnings for s in shot.standings))
                club = self.read()
                country = self.country()
                self.assertIs(first.owner, club.club)
                self.assertIs(first.team, club.team(501).choice.team)
                self.assertIs(last.team, club.team(502).choice.team)
                self.assertEqual(first.team_name, "CFN")
                self.assertEqual(club.team(501).league, shot.league.name)
                self.assertIs(second.owner, country.nation)
                self.assertIs(second.team, country.teams[1].entity)
                self.assertEqual(second.team_name, "Brasil")
                for row in shot.standings:
                    self.assertEqual(shot, LeagueSnapshot.from_team_id(self.m, self.index, row.team.id))
                    self.assertEqual(shot, LeagueSnapshot.read(self.m, self.index, row.team))
                self.assertEqual(shot.encoded(), b"".join(self.rows))

    def test_seven_fields_roundtrip(self):
        for case in CASES:
            with self.subTest(build=case[1]):
                self.prepare(case)
                before = self.m.data.copy(), self.m.records.copy()
                original = self.capture()
                changed = original.preview(1, played=255, wins=0, draws=15, losses=10,
                                           goals_for=255, goals_against=0, points=-32768)
                expected = record(SENIOR, 0, 255, 0, 15, 10, 255, 0, -32768)
                self.assertEqual(changed.encoded(), self.rows[0] + expected + self.rows[2])
                self.assertFalse(changed.standings[1].games_consistent)
                self.assertEqual(changed.standings[1].raw, self.rows[1])
                self.assertEqual(original.preview(0, wins=8).standings[0].points, 15)
                self.assertEqual((self.m.data, self.m.records), before)
                self.m.data.update(enumerate(changed.encoded(), TABLE))
                actual = self.capture()
                self.assertEqual(actual.encoded(), changed.encoded())
                for key in STATS:
                    self.assertEqual(getattr(actual.standings[1], key),
                                     getattr(changed.standings[1], key))

    def test_ranges_and_readonly(self):
        self.prepare()
        shot = self.capture()
        for name in STATS:
            lo, hi = (-32768, 32767) if name == "points" else (0, 255)
            for val in (lo, hi):
                self.assertEqual(getattr(shot.preview(0, **{name: val}).standings[0], name), val)
            for val in (True, 1.0, lo-1, hi+1):
                with self.assertRaises(ValueError):
                    shot.preview(0, **{name: val})
        for key in ("team_ptr", "raw_position", "position", "owner", "goal_difference"):
            with self.assertRaises(ValueError):
                shot.preview(0, **{key: 0})
        for slot in (False, -1, 3, 0.0):
            with self.assertRaises(ValueError):
                shot.preview(slot, points=1)

    def test_table_absence_and_bad_chain(self):
        for address in (L + 208, A, P + 52):
            self.prepare()
            self.m.put(address, 0)
            self.assertEqual(self.capture().table_ptr, 0)
            self.assertEqual(self.capture().standings, ())
            self.m.put(address, 1)
            with self.assertRaises(LoadError):
                self.capture()
        self.prepare()
        self.table([])
        self.assertEqual(self.capture().table_ptr, TABLE)
        self.assertEqual(self.capture().encoded(), b"")
        self.m.put(P + 52, 0xfffffff0)
        self.m.write(0xffffffec, "B", 1)
        with self.assertRaises(LoadError):
            self.capture()

    def test_full_byte_count_and_position(self):
        self.prepare()
        self.table([record(0, 255, 0, 0, 0, 0, 0, 0, 0)] * 254 + [self.rows[0]])
        shot = self.capture()
        self.assertEqual(len(shot.standings), 255)
        self.assertEqual(shot.standings[0].position, 0)
        self.assertEqual(shot.standings[0].raw_position, 255)
        self.assertEqual(shot.standings[-1].team.ptr, T)

    def test_gaps_duplicates_and_other_competition(self):
        self.prepare()
        self.table([record(p, i, 1, 0, 0, 1, 0, 2, 0)
                    for i, p in enumerate((T, T, 0, 0xdeadbeef, U))])
        rows = self.capture().standings
        self.assertEqual(len(rows), 5)
        self.assertTrue(all(r.warnings for r in rows[1:]))
        self.assertIsNone(rows[2].team)
        self.assertEqual(rows[-1].team.id, 504)
        with self.assertRaises(LoadError):
            LeagueSnapshot.from_team_id(self.m, self.index, 504)

    def test_wrong_entity_and_ambiguous_id(self):
        self.prepare()
        old = self.capture().league
        self.prepare()
        for entity in (old, self.read().club, self.country().nation):
            with self.assertRaises(LoadError):
                LeagueSnapshot.read(self.m, self.index, entity)
        for value in ("11", 11.0, False, -1, 2**32, 999):
            with self.assertRaises(LoadError):
                LeagueSnapshot.from_id(self.m, self.index, value)
        self.m.put(0x21008, 3)
        self.m.put(0x32004, 0xFC000, 0)
        self.m.put(0xFC000 + 20, 11)
        self.m.put(0xFC000 + 60, self.m.name("Liga B", False))
        self.index = build_index(self.m, self.m.snapshot())
        with self.assertRaises(LoadError):
            self.capture()
        self.assertEqual(LeagueSnapshot.from_team_id(self.m, self.index, 501).league.ptr, L)

    def test_first_occurrence_of_same_league(self):
        self.prepare()
        self.m.put(0x21008, 3)
        self.m.put(0x32004, L, 0)
        self.index = build_index(self.m, self.m.snapshot())
        self.assertEqual(self.capture().league.slot, 0)
        self.assertEqual(LeagueSnapshot.from_team_id(self.m, self.index, 501).league.slot, 0)
        self.m.put(0x32000, 0)
        with self.assertRaises(LoadError):
            self.capture()

    def test_stale_links(self):
        for addr, val in ((L+20, 99), (L+60, 0), (0x32000, 0), (0x31000, B),
                          (T+56, BR), (T+84, 0), (T+20, 99), (SENIOR, 0),
                          (C+20, 98), (C+56, 0), (BR+20, 88), (0x34000, 0)):
            with self.subTest(address=addr):
                self.prepare()
                self.m.put(addr, val)
                with self.assertRaises(LoadError):
                    self.capture()

    def test_concurrent_changes(self):
        for addr in (L+208, A, P+52, TABLE-4, TABLE, C+20):
            self.prepare()
            read = self.m.read

            def mutate(at, size):
                data = read(at, size)
                if at == addr:
                    if at == TABLE:
                        self.m.write(at+30, "h", -100)
                    elif size == 1:
                        self.m.write(at, "B", 99)
                    else:
                        self.m.put(at, 0)
                return data

            with patch.object(self.m, "read", mutate), self.assertRaises(LoadError):
                self.capture()

    def test_secondary_team_requires_current_club_anchor(self):
        for case in CASES:
            with self.subTest(build=case[1]):
                self.prepare(case)
                self.table([self.rows[2]])
                self.assertIs(self.capture().standings[0].owner, self.read().club)
                self.m.put(0x31000, 0)
                for read in (self.capture, self.read,
                             lambda: LeagueSnapshot.from_team_id(self.m, self.index, 502)):
                    with self.assertRaises(LoadError):
                        read()

    def test_league_alias_requires_both_slots(self):
        for slot in (0, 1):
            self.prepare()
            self.m.put(0x21008, 3)
            self.m.put(0x32004, L, 0)
            self.index = build_index(self.m, self.m.snapshot())
            alias = self.index.at("liga", 1)
            self.assertIs(LeagueSnapshot.read(self.m, self.index, alias).league,
                          self.index.at("liga", 0))
            self.m.put(0x32000 + slot * 4, 0)
            with self.assertRaises(LoadError):
                LeagueSnapshot.read(self.m, self.index, alias)

    def test_integrity_warnings_follow_previews(self):
        self.prepare()
        self.table([record(T, 0, 2, 1, 1, 0, 3, 2, -10),
                    record(B, 1, 2, 0, 1, 1, 2, 3, 8)])
        original = self.capture()
        self.assertFalse(original.balance_warnings)
        self.assertFalse(original.preview(0, points=-32768).balance_warnings)
        changed = original.preview(0, played=3, wins=2, draws=0, goals_against=4)
        self.assertFalse(changed.standings[0].games_consistent)
        self.assertEqual(len(changed.balance_warnings), 4)
        fixed = changed.preview(0, played=2, wins=1, draws=1, goals_against=2)
        self.assertEqual(fixed, original)
        self.assertEqual(self.capture(), original)

    def test_rank_anomalies_do_not_reorder_or_rewrite(self):
        self.prepare()
        rows = [record(p, i, 0, 0, 0, 0, 0, 0, 0)
                for p, i in ((T, 1), (SENIOR, 1), (B, 255))]
        self.table(rows)
        shot = self.capture()
        self.assertEqual([r.position for r in shot.standings], [2, 2, 0])
        self.assertIn("Posição repetida", shot.standings[1].warnings)
        self.assertIn("255", shot.standings[2].warnings[0])
        self.assertEqual(shot.encoded(), b"".join(rows))

    def test_single_field_isolation(self):
        for case in CASES:
            self.prepare(case)
            original = self.capture()
            raw = b"".join(self.rows)
            for slot in range(3):
                for name, offset in EXPECTED_FIELDS:
                    for value in ((-32768, -1, 0, 32767) if name == "points" else (0, 127, 128, 255)):
                        with self.subTest(build=case[1], slot=slot, name=name, value=value):
                            changed = original.preview(slot, **{name: value})
                            expected = bytearray(raw)
                            pack_into("<h" if name == "points" else "<B",
                                      expected, 80*slot + offset, value)
                            self.assertEqual(changed.encoded(), expected)
            self.assertEqual(original, self.capture())

    def test_all_stat_values_preserve_other_bytes(self):
        for case in CASES:
            self.prepare(case)
            original = self.capture()
            row = original.standings[1]
            for name, offset in EXPECTED_FIELDS:
                expected = bytearray(self.rows[1])
                signed = name == "points"
                for value in (range(-32768, 32768) if signed else range(256)):
                    pack_into("<h" if signed else "<B", expected, offset, value)
                    if row.preview(**{name: value}).encoded() != expected:
                        self.fail(f"Build {case[1]}, campo {name}, valor {value}")
            self.assertEqual(original, self.capture())

    def test_same_id_different_owners(self):
        self.prepare()
        self.m.put(SENIOR + 20, 501)
        self.index = build_index(self.m, self.m.snapshot())
        club_team = self.read().team(501).choice.team
        national_team = self.country().teams[1].entity
        with self.assertRaises(LoadError):
            LeagueSnapshot.from_team_id(self.m, self.index, 501)
        shot = LeagueSnapshot.read(self.m, self.index, national_team)
        self.assertEqual(shot, LeagueSnapshot.read(self.m, self.index, club_team))
        self.assertIs(shot.standings[0].team, club_team)
        self.assertIs(shot.standings[1].team, national_team)
        self.assertEqual([r.owner.kind for r in shot.standings], ["clube", "nacao", "clube"])

    def test_cli(self):
        self.prepare()
        for option, key in (("--liga", "11"), ("--liga-da-equipe", "501")):
            output = StringIO()
            with patch("src.fm2008.__main__.game", return_value=nullcontext(
                    (self.m, self.m.version, self.m.private))), redirect_stdout(output):
                main([option, key, "--previa-liga", "0", "points", "-8"])
            self.assertIn("Liga 11 | Liga A", output.getvalue())
            self.assertIn("0 | 2 | CFN (501) | 12 | 5 | 3 | 4 | 21 | 15 | 6 | -8", output.getvalue())
            self.assertEqual(self.capture().standings[0].points, 15)


@skipUnless(os.getenv("FMRTE_EXE"), "Defina FMRTE_EXE")
class LeagueEvidence(TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.cil import CILReader
        cls.reader = CILReader.from_file(os.environ["FMRTE_EXE"])

    def ops(self, rid):
        return self.reader.method(rid).instructions

    def test_build_dispatch(self):
        ops = self.ops(293)
        targets, = [op.operand for op in ops if op.opcode == "switch"]
        self.assertEqual(len(targets), 4)
        for case, target in zip(CASES, targets):
            start = next(i for i, op in enumerate(ops) if op.offset == target)
            self.assertEqual(ops[start].token, 0x06000000 + 291)
            self.assertEqual((ops[start+3].operand, ops[start+1].operand), BUILDS[case[:2]].leagues)

    def test_table_chain_and_panel(self):
        ops = self.ops(305)
        body = [op for op in ops if 43 <= op.offset < 73]
        self.assertEqual([op.opcode for op in body],
                         ["ldarg.1", "ldc.i4", "add", "call", "stloc.0", "ldloc.0",
                          "call", "stloc.0", "ldloc.0", "ldc.i4.s", "add", "call", "stloc.0"])
        self.assertEqual([op.operand for op in body if op.opcode.startswith("ldc")], [208, 52])
        self.assertEqual([op.token for op in body if op.opcode == "call"], [0x06000000 + 599]*3)
        self.assertEqual([op.opcode for op in ops if 87 <= op.offset <= 89],
                         ["ldc.i4.4", "sub", "call"])
        self.assertEqual(next(op.token for op in ops if op.offset == 89), 0x06000000 + 597)
        self.assertEqual(next(op.operand for op in ops if op.offset == 142), STRIDE)
        for rid, targets in ((234, [294, 304]), (235, [306]), (304, [305]), (305, [325]),
                             (306, [327]), (310, [1001]), (325, [326]), (1001, [974])):
            for target in targets:
                self.assertIn(0x06000000 + target, [op.token for op in self.ops(rid)])
        ui = self.ops(231)
        properties = [ui[i-1].operand.strip("'") for i, op in enumerate(ui)
                      if str(op.operand).endswith("::set_DataPropertyName")]
        self.assertEqual(properties[:9], ["Position", "TeamName", "GamesPlayed", "Wins",
                                          "Draws", "Losts", "GoalsScored", "GoalsAllowed", "TotalPts"])
        self.assertEqual(len(properties), 19)
        hidden = [ui[i-1].opcode for i, op in enumerate(ui) if str(op.operand).endswith("::set_Visible")]
        self.assertEqual(hidden, ["ldc.i4.0"]*10)
        self.assertEqual([op.operand for op in self.ops(233) if op.opcode == "ldstr"],
                         [repr(str(i)) for i in range(8500, 8509)])

    def test_accessors(self):
        init = self.ops(291)
        offsets = {}
        for i, op in enumerate(init):
            if op.opcode == "stsfld":
                prev = init[i-1]
                value = prev.operand if prev.operand is not None else int(prev.opcode[-1])
                offsets[op.operand.split("::Offset")[-1]] = value
        self.assertEqual([offsets[key] for key in ("LeagueID", "LeagueNamePTR",
                                                   "StandingTeamPtr", "StandingPosition")], [20, 60, 0, 4])
        load, save = self.ops(326), self.ops(327)
        self.assertEqual([op.opcode for op in load if 164 <= op.offset <= 166],
                         ["ldc.i4.1", "add", "conv.u1"])
        self.assertEqual(sum(op.opcode == "pop" for op in save), 7)
        self.assertEqual(sum(op.opcode == "ldsfld" for op in save), 7)
        for key, suffix in (("played", "GamesPlayed"), ("wins", "GamesWon"), ("draws", "GamesDraws"),
                            ("losses", "GamesLost"), ("goals_for", "GoalsScored"),
                            ("goals_against", "GoalsAllowed"), ("points", "TotalPts")):
            offset, fmt = STATS[key]
            self.assertEqual(offsets["Standing"+suffix], offset)
            name = "Leagues::OffsetStanding" + suffix
            read_at = next(i for i, op in enumerate(load) if str(op.operand).endswith(name))
            write_at = next(i for i, op in enumerate(save) if str(op.operand).endswith(name))
            width = {"h": "16BitsValue", "B": "ByteValue"}[fmt]
            self.assertTrue(load[read_at+2].operand.endswith("::read"+width))
            self.assertTrue(save[write_at+4].operand.endswith("::save"+width))
            self.assertEqual(load[read_at+3].token, save[write_at+3].token)

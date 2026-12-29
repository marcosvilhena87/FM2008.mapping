"""Cenários independentes do processo do Windows para Club e Team."""
import os
from contextlib import nullcontext, redirect_stdout
from datetime import date
from io import StringIO
from unittest import TestCase, skipUnless
from unittest.mock import patch

from test_player import CASES
from test_staff import StaffMatch
from src.fm2008 import TeamSnapshot, PlayerSnapshot, StaffSnapshot
from src.fm2008 import ClubLink, ClubSnapshot, SquadSnapshot
from src.fm2008.__main__ import main
from src.fm2008.entities import build_index
from src.fm2008.loader import LoadError
from src.fm2008.player import LAYOUTS

C, T, B = 0x61000, 0x53000, 0x55000
F, S, A = 0xD3000, 0xD4000, 0xD5000
D, U = 0xD6000, 0xD7000


class ClubFixture:
    def prepare(self, case=CASES[-1]):
        m = self.m = StaffMatch(case)
        # Blocos independentes para as carreiras, e ausência explícita nos
        # campos do segundo jogador que a proteção global consulta.
        layout = LAYOUTS[m.snapshot().build.name]
        m.put(0x42000+layout.hybrid_skills, 0xC3000)
        m.write(0xC3000+28, "80B", *range(28, 108))
        for off in (48, layout.skills, 396, 440, 444):
            m.put(0x51000+off, 0)
        m.put(C + 104, 0xD0000)
        m.put(0xD0000, B, T)
        m.write(C + 108, "B", 2)
        m.write(C + 224, "BB", 1, 14)
        m.write(C + 232, "hBB", 15, 1, 17)
        m.write(C + 244, "iii", 50000, 10000, 90000)
        m.put(C + 284, F)
        if m.private == 52395:
            m.put(F + 8, C)
        m.put(F, {44497: 0x155EEDC, 48774: 0x1585954,
                  52395: 0x15994B4, 52512: 0x15994B4}[m.private])
        m.write(F + 4, "i", -1000000)
        m.write(F + 64, "iiB", 500, 800, 75)
        m.write(F + 184, "i", 42)
        m.write(F + 192, "i", 37)
        for team, kind, rep, stadium in ((T, 0, 7000, S), (B, 3, 4000, 0)):
            m.write(team + 60, "B", kind)
            m.write(team + 184, "B", 1)
            m.write(team + 112, "h", rep)
            m.write(team + 96, "B", 3)
            m.put(team + 108, stadium)
        m.put(B + 180, 0xD8000)
        m.put(0xD8000, 0x50000)
        m.put(T + 180, 0xD1000)
        m.put(0xD1000, 0x50000)
        m.put(S + 36, m.name("Estádio do Norte", False))
        m.write(S + 56, "iiii", 90000, 80000, 75000, 120000)
        m.write(S + 78, "B", 105)
        m.write(S + 80, "B", 68)
        m.put(0x20008, 5)
        m.put(0x31000 + 12, U, 0)
        m.put(U, int.from_bytes(m.records[T], "little"))
        m.put(U + 20, 504)
        m.put(U + 56, D)
        m.put(U + 84, 0)
        m.write(U + 60, "B", 0)
        m.write(U + 184, "B", 0)
        m.put(U + 108, 0)
        m.put(D + 20, 78)
        m.put(D + 40, m.name("Clube de Futebol do Nordeste", False))
        m.put(D + 56, m.name("CFNE", False))
        m.put(D + 220, 0x60000)
        m.put(D + 284, 0)
        m.write(D + 312, "B", 0)
        m.put(D + 104, 0xD9000)
        m.write(D + 108, "B", 1)
        m.put(0xD9000, U)
        m.put(C + 308, 0xD2000)
        m.write(C + 312, "B", 1)
        m.put(0xD2000, A)
        m.put(A, C, D)
        m.put(A + 12, 0x80000102)
        m.write(A + 16, "h", 389)
        m.write(A + 24, "hh", 59, 2008)
        m.write(A + 44, "i", 800)
        self.index = build_index(m, m.snapshot())

    def read(self):
        return ClubSnapshot.from_id(self.m, self.index, 77)


class ClubTests(ClubFixture, TestCase):
    def test_four_builds(self):
        for case in CASES:
            with self.subTest(case=case):
                self.prepare(case)
                c = self.read()
                self.assertEqual([x.id for x in self.index.search("CFN", "clube")], [77, 78])
                self.assertEqual((c.club.short, c.nation, c.status, c.academy, c.youth,
                                  c.facilities, c.morale), ("CFN", "Brasil", 1, 1, 14, 17, 15))
                self.assertEqual((c.minimum, c.average, c.maximum), (10000, 50000, 90000))
                self.assertEqual(c, ClubSnapshot.from_team_id(self.m, self.index, 502))
                with self.assertRaises(LoadError):
                    ClubSnapshot.from_team_id(self.m, self.index, 503)
                b, t = c.teams
                self.assertIs(c.team(501), t)
                self.assertEqual((b.reputation, b.stadium), (4000, None))
                self.assertEqual((t.league, t.reputation, t.last_position), ("Liga A", 7000, 3))
                s = t.stadium
                self.assertEqual((s.name, s.capacity, s.seating, s.used, s.expansion, s.length, s.width),
                                 ("Estádio do Norte", 90000, 80000, 75000, 120000, 105, 68))
                f = c.finances
                self.assertEqual(f.amounts("EUR"), dict(cash=-1450000, remaining=725,
                                                       transfer_budget=1160, wage_budget=61, wage_used=54))
                self.assertEqual(f.percentage, 75)
                a, = c.affiliations
                self.assertEqual((a.main.id, a.other.id, a.start, a.payment, a.primary, a.benefits),
                                 (77, 78, date(2008, 2, 29), 800, 389, (1, 8)))

    def test_shared_index_player_staff_and_loan(self):
        for case in CASES:
            with self.subTest(build=case[1]):
                self.prepare(case)
                m = self.m
                # O clube do empréstimo difere do empregador. O segundo
                # relacionamento aponta à equipe B e não ao clube proprietário.
                m.put(0xB6000 + 8, D)
                m.write(0xB4000, "IBxBBIBxBB", C, 1, 3, 80, B, 4, 25, 90)
                before = m.records.copy(), m.data.copy()
                club = self.read()
                team = club.team(502)
                self.assertEqual(TeamSnapshot.read(m, team.choice), team)
                self.assertEqual(ClubSnapshot.from_team_id(m, self.index, 502), club)
                squad = SquadSnapshot.read(m, self.index, 77, 501)
                player = PlayerSnapshot.from_id(m, self.index, 11)
                self.assertEqual(squad.players[0], player.player)
                self.assertEqual(player.contract_clubs, (club.club,))
                self.assertEqual(player.loan_clubs, self.index.search(78, "clube"))
                self.assertEqual(player.loan_clubs[0].ptr, club.affiliations[0].other.ptr)
                targets = ((club.club,), (team.choice.team,))
                self.assertEqual(player.relation_targets, targets)
                hybrid = PlayerSnapshot.from_id(m, self.index, 14)
                for pid in (13, 14, 15):
                    staff = StaffSnapshot.from_id(m, self.index, pid)
                    self.assertEqual(staff.clubs, (club.club,))
                    if pid != 15:
                        self.assertEqual(staff.relation_targets, targets)
                    if pid == 14:
                        self.assertEqual(hybrid.contract_clubs, staff.clubs)
                        self.assertEqual(hybrid.player.contract, staff.contract)
                        self.assertEqual(hybrid.coach, staff.career)
                self.assertEqual(club.preview(morale=20).morale, 20)
                self.assertEqual(squad.preview("inspire")[0].player.info.morale, 100)
                self.assertEqual(self.read(), club)
                self.assertEqual((m.records, m.data), before)

    def test_direct_team_revalidates_both_vectors(self):
        for addr, value in ((T + 56, D), (T + 20, 502), (T, 0), (C + 20, 78),
                            (0x31000, B), (0xD0004, B), (0x20008, 4)):
            with self.subTest(address=addr):
                self.prepare()
                choice = self.read().team(501).choice
                self.m.put(addr, value)
                with self.assertRaises(LoadError):
                    TeamSnapshot.read(self.m, choice)
        for addr in (T + 60, T + 184, C + 108):
            self.prepare()
            choice = self.read().team(501).choice
            self.m.write(addr, "B", 0 if addr == C + 108 else 3)
            with self.assertRaises(LoadError):
                TeamSnapshot.read(self.m, choice)

    def test_stale_anchor_and_affiliation(self):
        self.prepare()
        self.m.write(C + 108, "B", 0)
        self.assertEqual(self.read().teams, ())
        self.m.put(0x31000, 0)
        with self.assertRaises(LoadError):
            self.read()
        for offset, value in ((20, 99), (56, 0)):
            self.prepare()
            self.m.put(D + offset, value)
            with self.assertRaises(LoadError):
                self.read()
            with self.assertRaises(LoadError):
                ClubLink.select(self.m, self.index, 78)
        self.prepare()
        self.m.put(0x31000 + 12, 0)
        self.index = build_index(self.m, self.m.snapshot())
        self.assertEqual(self.read().affiliations[0].other.id, 78)

    def test_invalid_id_before_lookup(self):
        self.prepare()
        club = self.read()
        for value in (501.0, True, None, -1, 2**32, 10**5000):
            with patch.object(self.index, "search", side_effect=AssertionError):
                with self.assertRaises(LoadError):
                    ClubSnapshot.from_id(self.m, self.index, value)
                with self.assertRaises(LoadError):
                    ClubSnapshot.from_team_id(self.m, self.index, value)
                with self.assertRaises(LoadError):
                    club.team(value)
                with self.assertRaises(LoadError):
                    SquadSnapshot.read(self.m, self.index, 77, value)

    def test_previews(self):
        self.prepare()
        c = self.read()
        self.assertEqual(c.preview(morale=20).morale, 20)
        self.assertEqual(c.preview(morale=20, original=True).morale, 15)
        f = c.finances
        self.assertEqual(f.preview(wage_used=193, currency="USD").wage_used, 100)
        self.assertEqual(f.preview(wage_used=193, original=True).wage_used, 37)
        self.assertEqual(c.team(501).preview(reputation=7100).reputation, 7100)
        self.assertEqual(c.team(501).stadium.preview(width=70).width, 70)
        a, = c.affiliations
        p = a.preview(main=ClubLink.select(self.m, self.index, 78),
                      other=ClubLink.select(self.m, self.index, 77),
                      benefits=[3, 11], start=date(2009, 1, 1), payment=145, currency="EUR", primary=33)
        self.assertEqual((p.main.short, p.other.short, p.mask, p.day, p.year, p.payment, p.primary),
                         ("CFNE", "CFN", 0x80000808, 0, 2009, 100, 33))
        self.assertEqual(a.preview(original=True).mask, 258)
        for obj, changes in ((c, dict(youth=21)), (c, dict(club=0)), (f, dict(percentage=101)),
                             (a, dict(benefits=[7])), (c.team(501).stadium, dict(width=256))):
            with self.assertRaises(ValueError):
                obj.preview(**changes)
        self.assertEqual(c, self.read())

    def test_missing_and_invalid(self):
        self.prepare()
        self.m.put(F, 0x155EEDC)
        self.assertIsNone(self.read().finances)
        self.m.put(C + 284, 0)
        self.m.write(C + 312, "B", 0)
        self.assertEqual(self.read().affiliations, ())
        self.m.write(C + 312, "B", 200)
        with self.assertRaises(LoadError):
            self.read()
        self.m.write(C + 312, "B", 2)
        self.m.put(0xD2000, A, A)
        with self.assertRaises(LoadError):
            self.read()

    def test_multiple_links_and_shared_stadium(self):
        self.prepare()
        second = A + 128
        self.m.write(C + 312, "B", 2)
        self.m.put(0xD2000, A, second)
        self.m.put(second, D, C)
        self.m.put(second + 12, 0)
        self.m.write(second + 16, "h", 65)
        self.m.write(second + 24, "hh", 0, 2007)
        self.m.write(second + 44, "i", 0)
        self.m.put(B + 108, S)
        c = self.read()
        self.assertEqual(c.team(501).stadium, c.team(502).stadium)
        first, last = c.affiliations
        self.assertEqual((first.main, first.other), (last.other, last.main))
        self.assertEqual(last.start, date(2007, 1, 1))
        self.assertEqual(last.preview(benefits=[0, 1, 2, 3, 8, 9, 11]).mask, 0xB0F)
        self.assertEqual(self.read(), c)

    def test_stale_during_capture(self):
        self.prepare()
        read = self.m.read

        def mutate(addr, size):
            data = read(addr, size)
            if addr == F + 4:
                self.m.write(addr, "i", 123)
            return data

        with patch.object(self.m, "read", mutate), self.assertRaises(LoadError):
            self.read()

    def test_selection_and_cli(self):
        self.prepare()
        squad = SquadSnapshot.read(self.m, self.index, 77, 501)
        self.assertEqual(squad.selection(0), squad.selection())
        self.assertEqual(squad.selection()[0].id, 11)
        with self.assertRaises(IndexError):
            squad.selection(-1)
        out = StringIO()
        game = nullcontext((self.m, self.m.version, self.m.private))
        with patch("src.fm2008.__main__.game", return_value=game), redirect_stdout(out):
            main(["--clube", "77", "--moeda", "EUR"])
        for value in ("CFN", "CFNE", "Equipe 501", "Caixa -1450000", "105 × 68", "2008-02-29"):
            self.assertIn(value, out.getvalue())

    def test_boundary_and_unknown(self):
        self.prepare()
        self.m.write(A + 16, "h", -3)
        self.m.write(A + 24, "hh", 365, 2009)
        self.m.put(T + 84, 0)
        self.index = build_index(self.m, self.m.snapshot())
        c = self.read()
        self.assertEqual(c.team(501).league, "")
        a, = c.affiliations
        self.assertIsNone(a.start)
        self.assertEqual(a.preview(payment=0).primary, -3)
        self.m.put(T + 84, 0x54000)
        with self.assertRaises(LoadError):
            self.read()


@skipUnless(os.getenv("FMRTE_EXE"), "Defina FMRTE_EXE")
class ClubEvidence(TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.cil import CILReader
        cls.cil = CILReader.from_file(os.environ["FMRTE_EXE"])

    def offsets(self, rid):
        ops = self.cil.method(rid).instructions
        values = {}
        for i, op in enumerate(ops):
            if op.opcode == "stsfld":
                prev = ops[i-1]
                value = prev.operand
                if prev.opcode[-1].isdigit() and prev.opcode.startswith("ldc.i4."):
                    value = int(prev.opcode[-1])
                values[op.operand.split("::")[-1]] = value
        return values

    def test_layout(self):
        from src.fm2008.club import CLUB, TEAM, FINANCES, STADIUM, FINANCE_TAGS
        from src.fm2008.entities import PROFILES
        common = self.offsets(967)
        for rid, build in [(991, "v8_0_2v2"), (992, "v8_0_2v1"), (993, "v8_0_0"), (994, "v8_0_1")]:
            fields = self.offsets(rid)
            self.assertIn(0x06000000 + 967, [op.token for op in self.cil.method(rid).instructions])
            self.assertEqual(int(fields["financesTrueString"].strip("'"), 16), FINANCE_TAGS[build])
            self.assertEqual((fields["OffsetClub"], fields["OffsetNation"]), PROFILES[build][:2])
            for layout, names, source in (
                (TEAM, "TeamReputation TeamLastPosition", fields),
                (STADIUM, "StadiumCapacity StadiumSeating StadiumUsedCap StadiumExpCap StadiumPitchLen StadiumPtichW", fields),
                (CLUB, "YouthAcademy YouthSetup Morale ProfessionalStatus Facilities AverageAttend MinimumAttend MaximumAttend", common),
                (FINANCES, "Cash BudgetRemain TransferBudget AvaiablePercentage WageBudget WageUsed", common),
            ):
                self.assertEqual([source["Offset" + k] for k in names.split()],
                                 [v[0] for v in layout.values()])
            self.assertEqual([fields["Offset"+k] for k in ("ClubPtr", "TeamStadiumPtr",
                                                          "TeamLeaguePtr", "StadiumNamePtr")],
                             [56, 108, 84, 36])
        self.assertEqual([common["OffsetClub"+k] for k in (
            "Information", "NationPtr", "Affiliations", "TotalAffs", "AffMainClubPtr",
            "AffOtherClubPtr", "AffFrindshipType", "AffBenefitType", "AffDataDay",
            "AffDataYear", "AffAnualPayment")], [284, 220, 308, 4, 0, 4, 12, 16, 24, 26, 44])

    def test_accessors_and_panel(self):
        from src.fm2008.club import BENEFITS, PRIMARY

        def names(rid):
            return [str(o.operand).split("::")[-1] for o in self.cil.method(rid).instructions]

        for load, save in ((1059, 1060), (1075, 1076), (1024, 1023), (1053, 1054)):
            reads, writes = names(load), names(save)
            for key in writes:
                if key.startswith("Offset"):
                    self.assertIn(key, reads)
        self.assertIn("set_WageUsed", names(578))
        self.assertIn("OffsetWageUsed", names(1024))
        self.assertNotIn("OffsetWageUsed", names(1023))
        save = names(1054)
        self.assertEqual(save.count("OffsetMorale"), 2)
        self.assertLess(save.index("read16BitsValue"), save.index("save16BitsValue"))
        for rid, values in ((223, BENEFITS), (224, PRIMARY)):
            ops = self.cil.method(rid).instructions
            keys = [ops[i-1] for i, op in enumerate(ops) if op.opcode == "ldstr"
                    and str(op.operand).strip("'").isdigit()]
            self.assertEqual([int(k.opcode[-1]) if k.opcode.startswith("ldc.i4.")
                              and k.opcode[-1].isdigit() else k.operand for k in keys], list(values))

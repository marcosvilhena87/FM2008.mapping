from datetime import date
from unittest import TestCase
from unittest.mock import patch
from test_player import PlayerMatch, CASES
from src.fm2008.entities import build_index
from src.fm2008.injury import PlayerInjurySnapshot
from src.fm2008.loader import LoadError
from tools.injury_probe import report

I, T, V = 0x160000, 0x170000, 0x180000


class InjuryTests(TestCase):
    def setUp(self):
        m = self.m = PlayerMatch(CASES[2])
        m.write(0x191530c, "hh", 63, 2007)
        m.put(0xa000c, 0x15e9848, V)
        m.put(0xa0018, 0x15e9884)
        m.write(0xa0014, "B", 1)
        m.put(V, I)
        m.write(I, "104x")
        m.write(I, "IIIIhh5B", 0x129acc4, 0x129acb8, T, 0x50000+236, 10, 30, 255, 0, 0, 4, 1)
        m.write(I+28, "II", 0x129acac, 0x129aca0)
        m.write(I+96, "Ihh", 0x154e4c0, 58, 2007)
        m.write(T, "92x")
        m.write(T, "7I", 0x1595afc, 0x1595ae8, 0x1595ac0, 0x1595ab4, 0x1595a8c, 55, 9)
        m.write(T+28, "III", 0x166a398, 0x166a38c, m.name("Teste", False))
        self.idx = build_index(m, m.snapshot())

    def read(self):
        return PlayerInjurySnapshot.from_id(self.m, self.idx, 11)

    def test_dates_and_identity(self):
        before = self.m.data.copy()
        row, = self.read().injuries
        self.assertEqual((row.type_key, row.catalog_index, row.labels), (55, 9, ("Teste", None)))
        self.assertEqual(row.start, date(2007, 2, 28))
        self.assertEqual(row.first_date, date(2007, 3, 10))
        self.assertEqual(row.projected_end, date(2007, 3, 30))
        self.assertEqual(row.remaining_calendar_days, 25)
        self.assertTrue(row.at_least_30_days)
        self.assertEqual((row.mode_23, row.ref_12), (4, "Person"))
        self.assertEqual(before, self.m.data)

    def test_multiple_and_adjusted(self):
        self.m.write(0xa0014, "B", 2)
        self.m.put(V+4, I+260)
        self.m.write(I+256, "104s", self.m.read(I, 104))
        self.m.write(I+256+100, "hh", 59, 2008)
        first, second = self.read().injuries
        self.assertEqual((first.view_offset, second.view_offset), (0, 4))
        self.assertEqual(second.start, date(2008, 2, 29))
        self.m.put(V+4, I+4)
        self.assertRaises(LoadError, self.read)

    def test_empty_and_bounds(self):
        self.m.write(0xa0014, "B", 0)
        self.assertEqual(self.read().injuries, ())
        self.m.write(0xa0014, "B", 128)
        self.assertRaises(LoadError, self.read)
        self.m.write(0xa0014, "B", 1)
        self.m.put(V, 3)
        self.assertRaises(LoadError, self.read)

    def test_corruption(self):
        for addr, fmt, value in ((I+4,"I",0), (I+28,"I",0), (I+96,"I",0),
                                 (I+100,"h",365), (I+18,"h",-1), (T,"I",0)):
            with self.subTest(addr=addr):
                old = self.m.data.copy()
                self.m.write(addr, fmt, value)
                self.assertRaises(LoadError, self.read)
                self.m.data = old

    def test_recheck(self):
        read = self.m.read
        def change(addr, size):
            data = read(addr, size)
            if addr == I and size == 104:
                self.m.write(I+18, "h", 31)
            return data
        with patch.object(self.m, "read", change):
            self.assertRaises(LoadError, self.read)

    def test_build_gate(self):
        for case in CASES:
            if case[1] != 52395:
                m = PlayerMatch(case)
                idx = build_index(m, m.snapshot())
                with patch.object(m, "read", side_effect=AssertionError):
                    self.assertRaises(LoadError, PlayerInjurySnapshot.from_id, m, idx, 11)

    def test_report(self):
        data = report(self.m, self.idx, [11, 11, 999999])
        self.assertEqual(data["summary"]["records"], 1)
        self.assertEqual(data["summary"]["errors"], 1)
        self.assertNotIn("baseline_totals_match", data["summary"])

    def test_missing_label_and_threshold(self):
        self.m.write(T+28, "I", 0)
        self.m.write(I+18, "h", 29)
        row, = self.read().injuries
        self.assertFalse(row.at_least_30_days)
        self.assertIsNone(row.labels[0])

    def test_rtti_rejects_wrong_image(self):
        from tools.injury_rtti import inspect_image
        self.assertRaises(ValueError, inspect_image, b"MZ")

    def test_other_reference_candidates(self):
        for ptr, expected in ((0x61000, ("clube#77",)), (0xdead0000, ()),
                              (0x40000, ("comissao#13", "Person[1]"))):
            self.m.write(I+12, "I", ptr)
            item, = self.read().injuries
            self.assertEqual(item.ref_12, "outro")
            self.assertEqual(item.ref_12_candidates, expected)
        self.m.put(0x33004, 0)
        self.assertRaises(LoadError, self.read)

    def test_observed_exceptions(self):
        self.m.write(T+20, "ii", 84, 77)
        self.m.write(I+16, "hh", 204, 240)
        item, = self.read().injuries
        self.assertEqual((item.type_key, item.catalog_index), (84, 77))
        self.assertEqual((item.projected_end-item.first_date).days, 36)

    def test_reference_without_player(self):
        ref = 0x40000
        self.m.put(0x33014, 0)
        self.m.write(I+12, "I", ref)
        self.m.put(ref-44, 0x15b0e64, 0x15b10b0, 0, 0x53000, 0)
        self.m.put(ref, 0x15b0b7c, 0x15b0b6c, 0x15b0b44, 0x15b0b38, 0x15b0b10, 987)
        idx = build_index(self.m, self.m.snapshot())
        def related():
            return PlayerInjurySnapshot.from_id(self.m, idx, 11, resolve_refs=True).injuries[0].related_person
        person = related()
        self.assertEqual((person.slot, person.native_class, person.database_id), (1, "VIRTUAL_PLAYER", 987))
        self.assertIsNone(person.indexed_name)
        self.assertEqual((person.virtual.team_id, person.virtual.cache_state), (501, "nulo"))
        self.m.write(I+80, "II", 0x53000, 0x55000)
        shot = PlayerInjurySnapshot.from_id(self.m, idx, 11, resolve_refs=True)
        self.assertTrue(shot.injuries[0].fixture.virtual_team_match)
        cache = 0x1b0000
        self.m.put(ref-28, cache)
        self.m.put(cache, 0x15ab414)
        self.m.put(cache+236, 0x15ab12c, 0x15ab11c, 0x15ab0f4, 0x15ab0e8, 0x15ab0c0, 988)
        self.assertEqual(related().virtual.cache_state, "id_divergente")
        self.assertIsNone(related().virtual.cached_name)
        self.m.put(cache+256, 987)
        self.m.put(cache+280, self.m.name("Exemplo"), 0, 0)
        self.assertEqual(related().virtual.cached_name, "Exemplo")
        self.m.put(ref-44, 0)
        self.assertRaises(LoadError, related)
        self.m.put(ref-44, 0x15b0e64)
        self.m.put(ref+16, 0)
        self.assertIsNone(related().database_id)
        self.m.put(0x33004, 0)
        self.assertRaises(LoadError, related)

    def test_indexed_reference(self):
        ref = 0x51000+236
        self.m.write(I+12, "I", ref)
        self.m.put(0x33004, ref)
        self.m.put(ref, 0x15ab12c, 0x15ab11c, 0x15ab0f4, 0x15ab0e8, 0x15ab0c0)
        idx = build_index(self.m, self.m.snapshot())
        person = PlayerInjurySnapshot.from_id(self.m, idx, 11, resolve_refs=True).injuries[0].related_person
        self.assertEqual((person.database_id, person.indexed_name), (12, "João da Silva"))
        self.m.put(ref+20, 999)
        with self.assertRaises(LoadError):
            PlayerInjurySnapshot.from_id(self.m, idx, 11, resolve_refs=True)

    def test_short_fixture(self):
        def fixture():
            return PlayerInjurySnapshot.from_id(self.m, self.idx, 11, resolve_refs=True).injuries[0].fixture
        self.assertIsNone(self.read().injuries[0].fixture)
        self.m.write(I+36, "Ihh", 0x154e4c0, 58, 2007)
        self.m.write(I+80, "II", 0x53000, 0x55000)
        data = fixture()
        self.assertTrue(data.same_day)
        self.assertEqual((data.side_52[1], data.side_56[1]), (501, 502))
        self.assertIsNone(data.virtual_team_match)
        self.m.write(I+36, "Ihh", 0x154e4c0, 0, 1900)
        self.m.write(I+84, "I", 0xdead0000)
        self.assertIsNone(fixture().same_day)
        self.assertEqual(fixture().side_56[0], "fora_do_indice")
        self.m.put(0x31000, 0)
        self.assertRaises(LoadError, fixture)

    def test_fixture_groups(self):
        from tools.injury_probe import fixture_audit
        self.m.write(I+12, "I", 0)
        self.m.write(I+36, "Ihh", 0x154e4c0, 58, 2007)
        self.m.write(I+80, "II", 0x53000, 0x55000)
        data = report(self.m, self.idx, [11], resolve_refs=True)
        item = data["players"][0]["injuries"][0]
        result = fixture_audit(self.m, self.idx, data)
        self.assertEqual(result["groups"]["+21=0, +12=nulo"]["both"], 1)
        self.assertFalse(result["cases"])
        item["ref_12"] = "outro"
        item["related_person"] = dict(native_class="VIRTUAL_PLAYER", virtual=dict(team_id=502))
        item["fixture"]["virtual_team_match"] = True
        self.m.write(0x53000+60, "B", 0)
        self.m.write(0x55000+60, "B", 1)
        self.m.write(0x53000+184, "B", 1)
        self.m.put(0x53000+180, 0x210000)
        self.m.put(0x210000, 0x50000)
        self.m.write(0x55000+184, "B", 0)
        def current():
            return fixture_audit(self.m, self.idx, data)["cases"][0]["current"]
        self.assertTrue(current()["opposite"])
        self.m.write(0x53000+184, "B", 0)
        self.assertIsNone(current()["opposite"])

    def test_context_corroboration(self):
        def context():
            return PlayerInjurySnapshot.from_id(self.m, self.idx, 11, resolve_refs=True).injuries[0].match_context
        self.assertIsNone(self.read().injuries[0].match_context)
        self.m.write(I+21, "B", 1)
        self.assertEqual(context(), "revisar")
        self.m.write(I+36, "Ihh", 0x154e4c0, 58, 2007)
        self.m.write(I+80, "II", 0x53000, 0x55000)
        self.assertEqual(context(), "partida_associada")
        self.m.write(I+21, "B", 2)
        self.assertEqual(context(), "revisar")
        self.m.write(I+80, "II", 0, 0)
        self.assertEqual(context(), "indeterminado")

    def test_other_teams(self):
        from tools.injury_probe import other_memberships
        self.m.write(0x53000+60, "B", 0)
        self.m.write(0x55000+60, "B", 1)
        self.m.write(0x53000+184, "B", 1)
        self.m.put(0x53000+180, 0x210000)
        self.m.put(0x210000, 0x50000)
        self.m.write(0x55000+184, "B", 0)
        self.m.write(0x56000+184, "B", 0)
        result = other_memberships(self.m, self.idx, {11})
        self.assertEqual(result["memberships"][11][0]["team_id"], 501)
        self.assertEqual(result["memberships"][11][0]["owner_id"], 77)
        self.assertEqual(result["team_errors"], 0)

    def test_owner_evidence_is_separate(self):
        from tools.injury_probe import _club_sides
        for injured, related, missing, owner in (([52], [], 2, 316), ([], [56], 1, 323)):
            owners = {52: dict(kind="clube", id=323), 56: dict(kind="clube", id=316)}
            current = dict(injured=injured, related=related, opposite=None, owners=owners)
            case = dict(id=1, related_id=2, current=current)
            rows = [dict(owner_kind="clube", owner_id=owner)]
            extra = dict(team_errors=0, memberships={missing: rows})
            self.assertTrue(_club_sides(case, extra)["opposite"])
            self.assertIsNone(current["opposite"])
            extra["team_errors"] = 1
            self.assertIsNone(_club_sides(case, extra)["opposite"])
            extra["team_errors"] = 0
            rows.append(dict(owner_kind="clube", owner_id=999))
            self.assertIsNone(_club_sides(case, extra)["opposite"])
            owners[52]["id"] = 316
            self.assertIsNone(_club_sides(case, extra))

    def test_origin_paths_do_not_assert_fixture_or_fault(self):
        for code, path in ((0, "inicializacao"), (1, "com_partida"),
                           (2, "sem_contexto_de_partida"), (255, "desconhecido")):
            self.m.write(I+21, "B", code)
            item, = self.read().injuries
            self.assertEqual(item.origin_path, path)
            self.assertIsNone(item.match_context)
            row = report(self.m, self.idx, [11])["players"][0]["injuries"][0]
            self.assertEqual(row["origin_path"], path)

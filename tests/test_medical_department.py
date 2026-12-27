from dataclasses import asdict
from unittest import TestCase

import test_injury
from test_club import ClubFixture, T, B
from test_player import CASES
from test_staff import STAFF, HUMAN
from src.fm2008.entities import build_index
from src.fm2008.loader import LoadError
from src.fm2008.medical_department import read_department
from tools.medical_department import current_club


class DepartmentTests(ClubFixture, TestCase):
    def setUp(self):
        self.prepare(CASES[2])
        m = self.m
        for team, ptr, member, tag in ((B, 0x180000, STAFF-52, 0x15B09CC),
                                       (T, 0x181000, HUMAN-668, 0x15AE30C)):
            m.put(team+164, 0x121AE44, ptr)
            m.write(team+172, "B", 1)
            m.put(ptr, member)
            m.put(member, tag)
        self.idx = build_index(m, m.snapshot())

    def read(self):
        return read_department(self.m, self.idx, 77)

    def test_tie_and_order(self):
        before = self.m.data.copy()
        d = self.read()
        self.assertEqual(d.candidate, d.teams[0].members[0])
        self.assertEqual(d.initial_skill, 7)
        self.assertEqual(self.m.data, before)
        self.m.write(0xc2000+60, "B", 78)
        d = self.read()
        self.assertEqual(d.candidate, d.teams[1].members[0])
        self.assertEqual(d.initial_skill, 7)
        self.assertEqual(d.candidate.physio_native, 16)

    def test_empty(self):
        self.m.put(0x180000, 0)
        self.m.write(T+172, "B", 0)
        d = self.read()
        self.assertIsNone(d.candidate)
        self.assertEqual(d.initial_skill, 1)

    def test_invalid(self):
        self.m.write(T+172, "B", 128)
        self.assertRaises(LoadError, self.read)
        self.m.write(T+172, "B", 1)
        self.m.put(T+164, 0)
        self.assertRaises(LoadError, self.read)
        self.m.put(T+164, 0x121AE44)
        self.m.put(0x181000, HUMAN)
        self.assertRaises(LoadError, self.read)

    def test_current_link(self):
        f = test_injury.InjuryTests()
        f.setUp()
        f.m.put(0x50000+236+112, T)
        f.m.write(T+64, "B", 0)
        rows = [asdict(f.read().injuries[0])]
        self.assertEqual(current_club(f.m, f.idx, 11, rows), 77)
        f.m.write(T+64, "B", 1)
        self.assertIsNone(current_club(f.m, f.idx, 11, rows))
        rows[0]["first_days"] += 1
        self.assertRaises(LoadError, current_club, f.m, f.idx, 11, rows)

    def test_score_can_reverse_order(self):
        self.m.write(0xc1000+60, "B", 100)
        self.m.write(STAFF-38, "h", 40)
        self.m.write(STAFF-44, "5h", 300, 500, 700, 40, 50)
        d = self.read()
        self.assertEqual(d.initial_skill, 20)
        self.assertEqual(d.candidate, d.teams[1].members[0])
        self.assertEqual(d.candidate.score, 26)

    def test_image_guard(self):
        from tools.medical_department import verify
        self.assertRaises(ValueError, verify, b"")

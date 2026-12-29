from datetime import date
from struct import pack, pack_into
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from src.fm2008 import PlayerDisciplineSnapshot
from src.fm2008.discipline_snapshot import read_queues, BUILD
from src.fm2008.loader import LoadError
from src.fm2008.suspension import TAGS, PlayerSuspensionSnapshot
from tools.discipline_review import review


class Memory(dict):
    def read(self, addr, n):
        return self.get(addr, b"")[:n]


class DisciplineSnapshotTests(TestCase):
    def setUp(self):
        m = self.mem = Memory()
        m[0x1B1FAB8] = pack("<I", 0x10000)
        m[0x10604] = pack("<I", 0x20000)
        m[0x20000] = pack("<I", 0x15FCF70)
        m[0x20010] = pack("<IIh", 0x15FD364, 0x30000, 1)
        m[0x20020] = pack("<IIh", 0x15FD3A0, 0x30004, 1)
        m[0x30000] = pack("<I", 0x40000)
        m[0x30004] = pack("<I", 0x50000)
        day = pack("<IhH", 0x154e4c0, 58, 2008)
        m[0x40000] = pack("<IIib3x", 0x1601258, 0x160124C, 1, 0)+day+pack("<Bxh", 2, 1)
        m[0x50000] = pack("<iI4x", 2, 0x60000)+day
        raw = bytearray(44)
        pack_into("<II", raw, 0, *TAGS)
        raw[20:28] = day
        m[0x60000] = bytes(raw)

    def test_queues(self):
        a, f = read_queues(self.mem, BUILD)
        self.assertEqual((a[0].person_key, a[0].state, a[0].adjustment), (1, 2, 1))
        self.assertEqual(f[0].person_key, 2)
        self.assertEqual(f[0].day, f[0].ban.start)
        self.assertRaises(LoadError, read_queues, self.mem, "other")

    def test_corrupt(self):
        for key in (0x20000, 0x20010, 0x20020, 0x40000, 0x60000):
            self.assertRaises(LoadError, read_queues, Memory({**self.mem, key: bytes(44)}), BUILD)

    def test_identity(self):
        m = self.mem
        person = 0x70000+236
        m[person+24] = pack("<I", 1)
        m[person+20] = pack("<I", 91)
        m[0x80004] = pack("<I", person)
        m[0x70000+216] = pack("<IIb", 0x15AAFDC, 0, 0)
        snap = SimpleNamespace(build=SimpleNamespace(name=BUILD), persons=(0, person, 0),
                               persons_vector=0x80000, validate=lambda mem: None)
        entity = SimpleNamespace(role="jogador", ptr=0x70000)
        idx = SimpleNamespace(snapshot=snap, search=lambda k, t: (entity,) if t=="jogador" else ())
        shot = PlayerSuspensionSnapshot(91, "A", "jogador", date(2008, 2, 28), 0, ())
        with patch.object(PlayerSuspensionSnapshot, "from_id", return_value=shot):
            row = PlayerDisciplineSnapshot.from_id(m, idx, 91)
            self.assertEqual((len(row.appeals), len(row.future)), (1, 0))
            m[person+24] = pack("<I", 9)
            self.assertRaises(LoadError, PlayerDisciplineSnapshot.from_id, m, idx, 91)

    def test_distinct_accumulator(self):
        rules = {str(k): dict(red_mode=0, red_base=1, bytes_8_15=[1]*6+[k, 0]) for k in (13, 15)}
        rows = [dict(id=k, rule=k, bookings=[dict(rule=k, red=2)],
                     ban=dict(reason_code=2, raw_8=k, reason_value=1, matches=n, raw_40=3))
                for k, n in [(13, 2), (15, 1)]]
        result = review(dict(rows=rows, rules=rules, issues=[], missing=[], added=[],
                             records=2, matched=2, booking_reads=2))
        self.assertEqual(result["different_from_base"], [13])
        self.assertTrue(result["same_observed_parameters"])

    def test_incident(self):
        from src.fm2008.discipline_snapshot import dismissal_path, appeal_score_delta
        self.assertEqual(dismissal_path(2, 1, 0, 1, 1), ("segundo_amarelo", 3))
        self.assertEqual(dismissal_path(0, 1, 1, 0, 1), ("vermelho_direto", 3))
        self.assertEqual(dismissal_path(1, 1, 1, 255, 1), ("vermelho_direto", 0))
        self.assertEqual(dismissal_path(0, 1, 1, 128, 0)[1], 0)
        self.assertIsNone(dismissal_path(1, 0, 1, 1, 0))
        self.assertEqual(appeal_score_delta(0), -6000)
        self.assertIsNone(appeal_score_delta(255))

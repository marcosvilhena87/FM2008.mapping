import unittest
from struct import pack

from tools.finished_match_injury import audit, decode_entry, select_event


class FinishedMatchInjuryTests(unittest.TestCase):
    def test_last_maximum_for_same_person(self):
        rows = [(7, 0, 1, 42), (8, 5, 2, 99), (7, 3, 6, 42), (7, 4, 1, 41)]
        raw = b"".join(pack("<8xiibb2x", *r) for r in rows)
        self.assertEqual(select_event(raw, 7), dict(index=2, related_slot=3,
                                                    raw_code=6, score=42))
        self.assertIsNone(select_event(raw, 9))

    def test_signed_threshold(self):
        for score in (-1, 0, 10):
            self.assertIsNone(select_event(pack("<8xiibb2x", 2, 0, 3, score), 2))
        for slot, expected in ((-1, None), (0, 0)):
            event = select_event(pack("<8xiibb2x", 2, slot, 3, 11), 2)
            self.assertEqual(event["related_slot"], expected)

    def test_transient_entry(self):
        self.assertEqual(decode_entry(pack("<4I", 55, 0, 33, 88)),
                         dict(player_ptr=55, type_index=0, team_ptr=33, related_person_ptr=88))

    def test_invalid_inputs(self):
        for buf in (bytes(19), bytes(2020)):
            with self.assertRaises(ValueError):
                select_event(buf, 0)
        with self.assertRaises(ValueError):
            decode_entry(bytes(20))
        with self.assertRaises(ValueError):
            audit(b"")

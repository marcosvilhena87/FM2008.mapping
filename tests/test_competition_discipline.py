from unittest import TestCase
from tools.competition_discipline import flags


class CompetitionTests(TestCase):
    def test_types(self):
        for national in (True, False):
            f = [flags(n, national) for n in range(256)]
            for field, expected in (("v88", [0, 1, 14]), ("v8c", [2, 3, 4, 5]), ("v90", [5])):
                self.assertEqual([i for i, row in enumerate(f) if row[field]], expected if national else [])
            self.assertEqual([i for i, row in enumerate(f) if row["vcc"]], [8, 23])
            self.assertEqual([i for i, row in enumerate(f) if row["d6d1a0"]], [26])

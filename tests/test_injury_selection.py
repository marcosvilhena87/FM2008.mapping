from dataclasses import replace
from struct import pack_into
import unittest

from src.fm2008.injury import SelectionFields
from src.fm2008.loader import LoadError
from tools.injury_selection import audit, bands, choose, duration, treatment_factor, weight


class SelectionTests(unittest.TestCase):
    def test_offsets(self):
        raw = bytearray(92)
        raw[57] = 7
        pack_into("<f", raw, 60, 2.5)
        raw[64:67] = bytes([65, 2, 1])
        raw[69:72] = bytes([3, 255, 12])
        self.assertEqual(SelectionFields.from_catalog(raw),
                         SelectionFields(7, 2.5, 65, 2, 1, 3, -1, 12))
        pack_into("<f", raw, 60, float("nan"))
        with self.assertRaises(LoadError):
            SelectionFields.from_catalog(raw)

    def test_thresholds(self):
        self.assertIsNone(bands(10, 0, 1, None))
        self.assertEqual(bands(11, 0, 1, None), (4, 5))
        self.assertIsNone(bands(34, 1, 0, lambda n: n-1))
        self.assertEqual(bands(35, 1, 1, lambda n: 0), (3, 3))
        self.assertEqual(bands(69, 1, 1, lambda n: 1), (4, 5))
        self.assertEqual(bands(70, 1, 1, lambda n: 0), (1, 2))
        self.assertEqual(bands(70, 1, 0, lambda n: 0), (4, 4))

    def test_weights(self):
        f = SelectionFields(2, 10, 60, 0, 1, 3, 20, 30)
        args = (2, (3, 3), True, 15, 15, 29)
        self.assertAlmostEqual(weight(76, f, *args, previous=True), 4.6)
        self.assertEqual(weight(77, f, *args), 0)
        self.assertEqual(weight(83, f, *args), 0)
        self.assertEqual(weight(84, replace(f, flag_65=3), *args), 0)
        self.assertAlmostEqual(weight(84, f, -1, (1, 5), False, 0, 0, 28), .6)
        self.assertEqual(weight(84, f, -2, (1, 5), False, 0, 0, 28), 0)

    def test_strict_limit(self):
        self.assertEqual(choose([(2, 1), (0, 1)], lambda n: n//2), 0)
        self.assertEqual(choose([], None), -1)

    def test_factor(self):
        self.assertEqual(treatment_factor(0, 0), 99)
        self.assertEqual(treatment_factor(101, 12), 70)
        self.assertEqual(treatment_factor(200, 20), 1)

    def test_recovery(self):
        self.assertEqual(duration(21, 10, 70, 1), (23, 28))
        self.assertEqual(duration(21, 10, 70, 2, 3), (26, 31))
        self.assertEqual(duration(21, 10, 70, 4), (23, 28))
        self.assertEqual(duration(21, 10, 70, 8), (28, 28))

    def test_archive(self):
        r = dict(raw_20_24=[0, 1, 0, 1, 0], mode_23=1, first_days=23,
                 duration_days=28, start="2007-02-07", first_date="2007-03-02",
                 projected_end="2007-03-07", remaining_calendar_days=2,
                 type_ranges=[[21, 10]], type_key=42)
        p = dict(date="2007-03-05", player_id=1, injuries=[r])
        data = dict(summary=dict(build="v8_0_2v1", records=1, errors=0),
                    errors=[], players=[p])
        self.assertEqual(audit(data)["groups"]["1/1"]["compatible"], 1)
        r["type_ranges"] = [[100, 10]]
        self.assertEqual(audit(data)["mismatches"], [1])

    def test_observed_fields(self):
        from tools.injury_selection import observed_fields
        def row(origin, days, band):
            return dict(type_key=84 if not band else 13, raw_20_24=[0, origin],
                        duration_days=days, selection=dict(band_69=band, flag_65=1,
                                                          category_57=1, base_60=band))
        data = dict(players=[dict(injuries=[row(0, 341, 0), row(0, 313, 1),
                                            row(1, 80, 1), row(2, 60, 1), {}])])
        result = observed_fields(data)
        self.assertEqual(result["missing"], 1)
        self.assertEqual(result["match_filter_conflicts"], [])
        self.assertEqual(result["by_band"][1]["median_days_origins_1_2"], 70)
        self.assertEqual(result["by_band"][1]["types"], [13])
        self.assertIsNone(result["by_band"][0]["median_days_origins_1_2"])
        data["players"][0]["injuries"].append(row(1, 341, 0))
        self.assertEqual(observed_fields(data)["match_filter_conflicts"], [84])

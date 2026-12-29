from datetime import date
import unittest
from tools.coownership_generation import scenario


class GenerationTest(unittest.TestCase):
    def test_branches(self):
        for age, year, result in [(16, 1900, 29), (17, 2010, 30), (20, 2010, 30),
                                  (21, 2009, 29), (28, 2009, 29), (29, None, 29),
                                  (34, None, 29), (35, 2008, 29)]:
            _, before, after = scenario(date(1900, 1, 1), age, date(2007, 7, 13),
                                        date(2009, 6, 30))
            self.assertEqual(before and before.year, year)
            self.assertEqual(after, date(2010, 6, result))

    def test_explicit(self):
        end = date(2012, 6, 30)
        self.assertEqual(scenario(end, 16, date(2007, 7, 13), date(2009, 6, 30)),
                         ("explicito", end, end))

    def test_distinct_draws(self):
        self.assertIsNone(scenario(date(1900, 1, 1), 29, date(2007, 7, 13),
                                   date(2008, 6, 30))[2])

import unittest
from datetime import date, timedelta
from tools.coownership_dates import normalize, inverse, audit


class DatesTest(unittest.TestCase):
    def test_signed_threshold(self):
        r = date(2009, 6, 30)
        for days in (-731, -50, -1, 0, 49, 50, 51, 364, 365):
            end = r + timedelta(days=days)
            result = normalize(end, r)
            self.assertEqual(result, date(2010, 6, 29) if days < 50 else end)
            self.assertEqual(normalize(end, r, loan=True), end)
            self.assertEqual(normalize(result, r), result)
        self.assertEqual(inverse(r, r), "incompativel")
        self.assertEqual(inverse(date(2010, 6, 29), r), "ambiguo")
        self.assertEqual(inverse(date(2010, 6, 30), r), "preservado")

    def test_leap(self):
        r = date(2007, 6, 30)
        self.assertEqual(normalize(r, r), date(2008, 6, 28))

    def test_originals(self):
        info = dict(slot=0, person_key=10, reference_date="2009-06-30")
        pair = [dict(club_id=i, name=str(i), start="2007-07-01", end=end,
                     flag60=1, raw_68_71=[0, 1, 100, 0])
                for i, end in enumerate(("2010-06-29", "2010-06-30"), 1)]
        case = dict(player_id=3, name="A", game_date="2007-07-13", person_key=10,
                    info=info, contracts=pair, status="registro_e_par_confirmados",
                    roster_contract_index=0, current_club=1, end_minus_reference_days=[364,365])
        data = dict(build="v8_0_2v1", cases=[case], records=[info], count=1)
        original = dict(player_id=3, club_id=1, end="2009-06-30")
        self.assertEqual(audit(data)["summary"]["original_checks"], {})
        self.assertEqual(audit(data, [original, dict(original, club_id=2)])["summary"]
                         ["original_checks"], {"ajustado": 1, "divergente": 1})
        self.assertRaises(ValueError, audit, data, [original, original])
        self.assertRaises(ValueError, audit, data, [dict(original, club_id=42)])
        case["end_minus_reference_days"][0] = 365
        self.assertRaises(ValueError, audit, data)

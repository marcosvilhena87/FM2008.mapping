import io
import json
import unittest
from unittest.mock import patch

from tools.medical_timeline import audit_context, watch, LoadError


class TimelineTests(unittest.TestCase):
    def test_group(self):
        rows = [dict(player_id=i, club=i, start="2007-01-10", best=None,
                     club_model=dict(rep=r, factor=f), factors=[k])
                for i, r, f, k in [(1, 1000, 95, 70), (2, 6000, 70, 70)]]
        data = {"rows": rows, "global": {"factor": 95, "raw": 50},
                "counts": {"sem_candidato_local": 2}}
        result = audit_context(data, 10)
        self.assertEqual((result["missing"], result["same_day"]), (1, 1))
        rows[1]["club_model"]["factor"] = 55
        with self.assertRaises(ValueError):
            audit_context(data, 10)

    @patch("tools.medical_timeline.sleep")
    @patch("tools.medical_timeline.monotonic")
    @patch("tools.medical_timeline.sample")
    def test_changes_and_gaps(self, sample, clock, sleep):
        clock.side_effect = [0]+[n for n in range(5) for _ in range(3)]+[5]
        sample.side_effect = [{"factor": 95}, {"factor": 95}, LoadError("fail"),
                              {"factor": 95}, {"factor": 70}]
        stream = io.StringIO()
        totals = watch(None, None, 5, .1, stream)
        self.assertEqual(totals, dict(accepted=4, rejected=1, events=4))
        self.assertEqual([json.loads(x)["ms"] for x in stream.getvalue().splitlines()],
                         [0, 2000, 3000, 4000])

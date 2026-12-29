import unittest
from unittest.mock import patch, Mock
from contextlib import redirect_stdout
from io import StringIO
from tools import ban_timeline as bt


class TestTimeline(unittest.TestCase):
    def test_headers(self):
        snap = Mock(headers=[(100, 200, 5)], persons_vector=200)
        with patch.object(bt, "header", return_value=(300, 6)):
            self.assertEqual(bt.changed_headers(None, snap),
                [dict(table="persons", before=5, after=6, relocated=True)])

    def test_rebuild(self):
        identity = (7200117, 100, 3920, "jogador", "jogador")
        entries = [(Mock(), i, identity) for i in range(2)]
        entries.append((Mock(), 2, (7200117, 101, 3920, "jogador", "jogador")))
        with patch.object(bt.Reader, "load_index", side_effect=entries), \
             patch.object(bt, "read_game_date", return_value=1), \
             patch.object(bt, "changed_headers", return_value=[dict(table="persons")]), \
             patch.object(bt.PlayerDisciplineAvailability, "from_id",
                          return_value=Mock(day=1, player_id=7200117)) as capture:
            reader = bt.Reader(None, "", 0, 7200117)
            reader()
            capture.assert_called_once_with(None, 1, 7200117)
            with self.assertRaises(bt.SessionChanged):
                reader()
            self.assertEqual(reader.index, 1)

    def test_stop(self):
        with redirect_stdout(StringIO()):
            result = bt.monitor(Mock(pending=[], side_effect=bt.LoadError("falha")), StringIO(),
                                10, 100, wait=lambda _: None)
            self.assertEqual(result["rejected"], 8)
            self.assertEqual(result["events"], 0)
            self.assertIn("stopped", result)
            result = bt.monitor(Mock(side_effect=KeyboardInterrupt), StringIO(), 10, 100)
            self.assertEqual(result["stopped"], "interrompido")

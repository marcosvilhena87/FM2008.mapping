import io
import json
import unittest
from contextlib import redirect_stdout
from struct import pack
from unittest.mock import patch, Mock
from tools import club_ban_probe as p


class ClubBan(unittest.TestCase):
    def test_fingerprints(self):
        for name in p.PANELS:
            a, *b = p.tables(name)
            data = pack("<I12xIII", a, *b)
            groups, size = p.panels([(4096, data[:11]), (4107, data[11:])])
            self.assertEqual(groups[name], {4096})
            self.assertEqual(size, 28)
            self.assertFalse(p.panels([(4096,data[:11]),(4108,data[11:])])[0][name])
            self.assertFalse(p.panels([(4096,data[:-4]+bytes(4))])[0][name])

    def test_unknown_build(self):
        with self.assertRaises(ValueError):
            p.verify(b"wrong")

    def test_transition(self):
        before = dict(date="2007-06-01", player=7200117, expired=1, present=True,
                      rows=[dict(scope=26, end="2007-05-31")])
        after = dict(before, present=False, expired=0, rows=[])
        reader = Mock(side_effect=[before, before, before, after, after], rebuilds=0)
        reader.src.blocks.return_value = []
        clock = [32.808007]
        out = io.StringIO()
        def advance(_):
            clock[0] += .251924
        with patch.object(p, "sample", lambda x:x), patch.object(p, "roster", return_value={}), \
             patch.object(p, "monotonic", lambda:clock[0]), patch.object(p, "sleep", advance), \
             patch("builtins.input", return_value=""), redirect_stdout(io.StringIO()):
            p.run(reader, ["clube", "elenco"], .4, out)
        events = [json.loads(line) for line in out.getvalue().splitlines()]
        changes = [x for x in events if "previous_begin" in x]
        self.assertEqual(len(changes), 1)
        self.assertEqual(changes[0]["phase"], "clube")
        self.assertFalse(changes[0]["state"]["present"])
        self.assertEqual(events[-1]["point"], "apos_varredura")
        self.assertFalse(p.baseline(after))

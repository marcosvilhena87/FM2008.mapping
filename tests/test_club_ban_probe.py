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
        with patch.object(p, "sample", lambda x:x), patch.object(p, "roster", return_value={"members":[]}), \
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

    def test_virtual(self):
        base, team = 0x20000, 0x30000
        index = Mock(hybrid_players={}, snapshot=Mock(persons=(base+44, 0), persons_vector=0x40000))
        data = {base:0x15B0E64, base+4:0x15B10B0, base+12:team, base+64:123, 0x40000:base+44}
        for i, tag in enumerate(next(k for k,v in p.PERSON_TABLES.items() if v=="VIRTUAL_PLAYER")):
            data[base+44+4*i] = tag
        with patch.object(p, "word", side_effect=lambda _, addr:data[addr]):
            for ptr in [base, base+44]:
                self.assertEqual(p.classify(None,index,ptr,team), ("virtual",123))
            self.assertIsNone(p.classify(None,index,base,team+4)[1])
            index.snapshot.persons = (0, base+44)
            data[0x40004] = base+44
            diag = {}
            self.assertEqual(p.classify(None,index,base,team,diag), ("virtual_tail",123))
            self.assertTrue(diag["is_tail"])
            self.assertEqual(diag["failed"], [])
            data[0x40004] = 0
            self.assertIsNone(p.classify(None,index,base,team,diag)[1])
            self.assertEqual(diag["failed"], ["live_slot"])
            index.snapshot.persons = (base+44, base+44)
            self.assertIsNone(p.classify(None,index,base,team,diag)[1])
            self.assertEqual(diag["failed"], ["unique_person"])
            index.snapshot.persons = (base+44, 0)
            data[0x40000] = 0
            self.assertIsNone(p.classify(None,index,base,team)[1])

    def test_delta(self):
        first = [dict(kind="indexed", id=i) for i in range(3)]
        extra = [dict(kind="virtual", id=i) for i in range(3,23)]
        d = p.delta(dict(members=first), dict(members=extra+first[::-1]))
        self.assertEqual(len(d["added"]),20)
        self.assertFalse(d["gone"])

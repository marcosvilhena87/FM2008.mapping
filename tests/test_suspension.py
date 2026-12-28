from datetime import date
from struct import pack_into, pack
from types import SimpleNamespace
from unittest import TestCase
from src.fm2008 import PlayerSuspensionSnapshot
from src.fm2008.loader import LoadError
from src.fm2008.suspension import TAGS, _read_list, decode_ban, _competition


def sample(total=3, served=1, days=-1, reason=0):
    raw = bytearray(44)
    pack_into("<II", raw, 0, *TAGS)
    pack_into("<bb", raw, 9, total, served)
    pack_into("<hbxh", raw, 12, days, reason, 5)
    pack_into("<IhH", raw, 20, 0x154e4c0, 58, 2008)
    pack_into("<ib", raw, 28, 0, 10)
    return raw


class Memory(dict):
    def read(self, addr, size):
        return self[addr][:size]


class BanTests(TestCase):
    def test_cards(self):
        b = decode_ban(sample())
        self.assertEqual((b.reason, b.reason_value, b.remaining), ("cartoes_amarelos", 5, 2))
        self.assertIsNone(b.calculated_end)
        self.assertEqual(decode_ban(sample(reason=2)).reason, "expulsao")
        self.assertEqual(decode_ban(sample(reason=99)).reason, "desconhecido")
        self.assertIsNone(decode_ban(sample(served=4)).remaining)

    def test_calendar(self):
        b = decode_ban(sample(-1, 0, 2, -1))
        self.assertEqual(b.calculated_end, date(2008, 3, 1))
        self.assertIsNone(b.remaining)
        self.assertEqual(decode_ban(sample(days=4)).mode, "misto")
        raw = sample()
        pack_into("<h", raw, 24, 366)
        with self.assertRaises(LoadError):
            decode_ban(raw)

    def test_rejections(self):
        for raw in (sample()[:-1], bytes(44)):
            with self.assertRaises(LoadError):
                decode_ban(raw)
        for build in ("other", "v8_0_0"):
            with self.assertRaises(LoadError):
                PlayerSuspensionSnapshot.from_id(None, SimpleNamespace(
                    snapshot=SimpleNamespace(build=SimpleNamespace(name=build))), 1)

    def test_list(self):
        m = Memory({0x2001c: pack("<I", 0x30000), 0x30000: pack("<I", 0x40004),
                    0x40004: pack("<I", TAGS[1]), 0x40000: sample()})
        self.assertEqual(_read_list(m, None, 0x20000, 1, 0x10000)[0].view_offset, 4)
        m[0x30004] = m[0x30000]
        with self.assertRaises(LoadError):
            _read_list(m, None, 0x20000, 2, 0x10000)
        pack_into("<I", m[0x40000], 36, 0x50000)
        m[0x50000] = bytearray(68)
        with self.assertRaises(LoadError):
            _read_list(m, None, 0x20000, 1, 0x10000)
        pack_into("<IIIhH", m[0x50000], 0, 0x129acac, 0x129aca0, 0x154e4c0, 58, 2008)
        idx = SimpleNamespace(snapshot=None)
        self.assertTrue(_read_list(m, idx, 0x20000, 1, 0x10000)[0].fixture.same_day)

    def test_competition(self):
        raw = sample()
        raw[32] = 1
        m = Memory({k: pack("<I", v) for k, v in [
            (0x1b1ece4, 0x20000), (0x20004, 0x30000), (0x20018, 0),
            (0x30008, 1), (0x30004, 0x40000), (0x40000, 0x50000),
            (0x60000, 0x50000), (0x50014, 444), (0x50018, 0)]})
        e = SimpleNamespace(slot=0, id=444, name="Liga")
        idx = SimpleNamespace(snapshot=SimpleNamespace(leagues_vector=0x60000),
                              resolve=lambda p, k: (e,))
        self.assertEqual(_competition(m, idx, decode_ban(raw)), (444, "Liga"))
        m[0x50014] = bytes(4)
        with self.assertRaises(LoadError):
            _competition(m, idx, decode_ban(raw))

    def test_coverage(self):
        from unittest.mock import patch
        from tools.suspension_probe import report
        from src.fm2008.injury import BUILD
        ids = [736495, 22006061] + list(range(1, 7225))
        players = [SimpleNamespace(kind="jogador", id=k, ptr=100000+i*1024, slot=i)
                   for i, k in enumerate(ids)]
        by_id = {e.id: e for e in players}
        persons = [e.ptr+236 for e in players] + [0]
        snap = SimpleNamespace(build=SimpleNamespace(name=BUILD), persons=persons,
                               persons_vector=0x10000, validate=lambda mem: None)
        index = SimpleNamespace(entities=players, snapshot=snap, issues=[], unmapped_players=[],
                                hybrid_players={}, search=lambda k, kind: (by_id[k],))
        today = date(2007, 3, 8)
        ban = decode_ban(sample())

        def read(source, idx, key):
            i = by_id[key].slot
            return PlayerSuspensionSnapshot(key, "A", "jogador", today,
                int(i < 2 or 59 <= i < 436), (ban,) if i < 59 else ())

        with patch.object(PlayerSuspensionSnapshot, "from_id", read), \
                patch("tools.suspension_probe.read_game_date", return_value=today), \
                patch("tools.suspension_probe.word", lambda m, a: persons[(a-0x10000)//4]):
            result = report(None, index)
        self.assertTrue(result["summary"]["baseline_match"])
        self.assertEqual(len(result["players"]), 59)

    def test_nation_scope(self):
        from tools.suspension_context import nation
        self.assertEqual(decode_ban(sample(-1, 0, 20, -1)).reason, "nao_especificado")
        m = Memory({k: pack("<I", v) for k, v in [
            (0x1b1ed00, 0x20000), (0x20004, 0x30000), (0x20018, 0),
            (0x30008, 229), (0x30004, 0x40000), (0x40000+4*189, 0x50000),
            (0x50014, 123), (0x50018, 189)]})
        idx = SimpleNamespace(resolve=lambda p, k: (SimpleNamespace(id=123, name="A"),))
        self.assertEqual(nation(m, idx, 189)["id"], 123)
        m[0x50018] = bytes(4)
        with self.assertRaises(LoadError):
            nation(m, idx, 189)

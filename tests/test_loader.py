"""Memória sintética independente das tabelas do carregador."""

import ctypes as C
import os
import sys
import unittest
from struct import pack

from src.fm2008.loader import load, identify, LoadError, AmbiguousList
from src.fm2008.windows import select_pid, version_info, GameMemory, Region

# versão, build, jogadores, marcador das equipes, tipo de técnico
CASES = [
    ("8.0", 44497, 39714916, 22395148, 22501220),
    ("8.0.1", 48774, 28339108, 22553468, 22661292),
    ("8.0.2", 52395, 28437836, 22634204, 22742756),
    ("8.0.2", 52512, 28437836, 22634204, 22742772),
]


class Fixture:
    def __init__(self, case=CASES[-1]):
        self.version, self.private, self.player_addr, m, staff = case
        self.records = {}
        self.put(self.player_addr, 0x30000, 2)
        self.put(0x30000, 0x50000, 0x51000)
        self.zone = pack("<8I", m, 0, m, 0x20000, m + 4724, 0x21000, m - 8, 0x22000)
        self.put(0x20000, m + 3920, 0x31000, 1)
        self.put(0x21000, m + 5224, 0x32000, 1)
        self.put(0x22000, m + 8076, 0x33000, 6)
        self.put(0x31000, 0x53000)
        self.put(0x32000, 0x54000)
        self.put(0x33000, 0, 0x40000, 0x41000, 0x42000, 0x43000, 0x40000)
        extra = {
            44497: (22721572, 22491308),
            48774: (22882132, 22651372),
            52395: (22977756, 22732836),
            52512: (22977772, 22732852),
        }
        self.put(0x40000, staff)
        self.put(0x41000, 1)
        self.put(0x42000, extra[self.private][0])
        self.put(0x43000, extra[self.private][1])

    def put(self, addr, *nums):
        for i, n in enumerate(nums):
            self.records[addr + i * 4] = pack("<I", n)

    def blocks(self):
        # Marcador partido no meio de dois blocos consecutivos.
        yield 0x10000, self.zone[:10]
        yield 0x1000A, self.zone[10:]

    def read(self, addr, size):
        if 0x10000 <= addr < 0x10000 + len(self.zone):
            return self.zone[addr - 0x10000 : addr - 0x10000 + size]
        try:
            return b"".join(self.records[a] for a in range(addr, addr + size, 4))
        except KeyError as e:
            raise OSError("endereço ausente") from e


class LoaderTests(unittest.TestCase):
    def test_four_builds(self):
        for case in CASES:
            with self.subTest(build=case[1]):
                mem = Fixture(case)
                events = []
                data = load(mem, *case[:2], lambda n, k: events.append((n, k)))
                self.assertEqual(data.staff_indices, (1, 3, 4))
                self.assertEqual(data.teams, (0x53000,))
                self.assertEqual(data.leagues, (0x54000,))
                self.assertEqual(data.players, (0x50000, 0x51000))
                self.assertEqual(
                    events,
                    list(enumerate(("teams", "leagues", "players", "persons"), 1)),
                )

    def test_version(self):
        self.assertEqual(identify("8.0.0", 44497).name, "v8_0_0")
        for key in [("8.0.1", 52512), ("8.0.2", 0), ("9.0", 52512)]:
            with self.assertRaises(LoadError):
                load(None, *key)

    def test_process(self):
        title = "Football Manager 2008 - partida"
        self.assertEqual(select_pid([(1, "outro"), (2, title), (2, title)]), 2)
        for windows in [[], [(0, title)], [(1, title), (2, title)]]:
            with self.assertRaises(LoadError):
                select_pid(windows)

    def test_missing_or_corrupt(self):
        for addr, value in [
            (0x21000, 0),
            (0x20004, 0),
            (0x22008, 2_000_001),
            (28437840, 0),
            (0x31000, 0),
        ]:
            with self.subTest(addr=addr):
                mem = Fixture()
                mem.put(addr, value)
                with self.assertRaises(LoadError):
                    load(mem, mem.version, mem.private)

    def test_ambiguous(self):
        mem = Fixture()
        mem.zone += pack("<II", 22634204, 0x24000)
        mem.put(0x24000, 22638124, 0x31000, 1)
        with self.assertRaises(AmbiguousList):
            load(mem, mem.version, mem.private)

    def test_short_read(self):
        mem = Fixture()
        mem.records[0x30004] = b""
        with self.assertRaisesRegex(LoadError, "incompleta"):
            load(mem, mem.version, mem.private)

    def test_reload(self):
        mem = Fixture()
        events = []

        def change(step, name):
            events.append(step)
            mem.put(mem.player_addr + 4, 1)

        with self.assertRaisesRegex(LoadError, "mudou"):
            load(mem, mem.version, mem.private, change)
        self.assertEqual(events, [1, 2, 3])
        self.assertEqual(len(load(mem, mem.version, mem.private).players), 1)


@unittest.skipUnless(os.name == "nt", "requer Windows")
class NativeTests(unittest.TestCase):
    def test_version_resource(self):
        version, part = version_info(sys.executable)
        self.assertTrue(version.startswith(str(sys.version_info.major) + "."))
        self.assertIsInstance(part, int)

    def test_local_buffer(self):
        kernel = C.WinDLL("kernel32", use_last_error=True)
        kernel.GetCurrentProcess.restype = C.c_void_p
        memory = GameMemory(kernel, kernel.GetCurrentProcess())
        buf = C.create_string_buffer(b"teste")
        self.assertEqual(memory.read(C.addressof(buf), 5), b"teste")
        region = Region()
        self.assertTrue(
            memory._query(
                memory.handle, C.addressof(buf), C.byref(region), C.sizeof(region)
            )
        )
        self.assertEqual(region.state, 0x1000)

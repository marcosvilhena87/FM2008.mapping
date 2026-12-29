"""Cenários sintéticos: não equivalem à homologação FIFA nas outras builds."""
from struct import pack
from unittest import TestCase
from unittest.mock import patch

from test_loader import CASES
from src.fm2008.loader import LoadError, Snapshot, identify
from src.fm2008.search import Entity, Index
from tools.fifa_probe import probe


class RankingMemory:
    def __init__(self, case):
        self.data = {}
        self.segments = []
        nations = tuple(0x40000+0x100*i for i in range(12))
        entries = tuple(Entity("nacao", 100+i, p, i, f"Pais {i}")
                        for i, p in enumerate(nations))
        snapshot = Snapshot(identify(*case[:2]), (), (), (), (), (),
                            nations=nations+(0,), nations_vector=0x30000)
        self.index = Index(entries, snapshot=snapshot)
        for e in entries:
            self.put(0x30000+4*e.slot, pack("<I", e.ptr))
            self.put(e.ptr+20, pack("<I", e.id))

    def put(self, addr, data):
        self.data.update(enumerate(data, addr))

    def table(self, addr, *, conflict=False, bad_prefix=False):
        # Saltos legítimos no catálogo; primeiro slot pode ser discrepante.
        slots = (0, 1, 3, 4, 5, 6, 7, 8, 10, 11)
        raw = b"".join(pack("<HIHI", 2 if i == 0 and bad_prefix else slot,
                           100+slot, i+1, 1200-10*i+(1 if conflict and i == 4 else 0))
                       for i, slot in enumerate(slots))
        # Padrão dividido na fronteira de dois blocos consecutivos.
        self.put(addr, raw)
        self.segments.extend(((addr, 17), (addr+17, len(raw)-17)))

    def read(self, addr, size):
        try:
            return bytes(self.data[addr+i] for i in range(size))
        except KeyError as e:
            raise OSError("inacessível") from e

    def blocks(self):
        for addr, size in sorted(self.segments):
            yield addr, self.read(addr, size)


class FifaProbeTests(TestCase):
    def test_discovery_copies_and_rejected_slot_all_builds(self):
        for case in CASES:
            with self.subTest(build=case[1]):
                mem = RankingMemory(case)
                mem.table(0x80000, bad_prefix=True)
                mem.table(0x90000, conflict=True)
                result = probe(mem, mem.index)
                self.assertEqual([s["count"] for s in result["segments"]], [9, 10])
                first = result["segments"][0]
                self.assertEqual(first["start"], 0x8000c)
                self.assertEqual(first["boundaries"][0]["reason"], "slot_divergente")
                self.assertEqual(first["boundaries"][0]["rejected"]["id"], 100)
                self.assertEqual(result["conflicts"], [
                    {"id": 105, "values": [(5, 1160), (5, 1161)]}])
                self.assertIsNone(result["authoritative_table"])
                self.assertFalse(result["homologated"])

    def test_short_false_signature_and_disjoint_blocks(self):
        mem = RankingMemory(CASES[2])
        raw = pack("<HIHI", 3, 103, 1, 1648)
        mem.put(0x80000, raw)
        mem.segments.append((0x80000, len(raw)))
        # Não juntar blocos separados por um byte.
        mem.put(0x90000, raw[:3])
        mem.put(0x90004, raw[3:])
        mem.segments.extend(((0x90000, 3), (0x90004, 9)))
        result = probe(mem, mem.index, anchor_ids=[103, 104])
        self.assertEqual(result["seed_count"], 1)
        self.assertEqual(result["segments"], [])

    def test_stale_vector_rejected(self):
        mem = RankingMemory(CASES[2])
        mem.table(0x80000)
        mem.put(0x30000+4*3, pack("<I", 0x40000))
        with self.assertRaises(LoadError):
            probe(mem, mem.index)

    def test_changed_record_rejected(self):
        mem = RankingMemory(CASES[2])
        mem.table(0x80000)
        original = mem.read
        reads = 0

        def read(addr, size):
            nonlocal reads
            data = original(addr, size)
            if addr == 0x80000 and size == 12:
                reads += 1
                if reads >= 3:
                    return data[:-1]+b"\xff"
            return data

        with patch.object(mem, "read", side_effect=read):
            with self.assertRaises(LoadError):
                probe(mem, mem.index)

    def test_anchor_validation(self):
        mem = RankingMemory(CASES[2])
        with self.assertRaises(ValueError):
            probe(mem, mem.index, anchor_ids=[9999])

    def test_pointer_table_unsorted_and_copies_all_builds(self):
        for case in CASES:
            with self.subTest(build=case[1]):
                mem = RankingMemory(case)
                mem.table(0x80000)
                slots = (11, 0, 3, 1, 4, 10, 5, 8, 6, 7)
                logical = (0, 1, 3, 4, 5, 6, 7, 8, 10, 11)
                raw = b""
                for slot in slots:
                    i = logical.index(slot)
                    ptr = mem.index.at("nacao", slot).ptr
                    raw += pack("<IHI", ptr, i+1, 1200-10*i) + bytes(14)
                mem.put(0x90000, raw)
                mem.segments.extend(((0x90000, 31), (0x9001f, len(raw)-31)))
                result = probe(mem, mem.index)
                self.assertEqual([(s["kind"], s["stride"], s["count"])
                                  for s in result["segments"]],
                                 [("ID", 12, 10), ("PTR", 24, 10)])
                self.assertEqual(result["country_count"], 10)
                self.assertEqual(result["positive_rank_count"], 10)
                self.assertEqual(result["conflicts"], [])

    def test_reports_rejected_seeds_and_rank_limit(self):
        mem = RankingMemory(CASES[2])
        raw = pack("<HIHI", 3, 103, 100, 1648)
        mem.put(0x80000, raw)
        mem.segments.append((0x80000, len(raw)))
        result = probe(mem, mem.index, anchor_ids=[103, 104])
        self.assertEqual(result["seed_outcomes"], [
            {"kind": "ID", "reason": "ranking_fora_da_faixa", "count": 1}])
        self.assertEqual(result["rejected_examples"][0]["observed"]["rank"], 100)
        self.assertEqual(result["segments"], [])

    def test_automatic_ignores_dense_zero_rank_seeds(self):
        for case in CASES:
            with self.subTest(build=case[1]):
                mem = RankingMemory(case)
                mem.table(0x80000)
                raw = pack("<HIHI", 0, 100, 0, 0) * 4100
                mem.put(0xa0000, raw)
                mem.segments.append((0xa0000, len(raw)))
                result = probe(mem, mem.index)
                self.assertEqual(result["seed_policy"], "automatic_positive_neighbor")
                self.assertEqual(result["country_count"], 10)
                self.assertLess(result["seed_count"], 100)
                with self.assertRaisesRegex(LoadError, "Excesso de sementes"):
                    probe(mem, mem.index, anchor_ids=[100, 103])

    def test_ptr_only_ignores_id_candidates(self):
        mem = RankingMemory(CASES[2])
        mem.table(0x80000)
        raw = b"".join(pack("<IHI", mem.index.at("nacao", i).ptr,
                            i+1, 1000-i)+bytes(14) for i in range(10))
        mem.put(0x90000, raw)
        mem.segments.append((0x90000, len(raw)))
        result = probe(mem, mem.index, kind="PTR")
        self.assertEqual(result["stride_candidates"], {"PTR": 24})
        self.assertEqual([(s["kind"], s["count"]) for s in result["segments"]],
                         [("PTR", 10)])
        self.assertFalse(result["homologated"])

import unittest
import struct
from tools.coownership_classification import fields, juvenile, decode_list


class ClassificationTests(unittest.TestCase):
    def test_variable_stride(self):
        data = bytearray([2])
        for n in (1, 0):
            block = bytearray(65+5*n)
            block[1] = 5 if n else 1
            block[24] = n
            base = 26+5*n
            struct.pack_into("<i", block, base+9, 103+n)
            for rel in (13, 28):
                struct.pack_into("<HH", block, base+rel, 0, 1900)
            data.extend(block)
        records = decode_list(data, 0x475, order="<", count=2)
        result = fields(data, 0, records)
        self.assertEqual([(r["type58"], r["wage_raw"]) for r in result], [(5,104),(1,103)])
        with self.assertRaises(ValueError):
            fields(data[:-1], 0, records)
        records[1]["owner_ref"] = 1
        with self.assertRaises(ValueError):
            fields(data, 0, records)

    def test_scenario(self):
        for age, wage, expected in [(16,89,False),(17,89,True),(18,103,True),
                                    (18,125,False),(19,89,False),(18,0,False)]:
            self.assertEqual(juvenile(age,wage,"2010-06-30",125),expected)
        self.assertTrue(juvenile(18,0,"1900-01-01",125))

    def test_italy(self):
        from tools.coownership_types import italy
        class Memory:
            def read(self, address, size):
                return {65536:0x15aa73c,65556:776,66036:123,0x1b1ede4:1,
                        65996:70000,70040:80000,80092:90000,90000:0x16594b4,
                        90081:0x1112}[address].to_bytes(size,"little")
        self.assertEqual(italy(Memory(),[65536]),dict(nation=776,raw500=123,
                         state="ITA_TRANSFER_RULES",age51=18,age52=17))

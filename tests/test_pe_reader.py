import os
import unittest
from struct import pack_into

from tools.pe_reader import Directory, PEError, PEReader


def sample(plus=False):
    data = bytearray(0x410)
    data[:2] = b'MZ'
    pack_into('<I', data, 60, 0x80)
    data[128:132] = b'PE\0\0'
    size = 240 if plus else 224
    pack_into('<HH12xHH', data, 132, 0x8664 if plus else 332, 1, size, 2)
    opt = 152
    pack_into('<H', data, opt, 0x20B if plus else 0x10B)
    pack_into('<I', data, opt + 16, 0x1001)
    if plus:
        pack_into('<Q', data, opt + 24, 0x140000000)
    else:
        pack_into('<I', data, opt + 28, 0x400000)
    pack_into('<II', data, opt + 32, 4096, 512)
    pack_into('<II', data, opt + 56, 8192, 512)
    table = opt + size - 128
    pack_into('<I', data, table - 4, 16)
    pack_into('<II', data, table + 32, 0x400, 16)
    pack_into('<II', data, table + 112, 0x1008, 72)
    pack_into('<8sIIII', data, opt + size, b'.text', 768, 4096, 512, 512)
    data[512:516] = b'test'
    return data


class PETests(unittest.TestCase):
    def test_formats(self):
        for plus in (False, True):
            p = PEReader(sample(plus))
            self.assertEqual(p.image_base, 0x140000000 if plus else 0x400000)
            self.assertEqual(p.entry_point_rva, 0x1001)
            self.assertEqual(p.directory_offset(p.CLI), 520)
            self.assertEqual(p.directory_offset(p.SECURITY), 1024)
            self.assertIsNone(p.directory_offset(0))
            self.assertIsNone(p.directory_offset(16))

    def test_mapping(self):
        p = PEReader(sample())
        self.assertEqual(p.read_rva(0, 2), b'MZ')
        self.assertEqual(p.read_rva(4096, 4), b'test')
        self.assertEqual(p.rva_to_offset(0x11ff), 1023)
        for args in [(-1,), (0, 0), (511, 2), (512,), (0x11ff, 2), (0x1200,)]:
            with self.assertRaises(PEError):
                p.rva_to_offset(*args)

    def test_truncation(self):
        data = sample()
        for length in range(1024):
            with self.assertRaises(PEError):
                PEReader(data[:length])

    def test_bad_headers(self):
        for offset, fmt, value in [(0, 'H', 0), (128, 'I', 0), (152, 'H', 0),
                                   (148, 'H', 64), (244, 'I', 17),
                                   (212, 'I', 400), (396, 'I', 1)]:
            data = sample()
            pack_into('<' + fmt, data, offset, value)
            with self.assertRaises(PEError):
                PEReader(data)

    def test_overlap(self):
        data = sample()
        pack_into('<H', data, 134, 2)
        data[416:456] = data[376:416]
        pack_into('<I', data, 432, 0)
        with self.assertRaises(PEError):
            PEReader(data)

    def test_directory_limits(self):
        data = sample()
        pack_into('<II', data, 360, 0x11ff, 2)
        p = PEReader(data[:-1])
        for index in (-1, p.SECURITY, p.CLI):
            with self.assertRaises(PEError):
                p.directory_offset(index)

    @unittest.skipUnless(os.getenv('FMRTE_EXE'), 'Defina FMRTE_EXE')
    def test_fmrte(self):
        p = PEReader.from_file(os.environ['FMRTE_EXE'])
        self.assertEqual(p.magic, 0x10b)
        self.assertEqual(p.machine, 0x14c)
        self.assertEqual(p.image_base, 0x400000)
        self.assertEqual([(s.name, s.rva, s.raw_offset) for s in p.sections],
                         [('.text', 0x2000, 512), ('.rsrc', 0x9c000, 0x99e00),
                          ('.reloc', 0xa2000, 0x9e800)])
        self.assertEqual(p.directories[p.CLI], Directory(0x2008, 72))
        self.assertEqual(p.directory_offset(p.CLI), 0x208)
        self.assertEqual(p.read_rva(0x2008, 4), b'H\0\0\0')

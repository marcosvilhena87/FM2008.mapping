import hashlib
import os
import unittest
from pathlib import Path

from tools.binary_reader import BinaryReader


class ReaderTests(unittest.TestCase):
    def test_integers(self):
        for width in (8, 16, 32, 64):
            size = width // 8
            data = b'\0' * (size - 1) + b'\x80'
            reader = BinaryReader(data * 2)
            high = 1 << (width - 1)
            self.assertEqual(getattr(reader, f'u{width}')(), high)
            self.assertEqual(getattr(reader, f'i{width}')(), -high)
            self.assertEqual(reader.remaining, 0)

    def test_float(self):
        reader = BinaryReader(bytes.fromhex('0000803f 00000000000004c0'))
        self.assertEqual(reader.f32(), 1.0)
        self.assertEqual(reader.f64(), -2.5)

    def test_cursor(self):
        data = bytearray(b'abcde')
        reader = BinaryReader(data)
        data.clear()
        self.assertEqual(reader.read_at(2, 2), b'cd')
        self.assertEqual(reader.read(1), b'a')
        reader.align()
        reader.align()
        self.assertEqual(reader.read(1), b'e')
        self.assertEqual(reader.read(0), b'')

    def test_bounds(self):
        reader = BinaryReader(b'abc')
        reader.seek(1)
        for operation, error in [
            (reader.u32, EOFError), (reader.align, EOFError),
            (lambda: reader.seek(-1), ValueError),
            (lambda: reader.read(-2), ValueError),
            (lambda: reader.read(3), EOFError),
            (lambda: reader.align(0), ValueError),
            (lambda: reader.seek(1.5), TypeError),
        ]:
            with self.assertRaises(error):
                operation()
            self.assertEqual(reader.tell(), 1)

    def test_strings(self):
        reader = BinaryReader('á\0\0'.encode() + b'\xff\0')
        with self.assertRaises(EOFError):
            reader.cstring(2)
        self.assertEqual(reader.cstring(3), 'á')
        self.assertEqual(reader.cstring(1), '')
        with self.assertRaises(UnicodeDecodeError):
            reader.cstring(2)
        self.assertEqual(reader.tell(), 4)

    @unittest.skipUnless(os.getenv('FMRTE_EXE'), 'Defina FMRTE_EXE para a referência')
    def test_reference(self):
        path = Path(os.environ['FMRTE_EXE'])
        reader = BinaryReader.from_file(path)
        self.assertEqual(reader.remaining, 649728)
        digest = hashlib.sha256(reader.read_at(0, reader.remaining)).hexdigest()
        self.assertEqual(digest, 'e7ba25394eb1f69fc73814a4cbe198a45a5681670f7472a07d9ba9f2a0b3fb07')
        self.assertEqual(reader.read(2), b'MZ')
        reader.seek(0x3c)
        pe = reader.u32()
        self.assertEqual(pe, 0x80)
        reader.seek(pe)
        self.assertEqual(reader.read(4), b'PE\0\0')
        self.assertEqual(reader.u16(), 0x14c)
        self.assertEqual(reader.u16(), 3)
        reader.seek(pe + 24)
        self.assertEqual(reader.u16(), 0x10b)

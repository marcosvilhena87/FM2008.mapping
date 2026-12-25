import csv
import os
import unittest
from pathlib import Path
from struct import pack
from types import SimpleNamespace

from tools.metadata_reader import MetadataError, MetadataReader


TABLE = pack('<IBBBBQQ', 0, 2, 0, 0, 1, 0, 0)


def reader(*streams, table=TABLE, shift=0):
    if table is not None:
        streams = (('#~', table),) + streams
    names = [name.encode() + bytes(4 - len(name) % 4) for name, _ in streams]
    base = 8 * len(names) + sum(map(len, names))
    headers = bytearray()
    body = bytearray()
    for name, (_, data) in zip(names, streams):
        headers.extend(pack('<II', base + len(body) + shift, len(data)) + name)
        body.extend(data)
        body.extend(bytes(-len(data) % 4))
    return MetadataReader(SimpleNamespace(stream_count=len(names), stream_headers_offset=0,
                                         metadata_bytes=lambda: bytes(headers + body)))


class MetadataTests(unittest.TestCase):
    def test_tables(self):
        table = pack('<IBBBBQQIII', 0, 2, 0, 0x45, 1, 65, 64, 1, 300, 42)
        m = reader(('#-', table), ('#Other', b'xyz'), table=None)
        self.assertEqual(m.row_counts, {0: 1, 6: 300})
        self.assertEqual(m.sorted_mask, 64)
        self.assertEqual(m.extra_data, 42)
        self.assertEqual(m.rows_offset, 36)
        self.assertEqual(m.index_sizes, {'#Strings': 4, '#GUID': 2, '#Blob': 4})
        self.assertEqual(m.stream('#Other'), b'xyz')

    def test_zero_and_missing(self):
        m = reader()
        self.assertEqual((m.string(0), m.guid(0), m.blob(0), m.user_string(0)),
                         ('', None, b'', ''))
        for read in (m.string, m.guid, m.blob, m.user_string):
            for index in (-1, 1, True):
                with self.assertRaises(MetadataError):
                    read(index)

    def test_strings(self):
        text = 'Aç\0😀'
        raw = text.encode('utf-16-le') + b'\x01'
        m = reader(('#Strings', '\0Ação\0'.encode()), ('#US', bytes([0, len(raw)]) + raw))
        self.assertEqual(m.string(2), 'ção')
        self.assertEqual(m.user_string(1), text)
        with self.assertRaises(MetadataError):
            m.string(3)

    def test_lengths(self):
        for prefix, size in [('00', 0), ('7f', 127), ('8080', 128),
                             ('bfff', 16383), ('c0004000', 16384)]:
            data = b'x' * size
            m = reader(('#Blob', b'\0' + bytes.fromhex(prefix) + data))
            self.assertEqual(m.blob(1), data)

    def test_invalid_heaps(self):
        for value in ('e0', '80', 'c00102', '8000', '0478', 'c0000000'):
            with self.assertRaises(MetadataError):
                reader(('#Blob', b'\0' + bytes.fromhex(value))).blob(1)
        for value in ('00', '020000', '0102'):
            with self.assertRaises(MetadataError):
                reader(('#US', b'\0' + bytes.fromhex(value))).user_string(1)
        with self.assertRaises(MetadataError):
            reader(('#Strings', b'\0abc')).string(1)
        with self.assertRaises(MetadataError):
            reader(('#GUID', bytes(16))).guid(2)

    def test_bad_streams(self):
        for shift in (-4, 1, 4):
            with self.assertRaises(MetadataError):
                reader(shift=shift)
        for name, value in [('#~', TABLE), ('#-', TABLE), ('#GUID', bytes(15)),
                            ('#Blob', b'x'), ('A'*32, b''), ('', b'')]:
            with self.assertRaises(MetadataError):
                reader((name, value))
        for table in (None, TABLE[:-1], TABLE[:8] + pack('<QQ', 1, 0)):
            with self.assertRaises(MetadataError):
                reader(table=table)

    @unittest.skipUnless(os.getenv('FMRTE_EXE'), 'Defina FMRTE_EXE')
    def test_fmrte(self):
        m = MetadataReader.from_file(os.environ['FMRTE_EXE'])
        self.assertEqual({k: v.size for k, v in m.streams.items()},
                         {'#~': 51388, '#Strings': 54648, '#US': 46524,
                          '#GUID': 16, '#Blob': 6000})
        self.assertEqual(m.string(10), 'FMRTE.exe')
        self.assertEqual(m.user_string(1), 'chkPlayersPrefMoves')
        self.assertEqual(str(m.guid(1)), 'd2b4a5d9-985d-4492-9603-7aff23790645')
        self.assertEqual(m.blob(1).hex(), 'b77a5c561934e089')
        self.assertEqual(m.row_counts[2], 100)
        self.assertEqual(m.row_counts[4], 1554)
        self.assertEqual(m.row_counts[6], 1421)
        folder = Path(__file__).resolve().parents[1] / 'docs' / 'indices'
        for name, field, table, excluded in [('metodos', 'metodo', 6, 46),
                                              ('propriedades', 'propriedade', 23, 0),
                                              ('recursos', 'recurso', 40, 0)]:
            with (folder / (name + '.csv')).open(encoding='utf-8', newline='') as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows) + excluded, m.row_counts[table])
            for row in rows:
                offset = m.stream('#Strings').find(row[field].encode() + b'\0')
                self.assertGreaterEqual(offset, 0, row[field])
                self.assertEqual(m.string(offset), row[field])

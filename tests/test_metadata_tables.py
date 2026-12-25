import csv
import os
import unittest
from collections import Counter
from pathlib import Path
from struct import pack
from types import SimpleNamespace

from tools.metadata_tables import MetadataError, MetadataTablesReader, TABLES


def synthetic(counts, data, size=2):
    metadata = SimpleNamespace(row_counts=counts, rows_offset=0, tables_name='#-',
                               stream=lambda name: data,
                               index_sizes=dict.fromkeys(('#Strings', '#GUID', '#Blob'), size))
    return MetadataTablesReader(metadata)


class TablesTests(unittest.TestCase):
    def test_widths(self):
        for count in (8191, 8192, 16383, 16384, 65535, 65536):
            t = synthetic({6: count}, bytes(count * 14))
            self.assertEqual(t.width('MethodDef'), 4 if count >= 65536 else 2)
            self.assertEqual(t.width('CustomAttributeType'), 4 if count >= 8192 else 2)
            self.assertEqual(t.width('HasCustomAttribute'), 4 if count >= 2048 else 2)
        for count in (16383, 16384):
            t = synthetic({2: count}, bytes(count * 16))
            self.assertEqual(t.width('TypeDefOrRef'), 4 if count == 16384 else 2)

    def test_large_heaps(self):
        t = synthetic({4: 1}, pack('<HII', 1, 70000, 80000), 4)
        self.assertEqual(t.row('Field', 1).values, dict(Flags=1, Name=70000, Signature=80000))

    def test_tokens_and_tags(self):
        t = synthetic({6: 1}, bytes(14))
        self.assertEqual(t.resolve_coded('CustomAttributeType', 10).token, 0x06000001)
        self.assertEqual(t.resolve_token(0x06000001).rid, 1)
        self.assertIsNone(t.resolve_token(0))
        self.assertIsNone(t.resolve_coded('HasConstant', 0))
        for token in (-1, 0x06000000, 0x06000002, 0xff000001, 1 << 32):
            with self.assertRaises(MetadataError):
                t.resolve_token(token)
        for value in (2, 8, 9, 12, 18):
            with self.assertRaises(MetadataError):
                t.resolve_coded('CustomAttributeType', value)

    def test_pointer_and_empty_lists(self):
        data = pack('<I5H', 0, 0, 0, 0, 1, 1) * 2 + pack('<HH', 2, 1) + bytes(12)
        t = synthetic({2: 2, 3: 2, 4: 2}, data)
        a, b = t.rows('TypeDef')
        self.assertEqual(list(t.members(a, 'FieldList')), [])
        self.assertEqual([f.rid for f in t.resolve(b, 'FieldList')], [2, 1])

    def test_invalid_layout(self):
        for counts in ({45: 1}, {0: 1}, {2: 0x1000000}):
            with self.assertRaises(MetadataError):
                synthetic(counts, b'')
        t = synthetic({2: 1}, bytes(14))
        with self.assertRaises(MetadataError):
            list(t.members(t.row('TypeDef', 1), 'MethodList'))


def inventory(name):
    path = Path(__file__).resolve().parents[1] / 'docs' / 'indices' / (name + '.csv')
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


@unittest.skipUnless(os.getenv('FMRTE_EXE'), 'Defina FMRTE_EXE')
class ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = MetadataTablesReader.from_file(os.environ['FMRTE_EXE'])

    def test_all_columns(self):
        t = self.t
        self.assertEqual(sum(t.counts.values()), 6616)
        self.assertEqual(t.data[t.end_offset:], bytes(4))
        for name, columns in TABLES.items():
            for row in t.rows(name):
                self.assertEqual(t.resolve_token(row.token), row)
                for col, kind in columns.items():
                    result = t.resolve(row, col)
                    if kind.startswith('@'):
                        list(result)
        self.assertEqual(t.resolve_token(0x70000001), 'chkPlayersPrefMoves')
        self.assertEqual(t.resolve_token(t.metadata.cli.entry_point_token).rid, 499)

    def test_methods_fields_events(self):
        t = self.t
        methods, fields, missing = {}, set(), Counter()
        for owner in t.rows('TypeDef'):
            name = t.resolve(owner, 'TypeName')
            for field in t.members(owner, 'FieldList'):
                fields.add((name, t.resolve(field, 'Name')))
            for method in t.members(owner, 'MethodList'):
                values = method.values
                if values['RVA']:
                    t.metadata.cli.pe.rva_to_offset(values['RVA'])
                    methods[method.rid] = (name, t.resolve(method, 'Name'))
                else:
                    missing[values['ImplFlags'] & 3, bool(values['Flags'] & 0x2000)] += 1
        self.assertEqual(missing, {(3, False): 40, (0, True): 6})
        self.assertEqual(len(methods), 1375)
        for index, expected in [('metodos', 1375), ('eventos', 199)]:
            rows = inventory(index)
            self.assertEqual(len(rows), expected)
            self.assertEqual(len({r['rid'] for r in rows}), expected)
            for r in rows:
                self.assertEqual(methods[int(r['rid'])], (r['tipo'], r['metodo']))
        ui = inventory('campos_ui')
        self.assertEqual(len(ui), 674)
        for r in ui:
            self.assertIn((r['tipo'], r['campo']), fields)

    def test_properties_resources(self):
        t = self.t
        access = {}
        for row in t.rows('MethodSemantics'):
            target = t.resolve(row, 'Association')
            if target.table == 'Property':
                key = target.rid, row.values['Semantics']
                self.assertNotIn(key, access)
                access[key] = str(row.values['Method'])
        actual = []
        for row in t.rows('PropertyMap'):
            owner = t.resolve(t.resolve(row, 'Parent'), 'TypeName')
            for prop in t.members(row, 'PropertyList'):
                actual.append((owner, t.resolve(prop, 'Name'),
                               access.get((prop.rid, 2), '-'), access.get((prop.rid, 1), '-')))
        self.assertCountEqual(actual, [(r['tipo'], r['propriedade'], r['leitura'], r['escrita'])
                                       for r in inventory('propriedades')])
        self.assertEqual([t.resolve(r, 'Name') for r in t.rows('ManifestResource')],
                         [r['recurso'] for r in inventory('recursos')])

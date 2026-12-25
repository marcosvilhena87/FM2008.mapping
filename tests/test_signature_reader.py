import os
import unittest
from collections import Counter

from tools.signature_reader import COLUMNS, SignatureError, SignatureReader


class SignatureTests(unittest.TestCase):
    def parse(self, blob, table='MethodDef'):
        return SignatureReader().decode(bytes.fromhex(blob), table)

    def test_generic(self):
        sig = self.parse('30 01 02 1e00 1300 101e00')
        self.assertEqual((sig.generic_count, sig.type_name, sig.parameters),
                         (1, '!!0', ('!0', '!!0&')))
        self.assertEqual(self.parse('151205011d08', 'TypeSpec').type_name,
                         'class TypeRef#1<int32[]>')
        self.assertEqual(self.parse('0a0108', 'MethodSpec').parameters, ('int32',))

    def test_array_bounds(self):
        sig = self.parse('1408030104037b8001c0000001', 'TypeSpec')
        self.assertEqual(sig.type_name, 'int32[rank=3, sizes=(4,), lower=(-3, -8192, -268435456)]')

    def test_locals_and_modifiers(self):
        sig = self.parse('07034510080f011f051c', 'StandAloneSig')
        self.assertEqual(sig.parameters, ('pinned int32&', 'void*', 'modreq(TypeRef#1) object'))
        self.assertEqual(self.parse('061b00010805', 'Field').type_name,
                         'fnptr[0x0,0](uint8) -> int32')
        self.assertEqual(self.parse('28010e08', 'Property').parameters, ('int32',))

    def test_varargs(self):
        s = self.parse('05020108410e', 'MemberRef')
        self.assertEqual((s.parameters, s.sentinel), (('int32', 'string'), 1))

    def test_invalid(self):
        for blob in ('', '0000', '00010101', '00000100', '00e0', '00800001',
                     '00001207', '00001200', '0000140800', '000014080102',
                     '0001014108', '0000' + '1d'*70 + '08', '0608', '10000001'):
            with self.subTest(blob=blob), self.assertRaises(SignatureError):
                self.parse(blob)


@unittest.skipUnless(os.getenv('FMRTE_EXE'), 'Defina FMRTE_EXE')
class ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader = SignatureReader.from_file(os.environ['FMRTE_EXE'])
        cls.t = cls.reader.tables

    def test_all_signatures(self):
        counts = Counter()
        for name in COLUMNS:
            for row in self.t.rows(name):
                sig = self.reader.read(row)
                counts[sig.kind] += 1
                if name == 'MethodDef':
                    for param in self.t.members(row, 'ParamList'):
                        self.assertLessEqual(param.values['Sequence'], len(sig.parameters))
        self.assertEqual(counts, dict(method=2122, field=1557, locals=157,
                                      property=301, type=18, methodspec=1))

    def test_relations(self):
        for rid, expected in [(74, ['int32', 'int32', 'class FMRTE.GameClasses.Relation[]']),
                              (75, ['int32', 'uint8', 'uint8', 'uint8', 'int32'])]:
            owner = self.t.row('TypeDef', rid)
            fields = self.t.members(owner, 'FieldList')
            self.assertEqual([self.reader.read(f).type_name for f in fields], expected)
        getter = ('int32', ())
        setter = ('void', ('int32',))
        save = ('void', ())
        byte_pair = [('uint8', ()), ('void', ('uint8',))]
        expected = ([getter, setter, ('void', ('int32', 'int32')), setter, save]
                    + byte_pair * 3 + [getter, setter, setter, setter, save])
        for rid, pair in enumerate(expected, 1317):
            sig = self.reader.read(self.t.row('MethodDef', rid))
            self.assertEqual((sig.type_name, sig.parameters), pair, rid)
            self.assertEqual(sig.flags, 0x20)

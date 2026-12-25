import os
import unittest
from struct import pack_into

from tools.cli_reader import CLIError, CLIReader, CorFlags
from tools.pe_reader import Directory, PEReader
from test_pe_reader import sample


def image(plus=False, flags=1, entry=0x06000001):
    data = sample(plus)
    pack_into('<IHH16I', data, 520, 72, 2, 5, 0x1080, 64, flags, entry,
              *([0] * 12))
    pack_into('<4sHHII4sHH', data, 640, b'BSJB', 1, 1, 0, 4, b'v4\0\0', 0, 1)
    pack_into('<II4s', data, 664, 36, 28, b'#~\0\0')
    return data


class CLITests(unittest.TestCase):
    def test_managed(self):
        for plus in (False, True):
            cli = CLIReader(PEReader(image(plus)))
            self.assertEqual(cli.entry_point_token, 0x06000001)
            self.assertIsNone(cli.entry_point_rva)
            self.assertIsNone(cli.resources)
            self.assertEqual(cli.version_string, 'v4')
            self.assertEqual(cli.stream_headers_offset, 24)
            self.assertEqual(len(cli.metadata_bytes()), 64)

    def test_native(self):
        cli = CLIReader(PEReader(image(flags=16, entry=0x1000)))
        self.assertEqual(cli.entry_point_rva, 0x1000)
        self.assertIsNone(cli.entry_point_token)
        with self.assertRaises(CLIError):
            CLIReader(PEReader(image(flags=16, entry=0x1200)))

    def test_no_entry(self):
        cli = CLIReader(PEReader(image(entry=0)))
        self.assertIsNone(cli.entry_point_token)
        self.assertIsNone(cli.entry_point_rva)

    def test_optional_directories(self):
        data = image()
        names = ('resources', 'strong_name_signature', 'code_manager_table',
                 'vtable_fixups', 'export_address_table_jumps', 'managed_native_header')
        for i in range(6):
            pack_into('<II', data, 544 + 8*i, 0x1100 + 8*i, 8)
        cli = CLIReader(PEReader(data))
        for i, name in enumerate(names):
            self.assertEqual(getattr(cli, name), Directory(0x1100 + 8*i, 8))

    def test_invalid_header(self):
        for pos, values in [(360, (0, 0)), (364, (71,)), (520, (71,)),
                            (520, (73,)), (528, (0, 0)), (528, (0x11ff, 2)),
                            (544, (0x1100, 0)), (584, (0x1200, 1))]:
            with self.subTest(pos=pos, values=values):
                data = image()
                pack_into('<' + 'I'*len(values), data, pos, *values)
                with self.assertRaises(CLIError):
                    CLIReader(PEReader(data))

    def test_invalid_root(self):
        for pos, value in [(640, 0), (532, 23), (652, 3), (652, 64),
                           (656, 0x41414141), (656, 255), (660, 5 << 16)]:
            with self.subTest(pos=pos, value=value):
                data = image()
                pack_into('<I', data, pos, value)
                with self.assertRaises(CLIError):
                    CLIReader(PEReader(data))

    @unittest.skipUnless(os.getenv('FMRTE_EXE'), 'Defina FMRTE_EXE')
    def test_reference_cli(self):
        cli = CLIReader.from_file(os.environ['FMRTE_EXE'])
        self.assertEqual((cli.header_rva, cli.header_offset, cli.cb), (0x2008, 520, 72))
        self.assertEqual(cli.runtime_version, (2, 5))
        self.assertEqual(cli.flags, CorFlags.IL_ONLY | CorFlags.REQUIRES_32BIT)
        self.assertEqual(cli.entry_point_token, 0x060001F3)
        self.assertEqual(cli.resources, Directory(0x41838, 0x33618))
        self.assertEqual(cli.metadata, Directory(0x74E50, 158684))
        self.assertEqual(cli.metadata_offset, 0x73050)
        self.assertEqual(cli.metadata_version, (1, 1))
        self.assertEqual(cli.version_string, 'v2.0.50727')
        self.assertEqual((cli.stream_count, cli.stream_headers_offset), (5, 32))

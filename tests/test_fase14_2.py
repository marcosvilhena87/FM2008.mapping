"""Regressão de divergências estruturais: quatro builds e CIL controlado."""
import os
from unittest import TestCase, skipUnless

import test_batch
import test_player_status
from test_player import CASES
from src.fm2008.loader import LoadError, word
from src.fm2008.entities import build_index
from src.fm2008.player import LAYOUTS
from tools.rid87 import trace


class StructuralEvidence(TestCase):
    def test_name_alias_in_common(self):
        for case in CASES:
            f = test_player_status.StatusTests()
            f.prepare(case)
            surname = word(f.mem, 0x50000+284)
            layout = LAYOUTS[f.idx.snapshot.build.name]
            f.mem.put(test_player_status.PTR, surname)
            f.mem.put(surname+12, layout.injury_tag)
            f.mem.put(surname+24, layout.suspension_tag)
            f.mem.write(surname+20, "B", 1)
            f.mem.write(surname+32, "B", 1)
            before = f.mem.data.copy()
            with self.subTest(build=case[1]), self.assertRaisesRegex(LoadError, "objeto de nome"):
                f.shot()
            self.assertEqual(f.mem.data, before)

    def test_batch_rejects_external_name_and_technical_alias(self):
        f = test_batch.BatchTests()
        for s in f.builds():
            f.squad(s)
            mem = f.m
            block = test_player_status.BLOCK
            # Sobrenome de outra pessoa apontando ao futuro byte médico.
            addr = 0x42000+48
            old = word(mem, addr)
            mem.put(addr, block)
            mem.put(block+36, word(mem, old+36))
            with self.assertRaisesRegex(LoadError, "nome"):
                s.prepare_squad("heal")
            mem.put(addr, old)
            # A estrutura técnica de outra carreira também protege a faixa.
            link = 0x42000-16
            old = word(mem, link)
            mem.put(link, block-8)
            with self.assertRaisesRegex(LoadError, "atributos técnicos"):
                s.prepare_squad("heal")
            mem.put(link, old)
            self.assertFalse(f.calls)

    def test_batch_rejects_alias_to_hybrid_sports_base(self):
        f = test_batch.BatchTests()
        for s in f.builds():
            f.squad(s)
            base = 0x42000-292
            layout = LAYOUTS[s._snapshot.build.name]
            f.m.put(test_player_status.PTR, base)
            f.m.write(base+12, "I", layout.injury_tag)
            f.m.write(base+24, "I", 0)
            f.m.write(base+20, "B", 1)
            with self.assertRaisesRegex(LoadError, "staff"):
                s.prepare_squad("heal")
            self.assertFalse(f.calls)

    def test_late_technical_alias_blocks_write(self):
        f = test_batch.BatchTests()
        for s in f.builds():
            f.squad(s)
            plan = s.prepare_squad("heal")
            f.m.put(0x42000-16, test_player_status.BLOCK-8)
            result = s.save(plan)
            self.assertFalse(result.ok)
            self.assertFalse(f.calls)

    def test_external_staff_name_text_overlap(self):
        f = test_batch.BatchTests()
        for s in f.builds():
            f.squad(s)
            mem = f.m
            block = test_player_status.BLOCK
            ptr = word(mem, 0x42000+48)
            ref = word(mem, ptr+36)
            layout = LAYOUTS[s._snapshot.build.name]
            mem.put(ref+8, block+20)
            mem.write(block+20, "32s", b"A\0\0\0")
            mem.write(block+24, "I", layout.suspension_tag)
            before = mem.data.copy()
            with self.subTest(build=s._snapshot.build.name):
                with self.assertRaisesRegex(LoadError, "texto de nome"):
                    s.prepare_squad("heal")
                self.assertEqual(mem.data, before)
                self.assertFalse(f.calls)
                # Um buffer terminado antes da escrita não é sobreposição.
                mem.put(ref+8, block-64)
                mem.write(block-64, "32s", b"A\0\0\0")
                self.assertTrue(s.prepare_squad("heal").changes)

    def test_late_staff_text_overlap(self):
        f = test_batch.BatchTests()
        for s in f.builds():
            f.squad(s)
            mem = f.m
            block = test_player_status.BLOCK
            ref = word(mem, word(mem, 0x42000+48)+36)
            layout = LAYOUTS[s._snapshot.build.name]
            mem.write(block+20, "32s", b"A\0\0\0")
            mem.write(block+24, "I", layout.suspension_tag)
            plan = s.prepare_squad("heal")
            # Alterar somente a referência externa após a preparação.
            mem.put(ref+8, block+20)
            result = s.save(plan)
            self.assertFalse(result.ok)
            self.assertIn("texto de nome", result.error)
            self.assertFalse(f.calls)

    def test_own_name_text_overlap(self):
        for case in CASES:
            f = test_player_status.StatusTests()
            f.prepare(case)
            mem = f.mem
            block = test_player_status.BLOCK
            ptr = word(mem, 0x50000+284)
            ref = word(mem, ptr+36)
            mem.put(ref+8, block+20)
            mem.write(block+20, "32s", b"A\0\0\0")
            f.idx = build_index(mem, mem.snapshot())
            with self.subTest(build=case[1]), self.assertRaisesRegex(LoadError, "texto de nome"):
                f.shot()

    @skipUnless(os.getenv("FMRTE_EXE"), "Defina FMRTE_EXE")
    def test_trace_rid87(self):
        expected = {
            1: [["load"], ["title", "editor - [0004]8.0.2"]],
            -1: [["load"], ["message", "[0005]", "[0006]", 0, 48]],
            -2: [["load"], ["message", "[0001] (8.0.2) [0001]"]],
            -3: [["load"]],
            0: [["load"]],
        }
        for debug in (False, True):
            for result, events in expected.items():
                with self.subTest(debug=debug, result=result):
                    row = trace(os.environ["FMRTE_EXE"], result, debug=debug)
                    self.assertEqual(row["events"], ([["stopwatch"]] if debug else []) + events)
                    self.assertIn(row["offsets"][-1], (0x4d, 0x94, 0xb6))

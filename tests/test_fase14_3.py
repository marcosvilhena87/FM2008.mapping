"""Propriedade de intervalos e concorrência simuladas nas quatro builds."""
from unittest import TestCase
from unittest.mock import patch

import test_batch
import test_editing
from test_club import C, D, F
from test_player import CASES
from src.fm2008 import CLONE_GROUPS
from src.fm2008.loader import LoadError, word
from src.fm2008.entities import build_index
from src.fm2008.memory_integrity import WriteSpan, audit_ownership
from src.fm2008.player import LAYOUTS


class MemoryIntegrityTests(TestCase):
    def test_individual_cross_career_skills(self):
        for case in CASES:
            f = test_editing.EditingTests()
            f.prepare(case)
            layout = LAYOUTS[f.index.snapshot.build.name]
            addr = 0x42000 + layout.hybrid_skills
            original = word(f.mem, addr)
            for alias in (0xB0000, 0xB0001):
                with self.subTest(build=case[1], alias=alias):
                    f.mem.put(addr, alias)
                    with self.assertRaisesRegex(LoadError, "skills"):
                        f.session.prepare("atributos", 11, Crossing=99)
                    self.assertFalse(f.calls)
            f.mem.put(addr, original)
            result = f.session.save(f.session.prepare("atributos", 11, Crossing=99))
            self.assertTrue(result.ok, result)
            self.assertTrue(f.session.save(f.session.restore_plan(result)).ok)

    def test_late_individual_alias(self):
        for case in CASES:
            f = test_editing.EditingTests()
            f.prepare(case)
            plan = f.session.prepare("comissao", 13, CoachTechnique=20)
            # A referência médica de outro jogador passa a atingir o byte técnico.
            f.mem.put(0x50000+48, 0xC1000+8)
            result = f.session.save(plan)
            self.assertFalse(result.ok)
            self.assertIn("status", result.error)
            self.assertFalse(f.calls)

    def test_relations_protect_indirect_data(self):
        for case in CASES:
            f = test_editing.EditingTests()
            f.prepare(case)
            # Descritor de relações de Staff; vetor externo sobre o atributo.
            f.mem.put(0x40000+208, 0xF4000)
            f.mem.put(0xF4000+4, 0xB0034, 1)
            with self.assertRaisesRegex(LoadError, "relações"):
                f.session.prepare("atributos", 11, Crossing=99)
            self.assertFalse(f.calls)
            f.mem.put(0xF4000+4, 0xB4000, 2)
            result = f.session.save(f.session.prepare("atributos", 11, Crossing=99))
            self.assertTrue(result.ok, result)

    def test_shared_finances(self):
        for case in CASES:
            f = test_editing.EditingTests()
            f.prepare(case)
            f.mem.put(D+284, F)
            with self.assertRaisesRegex(LoadError, "financas"):
                f.session.prepare("financas", 77, cash=-270000)
            self.assertFalse(f.calls)
            f.mem.put(D+284, 0)
            self.assertTrue(f.session.save(f.session.prepare("financas", 77, cash=-270000)).ok)

    def test_external_vector_change_and_restore(self):
        for case in CASES:
            f = test_editing.EditingTests()
            f.prepare(case)
            plan = f.session.prepare("jogador", 11, fitness=9000)
            old = word(f.mem, f.index.snapshot.teams_vector+4)
            f.mem.put(f.index.snapshot.teams_vector+4, 0x59000)
            result = f.session.save(plan)
            self.assertFalse(result.ok)
            self.assertFalse(f.calls)
            f.mem.put(f.index.snapshot.teams_vector+4, old)
            result = f.session.save(f.session.prepare("jogador", 11, fitness=9000))
            self.assertTrue(result.ok)
            # A restauração também consulta a proteção global.
            f.mem.put(0x40000+208, 0xF4000)
            f.mem.put(0xF4000+4, 0x50008, 1)
            with self.assertRaisesRegex(LoadError, "relações"):
                f.session.restore_plan(result)
            self.assertEqual(len(f.calls), 1)

    def test_same_block_late_batch_alias(self):
        f = test_batch.BatchTests()
        for s in f.builds():
            f.center(s, (1,))
            plan = s.prepare_clone(exclude=set(CLONE_GROUPS)-{"attributes"})
            self.assertGreater(len(plan.changes), 2)
            writer = s._edit._writer
            ptr = 0x42000-16
            original = word(f.m, ptr)

            def redirect(addr, raw):
                count = writer(addr, raw)
                f.m.put(ptr, 0x110000+32)
                return count

            with patch.object(s._edit, "_writer", redirect):
                result = s.save(plan)
            self.assertFalse(result.ok)
            self.assertEqual(len(f.calls), 1)
            self.assertEqual(len(result.confirmed), 1)
            self.assertIn("atributos técnicos", result.error)
            # A referência conflitante deve ser resolvida antes da restauração.
            with self.assertRaises(LoadError):
                s.restore_plan(result)
            f.m.put(ptr, original)
            self.assertTrue(s.save(s.restore_plan(result)).ok)

    def test_invalid_and_unproven_spans(self):
        for case in CASES:
            f = test_editing.EditingTests()
            f.prepare(case)
            span = WriteSpan(C+232, 2, C, "clube")
            audit_ownership(f.mem, f.index.snapshot, (span,))
            bad = (
                (span, WriteSpan(C+233, 1, C, "clube")),
                (WriteSpan(0xffffffff, 2, C, "clube"),),
                (WriteSpan(0xF5000, 1, C, "clube"),),
                (WriteSpan(C+232, 2, D, "clube"),),
                (WriteSpan(f.index.snapshot.teams_vector, 1, C, "clube"),),
            )
            for spans in bad:
                with self.subTest(build=case[1], spans=spans), self.assertRaises(LoadError):
                    audit_ownership(f.mem, f.index.snapshot, spans)
            self.assertFalse(f.calls)


    def test_identity_changed_during_individual_ownership(self):
        for case in CASES:
            for stage in ("prepare", "save"):
                f = test_editing.EditingTests()
                f.prepare(case)
                plan = (f.session.prepare("clube", 77, morale=18)
                        if stage == "save" else None)

                def redirect(*args):
                    audit_ownership(*args)
                    # Identidade muda depois da releitura global, sem
                    # alterar o valor do campo que seria gravado.
                    f.mem.put(C+20, 78)

                with self.subTest(build=case[1], stage=stage), patch(
                        "src.fm2008.editing.audit_ownership", side_effect=redirect):
                    if stage == "prepare":
                        with self.assertRaisesRegex(LoadError, "captura"):
                            f.session.prepare("clube", 77, morale=18)
                    else:
                        result = f.session.save(plan)
                        self.assertFalse(result.ok)
                        self.assertIsNone(result.attempted)
                        self.assertIn("captura", result.error)
                self.assertFalse(f.calls)

    def test_donor_changed_during_batch_ownership(self):
        f = test_batch.BatchTests()
        for s in f.builds():
            f.center(s, (1,))

            def redirect(*args):
                audit_ownership(*args)
                f.m.write(test_batch.A+28, "h", 77)

            with patch("src.fm2008.batch.audit_ownership", side_effect=redirect):
                with self.assertRaisesRegex(LoadError, "captura"):
                    s.prepare_clone(exclude=set(CLONE_GROUPS)-{"height"})
            self.assertFalse(f.calls)

    def test_descriptor_tag_changed(self):
        for case in CASES:
            f = test_editing.EditingTests()
            f.prepare(case)
            plan = f.session.prepare("clube", 77, morale=18)
            desc = next(h for h, ptr, _ in f.index.snapshot.headers
                        if ptr == f.index.snapshot.teams_vector)
            f.mem.put(desc-4, 0)
            result = f.session.save(plan)
            self.assertFalse(result.ok)
            self.assertIn("descritor global", result.error)
            self.assertFalse(f.calls)

    def test_unmapped_person_type_word_protected(self):
        for case in CASES:
            f = test_editing.EditingTests()
            f.prepare(case)
            f.mem.put(f.index.snapshot.persons_vector+8, C+232)
            f.index = build_index(f.mem, f.mem.snapshot())
            f.session = f.open()
            with self.assertRaisesRegex(LoadError, "tipo de pessoa não mapeada"):
                f.session.prepare("clube", 77, morale=18)
            self.assertFalse(f.calls)

    def test_shared_name_reads_deduplicated_and_revalidated(self):
        for case in CASES:
            f = test_editing.EditingTests()
            f.prepare(case)
            mem = f.mem
            name = word(mem, 0x50000+236+44)
            ref = word(mem, name+36)
            for person in (0x51000+236, 0x40000, 0x42000, 0x43000):
                mem.put(person+44, name)
            spans = (WriteSpan(C+232, 2, C, "clube"),)
            with patch.object(mem, "read", wraps=mem.read) as reader:
                audit_ownership(mem, f.index.snapshot, spans)
                self.assertEqual(sum(call.args == (name+36, 4) for call in reader.call_args_list), 2)
                self.assertEqual(sum(call.args == (ref+8, 4) for call in reader.call_args_list), 2)

            read = mem.read
            visits = 0

            def mutate(address, size):
                nonlocal visits
                if (address, size) == (name+36, 4):
                    visits += 1
                    if visits == 2:
                        mem.put(name+36, 0)
                return read(address, size)

            with patch.object(mem, "read", side_effect=mutate):
                with self.assertRaises(LoadError):
                    audit_ownership(mem, f.index.snapshot, spans)
            self.assertFalse(f.calls)

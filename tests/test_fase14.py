"""Regressões da evidência histórica da Fase 14.1 (não homologação)."""
import os
from collections import Counter
from unittest import TestCase, skipUnless

from tools.auditoria_global import rows
from tools.cil import CILReader


class Fase14Audit(TestCase):
    def test_rastreabilidade_historica(self):
        audit = rows("auditoria-fase14-1")
        self.assertEqual([r["id"] for r in audit], [f"FM-{i:03}" for i in range(1, 60)])
        self.assertEqual(Counter(r["alcance_base"] for r in audit),
                         {"consulta": 15, "prévia": 33, "parcial": 11})
        self.assertEqual(len({r["teste"] for r in audit}), 52)
        for r in audit:
            with self.subTest(id=r["id"]):
                self.assertEqual(r["homologacao_real"], "pendente")
                self.assertEqual(r["resultado_referencia"], "ok")
                self.assertIn(r["fase_proposta"], {"14.3", "14.4", "14.5"})
                for field in ("evidencia_original", "corpos_cil", "implementacao",
                              "simbolo", "teste", "caso_teste", "dependencias",
                              "parecer_fase14", "criterio_aceite"):
                    self.assertTrue(r[field].strip(), field)

    @skipUnless(os.getenv("FMRTE_EXE"), "Defina FMRTE_EXE")
    def test_rid87_sem_vinculo_direto(self):
        reader = CILReader.from_file(os.environ["FMRTE_EXE"])
        bodies = {r.rid: reader.method(r.rid) for r in reader.tables.rows("MethodDef")}
        refs = [(rid, i.offset, i.opcode) for rid, body in bodies.items() if body
                for i in body.instructions if i.token == 0x06000057]
        self.assertEqual(refs, [])
        load_refs = [(rid, i.offset) for rid, body in bodies.items() if body
                     for i in body.instructions if i.token == 0x06000249]
        self.assertEqual(load_refs, [(87, 0x22), (132, 0x51)])
        active = [(rid, i.offset, i.opcode) for rid, body in bodies.items() if body
                  for i in body.instructions if i.token == 0x06000084]
        self.assertEqual(active, [(84, 0x199C, "ldftn")])
        self.assertEqual(len(bodies[87].instructions), 68)
        self.assertEqual(len(bodies[132].instructions), 105)
        for table in ("Field", "MemberRef"):
            self.assertFalse(any("button1" in reader.tables.resolve(r, "Name").lower()
                                 for r in reader.tables.rows(table)))

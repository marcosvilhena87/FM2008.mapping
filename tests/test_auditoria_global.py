import os
from collections import Counter
from pathlib import Path
from unittest import TestCase, skipUnless

from tools.auditoria_global import event_map, review, rows, verify_binary


class AuditoriaGlobal(TestCase):
    def setUp(self):
        self.matrix = rows("matriz")
        self.coverage = rows("cobertura")

    def test_revisao_e_eventos(self):
        refs = review(self.matrix, self.coverage)
        self.assertEqual(len(refs), 316)
        self.assertEqual(Counter(r["alcance"] for r in self.coverage),
                         {"prévia": 33, "consulta": 15, "parcial": 11})
        events = list(event_map(refs))
        self.assertEqual(events, rows("eventos-cobertura"))
        self.assertEqual(Counter(e["evidencia"] for e in events),
                         {"direta": 106, "contextual": 72, "vazio": 20, "sem vínculo": 1})

    def test_rejeita_referencias_invalidas(self):
        for field, value in [("id", "FM-002"), ("simbolo", "Inexistente"),
                             ("teste", "test_inexistente"), ("depende", "FM-099"),
                             ("depende", "FM-016"), ("depende", "FM-001"),
                             ("aceite", ""), ("alcance", "homologado")]:
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                review(self.matrix, [dict(self.coverage[0], **{field: value})] + self.coverage[1:])

    def test_pendente_sem_promocao(self):
        self.matrix[21]["estado"] = "pendente"
        self.coverage[21]["alcance"] = "prévia"
        with self.assertRaisesRegex(ValueError, "FM-022"):
            review(self.matrix, self.coverage)

    @skipUnless(os.getenv("FMRTE_EXE"), "Defina FMRTE_EXE")
    def test_executavel(self):
        self.assertEqual(verify_binary(Path(os.environ["FMRTE_EXE"])), (1375, 199, 262))

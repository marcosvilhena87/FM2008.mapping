import os
from pathlib import Path
from unittest import TestCase, skipUnless

from test_loader import CASES
from tools.completude import BUILDS, REPORT, inspect_cil, report
from src.fm2008.session import PANELS
from src.fm2008.batch import GROUPS


class Completude(TestCase):
    def test_report(self):
        content = report()
        self.assertEqual(content.count("## FM-"), 59)
        self.assertEqual(content, REPORT.read_text(encoding="utf-8"))

    def test_scopes(self):
        self.assertEqual(set(BUILDS), {case[:2] for case in CASES})
        self.assertEqual(len(BUILDS), 4)
        self.assertEqual(len(set(GROUPS)), 15)
        self.assertEqual(set().union(*PANELS.values()), {
            "jogador", "posicoes", "atributos", "comissao", "clube",
            "equipe", "financas", "nacao", "classificacao",
        })

    @skipUnless(os.getenv("FMRTE_EXE"), "Defina FMRTE_EXE")
    def test_rid87_and_writes(self):
        inspect_cil(Path(os.environ["FMRTE_EXE"]))

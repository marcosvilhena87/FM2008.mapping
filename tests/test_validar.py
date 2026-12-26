"""Testes isolados dos vínculos entre matriz e inventário."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class Matriz(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        repo = Path(__file__).resolve().parents[1]
        for name in ("docs", "tools", "src", "tests"):
            shutil.copytree(repo / name, self.root / name)

    def check(self, path, old, new, expected):
        target = self.root / path
        data = target.read_text(encoding="utf-8")
        self.assertIn(old, data)
        target.write_text(data.replace(old, new, 1), encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(self.root / "tools/validar.py")],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(expected, result.stderr)

    def test_metodo_ausente(self):
        self.check(
            "docs/matriz.csv", "RID:132", "RID:99999", "referência estática inválida"
        )

    def test_chave_ausente(self):
        self.check(
            "docs/matriz.csv",
            "XML:0005",
            "XML:inexistente",
            "referência estática inválida",
        )

    def test_id_repetido(self):
        self.check("docs/matriz.csv", "FM-002", "FM-001", "duplicado")

    def test_estado_prematuro(self):
        self.check("docs/matriz.csv", ",implementado,", ",homologado,", "revisar evidência")

    def test_evento_sem_metodo(self):
        self.check(
            "docs/indices/eventos.csv",
            "1144,clubsPlayers",
            "99999,clubsPlayers",
            "RID não encontrado",
        )

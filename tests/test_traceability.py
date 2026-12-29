"""Contratos da matriz de homologação. Nenhuma conexão ao processo."""
import csv
from itertools import product
from pathlib import Path
from struct import calcsize
from unittest import TestCase

import test_editing as fixture
from src.fm2008.panels import resolve

DOCS = Path(__file__).resolve().parents[1] / 'docs'
PHASE = DOCS / 'fase14-5-1'


def rows(path, delimiter=';'):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream, delimiter=delimiter))


class Traceability(TestCase):
    def test_scenarios(self):
        original = rows(DOCS / 'matriz.csv', ',')
        features = rows(PHASE / 'funcionalidades.csv')
        cases = rows(PHASE / 'homologacao.csv')
        self.assertEqual(len(features), 59)
        self.assertEqual([(f['id'], f['funcao'], f['origem']) for f in features],
                         [(m['id'], m['funcionalidade'], m['referencias']) for m in original])
        expected = set(product((f['id'] for f in features), (44497, 48774, 52395, 52512)))
        self.assertEqual(len(cases), 236)
        self.assertEqual({(c['id'], int(c['build'])) for c in cases}, expected)
        for case in cases:
            self.assertIn(case['estado'], ('pendente de homologação', 'aprovado', 'reprovado'))
            if case['estado'] != 'pendente de homologação':
                self.assertTrue(case['evidencia'].strip() and case['resultado'].strip())

    def test_fields(self):
        expected = rows(PHASE / 'campos.csv')
        self.assertEqual(len(expected), 158)
        self.assertEqual(len({(r['painel'], r['campo']) for r in expected}), 158)
        panels = dict(jogador=11, atributos=11, posicoes=11, comissao=13,
                      clube=77, equipe=501, financas=77, nacao=11, classificacao=11)
        self.assertEqual({c[1] for c in fixture.CASES}, {44497, 48774, 52395, 52512})
        for case in fixture.CASES:
            sample = fixture.EditingTests()
            sample.prepare(case)
            actual = []
            for panel, key in panels.items():
                slot = 0 if panel == 'classificacao' else None
                view = resolve(sample.mem, sample.index, panel, key, slot)
                occupied = set()
                for name, (offset, fmt, (low, high)) in view.layout.items():
                    span = set(range(offset, offset + calcsize('<' + fmt)))
                    self.assertTrue(occupied.isdisjoint(span), (case[1], panel, name))
                    occupied.update(span)
                    actual.append(dict(painel=panel, campo=name, offset_decimal=str(offset),
                                       formato=fmt, minimo=str(low), maximo=str(high)))
            self.assertCountEqual(actual, expected, case[1])

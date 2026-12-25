from contextlib import nullcontext, redirect_stdout
from dataclasses import replace
from datetime import date
from io import StringIO
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import csv
from struct import calcsize
from test_player import PlayerMatch, CASES
from src.fm2008 import Contract, LoanContract, Player
from src.fm2008.contracts import read_contracts, FORMATS, TRANSFER, LOAN
from src.fm2008.loader import CONTRACT, LoadError
from src.fm2008.entities import build_index
from src.fm2008.__main__ import main


def rows(name):
    with (Path(__file__).resolve().parents[1] / "docs/indices" / (name + ".csv")).open(
        encoding="utf8"
    ) as f:
        return list(csv.DictReader(f))


class Contracts(TestCase):
    def setUp(self):
        self.m = PlayerMatch()
        self.c, self.l = read_contracts(self.m, 0x50000)

    def test_layout(self):
        keys = "PlayerPointer ClubPointer Salario DataInicioDM DataInicioAno DataFimDM DataFimAno SquadStatus TransfLoanStatus Unhappy Happiness SquadNumber AgreedPrice ApearsBonus GoalBonus CleanSheetBonus".split()
        mapping = dict(zip(keys, CONTRACT))
        self.assertEqual(len(mapping), len(CONTRACT))
        for rid, count in (("356", 12), ("363", 6)):
            subset = [r for r in rows("contratos") if r["carga"] == rid]
            self.assertEqual(len(subset), count + 2)
            used = set()
            for r in subset:
                k = mapping[r["simbolo"].split("Offset")[1]]
                self.assertEqual(
                    [int(v) for key, v in r.items() if key.startswith("v8")],
                    [CONTRACT[k]] * 4,
                )
                self.assertEqual(r["gravado"] == "-", k in ("player", "club"))
                size = {
                    "ByteValue": 1,
                    "16BitsValue": 2,
                    "32BitsValue": 4,
                    "64BitsValue": 8,
                }[r["tipo"]]
                self.assertEqual(size, calcsize("<" + FORMATS[k]))
                area = set(range(CONTRACT[k], CONTRACT[k] + size))
                self.assertFalse(area & used)
                used.update(area)

    def test_builds(self):
        for case in CASES:
            m = PlayerMatch(case)
            idx = build_index(m, m.snapshot())
            p = Player.from_id(m, idx, 11)
            self.assertEqual(p.contract.clubs(idx)[0].id, 77)
            self.assertIsInstance(p.loan, LoanContract)
            self.assertEqual((p.loan.salary, p.loan.agreed_price), (777, 50000))
            for slot in (1, 3, 4):
                e = idx.at("comissao", slot)
                m.put(e.ptr + 160, 0xB3000)
                c = Contract.from_staff(m, idx, e)
                self.assertEqual(c, p.contract)
                self.assertEqual(
                    c.with_amounts("EUR", salary=145), replace(c, salary=100)
                )
            self.assertIsNone(Player.from_id(m, idx, 14).loan)
            m.put(0xB3000, 0)
            self.assertEqual(read_contracts(m, 0x50000), (None, p.loan))
            m.put(0x50000 + 396, 0)
            self.assertEqual(read_contracts(m, 0x50000), (None, None))

    def test_money(self):
        for term in (self.c, self.l):
            base = term.with_amounts(**dict.fromkeys(term.money_fields, 100))
            for cur, display, legacy in [
                ("EUR", 145, 210),
                ("USD", 193, 372),
                ("GBP", 100, 100),
            ]:
                scaled = base.amounts(cur)
                self.assertEqual(set(scaled.values()), {display})
                self.assertEqual(base.with_amounts(cur, **scaled), base)
                self.assertEqual(
                    set(base.preview_original_save(cur).amounts().values()), {legacy}
                )
        with self.assertRaises(ValueError):
            self.l.with_amounts(goal_bonus=1)
        with self.assertRaises(OverflowError):
            self.c.with_amounts(salary=2**31)

    def test_status(self):
        combos = set()
        for t in TRANSFER:
            for l in LOAN:
                c = self.c.with_statuses(t, l)
                self.assertEqual(c.statuses, (t, l))
                self.assertEqual(c.preview_original_statuses(), (t, l))
                combos.add(c.transfer_loan)
        self.assertEqual(len(combos), 12)
        for code in (0, 2, 64, 255):
            c = replace(self.c, transfer_loan=code)
            self.assertIsNone(c.statuses)
            self.assertEqual(c.preview_original_statuses(), (4, 0))
            self.assertEqual(c.with_squad(number=99).transfer_loan, code)
        for role in range(1, 8):
            self.assertEqual(
                self.c.with_squad(squad_status=role), replace(self.c, squad_status=role)
            )
        with self.assertRaises(ValueError):
            self.c.with_statuses(0, 2)
        with self.assertRaises(ValueError):
            self.c.with_squad(number=256)

    def test_flags(self):
        for i, r in enumerate(rows("insatisfacao")):
            self.assertEqual(
                (int(r["chave"]), int(r["mascara"], 16)), (2000 + i, 1 << i)
            )
            self.assertEqual(self.c.with_reasons([i]).reasons, (i,))
        self.assertEqual(self.c.with_reasons(range(64)).unhappy, 2**64 - 1)
        self.assertEqual(self.c.with_reasons([]).unhappy, 0)
        self.assertEqual(self.c.with_reasons([63, 0, 0]).reasons, (0, 63))
        with self.assertRaises(ValueError):
            self.c.with_reasons([64])

    def test_dates(self):
        for term in (self.c, self.l):
            d = term.with_dates(start=date(2008, 2, 29), end=date(2008, 12, 31))
            self.assertEqual((d.start_day, d.end_day), (59, 365))
            self.assertEqual((d.start, d.end), (date(2008, 2, 29), date(2008, 12, 31)))
            self.assertIsNone(replace(d, end_year=2007).end)

    def test_stale(self):
        for addr in (0x50000 + 396, 0xB3000, 0xB3004, 0xB5008, 0xB6000, 0xB6004):
            original = self.m.read
            seen = set()

            def change(a, n):
                if a == addr and a in seen:
                    return bytes(n)
                seen.add(a)
                return original(a, n)

            with patch.object(self.m, "read", side_effect=change), self.assertRaises(
                LoadError
            ):
                read_contracts(self.m, 0x50000)

    def test_cli(self):
        out = StringIO()
        with patch(
            "src.fm2008.__main__.game",
            return_value=nullcontext((self.m, self.m.version, self.m.private)),
        ), redirect_stdout(out):
            main(["--player", "11", "--moeda", "EUR"])
        for token in (
            "Preço acordado EUR 72500",
            "Salário EUR 1127",
            "Insatisfação 2063",
            "Clube de Futebol do Norte",
        ):
            self.assertIn(token, out.getvalue())

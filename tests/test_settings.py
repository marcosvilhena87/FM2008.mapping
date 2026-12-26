"""FM-024 e FM-025. Catálogos, persistência local e integração por build."""
import hashlib
import io
import os
from contextlib import redirect_stdout, redirect_stderr, nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

import test_session
from src.fm2008 import Preferences, Settings, ConfigError, EditorSession, windows
from src.fm2008.settings import BUILTIN, NODE_KEYS
from src.fm2008.__main__ import main
from src.fm2008.session import NODES
from src.fm2008.loader import LoadError
from tools.auditoria_global import HASHES


class SettingsTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.store = Settings(self.folder)
        self.path = self.folder / "config.xml"

    def test_original_files(self):
        self.assertEqual(hashlib.sha256(Preferences().xml()).hexdigest(), HASHES["config.xml"])
        for name in ("english.xml", "portugues.xml"):
            self.assertEqual(hashlib.sha256((BUILTIN/name).read_bytes()).hexdigest(),
                             HASHES["Languages/"+name])
        en, pt = (set(self.store.languages[name].strings)
                  for name in ("english.xml", "portugues.xml"))
        self.assertEqual((len(en), len(pt), len(en & pt), len(en | pt)), (546, 544, 540, 550))
        self.assertIn("", pt)
        self.assertEqual(set(NODE_KEYS), {n for group in NODES.values() for n in group})

    def test_languages(self):
        s = self.store
        self.assertEqual(s.get_string("0010"), "Editor Options")
        s.preview(language="portugues.xml")
        self.assertEqual(s.get_string("0010"), "Editor Options")
        s.confirm()
        self.assertEqual(s.get_string("0010"), "Opções do Editor")
        self.assertEqual(s.get_string("0001"), "Versão detectada ")
        self.assertEqual(s.get_string("btnClearList"), "")
        self.assertEqual(s.label("btnClearList"), "&Clear")
        self.assertEqual(s.label("sem-chave", "Anterior"), "Anterior")
        s.set_string("0010", "Opções & ações")
        s.set_string("nova", "Teste")
        s.export("local.xml", "Local", {"nova": "A < B"})
        s.preview(language="local.xml")
        s.confirm()
        other = Settings(self.folder)
        self.assertEqual(other.get_string("nova"), "A < B")
        self.assertEqual(other.get_string("0010"), "Opções & ações")
        with self.assertRaises(ConfigError):
            other.export("english.xml", "X", {})

    def test_roundtrip(self):
        s = self.store
        self.assertFalse(self.path.exists())
        s.preview(debug=True, scale=100)
        s.cancel()
        self.assertFalse(self.path.exists())
        for money in ("GBP", "EUR", "USD"):
            for scale in (20, 100):
                for flag in (True, False):
                    for lang in ("english.xml", "portugues.xml"):
                        draft = s.preview(language=lang, currency=money, scale=scale, debug=flag)
                        self.assertEqual(s.confirm(), draft)
                        self.assertEqual(Settings(self.folder).current, draft)
                        self.assertEqual(draft.multiplier * scale, 100)
                        self.assertEqual(self.path.read_bytes(), draft.xml())

    def test_invalid_and_conflicts(self):
        s = self.store
        for values in (dict(currency="BRL"), dict(language="../english.xml"),
                       dict(language="C:\\foo.xml"), dict(language="missing.xml"),
                       dict(scale=True), dict(scale=5), dict(debug=1)):
            with self.assertRaises(ConfigError):
                s.preview(**values)
        s.preview(currency="EUR")
        other = Settings(self.folder)
        other.preview(currency="USD")
        other.confirm()
        with self.assertRaises(ConfigError):
            s.confirm()
        self.assertEqual(s.current, Preferences())
        self.assertEqual(s.draft.currency, "EUR")
        s.cancel()
        self.assertEqual(s.reload(), other.current)
        for bad in (b"<Config>", b"<!DOCTYPE Config><Config/>", b"<Bad/>",
                    Preferences().xml().replace(b"False", b"invalid"),
                    Preferences().xml().replace(b">5<", b">2<"),
                    Preferences().xml().replace(b"</Config>", b"<Debug>True</Debug></Config>")):
            self.path.write_bytes(bad)
            with self.assertRaises(ConfigError):
                s.reload()
            self.assertEqual(s.current, other.current)
            self.assertEqual(self.path.read_bytes(), bad)

    def test_bad_catalog_and_failed_commit(self):
        s = self.store
        folder = self.folder / "Languages"
        folder.mkdir()
        s.preview()
        s.confirm()
        old = self.path.read_bytes()
        s.preview(language="portugues.xml")
        (folder/"portugues.xml").write_text("<bad/>")
        with self.assertRaises(ConfigError):
            s.confirm()
        self.assertEqual(s.current, Preferences())
        self.assertEqual(self.path.read_bytes(), old)
        s.cancel()
        s.reload()
        self.assertIn("portugues.xml", s.errors)
        s.preview(debug=True)
        with patch("src.fm2008.settings.os.replace", side_effect=OSError("falha")):
            with self.assertRaises(OSError):
                s.confirm()
        self.assertFalse(s.current.debug)
        self.assertEqual(self.path.read_bytes(), old)
        self.assertEqual(set(self.folder.iterdir()), {self.path, folder})

    def test_cli(self):
        args = ["opcoes", "--config-dir", str(self.folder), "--idioma", "portugues.xml",
                "--moeda", "USD", "--escala", "100", "--debug", "sim", "--texto", "0010"]
        out = io.StringIO()
        with redirect_stdout(out):
            main(args)
            main(args+["--cancelar"])
            self.assertFalse(self.path.exists())
            main(args+["--confirmar"])
        self.assertIn("Opções do Editor", out.getvalue())
        self.assertEqual(self.store.reload(), Preferences("portugues.xml", "USD", True, 100))
        f = test_session.SessionTests()
        next(f.builds())
        m = f.mem
        for flags, currency, scale in (([], "USD", 100), (["--moeda","GBP","--escala","20"],"GBP",20)):
            output, err = io.StringIO(), io.StringIO()
            with patch("src.fm2008.__main__.game", return_value=nullcontext((m,m.version,m.private))), \
                    redirect_stdout(output), redirect_stderr(err):
                main(["--config-dir", str(self.folder), "--player", "11"] + flags)
            self.assertIn("Informação do Jogador", output.getvalue())
            self.assertIn("Valor "+currency, output.getvalue())
            self.assertIn(f"escala {scale}", output.getvalue())
            self.assertIn("Debug", err.getvalue())

    def test_four_builds(self):
        f = test_session.SessionTests()
        for i, original in enumerate(f.builds()):
            m = f.mem
            folder = self.folder / str(i)
            s = EditorSession(m, original._index, m.version, m.private,
                              writer=f.write, config_dir=folder)
            s.open_current()
            before = s.active
            labels = s.sections()
            s.preview_options(language="portugues.xml", currency="EUR", scale=100, debug=True)
            with self.assertRaises(LoadError) as cm:
                s.section("playerAttributes")
            self.assertIn("opções", str(cm.exception))
            s.confirm_options()
            self.assertEqual(s.active, before)
            self.assertNotEqual(s.sections(), labels)
            self.assertEqual(s.displayed_values("jogador")["value"], 29000)
            plan = s.prepare_displayed("jogador", value=14500)
            self.assertEqual(plan.changes[0].after, 10000)
            s.cancel(plan)
            s.section("playerAttributes")
            self.assertEqual(s.displayed_values("atributos")["Crossing"], 53)
            self.assertIn("ficha", s.diagnostics)
            s.preview_options(scale=20, debug=False)
            s.confirm_options()
            self.assertEqual(s.diagnostics, {})
            plan = s.prepare_displayed("atributos", Crossing=10, Dribling=18)
            self.assertEqual([(c.name,c.after) for c in plan.changes], [("Dribling",90)])
            self.assertTrue(s.save(plan).ok)
            self.assertEqual(m.read(0xB0035, 2), bytes((53,90)))
            s.reload()
            self.assertEqual(s.preferences.currency, "EUR")
            s.search(13, "comissao")
            s.add(0)
            s.open_item(0)
            shot = s.section("staffAttributes")
            self.assertEqual(s.displayed_values("comissao"), shot.career.attributes.display(20))
            external = Settings(folder)
            external.preview(currency="USD", debug=True)
            external.confirm()
            self.assertEqual(s.reload_options().currency, "USD")
            with patch.object(windows, "_connection", return_value=nullcontext((m,m.version,m.private,None))):
                with windows.editor_game(config_dir=folder) as fresh:
                    self.assertEqual(fresh.preferences, external.current)
                    self.assertIn("carga", fresh.diagnostics)

    @skipUnless(os.getenv("FMRTE_EXE"), "Defina FMRTE_EXE")
    def test_original_cil(self):
        from tools.cil import CILReader
        reader = CILReader.from_file(os.environ["FMRTE_EXE"])
        def code(rid):
            return [str(i.operand).split("::")[-1] for i in reader.method(rid).instructions]
        for rid, name in ((65, "get_AttributesRangeMultiplier"), (66, "ReadXml"),
                          (67, "GetValues"), (68, "saveConfig"), (69, "set_DialogResult"),
                          (114, "getString"), (115, "changeLang"), (168, "loadLanguage"),
                          (623, "ReadXml"), (627, "Contains"), (628, "Remove"),
                          (638, "ReadXml"), (639, "WriteXml"), (1345, "get_Debug")):
            self.assertIn(name, code(rid))
        table = reader.tables
        currencies = {}
        for row in table.rows("Constant"):
            field = table.resolve(row, "Parent")
            if field.table == "Field" and reader._label(field).startswith("FM_Editor.GameCurrencies::"):
                currencies[table.resolve(field, "Name")] = int.from_bytes(table.resolve(row, "Value"), "little")
        self.assertEqual(currencies, {"Euro": 0, "Pound": 1, "Dollar": 2})
        for rid, op in ((846, "div"), (847, "mul"), (1260, "div"), (1261, "mul")):
            self.assertIn("get_AttributesRangeMultiplier", code(rid))
            self.assertIn(op, [i.opcode for i in reader.method(rid).instructions])
        labels = code(110)
        for node, key in NODE_KEYS.items():
            start = labels.index(repr(node))
            self.assertIn(repr(key), labels[start+1:start+5])

    def test_options_isolate_pending_edit(self):
        f = test_session.SessionTests()
        for base in f.builds():
            m = f.mem
            s = EditorSession(m, base._index, m.version, m.private, config_dir=self.folder)
            s.open_current()
            plan = s.prepare("jogador", fitness=9000)
            with self.assertRaises(LoadError):
                s.preview_options(scale=100)
            with self.assertRaises(LoadError):
                s.reload_options()
            s.cancel(plan)
            s.preview_options(currency="USD")
            s.cancel_options()
            self.assertEqual(s.preferences.currency, "GBP")
            s.preview_options(currency="EUR")
            with patch("src.fm2008.settings.os.replace", side_effect=OSError("falha")):
                with self.assertRaises(OSError):
                    s.confirm_options()
            self.assertEqual(s.preferences, Preferences())
            s.cancel_options()
            self.assertEqual(s.active.entity.id, 11)
            self.assertFalse(self.path.exists())
            self.assertFalse(f.calls)

    def test_amounts_and_rounding(self):
        for currency, amount in (("EUR", 145), ("USD", 193), ("GBP", 100)):
            prefs = Preferences(currency=currency)
            self.assertEqual(prefs.money(100), amount)
            self.assertEqual(prefs.money(amount, to_pounds=True), 100)
        self.assertEqual(Preferences(currency="EUR").money(10), 14)
        self.assertEqual(Preferences(currency="EUR").money(30), 44)

    def test_updated_catalog(self):
        s = self.store
        s.export("custom.xml", "Custom", {"0010": "Primeiro"})
        path = self.folder / "Languages" / "custom.xml"
        s.preview(language="custom.xml")
        s.confirm()
        path.write_bytes(path.read_bytes().replace(b"Primeiro", b"Segundo"))
        self.assertEqual(s.get_string("0010"), "Primeiro")
        s.reload()
        self.assertEqual(s.get_string("0010"), "Segundo")
        path.write_bytes(b"<Language/>")
        with self.assertRaises(ConfigError):
            s.reload()
        self.assertEqual(s.get_string("0010"), "Segundo")

    def test_export_preserves_active_catalog(self):
        s = self.store
        s.set_string("0010", "Título local")
        s.export("copia.xml", "Cópia", {"texto": "A\r\nB"})
        self.assertEqual(s.get_string("0010"), "Título local")
        self.assertEqual(s.languages["copia.xml"].strings["texto"], "A\r\nB")
        s.preview(language="copia.xml")
        s.confirm()
        (self.folder / "Languages" / "copia.xml").unlink()
        s.export("backup.xml", "Backup", {})
        self.assertEqual(s.get_string("0010"), "Título local")

    def test_invalid_filename_and_dictionary(self):
        for bad in (" idioma.xml", "A?.xml", "NUL.xml", ".xml"):
            with self.subTest(bad=bad), self.assertRaises(ConfigError):
                self.store.export(bad, "X", {})
        folder = self.folder / "Languages"
        folder.mkdir(exist_ok=True)
        xml = (BUILTIN / "english.xml").read_bytes()
        (folder/"wrong.xml").write_bytes(xml.replace(b"System.Collections.SortedList", b"Invalid"))
        self.store.reload()
        self.assertIn("wrong.xml", self.store.errors)

    def test_no_overwrite_during_display_conversion(self):
        f = test_session.SessionTests()
        for s in f.builds():
            s.open_current()
            prepare = s._edit.prepare

            def mutate(*args, **kwargs):
                f.mem.write(0x50000+36, "i", 88888)
                return prepare(*args, **kwargs)

            with patch.object(s._edit, "prepare", side_effect=mutate):
                with self.assertRaises(LoadError):
                    s.prepare_displayed("jogador", value=10000)
            self.assertFalse(f.calls)
            s.cancel(s.prepare_displayed("jogador", value=10000))

    def test_every_translation_key(self):
        import csv
        from src.fm2008.settings import Language
        path = Path(__file__).resolve().parents[1] / "docs/indices/idiomas.csv"
        with path.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        keys = ["" if r["chave"] == "(vazia)" else r["chave"] for r in rows]
        self.assertEqual(len(keys), 550)
        self.assertEqual(len(set(keys)), 550)
        english = self.store.languages["english.xml"].strings
        for filename, col in (("english.xml", "ingles"), ("portugues.xml", "portugues")):
            self.store.preview(language=filename)
            self.store.confirm()
            current = Settings(self.folder)
            lang = current.language
            expected = {key for key, row in zip(keys, rows) if row[col] == "1"}
            self.assertEqual(set(lang.strings), expected)
            self.assertEqual(Language.parse(filename, lang.xml()), lang)
            for key in keys:
                literal = lang.strings.get(key, "")
                self.assertEqual(current.get_string(key), literal)
                self.assertEqual(current.label(key, "?"), literal or english.get(key) or "?")
            self.assertTrue(all(current.get_string(k) for k in NODE_KEYS.values()))

    def test_all_panels_with_preferences(self):
        from src.fm2008.panels import resolve
        from src.fm2008.coach import COACH_FIELDS
        panels = (
            ("jogador", 11, "playerDetails", "jogador", "value", 10000),
            ("jogador", 11, "playerAttributes", "atributos", "Crossing", 90),
            ("jogador", 11, "playerPositions", "posicoes", "NewPosAtcMidCenter", 20),
            ("comissao", 13, "staffAttributes", "comissao", "CoachDetermination", 90),
            ("clube", 77, "clubDetails", "clube", "morale", 12),
            ("clube", 77, "clubDetails", "financas", "cash", -270000),
            ("equipe", 501, "clubDetails", "equipe", "reputation", 7200),
            ("nacao", 11, "nationDetails", "nacao", "development", 1),
            ("liga", 11, "leagueStandings", "classificacao", "points", -3),
        )
        scaled = {"CoachDetermination", *COACH_FIELDS[26:]}
        f = test_session.SessionTests()
        total = 0
        for original in f.builds():
            m = f.mem
            s = EditorSession(m, original._index, m.version, m.private,
                              writer=f.write, config_dir=self.folder)
            baseline = m.data.copy()
            for currency, rate in (("EUR", 1.45), ("GBP", 1.0), ("USD", 1.93)):
                for scale, factor in ((20, 5), (100, 1)):
                    lang = "english.xml" if scale == 20 else "portugues.xml"
                    s.preview_options(language=lang, currency=currency, scale=scale)
                    s.confirm_options()
                    for kind, key, node, panel, field, edited in panels:
                        with self.subTest(build=m.private, currency=currency, scale=scale, panel=panel):
                            s.clear()
                            s.search(key, kind)
                            s.add(0)
                            s.open_item(0)
                            s.section(node)
                            self.assertEqual(s.sections()[node], s.languages[lang].strings[NODE_KEYS[node]])
                            slot = 0 if panel == "classificacao" else None
                            raw = resolve(m, original._index, panel, key, slot)
                            shown = s.displayed_values(panel, slot=slot)
                            self.assertEqual(set(shown), set(raw.layout))
                            for name, value in shown.items():
                                source = raw.get(name)
                                if (name in ("value", "asking_price") or
                                        (panel == "financas" and name != "percentage")):
                                    source = round(source * rate)
                                elif panel == "atributos" or name in scaled:
                                    source //= factor
                                self.assertEqual(value, source, name)
                                total += 1
                            requested = edited
                            if field in ("cash", "value"):
                                requested = round(edited * rate)
                            elif panel in ("atributos", "comissao"):
                                requested //= factor
                            shown[field] = requested
                            plan = s.prepare_displayed(panel, slot=slot, **shown)
                            self.assertEqual([(c.name, c.after) for c in plan.changes], [(field, edited)])
                            result = s.save(plan)
                            self.assertTrue(result.ok, result.error)
                            self.assertEqual(s.displayed_values(panel, slot=slot)[field], requested)
                            self.assertTrue(s.save(s.restore_plan(result)).ok)
                            self.assertEqual(baseline, m.data)
        self.assertEqual(total, 158 * 4 * 3 * 2)

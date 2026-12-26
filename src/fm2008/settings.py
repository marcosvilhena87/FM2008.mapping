"""Configuração do editor e catálogos XML do FMRTE 2008."""
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path, PureWindowsPath
from tempfile import NamedTemporaryFile
from types import MappingProxyType
from typing import Mapping
from xml.etree import ElementTree as ET
import os

from .player_info import convert

CURRENCIES = MappingProxyType({"Euro": "EUR", "Pound": "GBP", "Dollar": "USD"})
BUILTIN = Path(__file__).with_name("Languages")


class ConfigError(ValueError):
    pass


_RESERVED = {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"} | {
    prefix + digit for prefix in ("COM", "LPT") for digit in "123456789¹²³"
}


def _filename(value):
    if (type(value) is not str or not value.casefold().endswith(".xml")
            or value.strip() != value or not value[:-4].strip(" .")
            or value.split(".")[0].rstrip().upper() in _RESERVED
            or PureWindowsPath(value).name != value or any(c in '<>:"|?*' for c in value)
            or any(ord(c) < 32 for c in value)):
        raise ConfigError("Use apenas o nome do arquivo XML do idioma")
    return value


def _xml(data, tag):
    try:
        text = data.decode("utf-8-sig")
        if "<!DOCTYPE" in text or "<!ENTITY" in text or "\x00" in text:
            raise ConfigError("Declaração XML não permitida")
        root = ET.fromstring(text)
    except (ET.ParseError, UnicodeError) as exc:
        raise ConfigError(f"XML inválido em {tag}: {exc}") from exc
    if root.tag != tag or root.get("className", "FM_Editor."+tag) != "FM_Editor."+tag:
        raise ConfigError(f"Raiz inesperada para {tag}")
    return root


@dataclass(frozen=True)
class Preferences:
    language: str = "english.xml"
    currency: str = "GBP"
    debug: bool = False
    scale: int = 20

    def __post_init__(self):
        _filename(self.language)
        if self.currency not in CURRENCIES.values():
            raise ConfigError("Moeda inválida")
        if type(self.debug) is not bool:
            raise ConfigError("Debug exige um booleano")
        if type(self.scale) is not int or self.scale not in (20, 100):
            raise ConfigError("Escala inválida")

    @property
    def multiplier(self):
        return 100 // self.scale

    def money(self, amount, *, to_pounds=False):
        return convert(amount, self.currency, to_pounds=to_pounds)

    @classmethod
    def parse(cls, data):
        root = _xml(data, "Config")
        fields = {child.tag: (child.text or "").strip() for child in root}
        if (len(root) != 4 or any(len(c) for c in root) or
                set(fields) != {"LangFile", "Currency", "Debug", "AttributesRangeMultiplier"}):
            raise ConfigError("Campos ausentes, repetidos ou desconhecidos em config.xml")
        try:
            return cls(fields["LangFile"], CURRENCIES[fields["Currency"]],
                       {"true": True, "false": False}[fields["Debug"].lower()],
                       {"1": 100, "5": 20}[fields["AttributesRangeMultiplier"]])
        except KeyError as exc:
            raise ConfigError(f"Valor inválido em config.xml: {exc}") from exc

    def xml(self):
        root = ET.Element("Config", className="FM_Editor.Config")
        ET.SubElement(root, "LangFile").text = self.language
        ET.SubElement(root, "Currency").text = next(k for k, v in CURRENCIES.items()
                                                    if v == self.currency)
        ET.SubElement(root, "Debug").text = str(self.debug)
        ET.SubElement(root, "AttributesRangeMultiplier").text = str(self.multiplier)
        return ET.tostring(root, encoding="utf-8")


@dataclass(frozen=True)
class Language:
    filename: str
    name: str
    strings: Mapping[str, str]

    @classmethod
    def parse(cls, filename, data):
        root = _xml(data, "Language")
        if (len(root) != 2 or not (root.findtext("Name") or "").strip()
                or root.find("Strings") is None or len(root.find("Name"))
                or root.find("Strings").get("className", "System.Collections.SortedList")
                != "System.Collections.SortedList"):
            raise ConfigError(f"Idioma incompleto: {filename}")
        values = {}
        for entry in root.find("Strings"):
            key = entry.get("key")
            if (entry.tag != "DictionaryEntry" or len(entry) or key is None or key in values
                    or entry.get("className", "System.String") != "System.String"):
                raise ConfigError(f"Entrada inválida ou repetida em {filename}: {key}")
            values[key] = entry.text or ""
        if not values:
            raise ConfigError(f"Idioma vazio: {filename}")
        return cls(_filename(filename), root.findtext("Name").strip(), MappingProxyType(values))

    def xml(self):
        root = ET.Element("Language", className="FM_Editor.Language")
        ET.SubElement(root, "Name").text = self.name
        strings = ET.SubElement(root, "Strings", className="System.Collections.SortedList")
        for key, value in sorted(self.strings.items()):
            ET.SubElement(strings, "DictionaryEntry", key=key, className="System.String").text = value
        # XML normaliza CR literal para LF ao ler, inclusive em traduções.
        return ET.tostring(root, encoding="utf-8").replace(b"\r", b"&#13;")


@lru_cache(maxsize=2)
def _builtin(filename):
    return Language.parse(filename, (BUILTIN / filename).read_bytes())


def _read(path):
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def _write(path, data, previous):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            tmp = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if path.is_symlink() or _read(path) != previous:
            raise ConfigError("Arquivo alterado externamente. Recarregue antes de confirmar")
        os.replace(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


class Settings:
    """Uma instância por editor. As fichas consultam o mesmo estado confirmado."""

    def __init__(self, directory="."):
        self.directory = Path(directory).resolve()
        self.path = self.directory / "config.xml"
        self._draft = None
        self.reload()

    @property
    def current(self):
        return self._current

    @property
    def draft(self):
        return self._draft

    @property
    def language(self):
        return self._languages[self.current.language]

    @property
    def languages(self):
        return self._languages

    def _catalogs(self):
        result = {name: _builtin(name) for name in ("english.xml", "portugues.xml")}
        folder = self.directory / "Languages"
        errors = {}
        if folder.is_dir() and folder.resolve() != BUILTIN.resolve():
            for path in sorted(folder.iterdir()):
                if path.suffix.lower() != ".xml" or not path.is_file():
                    continue
                try:
                    if path.is_symlink():
                        raise ConfigError("Link de idioma indisponível")
                    result[path.name] = Language.parse(path.name, path.read_bytes())
                except (OSError, ConfigError) as exc:
                    errors[path.name] = str(exc)
        return MappingProxyType(result), MappingProxyType(errors)

    def _activate(self, prefs, data, *, save=False):
        languages, errors = self._catalogs()
        if prefs.language in errors or prefs.language not in languages:
            raise ConfigError(errors.get(prefs.language, f"Idioma ausente: {prefs.language}"))
        if save:
            _write(self.path, data, self._original)
        self._current, self._original = prefs, data
        self._languages, self.errors = languages, errors
        self._draft = None
        return prefs

    def reload(self):
        if self._draft is not None:
            raise ConfigError("Confirme ou cancele as opções antes de recarregar")
        raw = _read(self.path)
        return self._activate(Preferences() if raw is None else Preferences.parse(raw), raw)

    def preview(self, **values):
        prefs = replace(self._draft or self.current, **values)
        if prefs.language not in self.languages or prefs.language in self.errors:
            raise ConfigError(f"Idioma indisponível: {prefs.language}")
        self._draft = prefs
        return prefs

    def cancel(self):
        self._draft = None
        return self.current

    def confirm(self):
        if self._draft is None:
            raise ConfigError("Nenhuma alteração em preparação")
        return self._activate(self._draft, self._draft.xml(), save=True)

    def get_string(self, key):
        """RID 627. A chave ausente resulta em texto vazio."""
        return self.language.strings.get(key, "")

    def set_string(self, key, value):
        """RID 628. Substituição em memória até a próxima carga."""
        if type(key) is not str or type(value) is not str:
            raise ConfigError("Chave e texto devem ser strings")
        current = self.language
        updated = replace(current, strings=MappingProxyType({**current.strings, key: value}))
        self._languages = MappingProxyType({**self._languages, current.filename: updated})

    def label(self, key, default=""):
        """RID 114 com extensão de recurso ao inglês."""
        return self.get_string(key) or self.languages["english.xml"].strings.get(key) or default

    def export(self, filename, name, changes):
        """Cria um catálogo derivado sem substituir os originais."""
        filename = _filename(filename)
        folder = self.directory / "Languages"
        if folder.is_symlink() or folder.resolve() == BUILTIN.resolve():
            raise ConfigError("Pasta de destino inválida")
        if filename.casefold() in {n.casefold() for n in self.languages}:
            raise ConfigError("Idioma já existente")
        if type(name) is not str or not name.strip() or any(
                type(k) is not str or type(v) is not str for k, v in changes.items()):
            raise ConfigError("Nome ou textos de idioma inválidos")
        catalog = Language(filename, name.strip(), {**self.language.strings, **changes})
        data = catalog.xml()
        checked = Language.parse(filename, data)
        if checked != catalog:
            raise ConfigError("O XML alteraria textos do catálogo")
        _write(folder / filename, data, None)
        self._languages = MappingProxyType({**self.languages, filename: checked})
        return checked


# RID 110. A identidade dos nós independe das traduções.
NODE_KEYS = {
    "staffDetails": "0014", "playerDetails": "0014", "playerAndStaffDetails": "0014",
    "staffAttributes": "0103", "playerAttributes": "0015", "playerAndStaffAttributes": "0015",
    "playerPositions": "0016", "playerAndStaffPositions": "0016",
    "playersPrefMoves": "0017", "playerStaffPrefMoves": "0017",
    "playerContract": "0018", "staffContract": "0018", "staffRelations": "0019",
    "playerRelations": "0019", "playerAndStaffRelations": "0019", "cloneCenter": "5000",
    "nationDetails": "0020", "clubPlayers": "0100", "clubDetails": "0021",
    "clubAffiliations": "0036", "leagueStandings": "0101",
}


def options_cli(argv):
    from argparse import ArgumentParser
    parser = ArgumentParser(prog="python -m src.fm2008 opcoes")
    parser.add_argument("--config-dir", default=".")
    parser.add_argument("--idioma", dest="language", metavar="ARQUIVO.xml")
    parser.add_argument("--moeda", dest="currency", type=str.upper, choices=tuple(CURRENCIES.values()))
    parser.add_argument("--escala", dest="scale", type=int, choices=(20, 100))
    parser.add_argument("--debug", choices=("sim", "nao"))
    parser.add_argument("--texto", action="append", default=[], metavar="CHAVE")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--confirmar", action="store_true")
    actions.add_argument("--cancelar", action="store_true")
    args = parser.parse_args(argv)
    try:
        store = Settings(args.config_dir)
        values = {k: getattr(args, k) for k in ("language", "currency", "scale")
                  if getattr(args, k) is not None}
        if args.debug:
            values["debug"] = args.debug == "sim"
        prefs = store.preview(**values)
        if args.confirmar:
            prefs = store.confirm()
            print("Configuração salva em", store.path)
        elif args.cancelar:
            prefs = store.cancel()
            print("Alterações canceladas")
        else:
            print("Prévia sem gravação")
        lang = store.languages[prefs.language]
        print(lang.strings.get("0010", "Opções"), lang.name, prefs.currency,
              f"1–{prefs.scale}", f"×{prefs.multiplier}", f"Debug={prefs.debug}")
        for item in store.languages.values():
            print(item.filename, item.name, len(item.strings))
        for name, reason in store.errors.items():
            print(name, reason)
        for key in args.texto:
            print(key, lang.strings.get(key) or store.languages["english.xml"].strings.get(key, ""))
    except (ConfigError, OSError) as exc:
        parser.error(str(exc))

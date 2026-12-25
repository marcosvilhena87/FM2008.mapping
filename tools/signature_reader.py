"""Assinaturas de metadados CLI (ECMA-335 II.23.2)."""

from dataclasses import dataclass
from typing import Optional

from .binary_reader import BinaryReader
from .metadata_tables import MetadataTablesReader, MetadataError


class SignatureError(ValueError):
    pass


@dataclass(frozen=True)
class Signature:
    kind: str
    type_name: str = ''
    parameters: tuple = ()
    flags: int = 0
    generic_count: int = 0
    sentinel: Optional[int] = None


COLUMNS = dict.fromkeys(('Field', 'MethodDef', 'MemberRef', 'TypeSpec', 'StandAloneSig'),
                        'Signature')
COLUMNS.update(Property='Type', MethodSpec='Instantiation')
PRIMITIVES = dict(enumerate(
    'bool char int8 uint8 int16 uint16 int32 uint32 int64 uint64 float32 float64 string'.split(), 2))
PRIMITIVES.update({24: 'native int', 25: 'native uint', 28: 'object'})


class SignatureReader:
    def __init__(self, tables=None):
        self.tables = tables

    @classmethod
    def from_file(cls, path):
        return cls(MetadataTablesReader.from_file(path))

    def read(self, row):
        if row.table not in COLUMNS or self.tables is None:
            raise SignatureError("Tabela sem assinatura ou contexto ausente")
        try:
            return self.decode(self.tables.resolve(row, COLUMNS[row.table]), row.table)
        except (MetadataError, SignatureError) as exc:
            raise SignatureError(f"{row.table} RID {row.rid}: {exc}") from exc

    def decode(self, blob, table='MethodDef'):
        parser = _Parser(blob, self.tables)
        try:
            result = parser.signature(table)
            if parser.r.remaining:
                raise SignatureError("Bytes excedentes")
            return result
        except (EOFError, MetadataError) as exc:
            raise SignatureError(f"Assinatura inválida na posição {parser.r.tell()}: {exc}") from exc


class _Parser:
    def __init__(self, blob, tables):
        self.r = BinaryReader(blob)
        self.tables = tables

    def number(self, signed=False):
        first = self.r.u8()
        if first < 128:
            value, bits = first, 7
        elif first < 192:
            value, bits = ((first & 63) << 8) | self.r.u8(), 14
        elif first < 224:
            value, bits = ((first & 31) << 24) | int.from_bytes(self.r.read(3), 'big'), 29
        else:
            raise SignatureError("Prefixo comprimido reservado")
        if signed:
            value = (value >> 1) - ((value & 1) << (bits - 1))
        if bits > 7:
            previous = 7 if bits == 14 else 14
            limit = 1 << (previous - int(signed))
            if (-limit if signed else 0) <= value < limit:
                raise SignatureError("Inteiro comprimido não mínimo")
        return value

    def reference(self):
        code = self.number()
        if code < 4 or code & 3 == 3:
            raise SignatureError("TypeDefOrRef inválido")
        if self.tables is None:
            return f"{('TypeDef', 'TypeRef', 'TypeSpec')[code & 3]}#{code >> 2}"
        row = self.tables.resolve_coded('TypeDefOrRef', code)
        if row.table == 'TypeSpec':
            return f'TypeSpec#{row.rid}'
        ns = self.tables.resolve(row, 'TypeNamespace')
        return (ns + '.' if ns else '') + self.tables.resolve(row, 'TypeName')

    def types(self, count, depth, context='type'):
        if count > self.r.remaining:
            raise SignatureError("Contagem de tipos excede a assinatura")
        return tuple(self.type(depth, context) for _ in range(count))

    def type(self, depth=0, context='type'):
        if depth > 64:
            raise SignatureError("Aninhamento excessivo")
        code = self.r.u8()
        def nested(mode='type'):
            return self.type(depth + 1, mode)

        if code in PRIMITIVES:
            return PRIMITIVES[code]
        if code == 1 and context in ('return', 'pointer'):
            return 'void'
        if code == 22 and context in ('return', 'param', 'local'):
            return 'typedref'
        if code in (17, 18):
            return ('valuetype ' if code == 17 else 'class ') + self.reference()
        if code in (19, 30):
            return ('!' if code == 19 else '!!') + str(self.number())
        if code == 15:
            return nested('pointer') + '*'
        if code == 16 and context in ('return', 'param', 'local', 'property'):
            return nested() + '&'
        if code == 29:
            return nested() + '[]'
        if code == 20:
            element = nested()
            rank = self.number()
            if not rank:
                raise SignatureError("Array sem dimensões")
            sizes = self.number()
            if sizes > rank:
                raise SignatureError("Excesso de tamanhos")
            lengths = tuple(self.number() for _ in range(sizes))
            bounds = self.number()
            if bounds > rank:
                raise SignatureError("Excesso de limites inferiores")
            lower = tuple(self.number(True) for _ in range(bounds))
            return f'{element}[rank={rank}, sizes={lengths}, lower={lower}]'
        if code == 21:
            marker = self.r.u8()
            if marker not in (17, 18):
                raise SignatureError("Base genérica inválida")
            base = ('class ' if marker == 18 else 'valuetype ') + self.reference()
            args = self.types(self.number(), depth + 1)
            if not args:
                raise SignatureError("Instância genérica vazia")
            return base + '<' + ', '.join(args) + '>'
        if code == 27:
            fn = self.signature('FnPtr', depth + 1)
            args = list(fn.parameters)
            if fn.sentinel is not None:
                args.insert(fn.sentinel, '...')
            return f'fnptr[{fn.flags:#x},{fn.generic_count}]({", ".join(args)}) -> {fn.type_name}'
        if code in (31, 32):
            modifier = 'modreq' if code == 31 else 'modopt'
            return f'{modifier}({self.reference()}) ' + nested(context)
        if code == 69 and context == 'local':
            return 'pinned ' + nested('local')
        raise SignatureError(f"Tipo inválido {code:#x} em {context}")

    def signature(self, table, depth=0):
        if table == 'TypeSpec':
            return Signature('type', self.type(depth))
        flags = self.r.u8()
        if flags == 6 and table in ('Field', 'MemberRef', 'StandAloneSig'):
            return Signature('field', self.type(depth), flags=flags)
        if flags == 7 and table == 'StandAloneSig':
            return Signature('locals', parameters=self.types(self.number(), depth, 'local'), flags=flags)
        if flags == 10 and table == 'MethodSpec':
            args = self.types(self.number(), depth)
            if not args:
                raise SignatureError("Método genérico sem argumentos")
            return Signature('methodspec', parameters=args, flags=flags)
        if table == 'Property' and flags in (8, 40):
            count = self.number()
            return Signature('property', self.type(depth, 'property'),
                             self.types(count, depth, 'param'), flags)
        if table not in ('MethodDef', 'MemberRef', 'StandAloneSig', 'FnPtr'):
            raise SignatureError("Cabeçalho incompatível com a tabela")
        convention = flags & 15
        allowed = (0, 5) if table in ('MethodDef', 'MemberRef') else range(6)
        if convention not in allowed or flags & 128 or (flags & 64 and not flags & 32):
            raise SignatureError("Convenção de chamada inválida")
        arity = self.number() if flags & 16 else 0
        if flags & 16 and not arity:
            raise SignatureError("Aridade genérica nula")
        count = self.number()
        result = self.type(depth, 'return')
        args, sentinel = [], None
        for i in range(count):
            if self.r.read_at(self.r.tell(), 1) == b'\x41':
                if convention != 5 or sentinel is not None or table == 'MethodDef':
                    raise SignatureError("Sentinela inválida")
                sentinel = i
                self.r.u8()
            args.append(self.type(depth, 'param'))
        return Signature('method', result, tuple(args), flags, arity, sentinel)

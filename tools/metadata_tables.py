"""Tabelas ECMA-335 II.22–24. Colunas numéricas preservam os valores originais."""

from dataclasses import dataclass
from struct import Struct

from .metadata_reader import MetadataError, MetadataReader


# Ordem por ID. @ identifica listas, não referências escalares.
SCHEMAS = """
Module Generation:u2 Name:s Mvid:g EncId:g EncBaseId:g
TypeRef ResolutionScope:ResolutionScope TypeName:s TypeNamespace:s
TypeDef Flags:u4 TypeName:s TypeNamespace:s Extends:TypeDefOrRef FieldList:@Field MethodList:@MethodDef
FieldPtr Field:Field
Field Flags:u2 Name:s Signature:b
MethodPtr Method:MethodDef
MethodDef RVA:u4 ImplFlags:u2 Flags:u2 Name:s Signature:b ParamList:@Param
ParamPtr Param:Param
Param Flags:u2 Sequence:u2 Name:s
InterfaceImpl Class:TypeDef Interface:TypeDefOrRef
MemberRef Class:MemberRefParent Name:s Signature:b
Constant Type:u1 Padding:u1 Parent:HasConstant Value:b
CustomAttribute Parent:HasCustomAttribute Type:CustomAttributeType Value:b
FieldMarshal Parent:HasFieldMarshal NativeType:b
DeclSecurity Action:u2 Parent:HasDeclSecurity PermissionSet:b
ClassLayout PackingSize:u2 ClassSize:u4 Parent:TypeDef
FieldLayout Offset:u4 Field:Field
StandAloneSig Signature:b
EventMap Parent:TypeDef EventList:@Event
EventPtr Event:Event
Event EventFlags:u2 Name:s EventType:TypeDefOrRef
PropertyMap Parent:TypeDef PropertyList:@Property
PropertyPtr Property:Property
Property Flags:u2 Name:s Type:b
MethodSemantics Semantics:u2 Method:MethodDef Association:HasSemantics
MethodImpl Class:TypeDef MethodBody:MethodDefOrRef MethodDeclaration:MethodDefOrRef
ModuleRef Name:s
TypeSpec Signature:b
ImplMap MappingFlags:u2 MemberForwarded:MemberForwarded ImportName:s ImportScope:ModuleRef
FieldRVA RVA:u4 Field:Field
ENCLog Token:u4 FuncCode:u4
ENCMap Token:u4
Assembly HashAlgId:u4 MajorVersion:u2 MinorVersion:u2 BuildNumber:u2 RevisionNumber:u2 Flags:u4 PublicKey:b Name:s Culture:s
AssemblyProcessor Processor:u4
AssemblyOS OSPlatformID:u4 OSMajorVersion:u4 OSMinorVersion:u4
AssemblyRef MajorVersion:u2 MinorVersion:u2 BuildNumber:u2 RevisionNumber:u2 Flags:u4 PublicKeyOrToken:b Name:s Culture:s HashValue:b
AssemblyRefProcessor Processor:u4 AssemblyRef:AssemblyRef
AssemblyRefOS OSPlatformID:u4 OSMajorVersion:u4 OSMinorVersion:u4 AssemblyRef:AssemblyRef
File Flags:u4 Name:s HashValue:b
ExportedType Flags:u4 TypeDefId:u4 TypeName:s TypeNamespace:s Implementation:Implementation
ManifestResource Offset:u4 Flags:u4 Name:s Implementation:Implementation
NestedClass NestedClass:TypeDef EnclosingClass:TypeDef
GenericParam Number:u2 Flags:u2 Owner:TypeOrMethodDef Name:s
MethodSpec Method:MethodDefOrRef Instantiation:b
GenericParamConstraint Owner:GenericParam Constraint:TypeDefOrRef
""".strip().splitlines()
TABLES = {}
for line in SCHEMAS:
    table, *columns = line.split()
    TABLES[table] = dict(column.split(':') for column in columns)
NAMES = tuple(TABLES)
CODED = {
    'TypeDefOrRef': (2, 1, 27),
    'HasConstant': (4, 8, 23),
    'HasCustomAttribute': (6, 4, 1, 2, 8, 9, 10, 0, 14, 23, 20, 17, 26, 27,
                           32, 35, 38, 39, 40, 42, 44, 43),
    'HasFieldMarshal': (4, 8),
    'HasDeclSecurity': (2, 6, 32),
    'MemberRefParent': (2, 1, 26, 6, 27),
    'HasSemantics': (20, 23),
    'MethodDefOrRef': (6, 10),
    'MemberForwarded': (4, 6),
    'Implementation': (38, 35, 39),
    'CustomAttributeType': (None, None, 6, 10),
    'ResolutionScope': (0, 26, 35, 1),
    'TypeOrMethodDef': (2, 6),
}
HEAPS = {'s': '#Strings', 'b': '#Blob', 'g': '#GUID'}


def tag_bits(kind):
    # CustomAttributeType reserva três bits, embora só use as tags 2 e 3.
    return 3 if kind == 'CustomAttributeType' else (len(CODED[kind]) - 1).bit_length()


@dataclass
class Row:
    table: str
    rid: int
    values: dict

    @property
    def token(self):
        return NAMES.index(self.table) << 24 | self.rid


class MetadataTablesReader:
    @classmethod
    def from_file(cls, path):
        return cls(MetadataReader.from_file(path))

    def __init__(self, metadata):
        self.metadata = metadata
        self.data = metadata.stream(metadata.tables_name)
        self.counts = dict.fromkeys(NAMES, 0)
        self.layouts = {}
        for i, count in metadata.row_counts.items():
            if not 0 <= i < len(NAMES) or not 0 <= count <= 0xffffff:
                raise MetadataError(f"Tabela ou contagem inválida: {i}, {count}")
            self.counts[NAMES[i]] = count
        offset = metadata.rows_offset
        for name, columns in TABLES.items():
            formats = {1: 'B', 2: 'H', 4: 'I'}
            fmt = Struct('<' + ''.join(formats[self.width(k)] for k in columns.values()))
            self.layouts[name] = offset, fmt
            offset += fmt.size * self.counts[name]
            if offset > len(self.data):
                raise MetadataError(f"Tabela truncada: {name}")
        self.end_offset = offset

    def _target(self, kind):
        name = kind[1:]
        pointer = 'MethodPtr' if name == 'MethodDef' else name + 'Ptr'
        return pointer if self.counts[pointer] else name

    def width(self, kind):
        if kind in HEAPS:
            return self.metadata.index_sizes[HEAPS[kind]]
        if kind in ('u1', 'u2', 'u4'):
            return int(kind[1])
        if kind in CODED:
            largest = max(self.counts[NAMES[i]] for i in CODED[kind] if i is not None)
            return 4 if largest >= 1 << (16 - tag_bits(kind)) else 2
        name = self._target(kind) if kind.startswith('@') else kind
        return 4 if self.counts[name] >= 65536 else 2

    def row(self, name, rid):
        if type(rid) is not int or not 1 <= rid <= self.counts.get(name, 0):
            raise MetadataError(f"RID inválido: {name} {rid}")
        base, fmt = self.layouts[name]
        fields = fmt.unpack_from(self.data, base + (rid - 1) * fmt.size)
        return Row(name, rid, dict(zip(TABLES[name], fields)))

    def rows(self, name):
        for rid in range(1, self.counts[name] + 1):
            yield self.row(name, rid)

    def resolve_token(self, token):
        if type(token) is not int or not 0 <= token <= 0xffffffff:
            raise MetadataError("Token inválido")
        if not token:
            return None
        table, rid = token >> 24, token & 0xffffff
        if table == 0x70:
            return self.metadata.user_string(rid)
        if table >= len(NAMES):
            raise MetadataError("Tabela de token desconhecida")
        return self.row(NAMES[table], rid)

    def resolve_coded(self, kind, value):
        if kind not in CODED or type(value) is not int or value < 0:
            raise MetadataError("Índice codificado inválido")
        if not value:
            return None
        rid, tag = divmod(value, 1 << tag_bits(kind))
        targets = CODED[kind]
        if tag >= len(targets) or targets[tag] is None:
            raise MetadataError(f"Tag reservada: {kind} {tag}")
        return self.row(NAMES[targets[tag]], rid)

    def resolve(self, row, column):
        kind = TABLES[row.table][column]
        value = row.values[column]
        if kind in HEAPS:
            return getattr(self.metadata, {'s': 'string', 'g': 'guid', 'b': 'blob'}[kind])(value)
        if kind in CODED:
            return self.resolve_coded(kind, value)
        if kind.startswith('@'):
            return self.members(row, column)
        if kind in TABLES:
            return self.row(kind, value) if value else None
        return value

    def members(self, row, column):
        kind = TABLES[row.table][column]
        if not kind.startswith('@'):
            raise MetadataError(f"Coluna não é lista: {column}")
        target = self._target(kind)
        start = row.values[column]
        limit = self.counts[target] + 1
        stop = (self.row(row.table, row.rid + 1).values[column]
                if row.rid < self.counts[row.table] else limit)
        if not 1 <= start <= stop <= limit or (row.rid == 1 and start != 1):
            raise MetadataError(f"Lista inválida: {row.table}.{column}")
        for rid in range(start, stop):
            item = self.row(target, rid)
            if target.endswith('Ptr'):
                item = self.row(kind[1:], next(iter(item.values.values())))
            yield item

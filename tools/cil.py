"""Desassemblador estático CIL para imagens CLI (Python 3.9+)."""

from dataclasses import dataclass

from .binary_reader import BinaryReader
from .signature_reader import SignatureReader


class CILError(ValueError):
    pass


# O sufixo após : descreve o operando. Os intervalos omitidos são reservados.
OPS = {}


def _block(start, names):
    for code, item in enumerate(names.split(), start):
        name, _, kind = item.partition(':')
        OPS[code] = name, kind


_block(0, """
nop break ldarg.0 ldarg.1 ldarg.2 ldarg.3 ldloc.0 ldloc.1 ldloc.2 ldloc.3
stloc.0 stloc.1 stloc.2 stloc.3 ldarg.s:u8 ldarga.s:u8 starg.s:u8
ldloc.s:u8 ldloca.s:u8 stloc.s:u8 ldnull ldc.i4.m1 ldc.i4.0 ldc.i4.1
ldc.i4.2 ldc.i4.3 ldc.i4.4 ldc.i4.5 ldc.i4.6 ldc.i4.7 ldc.i4.8
ldc.i4.s:i8 ldc.i4:i32 ldc.i8:i64 ldc.r4:f32 ldc.r8:f64
""")
_block(0x25, 'dup pop jmp:M call:M calli:S ret')
_BRANCHES = 'br brfalse brtrue beq bge bgt ble blt bne.un bge.un bgt.un ble.un blt.un'.split()
_block(0x2b, ' '.join(name + '.s:short' for name in _BRANCHES))
_block(0x38, ' '.join(name + ':long' for name in _BRANCHES))
_block(0x45, """
switch:switch ldind.i1 ldind.u1 ldind.i2 ldind.u2 ldind.i4 ldind.u4 ldind.i8
ldind.i ldind.r4 ldind.r8 ldind.ref stind.ref stind.i1 stind.i2 stind.i4
stind.i8 stind.r4 stind.r8 add sub mul div div.un rem rem.un and or xor
shl shr shr.un neg not conv.i1 conv.i2 conv.i4 conv.i8 conv.r4 conv.r8
conv.u4 conv.u8 callvirt:M cpobj:T ldobj:T ldstr:U newobj:M castclass:T
isinst:T conv.r.un
""")
_block(0x79, """
unbox:T throw ldfld:F ldflda:F stfld:F ldsfld:F ldsflda:F stsfld:F stobj:T
conv.ovf.i1.un conv.ovf.i2.un conv.ovf.i4.un conv.ovf.i8.un conv.ovf.u1.un
conv.ovf.u2.un conv.ovf.u4.un conv.ovf.u8.un conv.ovf.i.un conv.ovf.u.un
box:T newarr:T ldlen ldelema:T ldelem.i1 ldelem.u1 ldelem.i2 ldelem.u2
ldelem.i4 ldelem.u4 ldelem.i8 ldelem.i ldelem.r4 ldelem.r8 ldelem.ref
stelem.i stelem.i1 stelem.i2 stelem.i4 stelem.i8 stelem.r4 stelem.r8
stelem.ref ldelem:T stelem:T unbox.any:T
""")
_block(0xb3, """
conv.ovf.i1 conv.ovf.u1 conv.ovf.i2 conv.ovf.u2 conv.ovf.i4 conv.ovf.u4
conv.ovf.i8 conv.ovf.u8
""")
_block(0xc2, 'refanyval:T ckfinite')
_block(0xc6, 'mkrefany:T')
_block(0xd0, """
ldtoken:A conv.u2 conv.u1 conv.i conv.ovf.i conv.ovf.u add.ovf add.ovf.un
mul.ovf mul.ovf.un sub.ovf sub.ovf.un endfinally leave:long leave.s:short
stind.i conv.u
""")
_block(0xfe00, """
arglist ceq cgt cgt.un clt clt.un ldftn:M ldvirtftn:M
""")
_block(0xfe09, 'ldarg:u16 ldarga:u16 starg:u16 ldloc:u16 ldloca:u16 stloc:u16 localloc')
_block(0xfe11, """
endfilter unaligned.:u8 volatile. tail. initobj:T constrained.:T cpblk initblk
no.:u8 rethrow
""")
_block(0xfe1c, 'sizeof:T refanytype readonly.')

TOKENS = {'M': (6, 10, 43), 'T': (1, 2, 27), 'F': (4, 10),
          'S': (17,), 'U': (112,), 'A': (1, 2, 4, 6, 10, 27, 43)}


@dataclass(frozen=True)
class Instruction:
    offset: int
    opcode: str
    operand: object = None
    token: object = None

    def __str__(self):
        arg = '' if self.operand is None else ' ' + str(self.operand)
        if self.opcode == 'switch':
            arg = ' (' + ', '.join(f'IL_{n:04X}' for n in self.operand) + ')'
        elif self.opcode.split('.')[0] in ('br', 'brtrue', 'brfalse', 'beq', 'bge',
                                            'bgt', 'ble', 'blt', 'bne', 'leave'):
            arg = f' IL_{self.operand:04X}'
        return f'IL_{self.offset:04X}  {self.opcode}{arg}'


@dataclass(frozen=True)
class Clause:
    kind: str
    try_range: tuple
    handler_range: tuple
    detail: object


@dataclass(frozen=True)
class Body:
    header_size: int
    code_size: int
    max_stack: int
    init_locals: bool
    local_token: int
    locals: tuple
    instructions: tuple
    clauses: tuple


class CILReader:
    @classmethod
    def from_file(cls, path):
        return cls(SignatureReader.from_file(path))

    def __init__(self, signatures):
        self.signatures = signatures
        self.tables = signatures.tables
        self.pe = self.tables.metadata.cli.pe
        self.owners = {}
        for owner in self.tables.rows('TypeDef'):
            for col in ('MethodList', 'FieldList'):
                for member in self.tables.members(owner, col):
                    self.owners[member.token] = owner

    def _label(self, row):
        if row is None:
            raise CILError("Referência de metadados ausente")
        t = self.tables
        if row.table in ('TypeRef', 'TypeDef'):
            ns = t.resolve(row, 'TypeNamespace')
            return (ns + '.' if ns else '') + t.resolve(row, 'TypeName')
        if row.table in ('TypeSpec', 'StandAloneSig'):
            sig = self.signatures.read(row)
            return sig.type_name if row.table == 'TypeSpec' else str(sig)
        if row.table == 'MethodSpec':
            args = self.signatures.read(row).parameters
            return self._label(t.resolve(row, 'Method')) + '<' + ', '.join(args) + '>'
        parent = t.resolve(row, 'Class') if row.table == 'MemberRef' else self.owners.get(row.token)
        if parent is None:
            raise CILError("Membro sem proprietário")
        return self._label(parent) + '::' + t.resolve(row, 'Name')

    def _token(self, token, kind):
        if token >> 24 not in TOKENS[kind] or not token & 0xffffff:
            raise CILError(f"Token inválido {token:#x}")
        row = self.tables.resolve_token(token)
        return repr(row) if kind == 'U' else self._label(row)

    def _instructions(self, code):
        r = BinaryReader(code)
        result, targets = [], set()
        while r.remaining:
            pos = r.tell()
            op = r.u8()
            if op == 0xfe:
                op = 0xfe00 | r.u8()
            if op not in OPS:
                raise CILError(f"Opcode {op:#x} desconhecido em IL_{pos:04X}")
            name, kind = OPS[op]
            token = arg = None
            if kind in TOKENS:
                token = r.u32()
                arg = self._token(token, kind)
            elif kind in ('short', 'long'):
                delta = r.i8() if kind == 'short' else r.i32()
                arg = r.tell() + delta
                targets.add(arg)
            elif kind == 'switch':
                count = r.u32()
                if count > r.remaining // 4:
                    raise CILError("Switch truncado")
                base = r.tell() + 4 * count
                arg = tuple(base + r.i32() for _ in range(count))
                targets.update(arg)
            elif kind:
                arg = getattr(r, kind)()
            result.append(Instruction(pos, name, arg, token))
        if targets.difference(i.offset for i in result):
            raise CILError("Desvio fora de uma instrução")
        return tuple(result)

    def _sections(self, read, offset, starts, size):
        clauses = []
        while True:
            offset = (offset + 3) & ~3
            header = int.from_bytes(read(offset, 4), 'little')
            fat = header & 64
            length = (header >> 8) if fat else ((header >> 8) & 255)
            width = 24 if fat else 12
            if header & 63 != 1 or length < 4 or (length - 4) % width:
                raise CILError("Seção de exceções inválida")
            r = BinaryReader(read(offset, length))
            r.seek(4)
            word, small = (r.u32, r.u32) if fat else (r.u16, r.u8)
            while r.remaining:
                flag, a, n, b, m, value = word(), word(), small(), word(), small(), r.u32()
                for start, span in ((a, n), (b, m)):
                    if not span or start not in starts or (start + span != size and start + span not in starts):
                        raise CILError("Intervalo de exceção inválido")
                kind = {0: 'catch', 1: 'filter', 2: 'finally', 4: 'fault'}.get(flag)
                if not kind or (flag == 1 and (value not in starts or value >= b)):
                    raise CILError("Cláusula inválida")
                detail = self._token(value, 'T') if not flag else value if flag == 1 else None
                clauses.append(Clause(kind, (a, a+n), (b, b+m), detail))
            if not header & 128:
                return tuple(clauses)
            offset += length

    def method(self, rid):
        row = self.tables.row('MethodDef', rid)
        rva = row.values['RVA']
        if not rva:
            return None
        if row.values['ImplFlags'] & 3:
            raise CILError("Método sem código IL gerenciado")
        return self.decode(lambda offset, size: self.pe.read_rva(rva + offset, size))

    def decode(self, read):
        try:
            return self._body(read)
        except (EOFError, ValueError) as exc:
            if isinstance(exc, CILError):
                raise
            raise CILError(str(exc)) from exc

    def _body(self, read):
        first = read(0, 1)[0]
        flags = token = 0
        local_types = clauses = ()
        if first & 3 == 2:
            header, size, stack = 1, first >> 2, 8
        elif first & 3 == 3:
            r = BinaryReader(read(0, 12))
            flags, stack, size, token = r.u16(), r.u16(), r.u32(), r.u32()
            header = (flags >> 12) * 4
            if header < 12:
                raise CILError("Cabeçalho Fat inválido")
            read(0, header)
            if token:
                if token >> 24 != 17:
                    raise CILError("Token local inválido")
                sig = self.signatures.read(self.tables.resolve_token(token))
                if sig.kind != 'locals':
                    raise CILError("Assinatura local inválida")
                local_types = sig.parameters
        else:
            raise CILError("Formato de método inválido")
        if not size:
            raise CILError("Corpo vazio")
        instructions = self._instructions(read(header, size))
        if flags & 8:
            clauses = self._sections(read, header + size, {i.offset for i in instructions}, size)
        return Body(header, size, stack, bool(flags & 16), token, local_types, instructions, clauses)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description="Desassemblar MethodDef por RID")
    parser.add_argument('exe')
    parser.add_argument('rid', type=int, nargs='+')
    args = parser.parse_args()
    reader = CILReader.from_file(args.exe)
    for rid in args.rid:
        body = reader.method(rid)
        print(rid, reader._token(0x06000000 | rid, 'M'))
        if body is None:
            print('Sem RVA')
            continue
        print('MaxStack', body.max_stack, 'Locais', body.locals)
        for item in (*body.instructions, *body.clauses):
            print(item)

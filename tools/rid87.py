"""Execução simbólica concreta e limitada do RID 87, sem chamar código nativo.

Somente as instruções do corpo identificado são aceitas; os efeitos externos
são substituídos por valores e eventos em memória. Não executa o EXE no CLR.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path

from tools.auditoria_global import HASHES
from tools.cil import CILReader


def trace(path, result, *, debug=False, version="8.0.2"):
    path = Path(path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != HASHES["FMRTE.exe"]:
        raise ValueError("Executável de referência divergente")
    if type(result) is not int or type(debug) is not bool or type(version) is not str:
        raise ValueError("Argumentos inválidos")
    ops = CILReader.from_file(path).method(87).instructions
    positions = {op.offset: i for i, op in enumerate(ops)}
    stack, locals_, events, visited = [], [None]*3, [], []
    fields = {"FM_Editor.AppConfig::_Conf": "config"}
    title = "editor"
    pc = 0

    def popn(n):
        args = stack[-n:]
        if len(args) != n:
            raise ValueError("Pilha insuficiente")
        del stack[-n:]
        return args

    for _ in range(len(ops)):
        ins = ops[pc]
        visited.append(ins.offset)
        pc += 1
        op, arg = ins.opcode, ins.operand
        if op == "ret":
            if stack:
                raise ValueError("Pilha não vazia no retorno")
            return {"return_code": result, "debug": debug, "events": events,
                    "offsets": visited, "title": title}
        if op == "ldsfld":
            stack.append(fields[arg])
        elif op == "stsfld":
            fields[arg] = stack.pop()
        elif op == "ldloca.s":
            stack.append(("local", arg))
        elif op.startswith("ldloc."):
            stack.append(locals_[int(op[-1])])
        elif op.startswith("stloc."):
            locals_[int(op[-1])] = stack.pop()
        elif op == "ldarg.0":
            stack.append("form")
        elif op == "dup":
            stack.append(stack[-1])
        elif op == "pop":
            stack.pop()
        elif op == "ldstr":
            stack.append(ast.literal_eval(arg))
        elif op == "ldc.i4.s":
            stack.append(arg)
        elif op.startswith("ldc.i4."):
            stack.append(-1 if op.endswith("m1") else int(op[-1]))
        elif op == "brfalse.s":
            if not stack.pop():
                pc = positions[arg]
        elif op == "bne.un.s":
            a, b = popn(2)
            if a != b:
                pc = positions[arg]
        elif op == "newarr" and arg == "System.String":
            stack.append([None]*stack.pop())
        elif op == "stelem.ref":
            array, index, value = popn(3)
            array[index] = value
        elif op in ("call", "callvirt", "newobj"):
            token = ins.token
            if token == 0x06000286:  # get_Debug
                popn(1)
                stack.append(debug)
            elif token == 0x0A0000EF:  # Stopwatch constructor
                stack.append("watch")
            elif token == 0x0A0000F0:
                popn(1)
                events.append(["stopwatch"])
            elif token == 0x06000249:  # loadFMProcess
                _, index = stack.pop()
                locals_[index] = version
                events.append(["load"])
                stack.append(result)
            elif token == 0x06000273:  # Multilang.getString
                stack.append("[" + stack.pop() + "]")
            elif token == 0x0A000057:  # get_Text
                popn(1)
                stack.append(title)
            elif token == 0x0A00002B:  # set_Text
                _, title = popn(2)
                events.append(["title", title])
            elif token == 0x0A0000F1:
                stack.append("".join(popn(4)))
            elif token == 0x0A0000F2:
                stack.append("".join(stack.pop()))
            elif token in (0x0A000082, 0x0A0000F3):
                args = popn(1 if token == 0x0A000082 else 4)
                events.append(["message", *args])
                stack.append(0)
            else:
                raise ValueError(f"Chamada não suportada: {token:#x}")
        else:
            raise ValueError(f"Opcode não suportado: {op}")
    raise ValueError("Execução sem retorno dentro do limite")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe")
    args = parser.parse_args()
    print(json.dumps([trace(args.exe, code, debug=debug)
                      for debug in (False, True) for code in (1, -1, -2, -3, 0)],
                     ensure_ascii=False, indent=2))

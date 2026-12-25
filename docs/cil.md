# Fase 03.7.1.2.1.7 — Desassemblador CIL

O [desassemblador](../tools/cil.py) usa o [leitor de assinaturas](signature-reader.md)
e a biblioteca padrão do Python 3.9+. Na raiz do projeto, execute no PowerShell
com FMRTE_EXE apontando para o [original](binary-reader.md).

```powershell
py -3 -m tools.cil "$env:FMRTE_EXE" 1320 1321 1331 1332
py -3 -m unittest discover -s tests
```

```python
from tools.cil import CILReader

reader = CILReader.from_file("FMRTE.exe")
body = reader.method(1331)
for instruction in body.instructions:
    print(instruction, instruction.token)
```

method recebe o RID decimal de MethodDef. Retorna None para RVA zero.
Body expõe tamanhos em bytes, MaxStack, InitLocals, token e tipos das variáveis
locais, instruções e cláusulas de exceção. Os offsets são relativos à primeira
instrução. Os destinos de desvio são absolutos nesse sistema. O switch usa como
base o fim de toda a lista de deslocamentos. Os intervalos de exceção excluem
a posição final. O detalhe indica o tipo capturado ou o início do filtro.

Os tokens brutos são preservados junto aos nomes resolvidos. Use o token para
distinguir sobrecargas. Prefixos são instruções separadas. CILError sinaliza
erros de formato, operandos truncados ou destinos inválidos. O leitor não
verifica o fluxo de tipos da pilha, nem executa o código.

## Comparação estática

Os [testes](../tests/test_cil.py) comparam todos os RIDs com RVA aos de
[metodos.csv](indices/metodos.csv). Conferem a contagem por método, chamadas
diretas por call, callvirt e newobj e referências por ldftn e ldvirtftn
quando o destino é MethodDef. Não houve divergência nessas colunas.
A comparação não cobre cada operando nem o despacho virtual em execução.

| Medida | Resultado |
| --- | ---: |
| Cabeçalhos Tiny | 862 |
| Cabeçalhos Fat | 513 |
| Sem RVA | 46 |
| Instruções | 76520 |
| Cláusulas catch | 31 |
| Cláusulas finally | 23 |

## Relations e Relation

O RID 1320 cria o array e calcula cada endereço como base + 8 × índice.
O RID 1321 abandona a gravação se a lista for nula ou pointer for -1.
Percorre totalRelations e ignora elementos nulos. Os RIDs 1331 e 1332
usam os seguintes deslocamentos relativos ao início de cada registro.

| Bytes | Campo | Leitura e gravação |
| --- | --- | --- |
| +0 a +3 | referencePtr | 32 bits |
| +4 | type1 | byte |
| +5 | desconhecido | sem acesso nesses dois métodos |
| +6 | type3 | byte |
| +7 | value | byte |

O campo gerenciado pointer guarda a base do registro. O RID 1332 grava
type1, type3, value e por último referencePtr, descartando os retornos das
quatro chamadas. Preserve o byte +5 em futuras edições. Esta evidência vem
do editor original e ainda requer homologação no jogo por versão.

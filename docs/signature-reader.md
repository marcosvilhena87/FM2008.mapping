# Fase 03.7.1.2.1.6 — Assinaturas .NET

O [SignatureReader](../tools/signature_reader.py) usa o [leitor de tabelas](metadata-tables.md)
e Python 3.9+ sem pacotes adicionais. Exemplo na raiz do projeto.

```python
from tools.signature_reader import SignatureReader

reader = SignatureReader.from_file("FMRTE.exe")
t = reader.tables
for rid in (74, 75):
    owner = t.row("TypeDef", rid)
    for column in ("FieldList", "MethodList"):
        for row in t.members(owner, column):
            print(row.rid, t.resolve(row, "Name"), reader.read(row))
```

read recebe uma linha das sete tabelas abaixo. decode(blob, table) aceita
o conteúdo de uma assinatura sem o prefixo de comprimento do heap.
SignatureReader() sem tabelas mantém referências simbólicas por RID.
Signature.kind distingue os formatos. type_name representa o tipo ou retorno.
parameters contém os tipos dos parâmetros, locais ou argumentos genéricos.
flags conserva o cabeçalho, generic_count informa a aridade do método e
sentinel marca a posição do primeiro argumento opcional de uma chamada vararg.

O leitor distingue !n e !!n, referências, ponteiros, arrays com limites
inferiores assinados, modificadores e locais fixados. Rejeita truncamento,
bytes excedentes e mais de 64 níveis de tipos aninhados com SignatureError.
Os tipos são exibidos como texto. Referências indiretas a TypeSpec ficam
simbólicas para evitar ciclos. A decodificação não verifica todas as regras
semânticas do CLR nem associa assinaturas locais a corpos CIL.

## Conferência do FMRTE original

| Tabela | Registros decodificados |
| --- | ---: |
| Field | 1554 |
| MethodDef | 1421 |
| MemberRef | 703 |
| TypeSpec | 18 |
| StandAloneSig | 158 |
| Property | 301 |
| MethodSpec | 1 |

São 4156 registros, com possível reutilização de blobs. StandAloneSig inclui
157 listas de locais e uma assinatura de campo. MemberRef inclui dois campos.

| Tipo | Campos em ordem de declaração | Métodos |
| --- | --- | --- |
| Relations (74) | pointer e totalRelations int32, RelationsList FMRTE.GameClasses.Relation[] | 1317–1321 |
| Relation (75) | pointer int32, type1, type3 e value uint8, referencePtr int32 | 1322–1332 |

Relations recebe dois int32 no construtor e Relation recebe um. loadRelations
e loadRelation recebem um int32. saveRelations e saveRelation não recebem
parâmetros explícitos. Os quatro retornam void. Os campos pointer e referencePtr
são inteiros gerenciados. A assinatura não determina offsets nem a semântica
dos argumentos no jogo.

Defina FMRTE_EXE para o [original](binary-reader.md) e execute
python3 -m unittest discover -s tests. Os [testes](../tests/test_signature_reader.py)
conferem a contagem por formato, os índices de parâmetros de MethodDef e
as assinaturas dos oito campos e dezesseis métodos desses dois tipos.

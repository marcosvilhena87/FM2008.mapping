# Fase 03.7.1.2.1.5 — Tabelas de metadados

O [leitor](../tools/metadata_tables.py) recebe um [MetadataReader](metadata-reader.md)
ou o caminho de um PE gerenciado. Requer Python 3.9+ e a biblioteca padrão.
Para listar os métodos de Relations e Relation, execute na raiz do projeto.

```python
from tools.metadata_tables import MetadataTablesReader

t = MetadataTablesReader.from_file("FMRTE.exe")
for owner in t.rows("TypeDef"):
    name = t.resolve(owner, "TypeName")
    if name in ("Relations", "Relation"):
        for method in t.members(owner, "MethodList"):
            print(name, hex(method.token), t.resolve(method, "Name"), method.values["RVA"])
```

## Contrato

Os esquemas descrevem as 45 tabelas de 0x00 a 0x2C para o formato 2.0.
O FMRTE utiliza 28 delas. O leitor calcula as larguras antes de percorrer
os dados. layouts usa offsets relativos ao fluxo de tabelas. Índices de heaps
seguem HeapSizes. Índices simples usam 4 bytes a partir de 65536 linhas.
Nos codificados, os bits da tag reduzem o espaço disponível para o RID.

- row(nome, rid) usa RIDs a partir de 1. values mantém inteiros sem conversão.
- resolve(linha, coluna) retorna escalares, entradas dos heaps, linhas ou um
  iterador para listas. Blobs de assinatura continuam em bytes.
- resolve_token aceita tokens de tabela e literais 0x70. resolve_coded recebe
  o nome da codificação e seu inteiro bruto. A referência nula retorna None.
- members usa o começo da próxima lista como limite exclusivo. Na última
  linha usa a contagem mais um. As tabelas de ponteiros permitem reordenação.
- MetadataError indica truncamento, RID inválido ou tag reservada. A validação
  de referências e listas ocorre na resolução e no consumo dos iteradores.

Não há suporte a tabelas de Portable PDB, deltas de edição ou layouts históricos
alternativos. A presença de um esquema não implica teste com todas as variantes.

## Auditoria do FMRTE de referência

Os [testes](../tests/test_metadata_tables.py) percorrem as 6616 linhas e
resolvem todas as colunas. O fluxo #~ termina com quatro bytes zero após os
registros. O ponto de entrada 0x060001F3 resolve para MethodDef 499.

| Índice | Conferência | Resultado |
| --- | --- | --- |
| metodos.csv | RID, tipo, nome e mapeamento do RVA | 1375 correspondências |
| eventos.csv | RID, tipo e nome do método | 199 correspondências |
| campos_ui.csv | tipo e nome do campo | 674 correspondências |
| propriedades.csv | tipo, nome e RIDs get/set via PropertyMap e MethodSemantics | 301 correspondências |
| recursos.csv | nomes na ordem de ManifestResource | 21 correspondências |

Dos 1421 MethodDef, os 46 com RVA zero incluem 40 com ImplFlags Runtime
e 6 com Flags PInvokeImpl. A comparação não verifica instruções, chamadas,
delegados, literais ou efeitos no jogo. Essas evidências dependem de CIL
ou de validação dinâmica.

| TypeDef | RID | MethodDef | Campos |
| --- | ---: | --- | --- |
| Relations | 74 | 1317–1321 | pointer, totalRelations, RelationsList |
| Relation | 75 | 1322–1332 | pointer, type1, type3, value, referencePtr |

Preserve a caixa dos nomes. Os tipos relation (33) e relations (68) são distintos.
Os nomes dos campos não estabelecem offsets na memória do jogo.

Defina FMRTE_EXE com o caminho do [original](binary-reader.md) e execute
python3 -m unittest discover -s tests. Sem a variável, a auditoria de referência
é ignorada. Execute também python3 tools/validar.py para conferir a matriz.

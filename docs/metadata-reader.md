# Fase 03.7.1.2.1.4 — Leitor de metadados .NET

O [MetadataReader](../tools/metadata_reader.py) usa o [CLIReader](cli-reader.md)
e a biblioteca padrão do Python 3.9+. Execute na raiz do projeto.

```python
from tools.metadata_reader import MetadataReader

m = MetadataReader.from_file("FMRTE.exe")
print(m.tables_version, m.row_counts[6])
print(m.string(10), m.user_string(1), m.guid(1), m.blob(1).hex())
```

MetadataReader(cli) reutiliza uma imagem analisada. streams contém posições
relativas à raiz BSJB, e stream(nome) devolve os bytes do fluxo.
Os cabeçalhos devem ter nomes ASCII únicos terminados em zero em até 32 bytes.
Os dados devem estar alinhados em quatro bytes, dentro da raiz e sem sobreposição.

| Fluxo do FMRTE | Offset relativo | Bytes | Conteúdo |
| --- | ---: | ---: | --- |
| #~ | 108 | 51388 | Cabeçalho de tabelas 2.0 |
| #Strings | 51496 | 54648 | Nomes UTF-8 terminados em zero |
| #US | 106144 | 46524 | Literais UTF-16LE com indicador final |
| #GUID | 152668 | 16 | GUIDs com índices a partir de 1 |
| #Blob | 152684 | 6000 | Sequências binárias |

string, user_string e blob recebem offsets em bytes no heap, sem prefixo
de token. O índice zero devolve texto ou bytes vazios, e guid(0) devolve None.
#US e #Blob usam comprimento comprimido de 1, 2 ou 4 bytes. A leitura é sob
demanda e pressupõe que o chamador forneça o início da entrada. MetadataError
indica erros nesta camada. Erros PE e CLI anteriores são propagados.

O leitor aceita um fluxo #~ ou #- e preserva fluxos adicionais. valid_mask e
sorted_mask são as máscaras originais. heap_sizes determina index_sizes.
row_counts usa IDs numéricos de tabelas. rows_offset é relativo ao fluxo de
tabelas. A decodificação das linhas e a resolução de tokens ficam para a etapa
seguinte.

## Comparação com o inventário

O executável de referência contém 100 TypeDef, 1554 Field e 1421 MethodDef.
O [inventário](inventario.md) documenta 46 métodos sem corpo com RVA,
explicando a diferença para os 1375 métodos no CSV. Property e ManifestResource
têm 301 e 21 linhas. Os nomes das três listas foram localizados em #Strings,
inclusive por sufixo. Isso não valida a associação a cada RID ou a ausência de
corpo dos 46 métodos de forma independente.

Execute python3 -m unittest discover -s tests com FMRTE_EXE apontando para
o [original](binary-reader.md) para incluir a comparação. Sem a variável,
os [testes sintéticos](../tests/test_metadata_reader.py) continuam disponíveis.

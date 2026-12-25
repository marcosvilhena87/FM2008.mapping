# Fase 03.7.1.2.1.3 — Leitor CLI

O [CLIReader](../tools/cli_reader.py) usa o [PEReader](pe-reader.md) e a
biblioteca padrão do Python 3.9+. A leitura é estática, sem carregar o CLR.

```python
from tools.cli_reader import CLIReader

cli = CLIReader.from_file("FMRTE.exe")
print(cli.version_string, cli.stream_count)
root = cli.metadata_bytes()
print(root[cli.stream_headers_offset:][:12])
```

Para reutilizar uma imagem já analisada, passe CLIReader(pe). O leitor exige
o diretório PE 14 e interpreta os primeiros 72 bytes de IMAGE_COR20_HEADER.
Aceita extensões se cb couber no diretório. Os seis diretórios opcionais
são pares de RVA e tamanho ou None. A presença de StrongNameSignature
não comprova a validade da assinatura.

A flag NATIVE_ENTRYPOINT seleciona entry_point_rva em vez de entry_point_token.
O valor zero deixa ambos ausentes. A resolução do token depende das tabelas
de metadados. CLIError indica falhas na estrutura CLI ou no prefixo da raiz.
Erros na construção da imagem PE permanecem PEError.

## Referência FMRTE

| Campo | Valor |
| --- | --- |
| Cabeçalho CLI | RVA 0x2008, offset 0x208, 72 bytes |
| Versão do cabeçalho | 2.5 |
| Flags | 0x3 (IL_ONLY e REQUIRES_32BIT) |
| Token de entrada | 0x060001F3 |
| Recursos gerenciados | RVA 0x41838, 210456 bytes |
| Metadados | RVA 0x74E50, offset 0x73050, 158684 bytes |
| Raiz | BSJB, 1.1, v2.0.50727 |
| Fluxos declarados | 5, cabeçalhos a partir de 0x20 relativo à raiz |

A contagem é conferida contra o espaço mínimo disponível. A interpretação
individual dos fluxos, heaps e tabelas fica para o leitor de metadados.

Execute python3 -m unittest discover -s tests na raiz. Defina FMRTE_EXE
com o caminho do [original](binary-reader.md) para incluir a integração.
Os [testes sintéticos](../tests/test_cli_reader.py) cobrem PE32 e PE32+,
entradas nativas e gerenciadas, diretórios e dados truncados.

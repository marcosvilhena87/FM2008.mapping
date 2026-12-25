# Fase 03.7.1.2.1.2 — Leitor PE

Use Python 3.9+ na raiz do projeto. A leitura é estática e depende apenas
do [BinaryReader](binary-reader.md) e da biblioteca padrão.

```python
from tools.pe_reader import PEReader

pe = PEReader.from_file("FMRTE.exe")
offset = pe.directory_offset(PEReader.CLI)
if offset is not None:
    cli = pe.directories[PEReader.CLI]
    header = pe.read_rva(cli.address, cli.size)
    print(hex(offset), len(header))
```

PEReader(dados) também aceita bytes. O leitor verifica MZ e PE, extrai campos
COFF, distingue PE32 de PE32+ e expõe sections e directories na ordem do arquivo.
Os endereços relativos (RVA) não incluem image_base.

rva_to_offset(rva, size=1) aceita cabeçalhos e intervalos dentro dos bytes
físicos de uma única seção, incluindo padding bruto. Recusa lacunas, caudas
apenas virtuais, tamanhos não positivos e travessias entre blocos.
PEError indica falhas estruturais ou de mapeamento. A validação dos endereços
dos diretórios ocorre sob demanda. directory_offset retorna None para entradas
ausentes ou zeradas. O índice 4 usa offset físico. O índice 14 usa RVA.

## Conferência com objdump -hp

No [original identificado](binary-reader.md), a base é 0x400000 e o formato
é PE32 x86. O diretório CLI de 72 bytes começa no RVA 0x2008, offset 0x208.

| Seção | RVA | Offset físico |
| --- | --- | --- |
| .text | 0x2000 | 0x200 |
| .rsrc | 0x9C000 | 0x99E00 |
| .reloc | 0xA2000 | 0x9E800 |

Execute python3 -m unittest discover -s tests com FMRTE_EXE apontando para
o original. Sem essa variável os testes sintéticos continuam disponíveis.
PE32+ foi testado com dados sintéticos. O leitor não valida todos os requisitos
do carregador Windows nem interpreta internamente o cabeçalho CLI.

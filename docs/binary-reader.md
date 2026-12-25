# Fase 03.7.1.2.1.1 — BinaryReader

O [leitor](../tools/binary_reader.py) usa apenas a biblioteca padrão do Python 3.9+.
Carrega o arquivo inteiro em memória e trabalha sobre bytes imutáveis, sem executar o editor.

```python
from tools.binary_reader import BinaryReader

reader = BinaryReader.from_file("FMRTE.exe")
reader.seek(0x3C)
pe = reader.u32()
print(reader.read_at(pe, 4))
```

Use BinaryReader(dados) para buffers. As posições são absolutas em bytes.
read(n) exige exatamente n bytes e avança. read_at(pos, n) mantém o cursor.
tell() retorna a posição e remaining informa quantos bytes restam.
align(n) avança até o próximo múltiplo de n ou mantém a posição já alinhada.
O padrão é 4. O fim do arquivo é uma posição válida.

Os métodos u8/i8, u16/i16, u32/i32, u64/i64 e f32/f64 usam little-endian.
cstring(limite) usa UTF-8 por padrão e inclui o zero final no limite em bytes.
Use apenas codificações com terminador de um byte. Uma leitura truncada ou
sem terminador gera EOFError. Posições e tamanhos negativos geram ValueError.
Falhas preservam o cursor.

## Verificação estática

O blob Git 2b156045198cc43e6314301a3799ef6d15756a7d coincide com a referência
de tools/inventario.py. O arquivo tem 649728 bytes e SHA-256
`e7ba25394eb1f69fc73814a4cbe198a45a5681670f7472a07d9ba9f2a0b3fb07`.
O [teste](../tests/test_binary_reader.py) verifica MZ, assinatura PE em 0x80,
máquina 0x14C, três seções e formato PE32 (0x10B).

Na raiz, execute no PowerShell com o caminho da cópia original.

```powershell
$env:FMRTE_EXE = "C:\referencia\FMRTE.exe"
py -3 -m unittest discover -s tests
```

Sem FMRTE_EXE, o teste do executável é ignorado. Os cinco testes sintéticos
independem dele. A extração de metadados e CIL continua no inventário existente.

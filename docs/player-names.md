# Fase 03.8.2 — Nomes de jogadores

A tela original reutiliza um objeto de nome já existente. A seleção devolve
o ponteiro desse objeto, não o ID do jogador nem o endereço do texto UTF-16.
[FM-028](matriz.csv) cobre a prévia local. A gravação em partida fica pendente.

## Uso

No Windows, com o jogo pausado, consulte candidatos pelo componente desejado.
Na segunda linha, substitua os IDs de exemplo pelo destino e pelas origens.

```powershell
py -3 -m src.fm2008 --buscar Jo --tipo jogador --campo nome
py -3 -m src.fm2008 --player 14 --nome prenome 11 --nome sobrenome 12 --nome apelido 11
```

A CLI oferece a escolha pelo ID do jogador de origem como extensão.
Recusa IDs ausentes ou ambíguos e componentes vazios. Para homônimos,
selecione explicitamente pelo resultado da busca na mesma captura.

```python
from src.fm2008 import PlayerSnapshot, NameSelection

# Dentro do contexto de leitura com mem e index da mesma partida.
shot = PlayerSnapshot.from_id(mem, index, 14)
picker = NameSelection(index)
hits = picker.search("Jo", "first")
for pos, entity in enumerate(hits):
    print(pos, entity.id, entity.first, entity.slot)
if hits:
    picker.choose(0)  # posição de exemplo, após identificar a origem
    donor = picker.confirm()
    preview = shot.preview_names(mem, index, first=donor)
    print(preview.before.full_name, preview.after.full_name)
    print(preview.changed_writes())
```

Use first, last ou common para prenome, sobrenome e apelido. Cada nova
pesquisa limpa a escolha. cancel descarta a seleção e confirm exige escolha.
O seletor retorna uma entidade de origem. A prévia usa o campo correspondente
dessa entidade. Omitir um campo conserva o vínculo anterior. O apelido fica
separado do nome completo e só substitui o nome de exibição se ambos os
componentes principais estiverem vazios.

## Endereçamento e divergências

Os RIDs de MethodDef referem-se ao [executável original](binary-reader.md).
As quatro builds usam os mesmos offsets decimais, conferidos nos RIDs 754–756
e 1170–1173. Cada referência tem quatro bytes little-endian.

| Campo | Jogador comum | Jogador-técnico | Botão | Busca | Setter |
| --- | ---: | ---: | ---: | ---: | ---: |
| Prenome | +280 | +44 | 416 | 777 | 726 |
| Sobrenome | +284 | +48 | 417 | 778 | 728 |
| Apelido | +288 | +52 | 418 | 779 | 730 |

- **Leitura.** Os RIDs 747, 748, 761–763 e 771 seguem a base do objeto de nome
  +36 e depois a referência intermediária +8 até o texto. Ponteiro nulo
  produz texto vazio. O RID 748 recarrega os três nomes após cada troca.
  PlayerNames.reload reproduz a recarga. A prévia conjunta resolve os três
  após reunir as escolhas, sem alterar os objetos compartilhados.
- **Unicode.** O RID 594 lê blocos de 32 bytes e para ao encontrar dois
  zeros consecutivos. Isso pode truncar texto no meio de uma unidade UTF-16,
  por exemplo em AĀ. A leitura local exige terminação alinhada e limita a
  busca a 512 unidades. Bytes inválidos não são substituídos silenciosamente.
- **Pesquisa.** Os RIDs 484–486, 491, 495, 765–767, 770 e 777–779 distinguem
  os tipos 1, 2 e 3. A lista de origens usa jogadores comuns, inclusive para
  destino híbrido. Consultas interpretadas como Int32 não produzem resultados
  nesses modos. O RID 595 usa expressão regular sobre o início do texto.
  A pesquisa local usa prefixo literal normalizado, sem executar padrões.
  Os três botões usam a mesma legenda searchFirstName apesar dos campos distintos.
- **Identidade.** Nomes escritos da mesma forma podem ter referências
  diferentes. O índice registra as três referências junto com os textos.
  A prévia confere índice, slots, IDs, tipos, nacionalidades, referências e textos
  de origem e destino. Também confere a base do
  destino. A releitura detecta mudanças observáveis, sem garantir atomicidade.
- **Gravação original.** O RID 749 usa os offsets do jogador comum nos três
  campos, inclusive para o híbrido. O [registro A03](auditoria.md) descreve
  a diferença de 236 bytes. O plano local usa a base pessoal correta, inclui
  somente referências alteradas e não toca no texto compartilhado. Não há
  criação de strings nem gravação na memória do jogo.

[Implementação](../src/fm2008/player_names.py) · [Testes](../tests/test_player_names.py).
Execute python3 -m unittest discover -s tests com FMRTE_EXE definido para
incluir o confronto dos botões, chamadas e offsets com o CIL. Os testes usam
quatro builds simuladas. Em partida real, conferir também visualização após
troca de painel, cancelamento, homônimos e persistência após reabertura.

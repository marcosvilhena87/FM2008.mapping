# Fase 03.8.1 — Movimentos preferidos

[Catálogo bilíngue dos 48 bits](indices/preferred-moves.csv) · [Implementação](../src/fm2008/preferred_moves.py) · [Testes](../tests/test_preferred_moves.py)

## Consultar e simular

No Windows, substitua o ID pelo de um jogador da partida. A segunda consulta
limpa as opções visíveis, aplica o perfil de Messi e remove a opção 4003.

```powershell
py -3 -m src.fm2008 --player 12345
py -3 -m src.fm2008 --player 12345 --movimento limpar --movimento messi --movimento remover-4003
```

Repita --movimento na ordem desejada. Use uma chave de 4000 a 4047 para
marcar, remover-CHAVE para desmarcar, todos ou limpar para o conjunto visível,
ou um perfil da tabela. A CLI exige a ficha detalhada. Na API a máscara
também está presente no resumo. Nenhuma operação escreve no jogo.

```python
from src.fm2008 import PlayerSnapshot

# mem e index vêm da mesma captura da partida.
shot = PlayerSnapshot.from_id(mem, index, 12345)
preview = shot.preview_moves("messi", "iker", "remover-4003")
print(shot.moves.keys, preview.moves.keys)
print(preview.moves.hidden_bits)
print(preview.moves.to_bytes().hex())
```

Player.preview_moves segue o mesmo contrato imutável. PlayerInfo.preferred_moves
continua inteiro e move_keys continua uma tupla de chaves. A classe PreferredMoves
também oferece selected, with_move, select_all, clear, preset e apply.

## Evidência estática

- RIDs 674–675 e 715–716. Acesso de 64 bits em p+208 no jogador comum e
  p−84 no jogador-técnico, nas quatro builds. O endereço usa a base do jogador.
  No híbrido p+208 aponta para o descritor das relações. A representação sem
  sinal em Python preserva os oito bytes little-endian do Int64 original.
- RIDs 9 e 17–19. O painel adiciona as chaves em ordem crescente. A chave
  4000 corresponde ao bit menos significativo, 4047 ao bit 47. O carregamento
  limpa a seleção antes de aplicar a máscara.
- RIDs 11–14 e 16. Os botões percorrem os itens da tela. A aplicação de
  máscara só marca bits ligados. Os perfis são cumulativos e idempotentes.
  Para substituir a seleção, use limpar antes do perfil. O original permite
  combinações contraditórias, inclusive 4037 e 4038.
- RIDs 15 e 21. A conversão cria 48 + 16 posições, preenche as últimas
  com zero, reúne os bits em bytes e lê Int64. original_panel_mask reproduz
  esse resultado local. O RID 16 percorre 64 posições, embora só existam 48
  itens. Um bit superior ligado pode provocar acesso fora da lista durante
  a carga. Não se presume que a tela chegue à gravação nesse caso.
- RID 20. A tela chama set_PrefMoves e depois savePlayer (749), envolvendo
  outros grupos. A prévia limita a mudança à máscara, preserva os bits 48–63
  e expõe a conversão original separadamente. A finalidade desses 16 bits
  continua desconhecida.

## Perfis originais

| RID | Ação | Chaves acrescentadas |
| --- | --- | --- |
| 22 | iker | 4041 |
| 23 | danialves | 4001, 4005, 4047 |
| 24 | carvalho | 4015 |
| 25 | terry | 4014, 4037 |
| 26 | fabregas | 4007, 4020, 4022 |
| 27 | kaka | 4002, 4007, 4008, 4010, 4027 |
| 28 | ronaldo | 4009, 4035, 4045 |
| 29 | messi | 4003, 4007, 4012, 4020, 4021, 4046 |
| 30 | rooney | 4009, 4017, 4019, 4021 |

## Idiomas e limitações

O catálogo preserva a grafia dos arquivos [português](https://github.com/marcosvilhena87/FMRTE2008/blob/cac57cad924126c40d4a7afdcc79fb1e4ffe22de/Languages/portugues.xml)
e [inglês](https://github.com/marcosvilhena87/FMRTE2008/blob/cac57cad924126c40d4a7afdcc79fb1e4ffe22de/Languages/english.xml),
sem espaços finais. Os textos divergem em algumas chaves. Em 4027, o inglês
descreve adiantar a bola para ultrapassar o adversário, enquanto o português
descreve um desarme. Em 4037 e 4038 o inglês trata da decisão de se lançar
ao desarme e o português fala de cair ao contato. Em 4004, explorar canais e
trocar de flanco também têm sentidos diferentes. Use a chave como identidade.
Os textos não demonstram o efeito efetivo no motor da partida.

Defina FMRTE_EXE para a referência e execute python3 -m unittest discover -s tests.
Os testes cruzam os atalhos com as constantes, os vínculos dos botões, a ordem
das chaves, as rotinas de acesso e os oito bytes em quatro builds simuladas.
A validação dinâmica da interface Windows e das partidas permanece pendente.

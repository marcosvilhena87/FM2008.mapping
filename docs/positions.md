# Positions · Fase 03.4

[A classe Positions](../src/fm2008/positions.py) representa os 25 valores posicionais do jogador ou jogador-técnico. A ficha completa permite consultar, combinar atalhos e simular mudanças em uma cópia. A ficha resumida e jogadores sem bloco de habilidades retornam positions igual a None.

**Atenção à gravação original.** No executável de [referência](referencia.md), o método 845 troca os destinos dos valores de meia-atacante central (MAC) e direito (MAD). A leitura e os atalhos mantêm os campos separados. A inversão só é simulada com uma opção explícita. Nenhum comando grava no processo do jogo.

## Uso no Windows

Substitua 12345 por um ID obtido na [pesquisa](pesquisa.md).

```powershell
py -3 -m src.fm2008 --player 12345
py -3 -m src.fm2008 --player 12345 --posicao DE --posicao DD --funcao-livre 17
py -3 -m src.fm2008 --player 12345 --posicao MAC --simular-gravacao-original
```

O terminal apresenta os campos alterados e os valores da cópia. A escala de atributos 20 ou 100 não modifica posições. A opção de função livre aceita inteiros de 1 a 20. Não há ajuste automático dos pés ou de atributos.

Depois de [capturar um jogador](player.md), a API mantém o acesso por chave.

```python
pos = player.positions
if pos is not None:
    print(pos["PosGK"], pos.free_role, pos.group("lados"))
    copia = pos.shortcut("DE").shortcut("DD")
    copia = copia.with_values({"PosFreeRole": 17})
    print(copia.group("especificas"))
    print(pos.preview_original_save().group("especificas"))
```

## Estrutura e validação

Os RIDs abaixo são identificadores [MethodDef](indices/metodos.csv). O [mapa extraído](indices/posicoes.csv) cruza controles e validação (371), botões (379–393), vínculos de tela (394), acessores (792–841), leitura (844) e gravação (845). As colunas v8 indicam a origem da leitura e as colunas grava indicam o destino original. As colunas leitura e escrita identificam os acessores das propriedades.

| Grupo da API | Deslocamentos no bloco | Campos |
| --- | --- | --- |
| gerais | 28–35 | Goleiro, líbero, defesa, volante, meio-campo, meia-atacante, atacante e ala |
| funcao | 36 | Função livre |
| lados | 37–39 | Direito, esquerdo e central |
| especificas | 40–52 | Três defensores, volante central, três meias, três meias-atacantes, atacante central e dois alas |

Os construtores 842–843 usam o mesmo bloco de [PlayerAttributes](player-attributes.md). O vínculo é +200 em jogador comum e −92 em jogador-técnico na build 44497. Nas builds 48774, 52395 e 52512 é +204 e −88, respectivamente. Os deslocamentos internos permanecem iguais. A leitura única separa os bytes 28–52 das posições e 53–107 dos atributos.

A propriedade Pointer (790–791) é metadado. Os demais acessores são diretos, sem multiplicador. Valores lidos de 0 a 255 são preservados. O validador 376 limita a entrada da ficha a 1–20 e substitui texto inválido por 1. O método color aplica os cortes inclusivos 5, 10, 15 e 20 do RID 377 para valores válidos. A simulação local só valida os campos modificados, evitando corrigir silenciosamente dados brutos de outros campos.

## Efeito dos atalhos

Cada botão atribui 20 aos campos indicados. Os atalhos são cumulativos. A tabela usa os nomes originais das propriedades, inclusive PosAtacker. O [índice dos botões](indices/atalhos.csv) lista os controles correspondentes.

| Código | Alternativa | Campo geral ou lado | Campo específico |
| --- | --- | --- | --- |
| GK | G. Redes | PosGK | — |
| Sw | Líbero | PosSweeper | — |
| DE | DL | PosLeftSide | NewPosLeftDefender |
| DC | DC | PosDefender | NewPosCenterDefender |
| DD | DR | PosRightSide | NewPosRightDefender |
| AlaE | WBL | PosWingBack | NewPosWingBL |
| AlaD | WBR | PosWingBack | NewPosWingBR |
| MDC | DMC | PosDefMid | NewPosDefCM |
| ME | ML | PosMidfielder | NewPosMidLeft |
| MC | MC | PosMidfielder | NewPosMidCenter |
| MD | MR | PosMidfielder | NewPosMidRight |
| MAE | AML | PosAtcMid | NewPosAtcMidLeft |
| MAC | AMC | PosAtcMid | NewPosAtcMidCenter |
| MAD | AMR | PosAtcMid | NewPosAtcMidRight |
| AC | FC | PosAtacker | NewPosAtcCenter |

Nenhum botão altera diretamente PosFreeRole ou PosCenterSide. Os atalhos não calculam uma nota de adequação tática. O método 395 delega a gravação ao 845.

## Divergência entre leitura e gravação

| Propriedade | Leitura 844 | Destino em 845 |
| --- | ---: | ---: |
| NewPosAtcMidCenter | 48 | 49 |
| NewPosAtcMidRight | 49 | 48 |

Os acessores 792–795 e os vínculos de tela preservam os nomes. A inversão ocorre no método de gravação. Com MAC 20 e MAD 7, a simulação de salvar e reler produz MAC 7 e MAD 20. Os outros 23 valores são preservados. Esta conclusão vem do código estático. A verificação no jogo ainda depende de uma partida descartável com valores distintos nos dois campos.

## Validação

[Os testes](../tests/test_positions.py) comparam a captura e a simulação com os mapas extraídos nas quatro builds e nos dois perfis. Conferem ainda todos os atalhos, os limites dos bytes, a função livre, combinações de lados, a preservação de atributos e a CLI. Para homologar, comparar a ficha com o original antes e depois de cada ação, anotando separadamente o valor na tela e o valor após recarregar.

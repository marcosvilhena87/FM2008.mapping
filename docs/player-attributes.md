# PlayerAttributes · Fase 03.3

A [classe PlayerAttributes](../src/fm2008/player_attributes.py) implementa a leitura dos 54 atributos, a exibição nas duas escalas e simulações locais. A captura original permanece disponível após cada ajuste. Nenhuma operação grava dados no FM 2008.

## Consultar e simular

Com uma partida aberta no Windows, substitua 12345 por um ID encontrado em [pesquisa](pesquisa.md).

```powershell
py -3 -m src.fm2008 --player 12345 --escala 20
py -3 -m src.fm2008 --player 12345 --escala 100
py -3 -m src.fm2008 --player 12345 --perfil world-class
py -3 -m src.fm2008 --player 12345 --escala 100 --ajuste -1
```

A ficha completa agora usa escala 20 por padrão, correspondente ao multiplicador 5 do config.xml original. Use 100 para exibir os bytes sem divisão. Perfil e ajuste são mutuamente exclusivos. A ficha resumida não carrega os atributos. A linha de CA e PA continua mostrando a partida. A simulação de perfil mostra os alvos separadamente.

Na API, após [capturar Player](player.md), a consulta direta mantém a interface de mapeamento usada desde a Fase 03.1.

```python
attrs = player.attributes
if attrs is not None:
    print(attrs["Passing"])
    print(attrs.display(20, "tecnicos"))
    print(attrs.display(100, "goleiro"))
    copia = attrs.with_values({"LeftFoot": 15}, scale=20)
    print(copia["LeftFoot"], attrs["LeftFoot"])
    print(attrs.adjust(1).display())
    print(attrs.profile("pro", 100).display(100))
```

## Evidências e organização

O [índice de atributos](indices/atributos.csv) cruza os controles do inicializador 1112, os vínculos da ficha 1133, os acessores 846–953 e os campos de leitura 958 e gravação 959. Os números são identificadores MethodDef da [revisão de referência](referencia.md). O extrator verifica os mesmos pares de campo e deslocamento na leitura e na gravação. PID (954–955) fica fora dos 54 campos.

| Grupo da ficha | Chave da API | Quantidade | Exemplos |
| --- | --- | ---: | --- |
| Técnicos | tecnicos | 14 | Passing, Finishing, Dribling |
| Mentais | mentais | 18 | Creativity, Consistency, ImpMatch, Dirtiness, Versatility |
| Físicos | fisicos | 11 | Stamia, Pace, LeftFoot, RightFoot, InjuryProne |
| Goleiro | goleiro | 11 | GkHandling, GkReflexes, GkOneOnOnes |

A grafia acompanha o editor. Os pés e atributos por vezes ocultos no jogo permanecem nos grupos do FMRTE. A personalidade é um bloco separado.

| Build | Vínculo do jogador | Vínculo do jogador-técnico |
| --- | ---: | ---: |
| 44497 | +200 | −92 |
| 48774 | +204 | −88 |
| 52395 | +204 | −88 |
| 52512 | +204 | −88 |

As rotinas 784–785 e 956–957 resolvem esse vínculo. No bloco compartilhado, posições ocupam 28–52. Os atributos ocupam 53–69 e 71–107. A posição 70 é preservada sem atribuição de significado. Um bloco ausente resulta em attributes igual a None.

## Escalas e limites

Os 54 getters dividem o byte pelo multiplicador inteiro. Os setters multiplicam o valor da ficha pelo mesmo fator. Na escala 20 o fator é 5, na escala 100 é 1. O método display não aplica limites. Assim, 4 aparece como 0 e 99 como 19 na escala 20. Consultar outra escala mantém os dados. Reaplicar explicitamente 19 produz 95 e perde o resto da divisão.

O validador 1117 restringe a entrada a 1–20 ou 1–100. A API exige inteiros e limita somente os campos simulados. O auxiliar color reproduz os limites inclusivos do método 1119 em 5, 10, 15 e 20 ou em 25, 50, 75 e 100. O terminal mostra valores sem aplicar as cores do Windows Forms.

Os métodos 1122 e 1131–1132 ajustam cada caixa em uma unidade da escala visível. O original chama WriteValue antes de ValidateChildren. A simulação representa os valores visíveis após a validação. O comportamento de persistência nos extremos precisa de teste no editor.

## Perfis

Valores reconstruídos dos métodos 1121 e 1123–1130. A exceção InjuryProne é aplicada diretamente na escala escolhida. Em world-class o campo recebe 2 na tela, ou seja, byte 10 na escala 20 e byte 2 na escala 100.

| Perfil | Escala 20 | Escala 100 | InjuryProne exibido | CA alvo | PA alvo |
| --- | ---: | ---: | --- | ---: | ---: |
| legend | 20 | 100 | 1 | 200 | 200 |
| world-class | 16 | 80 | 2 | 160 | 190 |
| international | 14 | 70 | 3 | 140 | 170 |
| pro | 12 | 60 | 4 | 120 | 150 |
| average | 10 | 50 | 4 | 100 | 130 |
| poor | 5 | 25 | valor geral | 50 | 100 |
| very-poor | 1 | 5 | valor geral | 1 | 50 |

O método 1124 altera CA e PA em um objeto local. O método 1134 chama apenas saveAttributes. A análise não demonstrou persistência de CA e PA por esse caminho. Por isso os alvos do perfil ficam em PROFILES e a simulação não altera PlayerInfo.

## Validação

[Os testes](../tests/test_player_attributes.py) comparam as quatro builds e os dois perfis de pessoa com o CSV extraído, exercitam os 256 valores possíveis de um byte, os sete perfis nas duas escalas, os ajustes, a CLI e o isolamento de cada campo. A comparação com uma partida real continua pendente. Na homologação, conferir um goleiro e um jogador de linha, os dois pés, os campos de propensão a lesões e os limites após releitura.

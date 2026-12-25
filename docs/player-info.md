# PlayerInfo · Fase 03.2

[PlayerInfo](../src/fm2008/player_info.py) mantém os 20 campos brutos separados das conversões de exibição. Continua acessível por Player.info, src.fm2008.PlayerInfo e pelo caminho anterior src.fm2008.player.PlayerInfo. A leitura completa e a resumida usam a mesma classe imutável.

## Uso

Com uma partida pausada no Windows, substitua o ID abaixo pelo retornado pela pesquisa. A moeda padrão é GBP.

```powershell
py -3 -m src.fm2008 --player 12345 --moeda EUR --resumido
py -3 -m src.fm2008 --player 12345 --moeda USD
```

Depois de [obter um jogador](player.md), a ficha pode ser consultada mesmo com o processo de leitura fechado.

```python
info = player.info
print(info.birthday, player.game_date, player.age)
print(info.age_on(player.game_date, civil=True))
print(info.prices("EUR"))
print(info.outside_ui_ranges, info.move_keys)
```

## Mapa conferido

Referência [cac57ca](https://github.com/marcosvilhena87/FMRTE2008/tree/cac57cad924126c40d4a7afdcc79fb1e4ffe22de). Os números de métodos remetem ao [índice MethodDef](indices/metodos.csv). Os 20 pares de acessores 674–713 expõem os campos diretamente. O construtor 714 encaminha o tipo para 715. O caminho 716 usa os mesmos campos e foi examinado apenas para comparação. A implementação continua somente leitura.

Deslocamentos em bytes relativos à entrada de cada vetor, na ordem dos campos indicados. O [mapa extraído](indices/player.csv) mostra os mesmos deslocamentos em todas as builds para cada perfil. As diferenças de atributos e posições pertencem à classe Player.

| Campos | Jogador | Jogador-técnico | Tipo por campo |
| --- | --- | --- | --- |
| fitness, match_experience, jadedness | 8, 10, 12 | −284, −282, −280 | Int16 |
| home_rep, current_rep, world_rep | 14, 16, 18 | −278, −276, −274 | Int16 |
| ca, pa | 20, 22 | −272, −270 | Int16 |
| weight, height | 28, 30 | −264, −262 | Int16 |
| value, asking_price | 36, 40 | −256, −252 | Int32 |
| morale | 72 | −220 | byte |
| preferred_moves | 208 | −84 | máscara de 64 bits |
| birth_day, birth_year | 308, 310 | 72, 74 | Int16 |
| caps, youth_caps, goals, youth_goals | 327–330 | 91–94 | byte |

Os campos esportivos do híbrido são relativos a uma origem 292 bytes anterior. Para nascimento e seleções, a origem da pessoa fica 236 bytes adiante no jogador comum. A máscara expõe todos os bits como inteiro sem sinal. As [prévias de movimentos](preferred-moves.md) preservam a máscara. move_keys decodifica somente as 48 opções de 4000 a 4047, sem apagar os bits superiores.

## Calendário e idade

O método 1099 lê dois Int16 consecutivos, dia e ano. A data da partida é conferida antes e depois das dependências do jogador. Uma mudança interrompe a captura. Uma data inválida ou ilegível deixa a idade indisponível, sem substituir pela data do computador.

| Build | Endereço do dia no método 1099 |
| --- | --- |
| 44497 | 0x023D6564 |
| 48774 | 0x018FD16C |
| 52395 e 52512 | 0x0191530C |

O método 1097 soma dias a 1º de janeiro. O método 423 subtrai um do dia ordinal. Assim, 29/02/2008 corresponde a (2008, 59). decode_date rejeita dias fora do ano em vez de transportar a data para outro ano. encode_date retorna (ano, dia).

O cabeçalho (110) e a grade (1141) interpretam a diferença em ticks como data a partir de 01/01/0001 e subtraem um do ano. Para nascimento em 01/01/2000 e partida em 31/12/2000, passaram 365 dias. O FMRTE mostra 1 ano e a idade civil ainda é 0. A CLI informa ambos quando divergem. A opção civil considera 1º de março como aniversário de 29 de fevereiro em ano comum. Nascimento futuro ou ausente produz None.

## Dinheiro e limites

Os métodos 1093–1096 e 1101 usam taxas fixas históricas por libra de 1,45 EUR e 1,93 USD. A ficha 422 multiplica e 423 divide. convert usa precisão binária dupla e arredonda empates para o inteiro par. Por exemplo, 10 GBP viram 14 EUR e 30 GBP viram 44 EUR. A volta está disponível com to_pounds=True. A conversão rejeita excesso de Int32. A CLI conserva os dois valores em GBP nesse caso. Não há cotação externa.

A ligação 397 e os validadores 407–410 aceitam CA e PA de 1 a 200, moral de 1 a 20, condição, ritmo e reputações de 1 a 10000 e fadiga de −1000 a 1000. São limites da interface. A ação coletiva 1146 atribui moral 100 e o acessor 696 devolve o byte sem conversão. Por isso outside_ui_ranges apenas sinaliza campos e preserva inclusive PA negativa. Não há ajuste automático.

## Verificação

[Os testes](../tests/test_player_info.py) preenchem um buffer a partir do CSV original para comparar os 20 campos dos dois perfis nas quatro builds. Também cobrem datas inválidas, anos bissextos, divergência de idade, mudança do relógio, arredondamento, máscaras, limites e CLI. A comparação com o jogo real permanece pendente. Para cada build, compare a mesma pessoa nas três moedas, no dia anterior ao aniversário e no aniversário. Registre a data da partida e os valores brutos.

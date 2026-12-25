# Player · Fase 03.1

Veja a [captura integrada e a auditoria da fase 03.8](player-snapshot.md).

A [classe Player](../src/fm2008/player.py) captura o lado esportivo de uma pessoa identificada no [índice](pesquisa.md). A captura é imutável, não mantém o processo aberto e não grava dados no jogo. Inclui o jogador comum e o jogador-técnico. Os atributos da carreira de técnico pertencem ao módulo de comissão técnica.

## Consultar

No Windows, com Python 3.9 ou posterior e uma partida pausada, execute na raiz do repositório. Substitua 12345 pelo ID encontrado na primeira consulta.

```powershell
py -3 -m src.fm2008 --buscar "João"
py -3 -m src.fm2008 --player 12345 --resumido
py -3 -m src.fm2008 --player 12345
```

O terminal mostra um resumo dos dados esportivos e, no modo completo, os campos de posições, atributos e personalidade, a presença dos contratos e a quantidade de relações. A API expõe os registros completos e permite selecionar entre IDs coincidentes.

```python
from src.fm2008 import Player
from src.fm2008.windows import game
from src.fm2008.loader import load
from src.fm2008.entities import build_index

with game() as (mem, version, private):
    snapshot = load(mem, version, private, include_nations=True)
    index = build_index(mem, snapshot)
    player = Player.from_id(mem, index, 12345)

print(player.identity.name, player.info.ca, player.info.pa)
if player.contract:
    print(index.resolve(player.contract.club, "clube"))
for relation in player.relations:
    print(relation.value, index.resolve(relation.reference))
```

Para um ID ambíguo, examine `index.search(12345, "jogador")` e `index.search(12345, "comissao")`. Escolha a entidade pelo tipo e posição. Dentro do contexto do jogo, use `Player.read(mem, index, entidade)`. Um técnico sem função de jogador é recusado. Para atualizar os dados após uma troca de partida ou alteração de identidade, reconstrua a captura e o índice.

## Reconstrução do objeto original

Os números abaixo referenciam [MethodDef](indices/metodos.csv) do [FMRTE2008 de referência](referencia.md). O [mapa de 154 constantes](indices/player.csv) é gerado diretamente dos inicializadores 754–756 e 1170–1173. Os valores estão em decimal e incluem identificadores de tipo e deslocamentos relativos em bytes. Campos declarados no inicializador podem estar sem uso. Para o nascimento do híbrido foram seguidos os acessos efetivos do método 715.

| Métodos | Resultado da investigação | Implementação |
| --- | --- | --- |
| 744–747 | Três construtores chegam a loadPlayer. O 745 seleciona a carga reduzida. O 746 passa o tipo explícito. | read e from_id, com detailed=False para o resumo |
| 721–740, 748 | Identidade e recarga de três nomes. O caminho híbrido substitui o primeiro ID lido pelo ID da pessoa. | identity reutiliza Entity. A leitura confere novamente os três textos, o ID e a nação. nation é resolvida pelo índice. |
| 717–720, 747 | Dois bytes de estado protegidos por marcadores. Os setters permitem limpar indicadores existentes. | injury e suspension guardam os bytes. is_injured e is_banned distinguem verdadeiro, falso e indisponível. |
| 714–715 | Dois caminhos para os mesmos 20 campos esportivos e pessoais. | PlayerInfo inclui CA, PA, três reputações, condição, ritmo, fadiga, moral, altura, peso, valores, nascimento, seleções e máscara de movimentos. |
| 783–785, 843–844, 957–958 | Posições e atributos compartilham o bloco. | 25 posições nos bytes 28–52 e 54 atributos nos bytes 53–107, pulando 70. A grafia dos campos segue o original. |
| 672, 786, 1178 | Oito traços de personalidade em outro bloco. | [Personality](personality.md) preserva os bytes 28–35 e o ponteiro de origem. |
| 356, 363, 365–368, 1181 | Contrato principal indireto. Para o jogador comum, um segundo vínculo pode apontar para empréstimo do tipo 22335388. | [Contract e LoanContract](contracts.md) separados. O híbrido só carrega o contrato principal. |
| 741–742, 1319–1320, 1331 | Descritor com vetor e contagem. Elementos de oito bytes com referência, dois tipos e intensidade. | Tupla de Relation. O índice pode resolver o alvo quando conhecido. |
| 743, 749 | Dispose libera dependências. savePlayer grava vários grupos e não chama a gravação de relações. | O contexto game libera o identificador de acesso ao processo. As operações de gravação ficam fora da fase de leitura. |

## Diferenças entre as quatro builds

| Build | Rotina Players / Persons | Bloco de posições, comum / híbrido | Tipo jogador / híbrido | Marcadores de lesão / suspensão |
| --- | --- | --- | --- | --- |
| 44497 | 756 / 1173 | +200 / −92 | 22427308 / 22721572 | 22720400 / 22720460 |
| 48774 | 755 / 1172 | +204 / −88 | 22585628 / 22882132 | 22880960 / 22881020 |
| 52395 | 754 / 1171 | +204 / −88 | 22721556 / 22977756 | 22976600 / 22976660 |
| 52512 | 754 / 1170 | +204 / −88 | 22721556 / 22977772 | 22976600 / 22976660 |

As duas builds 8.0.2 compartilham a rotina de jogador, mas o marcador do jogador-técnico difere. O despacho em 758 e 1175 determina o par de inicializadores.

| Campo relativo à entrada do vetor | Jogador | Jogador-técnico |
| --- | ---: | ---: |
| ID | +256 | +20 |
| Prenome, sobrenome, apelido | +280, +284, +288 | +44, +48, +52 |
| Nação | +316 | +80 |
| CA e PA | +20, +22 | −272, −270 |
| Movimentos preferidos | +208 | −84 |
| Contratos | +396 | +160 |
| Personalidade | +440 | +204 |
| Relações | +444 | +208 |

A parte de identidade usa a base da pessoa, 236 bytes adiante no jogador comum. A parte esportiva usa a base do jogador, 292 bytes antes da pessoa no híbrido. Os dois deslocamentos não são intercambiáveis.

## Decisões e limites

- O modo resumido lê identidade, informações e estados. Os grupos detalhados ficam em None. No modo completo, um vínculo nulo produz None, e uma lista de relações vazia produz uma tupla vazia. Um endereço ilegível interrompe a captura.
- O original verifica o campo +48 nos dois perfis. No híbrido ele coincide com o ponteiro do sobrenome. A API informa estado indeterminado para o híbrido mesmo se houver coincidência de marcadores. No perfil comum exige os marcadores esperados. Não se presume que o atleta esteja saudável.
- Relações com contagem a partir de 200 são descartadas no original. A reconstrução sinaliza erro para diferenciar inconsistência de lista vazia. O marcador de empréstimo é fixo no método 368 e exige confirmação em todas as builds.
- Os valores são internos. Os inteiros de 16 e 32 bits preservam sinal nos dados esportivos e financeiros. Máscaras de 64 bits são expostas sem sinal. As conversões de data, moeda e escala são aplicadas sob demanda.
- Antes e depois da leitura são conferidos cabeçalhos, posição no vetor, tipo, ID, nomes e nacionalidade. Isso detecta trocas de identidade, mas não garante uma leitura atômica de todos os dados.
- A aceitação em jogo exige comparar uma partida conhecida por build com o editor original, incluindo jogador livre, emprestado, híbrido, homônimos, lesão e suspensão. Os testes automatizados utilizam memória sintética.

A [Fase 03.2](player-info.md) acrescenta data da partida, idade, preços em três moedas e diagnósticos da ficha sem modificar os campos brutos.

A [Fase 03.3](player-attributes.md) preserva a leitura bruta por chave e acrescenta escalas e simulações locais ao bloco de atributos.

A [Fase 03.4](positions.md) especializa o mapa de posições e documenta a troca de MAC e MAD em savePositions.

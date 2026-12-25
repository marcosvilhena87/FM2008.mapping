# Fase 03.8 — Captura integrada de Player

Para obter uma ficha com os vínculos já resolvidos, use PlayerSnapshot dentro
do contexto de leitura. A partida deve estar pausada. O exemplo usa Windows
e Python 3.9+ e requer um ID existente.

```python
from src.fm2008 import PlayerSnapshot
from src.fm2008.entities import build_index
from src.fm2008.loader import load
from src.fm2008.windows import game

with game() as (mem, version, private):
    index = build_index(mem, load(mem, version, private, include_nations=True))
    shot = PlayerSnapshot.from_id(mem, index, 12345)

print(shot.player.identity.name, shot.player.info.ca, shot.identity.nation_id)
print([club.name for club in shot.contract_clubs])
for slot, candidates in enumerate(shot.relation_targets or ()):
    print(slot, [entity.name for entity in candidates])
```

Player.read e Player.from_id compartilham a captura esportiva e dispensam
a leitura de CoachCareer. PlayerSnapshot detalhado inclui a carreira técnica
do híbrido e rejeita um bloco técnico inválido.
Se o ID for ambíguo, escolha a entidade no índice e chame
`PlayerSnapshot.read(mem, index, entity)`. Os componentes da ficha são
imutáveis. Nenhum retém o leitor ou o índice. Uma prévia com replace gera
outro Player e não atualiza os vínculos congelados da captura original.

## Estrutura e evidências

O [inventário CIL](indices/player-coverage.csv) cobre os 20 campos e 33 métodos
do TypeDef 47 do [original](binary-reader.md). IDs de campo e método pertencem
a tabelas distintas. Usos são pares únicos de RID e opcode. Dependências são
tokens e nomes das chamadas diretas, virtuais declaradas e construções.
O inventário não expande despacho virtual nem comprova execução de cada caminho.

| Campos originais (Field RID) | Exposição na API | Limite ou divergência |
| --- | --- | --- |
| 725–727 | identity.first_ptr, last_ptr, common_ptr | Preserva os três ponteiros mesmo com nomes iguais |
| 728–730 | identity.entity.nation, identity.entity.ptr, identity.nation_id | ID de nação derivado somente para candidato único |
| 731–734 | identity.entity.first, last, common, id | A identidade é conferida pelo slot e pelos textos |
| 735–736 | player.suspension e injury | None quando o marcador não é confiável |
| 737–740 | player.info, personality, contract e loan | O híbrido não carrega empréstimo |
| 741–742 | skills.positions e skills.attributes | Mesmos objetos da ficha, preservando o byte sem nome no offset 70 |
| 743 | player.relations, relations_ptr e relation_targets | Mantém ordem, alvos múltiplos e slots sem destino |
| 744 | identity.entity.kind e role | Perfil comum ou jogador-técnico |

A [tabela de builds](player.md) documenta os deslocamentos. identity.person e
identity.sports distinguem a pessoa e a base esportiva. Nos perfis comuns a
pessoa começa em p+236. Nos híbridos a base esportiva fica em p−292.
SkillsSnapshot.raw reúne os 80 bytes entre +28 e +107 do bloco de habilidades.

- RIDs 717–720 e 424–425. Os setters só limpam estados ativos. A prévia
  `shot.player.preview_status(injured=False)` conserva a suspensão e deixa
  estados desconhecidos em None. Marcar novamente não cria uma lesão.
- RIDs 721–742 e 748. O original recarrega nomes a partir dos ponteiros.
  O RID 747 grava temporariamente o ID do jogador em nationPointer em IL_0243,
  substituindo-o pela referência correta em IL_0255. O campo nationID só aparece
  nos acessores 733–734, chamados pelo centro de clonagem (1085). A resolução
  pelo índice é uma extensão. identity.nations retém todos os candidatos.
- RIDs 744–747. O construtor 745 recebe um booleano, mas envia a constante 1
  ao carregador em IL_000F. Não foi localizada chamada direta a ele. Os
  construtores 744 e 746 enviam 0. detailed=False omite os componentes caros,
  inclusive relation_targets. No modo detalhado, () significa lista vazia.
  relations_ptr diferencia descritor ausente de vetor vazio com endereço.
- RIDs 743 e 749. Dispose limpa seis campos e chama SuppressFinalize. O
  salvamento geral é chamado por 20, 423, 1085 e 1144–1146. Não chama a
  gravação das relações. As [divergências de escrita](auditoria.md), inclusive
  no híbrido, continuam relevantes. A fase não escreve na partida.

## Consistência da leitura

O [verificador](../src/fm2008/player_capture.py) registra cada intervalo lido
com sucesso. Conserva as verificações locais de cada componente e, antes de
entregar a ficha, relê os intervalos distintos em ordem inversa. Uma troca de
ponteiro, byte ou marcador invalida o resultado com LoadError. A releitura
aumenta o número de acessos. Não há bloqueio do processo nem garantia de
atomicidade. Uma alteração revertida entre leituras pode passar despercebida.

Clubes, nações e destinos usam o índice da mesma pesquisa. Um índice parcial
pode produzir listas vazias. Não há releitura integral de todas as entidades
referenciadas. Em caso de inconsistência, refaça a carga e o índice.

## Cobertura funcional e trabalho restante

Nos 30 cenários da [matriz](matriz.csv) selecionados abaixo,
todos têm implementação registrada. A contagem descreve
o recorte da ficha e ações relacionadas, sem medir paridade ou cobertura de linhas.

| Cenários FM | Cobertura | Pendência |
| --- | --- | --- |
| 004–005, 007–008, 012–014, 026–027, 029–031, 034–036, 039–043 | Leitura, conversões ou prévias conforme o cenário | Homologar em partidas reais |
| 006, 037–038 | [Movimentos](preferred-moves.md), seleção em lote e nove perfis em cópia | Gravação e homologação em partida |
| 028 | [Seleção, recarga e prévia de nomes](player-names.md) | Persistência e homologação em partida |
| 032–033 | [Leitura e prévias de remoção com revalidação](player-status.md) | Persistência e releitura |
| 047 | [Dupla carreira e atributos técnicos](player-staff.md) | Validar em partida e investigar estados médicos |
| 053–055 | [Seleção de equipe e prévias coletivas](squad.md) | Homologar em partida e validar persistência |

Fora desse recorte, FM-016, FM-044–046, FM-052 e FM-057–058 ainda afetam a
edição, comissão, formação do elenco e clonagem. Não substituir um vínculo
ausente por uma entidade arbitrária.

## Reprodução

Defina FMRTE_EXE com a cópia original. Na raiz, em PowerShell, execute

```powershell
py -3 -m tools.player_coverage "$env:FMRTE_EXE" "$env:TEMP\player-coverage.csv"
py -3 -m unittest discover -s tests -v
py -3 tools/validar.py
```

Os [testes](../tests/test_player_snapshot.py) comparam o inventário inteiro ao
executável quando disponível e exercitam as quatro builds simuladas, inclusive
o jogador-técnico. A comparação do CSV usa os valores das células.

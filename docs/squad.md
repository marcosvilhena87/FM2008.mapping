# Fase 03.8.5 · Seleção e operações coletivas

A [Fase 11](lotes.md) integra as ações à sessão de edição. Este documento descreve as prévias da CLI.

FM-053 a FM-055 cobrem a escolha do elenco, leitura, simulação local
e conferência das diferenças por atleta. A persistência e a homologação
no jogo estão pendentes.

## Escolha pelo clube e pela equipe

Pesquise o clube e substitua os IDs de exemplo pelos da partida. O primeiro
comando com `--elenco` lista as equipes na ordem interna do clube. A opção
`--equipe` recebe o ID exibido, inclusive quando a posição na lista é zero.

```powershell
py -3 -m src.fm2008 --buscar "Norte" --tipo clube
py -3 -m src.fm2008 --elenco 77
py -3 -m src.fm2008 --elenco 77 --equipe 501
py -3 -m src.fm2008 --elenco 77 --equipe 501 --operacao curar
py -3 -m src.fm2008 --elenco 77 --equipe 501 --operacao remover-suspensoes
py -3 -m src.fm2008 --elenco 77 --equipe 501 --operacao recuperar
py -3 -m src.fm2008 --elenco 77 --equipe 501 --operacao inspirar
```

Cada comando lê a partida novamente. As prévias partem do estado capturado
e não se acumulam. O resumo conta apenas jogadores com mudanças efetivas.

| Opção | API | Resultado local | Origem |
| --- | --- | --- | --- |
| curar | heal | Lesão conhecida passa a zero | 1144 → 718 |
| remover-suspensoes | unban | Suspensão conhecida passa a zero | 1145 → 720 |
| recuperar | recover | Condição e ritmo passam a 10000 | Extensão que isola dois efeitos de 1146 |
| inspirar | inspire | Satisfação 100, máscara de insatisfação 0, condição 10000, moral 100 e ritmo 10000 | 1146 → 345, 343, 677, 697 e 679 |

A recuperação preserva desgaste (jadedness), moral e contrato. A inspiração
preserva desgaste, lesão, suspensão e empréstimo. Zerar a máscara de
insatisfação limpa todos os 64 bits, inclusive os de significado desconhecido.
O original chama savePlayer (749) para cada atleta processado e pode reenviar
outros dados. Aqui as ações produzem cópias imutáveis.

```python
from src.fm2008 import SquadSnapshot, list_teams

choices = list_teams(mem, index, club_id)
squad = SquadSnapshot.read(mem, index, club_id, team_id)
for result in squad.preview("inspire"):
    original = squad.players[result.slot]
    print(result.slot, result.warning, original != result.player)
```

## Auditoria de seleção

O RID 1138 recebe um índice global de equipe. Os RIDs 999, 1052 e 1000
resolvem o ponteiro da equipe e depois o clube. O RID 1053 percorre o vetor
do clube. Cada elemento gera uma PlayersList pelos RIDs 1077 e 1078.
Os deslocamentos são decimais e coincidem nas quatro builds (991–994).

| Base | Deslocamento | Leitura |
| --- | ---: | --- |
| Clube | +20 | ID de 32 bits |
| Clube | +104 / +108 | Ponteiro do vetor de equipes / quantidade em um byte |
| Equipe | +20 / +56 | ID / ponteiro do proprietário |
| Equipe | +60 | Tipo em um byte |
| Equipe | +180 / +184 | Ponteiro do vetor de jogadores / quantidade em um byte |

Cada entrada dos dois vetores ocupa quatro bytes. O RID 1138 inclui
todos os tipos e seleciona a primeira entrada quando disponível. O tipo 0
usa o nome do clube. Tipos 10, 9, 18, 11, 3 e 13 usam respectivamente as
chaves 8001 a 8006. Os demais usam 8007. O RID 1141 usa o índice local da
caixa de seleção para montar a grade. Os botões 1144–1146 usam o mesmo
índice sobre PlayersList. A seleção da linha na grade não delimita a ação.

A reconstrução exige escolha explícita. O índice global confirma o ponteiro,
marcador e ID de cada equipe e a ligação ao clube. A ordem local é mantida.
ID ambíguo, equipe repetida, seleção nacional, vínculo divergente e vetor
inválido impedem a operação. Apenas os cabeçalhos das demais equipes do
clube são consultados. O vetor de atletas é lido somente na equipe escolhida.

## Limites e divergências

- Quantidade zero representa lista vazia. Aceitam-se até 199 entradas.
  A partir de 200 o original deixa de preencher a lista. A captura rejeita
  essa contagem para o vetor solicitado.
- O RID 787 aceita o marcador de jogador comum. Ponteiros sem jogador
  único indexado, inclusive referências diretas de comissão, recebem aviso.
  Uma lacuna ou repetição preserva a posição e não duplica a ação.
- O RID 1078 e a grade 1141 percorrem a lista completa. Os três botões
  percorrem apenas até Length−2. A prévia inclui o último atleta válido
  e o elenco unitário, conforme [A07](auditoria.md).
- O RID 1146 usa o contrato sem testar sua presença. Sem contrato a prévia
  altera os três campos esportivos e emite aviso. Estados médicos ou
  disciplinares desconhecidos permanecem indisponíveis, conforme A08.
- A leitura detalhada de cada jogador verifica a identidade no vetor global.
  A captura coletiva relê os intervalos observados, inclusive os ponteiros
  e dados dos primeiros atletas. Falha de leitura ou alteração detectada
  aborta a captura. Essa verificação não garante atomicidade.

## Reprodução e homologação

```powershell
$env:FMRTE_EXE = 'C:\FMRTE\FMRTE.exe'
py -3 -m tools.cil $env:FMRTE_EXE 787 991 992 993 994 1052 1053 1078 1138 1141 1144 1145 1146
py -3 -m unittest discover -s tests -p test_squad.py -v
```

Os testes usam memória simulada e inspeção CIL. Para homologar, comparar
em cópia de partida a ordem das equipes e os IDs da grade com os do editor.
Registrar antes e depois os campos da tabela no primeiro e no último atleta
e em outra equipe. Incluir jogador sem contrato e elenco unitário.
Quando houver persistência, repetir após recarregar a partida.

# Regra 14, catálogo e calendário na imagem 52395

## Identidade das regras

A ordem de DE9B10 reflete o registro global. O índice local 1 só pode ser
atribuído à regra 14 após conferir o ponteiro. A sonda lê 13, 14 e 15 com
read_rules. Para cada competição brasileira com métodos reconhecidos, segue
+220, contexto+40, vetor em tabela+68 e seleciona Competition+176.
Exige coincidência de ponteiro na posição indicada por regra+0 no vetor
global e de regra+4 com o contexto. mapping agrupa tipo/local/global.
Um resultado nulo não autoriza completar a sequência aritmeticamente.
A regra da competição de origem e o filtro de cumprimento são testes distintos.
Ver [escopos](discipline-scope-52395.md).

## Catálogo e hierarquia

C546B0 instala COMP (01598194). A virtual +0x68 em A1C3C0 retorna falso.
C99AB0 usa argumento zero e só devolve o objeto se a virtual aceitar.
D805B0 chama C546B0 e instala ACTUAL_COMP (015F6D4C). D6D380 aceita
argumento zero. Não há conversão automática de um COMP simples em ACTUAL_COMP.

| Tipo | Construtor ou instalação | Relação |
|---|---|---|
| PARENT_COMP | D66FC0 chama D805B0 | ARRAY de CHILD_COMP* em +576, tag 015F4B44 |
| CHILD_COMP | E48F80 chama D805B0 | ponteiro +576 inicialmente nulo, getter E49000 |
| RESERVE_PARENT_COMP | F44279 chama D66FC0 | tipo 8, tag 0166839C |
| RESERVE_CHILD_COMP | E4A586 chama E48F80 | tipo 8, tag 0161117C |

D68E04 percorre o vetor do pai. D68E2B copia o contexto e D68E31 grava
o pai em +576 da filha. A sonda exige uma ocorrência de volta no vetor.
A ordem dos IDs não estabelece parentesco.

O arquivo de 14/03 tem sete vínculos sem resposta em seis equipes.
A primeira consulta só retinha objetos brasileiros com seis métodos conhecidos.
Agora links separa null, outside_index, COMP, actual_other, actual_brazil e
unknown. O estado actual_other não garante outra nação quando nation é nulo.
Não atribuir a liga atual à ocorrência original.

## Partidas e blocos

CA3D20 instala DEL_STEP_ARRAY de TEAM_FIXTURE_BLOCK* em Team+252.
Vetor +256, quantidade i16 +260. C9BE90 inicializa duas datas. C9EAFB
compara os limites inclusivos. D3EEF0 serializa datas +0/+8, palavra +16
e bytes +18/+19. C9EA90 consulta a palavra. Essas janelas não comprovam
jogos individuais nem que uma pena foi cumprida.

D8E170 e AFE600 identificam FIXTURE (0152CFD0, 0152CEA8), competição
+8, participantes +28/+40 e data +56. D8EC60 copia data para SHORT_FIXTURE
+8, Competition+24 para +16 e orienta os lados +52 e +56 pelo jogador.
C21690 seleciona o segmento da tabela global. origins valida índice,
identidade, data e pena para as 33 ocorrências da data de referência.
A leitura posterior não tenta reconstituir penas já removidas.

A busca em GameMemory.blocks limita-se a regiões legíveis abaixo
de 0x1F000000. São candidatos residentes, inclusive possíveis cópias,
sem prova de vigência, participação do jogador ou realização da partida.
O relatório conserva multiplicidade e separa a lista de origem das candidatas.
Os controles incluem as equipes atuais e as de origem, de 24/02/2007
até 60 dias depois da data consultada. origin exige data e adversário.
Os saldos devem ser comparados em nova coleta após jogo efetivo.

## Execução

Na raiz com os dois arquivos originais de 14/03/2007, usar a partida pausada.

    py -3 -m tools.discipline_calendar --live --save calendario_2007-03-14.json

Sem --live verifica apenas o arquivo de suspensões e o catálogo anterior.
O JSON completo inclui details.blocks, details.origins, details.calendar,
details.players e details.competitions. Não publicar os dados da partida.

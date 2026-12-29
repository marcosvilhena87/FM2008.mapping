# Aplicação disciplinar por partida na 52395

Modelo offline em src/fm2008/discipline_scope.py. Usa a competição da partida
avaliada, distinta da SHORT_FIXTURE de origem da punição. None indica informação
insuficiente. Não decide disponibilidade geral nem executa código do jogo.

DE9CC0 recebe suspensão, competição, data, equipe opcional e indicador.
O intervalo inclui início e fim. A data padrão da API representa 1900.
rule_exists requer índice global válido e regra resolvida. +33 explícito
exige Competition+176 igual. Se também coincide o contexto de +0x2F8
com regra+4, há aceitação antecipada. 255 segue pelo escopo.

| Escopo | Condição após os filtros |
|---|---|
| 1 | Igualdade dos IDs virtuais +0x10 com a competição resolvida |
| 5 | Mesma Nation, v8c, sem v90 e sem D6D1A0, ou Nation 1435 com v90 |
| 6 | Mesma Nation e pelo menos um entre v88 e v90, ou exceção |
| 10 | Mesma Nation salvo combinação 1435 e v90, ou exceção |
| 15 | Sem Nation, continente igual e contexto+45 fora de 0, 1, 9 |
| 20 | Contexto+45 em 0 ou 1 e teste da referência de equipe |
| 25 | Aceito |
| 26 | Sem equipe ou Team+64 diferente de 1 |

v88, v8c, v90 e vcc são retornos booleanos de métodos virtuais da
competição com deslocamento hexadecimal. A exceção DE9EB3 exige vcc,
quinto argumento zero e regra+10 zero. No escopo 20, ausência de equipe
passa pelo teste de referência. Caso contrário compara Team+60 com o
retorno de D03150 e admite referência nula se o quinto argumento for zero.
Não substituir Team+64 pela categoria lida em +60.

DEBAF1 passa 1 e Fixture+56 como data. Se a data da partida coincide com
o início, DEBB14 exige CAFD30 diferente de zero antes de DE86A0.
CAFD30 consulta a virtual +0x158 e D1FE90 lê uma palavra em +38 do
objeto retornado. Sem objeto retorna zero. service_gate modela somente
esse caminho, pois DEE802 também consulta a rotina com outro fluxo.
A passagem na barreira permite chamar a atualização, sem provar cumprimento.

Em 14/03/2007 as 51 penas nacionais usam +33 igual a 255 e regra+10
igual a 1. Logo dependem da igualdade de Nation e de v88 ou v90.
O arquivo de suspensões não documenta esses retornos para as próximas
partidas. Das 33 partidas de origem, 24 têm a equipe atual no lado +52
e as nove restantes têm coincidência de proprietário segundo a sonda.

## Métodos virtuais e coleta de 14/03

ACTUAL_COMP (015F6D4C), CHILD_COMP (01610AC4), RESERVE_CHILD_COMP
(0161117C), UNDER_X_COMP (015FC5D4), BRA_NAT_FIRST (0163210C),
BRA_NAT_SECOND (016324DC), BRA_NAT_THIRD (016328AC), BRA_CUP (01632C7C)
e BRA_STATE_LEAGUE (0163304C) compartilham os métodos abaixo na 52395.
A sonda confere entradas da tabela antes de interpretar campos. COMP
(01598194) não autoriza aplicar o layout de ACTUAL_COMP.

| Virtual | VA | Condição ou retorno |
|---|---|---|
| +0x88 | D6D140 | Nation em +100 e byte +233 em 0, 1, 14 |
| +0x8C | D6D170 | Nation em +100 e byte +233 em 2, 3, 4, 5 |
| +0x90 | D6D120 | Nation em +100 e byte +233 igual a 5 |
| +0xCC | D6D3E0 | byte +233 em 8, 23 |
| +0x2F8 | D670C0 | ponteiro em +220 |

D6D1A0 testa 26. O tipo 5 satisfaz v8c e v90 simultaneamente.
Para os 51 registros nacionais observados, o filtro de tipo aceita 0, 1,
5 e 14 com a mesma Nation. A liga atual em Team+84 pode diferir da
competição do jogo em análise. scope6_type não prova cumprimento.

As 33 partidas de origem têm equipes de categorias iguais entre lados.
Na regra 13 são 4 do tipo 0, 11 do tipo 1 e 12 do tipo 18. Na regra 15
são 6 do tipo 0. Nos nove casos sem correspondência direta o lado +52
é tipo 1 e a equipe atual tipo 0 do mesmo clube. A amostra não comprova
a categoria na data do cumprimento.

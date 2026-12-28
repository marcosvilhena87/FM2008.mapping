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

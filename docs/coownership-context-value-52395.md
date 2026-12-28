# Avaliação contextual de contratos na 52395

A tabela 015AB414 aponta em +0x28 para A36D90. Retorno comum A38EFF–A38F1C, quatro argumentos de pilha. O tipo 6 retornado pela virtual de contrato +0x20 leva a zero em A36E6D. Conferir o significado desse tipo separadamente.

## Dois chamadores

D0BE9B–D0BEAB passa contrato+8 (clube), 1, -1 e 0. A387FE testa o byte do segundo argumento. A38803 salta para A38EFF quando ele é diferente de zero. Isso exclui o teste de vencimento de A3886D e a referência a 01B1EE1C de A389B3 nesse percurso. A duração ainda entra no cálculo posterior D0A101 para reputação de equipe >=7250. O valor econômico é capturado antes da preparação salarial D0BEFA. O quarto argumento não tem leitura direta por EBP+14h identificada.

CAFA56–CAFAD4 aceita valor explícito ou recalcula quando recebe -1. Neste caso usa Person virtual +0x110, 0, estimativa e 0. A estimativa soma três divisões truncadas separadamente, PA ajustada/6, reputação mundial/75 e CA/3. A virtual +4 com argumento 1 chama CBBE80, que consulta idade inteira e clube. Com 0 devolve PA bruta em Player+22. O retorno vai a Player+36. Com segundo argumento zero o ramo de prazo pode devolver zero para menos de um dia em A388AD. Não extrapolar esse teste à inicialização.

## Componentes comprovados

A37616–A37631 chama C80C20 com 01B1EE10. A diferença de dias F481C0 é multiplicada pelo double 1/365 em 01308058. A idade inteira de D09EE0 e o desconto de goleiro são operações separadas.

Sem clube A3763E lê reputação atual. Com clube C61E20 procura referência via virtual +0x74, lista ou +0x100 e usa Person +0x64, com fallback 1500. Se a medida se anula, A37738 usa CA vezes 50. A379C9 testa reputação mundial acima de 5000. A387C2 usa 1/7500. Os demais coeficientes de posição, reputação e clube ainda não foram reproduzidos integralmente.

O terceiro argumento -1 aciona A37750–A37769, via +0x298 e C61EC0. Quando há observador e o modo é 1, A61129 combina PA bruta e ajustada. D é o módulo da diferença entre resultados virtuais +0x10. Com resto de D por 100 igual a 49 ou 50 o peso é 20 ou 1 respectivamente. Nos demais casos usa max(1, trunc(atributo 29/2)) + D%4 - 2 limitado a 0..20. Divide a combinação ponderada por 20 e limita a 1..200. Não atribuir nome ao atributo sem confirmar a tabela. A37772 multiplica a estimativa por 50. Antes de 27 anos o excesso sobre 8000 recebe fator 1 + 0,2 × min(5, 27 - idade). Essa etapa não fornece sozinha o preço final.

## Ensaio retrospectivo

    py -3 -m tools.coownership_context_value valores64_italia.json datas_italia.json --save avaliacao_italia_254.json

O ensaio varia apenas a idade inteira no modelo de D09EE0. A idade fracionária é informativa. As funções de componentes são testadas isoladamente. Faltam entradas históricas do observador. As coletas devem pertencer à mesma partida.

559 dias de 01/01/2006 a 13/07/2007. Há 286 dias com 20 zeros e nenhum falso zero, de 01/05/2006 a 10/02/2007. Em 13/07 há 14 zeros previstos, 140 positivos invertíveis, 93 abaixo do mínimo e um salto inteiro. Em 48 pares positivos ambos os intervalos existem e nenhum se cruza. Em toda a série o máximo é 140 inversões positivas, zero coincidências positivas com o cache e zero pares positivos com entrada comum. Os resultados dependem do vínculo e dos valores finais presumidos. O modelo anterior usa truncamentos inteiros e não emula x87. A data histórica, a quantia contextual original e o vínculo direto com luvas permanecem em aberto.

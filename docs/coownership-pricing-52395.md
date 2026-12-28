# Avaliação econômica condicional da 52395

A36D90 é o método Player +0x28. D0BEA8 usa (clube,1,-1,0), por isso A38803 salta para A38EFF, sem percorrer o ajuste tardio pelo vencimento. CAFACF usa o argumento 2 igual a zero. A23130 recebe clube, montante e 1.0 em A3867A e ainda pode alterar a avaliação antes da saída. Não confundir os componentes abaixo com o retorno final.

## Posições e idade

CBA2A0 a CBA300 passam índices 0..6 a CAE280. AD15F0 e CAE304 confirmam bytes da posição. A36F60–A37585 inclui cada posição com nota >=15, ponderando simultaneamente dois componentes pela nota. Ordem e valores em milhões e anos de referência.

| Posição | Virtual | Base | Referências |
|---|---|---:|---|
| Atacante | 180 | 15 | 26/27/28 |
| Meia ofensivo | 17C | 14 | 27/28/29 |
| Meio-campista | 178 | 13 | 27/28/29 |
| Volante | 174 | 12 | 27/28/29 |
| Goleiro | 168 | 10 | 31/32/33 |
| Defensor | 170 | 12 | 27/28/29 |
| Líbero | 16C | 12 | 27/28/29 |

O nível alto usa clube com indicador +17h da pilha ou contrato com código 1/2. O médio usa +15h. Sem posições elegíveis a rotina adiciona 240 milhões, 540 ou 580 e peso 20. O nível de posição e os indicadores do ajuste etário podem divergir. A36F34 consulta 893320 em contexto específico. Não identificar o nível com role37 isoladamente.

A37631 usa dias desde nascimento vezes 1/365. A37BD1–A37CA9 pode acrescentar idade em função das virtuais +DC e +CC e da distância à referência. A37CB3 usa diferença g entre idade ajustada e referência. Os indicadores da pilha atenuam g negativo por 1/2 ou 2/3 e g positivo pelo maior entre g-1,5 e 2g/3. A37D16 calcula trunc(10 × limitar(10-g,0,19)). A37D90 interpola por décimos os 20 bytes em 018C96C8 e trunca a porcentagem. Os cenários de coleta não aplicam a correção internacional prévia.

## Reputação e contexto

A376AE distribui os pesos de reputação de equipe 100%, 75%, 25%, 0%, 50% pelos códigos 1..5 quando há contrato, indicador +17h e reputação contextual menor que a do clube. A37747–A379C1 aplica a estimativa contextual, incluindo a transformação juvenil e ajustes por idade. A379C5 testa reputação mundial acima de 5000 e pode elevar R para 0,6 W + 0,5 R. A37A1C–A37B9C é o componente reputation. Abaixo de 6250, salvo exceções, trunca R²/6250 e, se abaixo de 5750, trunca novamente o quadrado dividido por 5750. Mantém ao menos max(R div 2,R-2000). Acima de 7500 a reputação mundial limita e amplifica o excedente. A37B9C calcula trunc(base × R³ × 10^-12).

C5E810 consulta o byte assinado Club+420 se existe Club+284. O marcador 100 pede atualização pela virtual +20h das finanças, que pode alterar o processo e não é chamada pela coleta. A37DCD–A37E61 aplica 85% ou 90% para -1 e 65% ou 75% para -2, conforme reputação abaixo ou a partir de 5250. Não inferir esses códigos do caixa.

A3816B reinicia a variável +38h em 1. A381D9–A38442 combina Nation+247, competição +132, referência anterior e duas relações de peso 0,00125. A38446–A385B3 pode limitar a 130 vezes a reputação de equipe e estabelecer piso 500. A385B3 reduz sucessivamente excedentes acima de 45, 25 e 15 milhões por 1/3, 2/3 e 0,8. Valores até 100 viram zero neste ponto. A rotina 0112F26C corrige FISTP pelo resíduo para truncar. Os componentes Python usam binary64 sem garantir igualdade x87.

## Limites do ensaio

    py -3 -m tools.coownership_pricing valores64_italia.json datas_italia.json julgamento_pa_alternativas.json --live --save precos_italia.json

A coleta relê o julgamento, posições e contexto atual. Também aceita julgamento_pa_italia.json como referência. Sem --live apenas verifica o arquivo e calcula intervalos. A saída linked usa os fatores hipotéticos 1, 2, 4, 8 no modelo de D09EE0, com redução nacional antes dos ajustes finais e quarto depois. As chaves indicam divisores. Nenhum fator é escolhido pelo melhor encaixe. A inversão não depende da estimativa de PA. A coluna youth é calculada separadamente. A coleta de 242 estimativas fornece 222 positivos com avaliação. Os 234 positivos admitem respectivamente 140, 175, 208 e 229 inversões. O caminho unlinked é independente e não demonstra ausência de contrato.

Faltam as entradas históricas de A36D90, a composição integral dos ramos intermediários, a transformação A23130 e a reconciliação final A386A4–A387FE. Não há reprodução direta dos 234 valores. Não expor quantia como luvas.

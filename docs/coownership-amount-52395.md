# FULL_CONTRACT +64 e substituição salarial na 52395

Desassemblagem x86 do fm.exe e comparação dos arquivos italianos de 13/07/2007. Deslocamentos de dados em decimal, slots virtuais em hexadecimal. A captura anterior contém +16, +58 a +60 e +68 a +71. Nenhum deles identifica o valor de +64.

## Evidência econômica

0x0058B879 zera o inteiro no construtor. FULL_CONTRACT 0x012A7F74 tem getter +0x4C em 0x00FA3220 e setter +0x50 em 0x0058B920. Há quatro chamadas diretas de 0x00D09EE0, em 0x00A576AF, 0x00D0BF8F, 0x00D0C2D2 e 0x00D0C63B. As duas centrais seguem a classificação. A última lê a proposta pela virtual +0x4C, soma o retorno à avaliação e marca 0x100 se o resultado for inferior ao referencial em EBP. O tipo e a remuneração semanal são avaliados separadamente.

É uma quantia contratual global avaliada pelo equivalente semanal. A hipótese principal é luvas. Em 0x004E49A7 o painel escolhe texto com signing on fee em 0x004E49E5 quando painel+0x2F0 é diferente de zero. Falta provar a ligação desse membro ao campo do contrato. Não inferir pagamento, destinatário ou valor de mercado.

## Fluxo de 0x00D09EE0

- Sem Player no temporário +8 ou se a virtual +0x28 retorna 5, grava zero. Em FULL essa virtual retorna 0.
- Com segundo argumento não nulo, calcula separadamente os equivalentes, dividindo cada quantia pela duração em dias vezes 1/7 e convertendo por 0x0112F26C. Subtrai referência da proposta. Se o módulo da diferença for inferior a 0,1 vezes o total de referência, retorna zero. O teste usa o total, apesar da diferença estar em equivalentes semanais. Fora da tolerância retorna a diferença assinada. Aritmética x87, sem extrapolar para datas inválidas.
- Sem proposta, corrige saldo negativo para zero. Exige proprietário aceito pela virtual +0x64. 0x00C61060 usa primeira Team +112, com alternativa 1500. Para reputações abaixo de 1500, 3000, 4750 e a partir de 4750 divide temporário +24 por 25, 20, 15 e 10, respectivamente, truncando para zero.
- Idade pela virtual +0x88. Se 0x00408820 encontra posição de goleiro pelo menos 15, subtrai três anos. A virtual Person +0x17C passa por 0x00C82430. Com vínculo retornado, toma seu salário e eleva ao de +16 se este for maior e não nulo. Até reputação 7249 usa 52 semanas. Desde 7250 usa a diferença entre fim e início dividida por sete com truncamento. O valor salarial do período multiplicado por 0,1 + reputação mundial × 0,00001 estabelece um piso para o acumulador (0x00D0A15D). A comparação ocorre antes da conversão.
- Sem vínculo retornado, reputação atual abaixo de 2750 e clube abaixo de 4250, aplica 0,25 e reduz o excedente de 5000 a 10%. Nos demais caminhos, reputação atual abaixo de 4250 usa 0,5 e retém 25% do excedente de 50000. De 4250 a 5749 usa 0,75 e retém 25% do excedente de 100000. Os ajustes em 0x00D0A270 podem reduzir pela metade quando +0xA4 retorna objeto com +0x9C falso ou quando +0x6C retorna contexto reprovado em 0x00CA60D0.
- Se o clube retornado coincide, idade ajustada inferior a 19 e reputação atual abaixo de 3750 zeram o valor. Com idade abaixo de 21 e reputação inferior a 50 × (85 + virtual +0x224), aplica 0,25 se reputação abaixo de 3250 e +0x228 abaixo de 15. Caso contrário usa 0,35 se +0x228 abaixo de 10 ou 0,5 nos demais. Fora desse ramo, reputações de jogador abaixo de 3500 e clube abaixo de 4250 juntas levam a 0,4. De 23 a 31 anos usa 0,75 se reputação abaixo de 4250 ou +0x224 acima de 15. Nos demais usa 1,05 se +0x224 abaixo de 6 e idade abaixo de 32, ou 0,9.
- Só no caminho de mesmo clube, +37 seleciona 1,10 para indispensável, 0,85 para primeira equipe, 0,75 para rotação, 0,35 para reserva e 0,25 para os demais. Com outro clube, se presente e abaixo de 4250, aplica 0,5 em lugar do ramo etário e de papel. O contexto +0x6C do clube selecionado com byte +247 abaixo de 12 ainda pode aplicar 0,25. A rotina converte intermediários em vários pontos. Não combinar todos os fatores e arredondar uma única vez.

## Carcuro, ID 43000106

Em 0x00D0BEFA, 0x00C795C0 antecede a construção do temporário e a chamada do classificador. O trecho 0x00C79741–0x00C7978F exige Player e clube, tipo 1 ou tipo 5 com Club+234 igual a 1, salário assinado menor que 110 e idade de ao menos 17 em 0x01B1EE1C. Nesse caso zera +16. Em seguida há alternativas de 50 para jovem com CA abaixo de 90 e idade inferior ao teto, ou abaixo da idade mínima, sujeitas aos indicadores da chamada. Há outra limpeza em 0x00C79BAD e substituição quando ainda zero e tipo diferente de 2 em 0x00C7A514. Assim o valor entregue a 0x00D0A580 pode diferir do original.

Fiorentina 1129 tinha tipo 5 e Treviso 1176 tipo 1. Ambos partiam de 103 e terminam em tipo 3 e salário 55. A condição de 110 explica por que 103 pode desaparecer. O valor exato regenerado e a execução de cada ramo permanecem sem rastreio intermediário. Entre dez vínculos associados com salário positivo inferior a 110 e idade civil de pelo menos 17, sete terminam juvenis e três integrais (Lamberti duas vezes e Vidoni). Esse corte não determina o tipo final.

## Conferência

    py -3 -m tools.coownership_amount italia_integral_2007-07-13.json tipos_italia_254.json --save valores64_italia.json

Usar o mesmo save pausado. O programa compara o censo por jogador, clube, índice e fim, confere o início, a regra, o salário e os bytes +58 a +60. Registra o inteiro assinado e componentes separados. side_only_wage_scenario usa apenas o próprio salário e a duração final. Não representa o limite histórico em presença de outro vínculo. reset_scenario pressupõe a idade civil 18 e os valores da DB 800 de Carcuro. A leitura posterior não recupera os temporários de inicialização. Sem alteração da API pública ou das outras builds.

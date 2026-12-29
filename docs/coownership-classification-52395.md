# Classificação dos contratos na inicialização italiana

Investigação parcial da build 52395, DB 800, 13/07/2007. Complementa [geração](coownership-generation-52395.md). Os deslocamentos de campos estão em decimal, exceto quando precedidos de 0x.

## Tipo +58 e remuneração +16

O formatador em 0x00C78274–0x00C783BD testa o byte e escolhe a legenda curta ou longa. A tela em 0x005411D9–0x005412FD distingue também a modalidade do vínculo. Separar o discriminador de serialização, a classe FULL/LOAN e a jornada.

|Código|Evidência|
|---|---|
|0|Part Time, 0x0159A9E0|
|1|Full Time, 0x0159ACB8|
|2|Amateur, 0x0159AA80|
|3|Youth Contract, 0x0129EDE4|
|4|Sem ramo próprio identificado. Não atribuir empréstimo ou experiência|
|5|Traço em 0x01233FC4. Usado durante reclassificação, sem significado único demonstrado|
|6|Non-Contract, 0x0129EDA0|
|7|Developmental, 0x0159AB18, contexto MLS|

O formatador também trata 8 (Senior). A enumeração não termina necessariamente em 7.

## Fluxo observado por desassemblagem

1. 0x00D0BD70 resolve o contexto de clube e pessoa. 0x00D0BCF0 preenche um temporário com salário, pessoa e Player pela virtual +0x2A4. Em 0x00D0BF7D grava +16, chama 0x00D0A580 com dois argumentos intermediários nulos e depois 0x00D09EE0. A virtual +0x20 distingue 2 e 3. As chamadas 0x00D0BFBF e 0x00D0BFF8 aplicam dia ordinal 1 de 1900 (02/01), distinto do ordinal 0 que aciona geração comum.
2. 0x00D0A580 tem uma entrada de comparação se o segundo argumento existe (inclui teste de 150). Na entrada de classificação em 0x00D0A622, resolve equipe e nação. Com o quarto argumento ligado, usa a referência 0x01B1EE1C. Sem o quinto argumento e com Player, idade estritamente menor que o retorno de 0x00A5BC60 leva a tipo 3 e remuneração por 0x00A5BCA0. Na revisão de juvenil, idade acima do retorno de 0x00A5BC40 pode produzir 5. Outro caminho converte 0 em 5 após 0x00A5C190.
3. 0x00D0A7ED inicia o corte em 125 e o substitui por 0x00CA5440 se há nação. Salário igual já segue o ramo alto. Abaixo, preserva 7, verifica impedimentos incluindo 0x00C8BF30 e, com Player, nação, idade até o teto inclusivo e quinto argumento desligado, pode gravar 3 em 0x00D0A8D7. Alternativamente ajusta ao piso e tipo 1 ou usa 0. No ramo alto, falta de equipe ou valor acima de 1000 pode produzir 1. Na inicialização preserva tipo diferente de 5 nesse caminho após os testes. Ao recalcular usa o estado do clube +234.
4. 0x00A5BC60 consulta 0x008DA440. Nation virtual +0x78(1) passa por +0x28 e +0x5C, com alternativa do gestor +0x460. A virtual +0x24 recebe o clube. Sem regra o retorno é 19. Na tabela italiana 0x016594B4, +0x24 aponta a 0x008F2520 (byte +0x52), enquanto +0x20 usado por 0x00A5BC40 aponta a 0x008F2510 (+0x51). A sonda lê apenas o caminho direto Nation+460 de 0x00CA5890, sem executar funções do jogo.
5. 0x00CA5440 recebe nação, clube, idade e pessoa. Há ramos especiais para IDs 390 (40/140), 784 (inclui 7471/3736 antes de conversão) e 799 (5 abaixo do limite e 30 a partir dele). No caminho genérico 0x00CA5737, Nation+500 positivo pode prevalecer se a idade alcança o limite e BL está zerado. Caso contrário, sem clube retorna 75, com clube de estado 3 retorna zero, com idade suficiente e BL zerado retorna 100, ou deriva a remuneração juvenil. A origem completa de BL e as exceções por país continuam em investigação.

## Contrato futuro

0x007A29BD–0x007A2B3A exige, entre outros testes, prazo válido e posterior à referência, idade abaixo de 22 e do mínimo, e salário estritamente superior à consulta com idade **24**, sem clube ou pessoa. A cópia via +0x18 antecede a classificação +0x70 do original (indicadores 0,1). Se este vira 3, 0x0058D7B0 e 0x00D0C860 participam da criação do contêiner, que recebe a cópia em +4 e código 2 em +42. A cópia passa por +0x70 com 1,1. O início considera nascimento, idade mínima e 0x00C8C1A0. Em 0x007A2CF9 o fim da cópia retorna ao original. Sem tipo 3 a cópia é descartada. A existência de dois clubes por si só não demonstra assinatura futura.

## Reprodução e limites

    py -3 -m tools.coownership_classification FM2008_DB_800.zip italia_integral_2007-07-13.json --save classificacao_italia_254.json
    py -3 -m tools.coownership_types italia_integral_2007-07-13.json --save tipos_italia_254.json

O primeiro comando usa segmentos candidatos validados pelo leitor 0x475, com passo variável. Há 233 contratos de origem (153 tipo 1 e 80 tipo 5). Os 254 lados do save incluem 34 de lista única, quatro sem clube correspondente e quatro sem segmento. Nos 212 comparáveis, 203 coincidiam. Os nove resíduos concentram-se em 17–18 anos civis. Testamos substituir o fim por 02/01/1900 antes da normalização quando nessa faixa e salário positivo abaixo de 125 ou salário zero com fim sentinela. O resultado coincide em 212, incluindo os seis padrões e três explícitos divergentes. É ajuste retrospectivo. Qualquer corte inteiro de 104 a 258 funciona nessa faixa. O valor 125 é uma constante do ramo sem nação, sem confirmação como piso italiano.

Mariani (0) contribui dois casos e Desenclos (0) só o segundo. O primeiro de Desenclos conserva 30/06/2010. Carcuro (103), Lamantia e Poli (89) contribuem dois cada. Controles Eramo (258), Fatic (965) e Forestieri (1241). Comparar o segundo comando no mesmo save pausado. Ele valida identidade, clube, início, fim e par, relê a captura e devolve o tipo e salário finais. Mesmo com concordância final, provar a sequência exige observar os estados intermediários antes e depois da classificação, da cópia e de 0x008E741F. Sem homologação em outras builds.

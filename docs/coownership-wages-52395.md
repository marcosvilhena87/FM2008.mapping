# Salários de copropriedade na Itália, 52395

## Caminho italiano

A tabela ITA_TRANSFER_RULES em 0x016594B4 aponta em +0x28 para 0x00D551E0. A comparação assinada descarta idades inferiores a 15 e superiores a 18. Entre 15 e 18 inclusive a instrução em 0x00D551EA carrega 0x37 (55). Fora desse intervalo retorna 0x5A (90). Essa função calcula um valor base e não decide o tipo.

0x00A5BCA0 recebe Nation, clube e Player. Obtém idade por 0x00A60B70 na vista ajustada ou usa 18 sem jogador. Clube +234 igual a 3 retorna zero. Para 776, a tabela de bytes 0x00A5C010 no índice 4 e a de endereços 0x00A5BFF8 levam a 0x00A5BD2E. Com regra encontrada e sem valor especial chama a virtual +0x28. Se Nation+500 for positivo, limita o resultado a metade inteira desse campo. Com clube presente e estado diferente de 1 divide de novo por dois, truncando para zero. A função italian_youth_wage reproduz esse caminho com regra italiana carregada. Outras nações podem atribuir constantes antes da consulta.

0x00A5C190 usa 0x008DA440 e despacha +0x48 com o clube. Na tabela italiana 0x00A1C3C0 devolve falso, assim como o caminho sem regra. Portanto essa consulta isolada não força o tipo integral na Itália.

0x00CA5440 consulta 0x00A5BC60. Os desvios específicos de 390, 784 e 799 não são executados para 776. BL começa zerado e a atribuição de 1 em 0x00CA5735 pertence ao caminho de 784. Com os dados italianos medidos (+500 zero, +0x52 igual a 17), sem clube o resultado é 75. Com estado 3 é zero. Nos demais clubes, idade a partir de 17 retorna 100, abaixo chama 0x00A5BCA0 com Player resolvido por +0x2A4 quando há Person. Essa segunda consulta deriva a própria idade. O teste em 0x00D0A828 usa maior ou igual. A preparação da cópia futura usa idade 24 sem clube e exige superioridade estrita. O valor 125 do modelo exploratório anterior não representa o limiar italiano.

## Temporário e campo separado

0x00D0BCF0 recebe quatro argumentos. Armazena o terceiro (salário) em +0, o primeiro em +4, Player obtido por +0x2A4 em +8, o segundo em +24 e o quarto em +28. Em +16 do temporário grava um double derivado do inteiro da vista ajustada +24 dividido pelo inteiro +8 do objeto referenciado por [retorno de 0x0084D350 +4]. Sem pessoa usa a constante em 0x0121A580. O chamador 0x00D0BF7D copia o primeiro inteiro para Contract+16 antes da classificação.

0x00D09EE0 recebe esse contexto após a classificação. Zera Contract+64 sem Player ou com virtual +0x28 igual a 5 (FULL retorna 0 por 0x00433B70). No ramo 0x00D0A0DC eleva o acumulador ao salário se maior e não nulo. Em 0x00D0A0F2 há multiplicação por 52 abaixo de 7250 no retorno assinado de 0x00C61060. Há ajustes por idade e consultas virtuais. O seletor assinado Contract+37 em 0x00D0A4AF multiplica +64 por 1,10, 0,85, 0,75 ou 0,35 para códigos 1 a 4 e 0,25 nos demais. Há conversões por 0x0112F26C e ajustes posteriores. A semântica completa de +64 e dos caminhos alternativos não foi demonstrada. Não se atribui a ele a geração do salário juvenil.

## Cruzamento em 13/07/2007

Junção única por jogador, clube, índice e fim nos 254 lados. Dos 229 com correspondência individual na DB, 143 passam de 1 a 1, 73 de 5 a 1, 9 de 1 a 3 e 4 de 5 a 3. A análise anterior exigia ambos os lados e, por isso, abrangia 212. Todos os 17 juvenis recebem 55, quinze têm idades civis candidatas entre 16 e 18 e dois não têm nascimento confirmado na origem. Seis integrais recebem 100.

- Desenclos, Inter 188 integral e Triestina 55 juvenil. Ambos partiam de zero, só a Triestina tinha fim sentinela.
- Vidoni, Ascoli 55 juvenil e Lazio 120 integral. O único contrato localizado na origem é o da Lazio, tipo 5 e salário 89.
- Bocalon, Treviso 55 juvenil e Inter 147 integral. O único vínculo localizado na origem é o do Treviso, tipo 5 e salário zero.

Carcuro é o controle negativo para uma explicação por simples comparação do salário original. Os dois 103 superam 100 e ambos terminam juvenis. Falta observar o salário efetivo e o tipo na entrada de 0x00D0A580 e eventuais substituições posteriores. Os valores finais não recuperam os intermediários.

## API

PlayerCoOwnershipSnapshot.contracts preserva a ordem. Cada ContractSide contém type58 e wage, expõe classification e mantém percentage independente. Os campos novos são opcionais para construções antigas. A captura via asdict inclui os dois valores brutos. Não se deriva o tipo pelo salário. Leitura restrita à build 52395.

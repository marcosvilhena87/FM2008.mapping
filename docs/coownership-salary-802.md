# Salários italianos, DB 802 e executável 52395

A rotina C795C0 é chamada em D0BEFA, antes de D0A580 e D09EE0. Os arquivos mostram extremos do processo. Os ramos abaixo são reconstruções estáticas condicionadas a objetos válidos, sem rastreamento de execução por contrato.

## Entrada e saídas

C796C0–C796DA combina reputação atual com Team+112 pelo máximo. C79737 consulta idade na referência 01B1EE1C. No caminho Player com clube, tipo 1 ou tipo 5 com Club+234 igual a 1, idade >=17 e salário <110, C7978F zera +16. Com o indicador de bloqueio desligado, C797D6 grava 50 para salário zero, CA <90 e idade inferior ao máximo. C7980F pode escrever 50 abaixo do mínimo. O relatório mantém os dois estados do indicador e usa 18/17 italianos. C79822–41 preserva salário positivo até 15 vezes a reputação contextual e salta a C79F5C.

C7985F–A1 pode trocar a data da avaliação pelo início contratual se o intervalo for de 1 a 1999 dias. Nas chamadas de A51F80, C79961 testa a virtual +1C acima de 12.500.000 e +290 abaixo de 450 para modo 1. C799BE testa 8.500.000 e 675 para modo 2. C79A20 também seleciona 2 se reputação atual e da equipe >6750, CA >140, retorno de +4(1) >160 e +290 <450. Os demais seguem para modo 0 neste despacho. C79B54–AD, em ramo separado, preserva diferença absoluta <100 para salário positivo ou valor estritamente entre 90% e 250% da base. O tipo 0 tem exceção anterior. Não aplicar esse filtro a todos os jogadores.

C79CCA–C79E73 ajusta a base pelo contexto. Para mundial >4250 e atual+500 > equipe, multiplica por 1,15 antes de 28 e 1,05 de 28 a 33. Fora desse ramo, após 34 multiplica por 0,75 e de 29 a 34 reduz 2,5% por ano acima de 28. Antes de 24 reduz apenas o excedente de trunc(mundial × equipe / 20000), com taxa de 10% por ano faltante se atual <=4750 e CA <=120, senão 5%, fator mínimo 0,25. C79E75–C79F50 compara as competições Team+84 e +92 quando +290(1,0)>365, valor >200 e +132 da segunda inferior ao da primeira. Usa max(0,25, 1+0,1 × int8(trunc(equipe/500) − primeira[132])). C7A00D pode limitar pela virtual +138 da competição quando o dobro do limite é inferior ao valor, com exceção do ID 40. C7A514 escreve por truncamento apenas se salário ainda zero e tipo diferente de 2. Os intermediários salvos como float são simulados em precisão simples. Sem garantia de igualdade em fronteiras x87.

A53A00 desvia do teto de A53A09 para 776. Há outras consultas financeiras em A54E0F e A54E54 dependentes do modo. Não se inferiu o estado financeiro na criação. C795C0 não apresenta chamada direta a F56800. 7A3322 usa sorteio de limite 2 no prazo. 7BC150 soma semanas. Não há evidência suficiente para atribuir os salários a um sorteio independente.

## Depois da classificação

D0BFF8 pode substituir o vencimento juvenil por ordinal 1 de 1900. Com esse marcador preservado, 8E73EB aceita diferença inferior a 50 dias e 8E7406–1F grava referência +364 dias. Para os 17 finais de tipo 3, o modelo condicionado ao tipo reproduziu os 17 salários pelo retorno D551E0 e as 17 datas. Nos quatro casos de 30/06/2010, a referência 30/06/2009 mais 364 resulta em 29/06/2010. Uma cópia profissional pode substituir o fim em 7A2CF9. As capturas não mostram qual ramo foi percorrido.

7A3247 usa max(anterior, proposta). 7A346F usa max(anterior, trunc(anterior/2)+trunc(proposta limitada/2)). O limite -1 desliga o corte. São caminhos alternativos. Para 28 aumentos com valor original >=110 e fim sentinela, o intervalo inverso da proposta limitada supõe que o salário anterior era o da DB. Os outros três aumentos partem de 89. Para 70 profissionais de origem zero o intervalo inverso de adjusted pressupõe ausência de outros ajustes, sem estimar A51F80 independentemente. Entre os 234 positivos o cenário preblend substitui somente os 28 salários pelos originais antes de D09EE0, com divisor 2 e +36 como controle. Verificaram-se 17 coincidências, 55 abaixo do piso e 178 intervalos possíveis. Isso não identifica o temporário +24.

## Reprodução offline

    py -3 -m tools.coownership_db800 FM2008_DB_802.zip italia_integral_2007-07-13.json --save origem802.json
    py -3 -m tools.coownership_salary origem802.json FM2008_DB_802.zip valores64_italia.json datas_italia.json mercado_italia.json --save inicializacao_salarial_802.json

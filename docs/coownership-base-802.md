# Finanças básicas e pisos na 52395

Dados de 13/07/2007, Itália 802. Endereços em hexadecimal. Diagnóstico experimental, sem gravações no jogo.

## Promoção

84151F cria uma base por CC3570 e 841528 grava Club+284 em um caminho. C62F40 tem chamadas diretas em 7BA46D, 7BA6B1, 7BA709, C208B3, D3C15F e DAE8F1. Em 7BA42B e 7BA684 o caminho normal até a promoção exige Club+A4h não nulo, Competition+68h(1) verdadeiro, +74h falso e Club+6Ch presente. C607B0 usa a primeira Team e +84, diferente de C60810, que pode preferir +88. COMP A1C3C0 retorna falso. D6D380(1) testa int16 em +240 diferente de −3. D6D3A0 testa ponteiro +220 e D63370 compara o byte +21 do objeto referenciado com 2. Sem ponteiro retorna falso. A classificação da divisão e a reputação não são comparadas diretamente nesse trecho.

Em C62F40, se não há instância, argumento 1 ligado escolhe MLS_FINANCE_BASE 015987FC e retorna. Senão CC3520 inicializa a base. Se +14h retorna 1 (EF3730 no completo), sai. Na base 433B70 retorna 0. Argumento 2 pode alterar o saldo usando a competição +140, a flag +12 e diferença de dois sorteios F56800 sobre um quarto da referência. O caminho 7BA6B1 passa (0,0). C630AE preserva campos e retornos de +100h e +104h, chama destrutor virtual com 1, aloca e chama CD3D20. O construtor instala 0159865C em CD3D45 e 015994B4 em CD3D94. Um marcador transitório não basta para classificar uma instância em criação. O teste live verifica a condição atual para CLUB com nação validada, não o histórico da troca.

## Fluxo de CD2B10 até CD3671

Seis argumentos. Pessoa nula ou clube presente com status 3 devolve 0. Sem dono, usa cinco vezes o retorno assinado de Player+Ch, ou duas vezes o de +10h da outra carreira, ou 5000. No caminho com dono há consultas de idade, função, carreiras e contrato de equipe. Finance+118h pode ser neutralizado pelo último argumento. C8BF30 testa os bits FEh da função. Se ativos, C7BF30 fornece um valor externo e os estados −2 a 2 aplicam 0,8 / 0,9 / 1 / 1,1 / 1,25 com truncamento. Sem carreiras há saída 3200. Com jogador, retorno não negativo de Competition+138h encerra cedo. C99DD0 lê ID por +10h, com exceções 40, 42, 43 e 0xEFAE5. Nenhuma das ligas 32–38 está nessa lista.

Com bit 0 e jogador, CD2DC1 usa reputação R de C61060, ajustada quando F+12, limitada então a 4250–10000. Fórmulas por limite superior exclusivo:

| R | Referência |
|---|---|
| <1500 | 250 + R/4 |
| <3250 | R − 875 |
| <5250 | 5R − 13575 |
| <6750 | 7R − 26575 |
| <8250 | 10R − 46825 |
| demais com nação | 35675 + (R−8250) × (15 + trunc(Nation[247]/2) + R div 750) |
| demais sem nação | 15R − 88075 |

CD2F00 usa idade, reputações atual e mundial, papel e potencial. Abaixo de 20 anos, atual inferior a 3750, potencial abaixo de 140 ou papel 6 basta para reduzir à metade. Nos outros jovens pode haver fator 0,75. Aos 20–22 e acima de 34 também há teste para 0,75. Os tetos por posição 60000, 75000 e 85000 retêm 15% do excesso. Não são atingidos nos 20 casos básicos. CD3078 aplica 0,75 para status diferente de 1, 1,1 para mundial acima de 7250 e 1,25 ou 1,1 para atual acima de 7250 ou 4750. Papéis 1–6 multiplicam por 1,5 / 1,1 / 0,95 / 0,75 / 0,35 / 0,15. Demais usam 0,01. role_scale implementa as respectivas compressões.

CD32C2–CD34C7 verifica mesmo clube, vínculo, salário anterior e duração. contract_steps recebe resultados externos dessas consultas. CD3530 passa o montante por endereço a CCC310. O ramo alternativo CD353E inclui bases 2000, 1200, 4500 e 2400, possível ajuste pelo vínculo e divisão por dois. CD361A chama CC5080 com segundo argumento zero. Se o mínimo for maior que o montante e inferior a 500, substitui o montante. Os auxiliares externos, contratos históricos, precisão x87 e estado no instante da chamada impedem declarar reprodução integral. A referência experimental dos 20 termina em CD32BD. Os outros 81 usam a aproximação v3. Não há prova de despacho para os 101.

## Dois momentos para o piso

A54A27 recupera o objeto financeiro. Com objeto, A54BBD usa CC5080 e eleva a oferta ao mínimo retornado. Sem proprietário ou nação, CC5080 devolve 75. Com status 3 e nação devolve zero. No caminho profissional ordinário fora da liga 40, idade suficiente leva a CA5440. CA57D8 retorna 100 sob condições de idade e BL zero no ramo genérico. Há também caminhos para A5BCA0 e CA5840.

Só com EDI nulo se usa A54BE2. Sem clube ou status 1, piso 75 abaixo de 20 anos e 100 depois. Para outros status, se R<3250, idade<18 e oferta<30, grava 30 e sai. Caso contrário R>2250 e oferta<75 leva a 75, ou oferta<50 leva a 50. Aos 30 exatos o caminho de 30 já não vale.

D0A81D consulta CA5440 novamente. D0A828 compara o salário. Há desvios juvenis, tipo 7 e autorização A5C190 antes da gravação do mínimo em +16 e tipo 1 em +58 em D0A8ED. post100 testa o efeito final isolado sem inferir a passagem pelo ramo. italy_offer testa mínimo antes da correção etária, no valor inteiro do controle. no_finance é contrafactual. Nenhum cenário soma seus acertos aos de outro.

## Reprodução

python -m tools.coownership_base financeiro_live_802_v3.json curva_salarial_live_802.json valores64_italia.json --save base_802.json

Usar --live com outro destino para verificar a competição. A amostra contém 101 salários. Controle, referência, ausência de finanças e mínimo de oferta acertam três cada. post100 acerta nove. O único efeito da referência é Marco Turati, 979 para 1012 frente a 511. O piso tardio deixa Lamberti no clube 1178 com 100 frente a 118 e Brivio no 1106 com 100 frente a 101. Restam 92 divergências nesse cenário.

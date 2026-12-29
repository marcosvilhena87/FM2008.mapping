# Inicialização salarial italiana na 52395

## Fluxo estático

D0BD70 é a entrada. D0BEA8 é uma instrução de chamada, não uma função separada. A virtual Player+28h recebe clube, 1, -1, 0. D0BEAB salva o resultado em ESP+14h. D0BEB1 pode usar zero. Depois D0BEFA chama C795C0, que pode substituir a remuneração. D0BF39 recupera a avaliação e D0BF5D lê o salário já processado. D0BF67 chama D0BCF0 com pessoa, avaliação, salário e -1. D0BD02 copia o salário em temporário+0, D0BD04 copia a avaliação em +24 decimal, D0BD07 grava a pessoa em +4 e D0BD26 o Player em +8. O double em +16 do temporário é outro dado. D0BF7D repõe o salário no contrato+16. D0BF80 chama D0A580, com escritas possíveis em D0A726, D0A753, D0A7B1, D0A8D4 e D0A8ED. D0BF8F chama D09EE0. Ainda há mutações posteriores como D0BFAA no tipo 2 e 7A343C no carregamento. Os salários da DB e do save são extremos observáveis.

Person+17Ch em C82430 verifica proprietários e candidatos. Para FULL, 58B8F0 testa bit 0 de +60. C824AB compara o proprietário ao clube da equipe quando disponível. C824EA pode limpar esse bit num candidato único. O leitor não invoca esse método. D0A0D9 lê o salário de referência. D0A0DC–E7 considera o próprio se não nulo e maior. D0A0F2 distingue 52 semanas de duração contratual a partir de 7250. A virtual Player+8 em D3F3D0 lê reputação mundial. O piso anterior às reduções é trunc(salário × semanas × (0,1 + W × 0,00001)). O ensaio usa a aproximação racional de coownership_clock, sem emular x87.

## Duas reduções distintas

D0A270 consulta Club+A4h (C607B0, primeira Team+84 decimal). Competição presente com virtual +9Ch falsa leva diretamente à metade em D0A2B7. 433B70 é falso. D6D1B0 requer ponteiro +100 não nulo e byte +233 zero. Caso contrário no fluxo de D0A298, CA60D0 aceita 765, 796, 776, 769, 771 e 788. Itália passa. Uma competição nula na Itália não ativa a metade por este teste. Outra metade em D0A521 depende do clube de referência distinto com reputação abaixo de 4250. O quarto final exige +247 assinado menor que 12. As reduções não são intercambiáveis.

## Ensaio

    py -3 -m tools.coownership_payroll valores64_italia.json datas_italia.json mercado_italia.json --live --save folha_contexto.json

Sem --database e --archive os salários da DB aparecem como missing. Para recuperá-los acrescente --database FM2008_DB_800.zip --archive italia_integral_2007-07-13.json. Sem --live dispensa o jogo. Usar o mesmo save pausado em 13/07/2007. O contexto atual é um controle, não certifica a competição durante a inicialização.

Na amostra, 122 salários iguais, 67 zeros substituídos, 40 outros diferentes e 25 sem correspondência na DB. As 15 coincidências de +36 com divisor 2 já ocorrem a preço zero. Entre 58 abaixo do piso, 39 são do elenco e 19 do segundo clube. Repondo apenas salários da DB onde disponíveis, 32 deixam de exceder o observado pelo piso, 16 ainda excedem e 10 não permitem comparação completa. Isso não valida o montante. O contrato 830300/1132 salta de 188384 para 188386 com preço 3805779 para 3805780. interval2 e absent2 são inversões condicionais. Não usar como entradas medidas.

## Correção de origem da partida italiana

O usuário confirmou DB 802. A seção anterior compara a DB 800 apenas como controle. A ferramenta agora distingue os conjuntos completos por tamanhos e confere o SHA-256 de cada arquivo lido. Versões 0475h e 0477h compartilham o layout de contrato usado aqui. A amostra 802 identifica dois vínculos por jogador em 127 casos. Dos 254 salários, 136 foram preservados, 78 partiram de zero e 40 mudaram de um valor não nulo. Entre os 58 abaixo do piso no cenário 2, respectivamente 14, 35 e 9. Repondo os salários da base, 40 deixam de violar o piso e 18 ainda o violam. As 15 coincidências permanecem no piso.

Há 185 marcadores de data 01/01/1900, 47 vencimentos preservados, 18 compatíveis com ajuste e 4 divergentes. Carcuro, Lamantia, Poli e Defendi apresentam no índice 0 tipo final 3, salário 55 e fim 29/06/2010 contra 30/06/2010 na DB. A associação não prova qual instrução mudou o vencimento.

    py -3 -m tools.coownership_payroll valores64_italia.json datas_italia.json mercado_italia.json --database FM2008_DB_802.zip --archive italia_integral_2007-07-13.json --save folha_802.json

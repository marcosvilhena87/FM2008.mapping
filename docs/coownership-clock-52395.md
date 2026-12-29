# Referências temporais e valor econômico na 52395

## Duas datas, um marcador

Person +0x88 da tabela 0x015AB12C passa por 0x00CBA5B0, ajusta this e chega a 0x00C80B80. O argumento nulo seleciona 0x01B1EE10 em 0x00C80B8F. É a chamada em 0x00D0A05F. A preparação de salário em 0x00C79737 fornece explicitamente 0x01B1EE1C. A função de idade não fixa janeiro.

Em 0x0046AF75 o programa atribui a data local a 0x01B1EE1C. Em 0x0046B167 verifica se 0x01B1EE10 é anterior à data local (0x00440FD0). Caso contrário chama 0x00F4B3B0 com 1, que usa 0x00F49140 para subtrair um dia, e escreve o resultado em 0x0046B195. Caso já seja anterior pode conservá-la. Em 0x0046B228 há nova atribuição a 0x01B1EE1C antes de 0x0046B2BB. A leitura de uma partida pronta não identifica a data de cada chamada passada. Em 0x01205840 o construtor de 0x01B20590 recebe ordinal zero e ano 1900. É o marcador de prazo ausente.

Os ordinais começam em zero. Se nascimento menos referência exceder um dia, desconta um ano. Abaixo de -1 conserva a diferença. Entre -1 e 1 usa 0x00C8C1A0, limiar 28/02/2000 e ajuste bissexto assimétrico. O dia 01/03 de ano comum pode ser tratado em 29/02 no ano bissexto. Limites 14 e 100. A redução de três anos para PosGK >= 15 ocorre depois da virtual.

## Temporário +24

0x00D0BEA8 chama Player +0x28 com clube contratante, 1, -1 e zero. Na tabela 0x015AB414 é 0x00A36D90. O resultado em [esp+0x14] passa em 0x00D0BF61 como segundo argumento de 0x00D0BCF0 para [esi+0x18]. Sem jogador ou proprietário elegível o chamador passa zero. Outra chamada em 0x00CAFACF grava o resultado em Player+36 (valor do jogador) com argumentos diferentes. Portanto o temporário é uma avaliação contextual. O cache atual não é substituto comprovado. A rotina considera, entre outros dados, a distância ao vencimento em 0x00A3886D–0x00A388CC.

## Teste retrospectivo da Itália

    py -3 -m tools.coownership_clock valores64_italia.json --origins classificacao_italia_254.json --save analise_temporal.json
    py -3 -m tools.coownership_clock valores64_italia.json --live --save datas_italia.json

O primeiro ensaio cobre 2006–2007 com datas candidatas da DB, sem ajuste de goleiro, supondo clube do elenco como referência e reputação constante. 282 dias entre 01/05/2006 e 06/02/2007 inclusive reproduzem 19 zeros e 106 positivos nos 125 controles com data. Falta o nascimento de Stefano Procida para o vigésimo zero e o de outro jogador com valor positivo. A segunda execução captura datas globais atuais, nascimentos, posição, virtuais +0x224/+0x228 e valor atual, sem executar código no processo.

Para os 234 positivos, bounds calcula a pré-imagem inteira do resultado, condicionada a uma avaliação não negativa. O modelo usa porcentagens inteiras truncadas a cada etapa, sem reproduzir a precisão estendida x87. Com 01/01/2007, atributos 10, sem ajustes nacionais e vínculo do elenco, 139 admitem intervalo e 94 falham, dos quais 93 abaixo do mínimo e um com zero obrigatório. Um lado carece de data. No caminho alternativo sem vínculo, todos os positivos admitem intervalo porque as divisões e reduções permitem muitos valores de origem. Não há prova independente do caminho. Carcuro no Treviso tem mínimo 143 no primeiro cenário e 134 observado. Sem vínculo e sem redução nacional, 4020–4049 produzem 134. Não se observou esse temporário.

## Interface

Em 0x004E879C o evento 0x73657473 (sets) conduz a 0x004E88EA. A propriedade 0x76616C75 (valu) passa por 0x00F4C250 e 0x00F5BD20 até painel+0x2F0 em 0x004E88FF. Existe outra gravação via 0x736C6374 (slct) em 0x004E84AC. 0x004E49A7 usa esse membro ao selecionar texto de luvas. Em 0x00D0C620 a proposta fornece +64 pela virtual +0x4C. O transporte de um campo ao outro permanece sem demonstração. Manter raw64 na coleta.

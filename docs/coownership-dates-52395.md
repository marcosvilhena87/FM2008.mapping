# Copropriedade italiana e normalização dos vencimentos

Build v8_0_2v1, executável 52395, SHA-256
157f484be2ead4ab27006d1002c2c666a7228197b88b14c8d026e76f31b1d62d.
Endereços e deslocamentos prefixados por 0x em hexadecimal. Os demais deslocamentos são decimais.

## Fluxo nativo

0x008E73C5 é uma chamada virtual dentro de 0x008E7180. O inicializador chama 0x008E6F00 em 0x00909730 e 0x008E7180 em 0x0090973A. A ordem importa para definir o que é a data original na entrada deste bloco.

1. A base 0x01B1ECD0 fornece a contagem via 0x00C21B10 e cada Person via 0x00C21650. 0x0045DD80 consulta o byte da base 0x01911140 deslocado de 0x219. Em ACTUAL_PLAYER, tabela 0x015AB12C, +0x2A4 passa por 0x00CBAD10 e 0x00CBAD20 para obter Player em Person−236. +0x2A0 passa por 0x00CBAD00 e 0x00C889C0 para obter a base Person+36. +0x29C retorna zero via 0x00433B50.
2. Com Player e indicador global habilitado, Player +0xCC chama 0x00CB2DF0. A consulta virtual +0x68 de FULL_CONTRACT testa o bit 0 do byte +60 via 0x0058B8F0. O clube em +64 é confrontado com o proprietário de Team obtido por Player+348, Team+56 e Team+64 igual a zero em 0x00C7C7A0. Isso separa o clube atual do outro participante.
3. Em 0x008E723C–0x008E72A0 ambos os clubes passam por +0x6C, 0x00D670C0, Club+220 e 0x00CA4E20. Nation +0x10 lê +20 via 0x01096C90 e exige 776 (Itália). O caminho também exige retorno nulo de +0x29C.
4. Os desvios de limpeza merecem tratamento separado. Em 0x008E730A a iteração reversa dos contratos sem empréstimo mantém o atual, limpa seu bit 0 em +60 e trata Person+198. Na falha de elegibilidade dos clubes, 0x008E7444 chama 0x00CB2EC0, que limpa o bit do atual ou remove a outra entrada qualificada via +0x0C do vetor.
5. Em 0x008E72AA o código preserva Team de Person+108, consulta o outro clube por +0x98, restaura a equipe via Person +0x2D8 e chama 0x008E62E0(Person, null). No caminho de criação com contador 2 a referência R fica em 30 de junho de 2007 + 2 anos.
6. No caminho de normalização, a base ajustada +0x80 fornece a contagem de um byte com sinal (Person+164). O vetor em +0x78 (Person+156) é consultado em ordem reversa via +0x2C. Entradas nulas são ignoradas. Em 0x008E73C5, +0x28 retorna falso para FULL_CONTRACT (0x012A7F74 → 0x00433B70) e verdadeiro para LOAN_CONTRACT (0x0154CF9C → 0x00EF3730), que fica fora do ajuste.
7. 0x006043C0 copia a data de Contract+28, com dia em +32 e ano em +34. 0x00F48DC0 calcula a diferença com sinal em dias entre fim e R, incluindo anos de 365/366 dias. CMP EAX,0x32 e SETL fazem o teste estrito. O argumento 0x34 de 0x005944B0 representa 52 semanas. 0x00F49020 soma os 364 dias a R. 0x0058A6A0 e 0x00402740 substituem dia e ano do fim. O início permanece intacto.

Equivalência para datas válidas após os testes de entrada, aplicada independentemente aos dois contratos:

    para contrato em ordem reversa:
        se nulo ou empréstimo: continuar
        se (fim − R).dias < 50: fim = R + 364 dias

Para R = 30/06/2009, até 18/08/2009 inclusive, mesmo um fim anterior a R passa a 29/06/2010. Desde 19/08/2009 o fim é preservado. Repetir com a mesma referência é idempotente. A instrução não adiciona um ano civil. Um fim original de 29/06/2010 também é preservado. Há outros chamadores do gravador, entre eles 0x008F73F8, 0x00A0BAF9, 0x00A0BBB0 e 0x00C36D2D.

## Censo de 13/07/2007

127 chaves pessoais distintas, 63 clubes e 254 FULL_CONTRACT. A comparação cobre os campos exportados. Todos os registros têm R = 30/06/2009, contador 2, +16 igual a −1, +20 zero e +24/+28 nulos. Nenhuma oferta observada.

| Fim do primeiro | Segundo 29/06/2010 | Segundo 30/06/2010 |
|---|---:|---:|
| 29/06/2010 | 66 | 5 |
| 30/06/2010 | 20 | 20 |
| 30/06/2011 | 6 | 2 |
| 30/06/2012 | 6 | 2 |
| Total | 98 | 29 |

Os cinco casos da primeira linha à direita mostram por que não se deve ordenar por vencimento. Sob a hipótese de passagem pelo bloco sem edição posterior, 169 datas admitem duas origens (71 primeiras e 98 segundas) e 85 exigem preservação (56 primeiras e 29 segundas). Todas as 254 ficam inalteradas numa segunda passagem. A coleta não contém uma cópia anterior à gravação.

### Controles do Empoli

Ambos os contratos começam em 01/07/2007. O primeiro pertence ao Empoli (1126) e termina em 30/06/2010.

| ID | Jogador | Segundo clube | Segundo fim |
|---:|---|---|---|
| 829394 | Luca Antonini | Milan | 29/06/2010 |
| 7983987 | Ignazio Abate | Milan | 30/06/2010 |
| 6100725 | Felice Piccolo | Juventus | 29/06/2010 |
| 7984581 | Rey Volpato | Juventus | 30/06/2010 |

Em cada dupla, os clubes e os inícios coincidem. Esses critérios isolados não distinguem os dois resultados. Os intervalos de 364 e 365 dias compartilham a mesma referência e não atravessam 29 de fevereiro.

### Direitos e limites

Nos 127 pares o primeiro clube coincide com o vínculo esportivo atual. Em 25 casos o ID da equipe difere do ID do clube, portanto é necessário resolver o proprietário. A posição no vetor sozinha não estabelece o direito futuro. Os 254 contratos repetem +60 = 1 e +68…71 = [0,1,100,0]. Esses campos não discriminam beneficiários. O bit de +60 participa da identificação do vínculo. O valor 100 não demonstra uma quota individual.

A avaliação pela metade em 0x00904447 e a liquidação por 0x008F956B → 0x008EF5C0 → 0x008EA510, com débito em 0x00CC7DA0 e crédito em 0x00CC7B60, são operações distintas da correção de prazo. Ver [análise econômica](coownership-52395.md). Sem oferta e saldos antes/depois não se pode validar rateio universal de 50% ou atribuir uma transferência observada a esses clubes.

## Reprodução sem acesso ao processo

    py -3 -m tools.coownership_dates italia_integral_2007-07-13.json --save datas_italia_2007-07-13.json

Para testar a origem, adicionar --originals originais.json com uma lista de objetos contendo player_id e club_id numéricos e end em AAAA-MM-DD, obtidos imediatamente antes do ajuste, no mesmo cenário. Comparar por pessoa e clube. Um banco inicial anterior a 0x008E6F00 pode já diferir da entrada. O auditor recusa outras builds e não modifica a API existente.

# Geração e normalização contratual na build 52395

O CALL 0x0046B2BB executa 0x007A2270 antes de 0x0046B2CE chamar 0x00909730. Este chama 0x008E6F00 (WORK_PERMIT), 0x008E7180 (copropriedade), 0x008FBA50 e 0x00908790. Ordem estática. Os dois arquivos de dados não contêm um rastreamento das chamadas por objeto.

## Antes da copropriedade

- 0x007A22C2 obtém a data de 0x01911140+20 e soma um dia. 0x007A27C3 percorre a lista em ordem inversa. Em 0x007A2894 existe um desvio que limpa o bit de copropriedade no primeiro contrato. O tipo 2 em 0x007A28E1 zera o salário e escreve dia 1, ano 1900. Em 0x007A2945 há um caminho especial para tipo 6 com 90 ou 365 dias, aplicado em 0x007A3483–0x007A34F4 a partir de 0x01B1EE1C.
- A inicialização global 0x01205840 grava em 0x01B20590 dia **0**, ano 1900. Já 0x007A2D33 constrói dia **1**, ano 1900. São 01 e 02 de janeiro respectivamente. 0x007A2D6B protege o segundo marcador do saneamento de fins anteriores ao corte ou posteriores a 2015. O outro caminho compara com o corte menos 750 dias e pode gravar o global em 0x007A2EDF. A comparação em 0x007A2EEF usa o dia e o ano globais.
- Para formar uma cópia em 0x007A2B3A há testes de nação, empréstimo, fim posterior ao início e à referência, clube, idade inferior a 22 e ao limite de 0x00A5BC60, além do salário +16 estritamente superior ao retorno de 0x00CA5440. O limite vem da virtual +0x24 da regra localizada por 0x008DA440 ou, na ausência dela, 19. A cópia FULL recebe a tabela 0x012A7F74 e a virtual +0x18. O contrato corrente passa pela virtual +0x70 (0x00D0BD70) mesmo sem cópia.
- 0x00D0BF80 chama 0x00D0A580, que pode reclassificar para 3 em 0x00D0A716 após comparar idade e limite, dependendo dos argumentos. Tipos 2 e 3 recebem dia 1 em 0x00D0BFBF e 0x00D0BFF8. Com cópia e tipo corrente 3, a cópia é associada a outro objeto em 0x007A2C10 e processada com argumentos distintos. 0x007A2CB6 pode alterar o início da cópia. 0x007A2CF9 copia o fim dela para o corrente, seguindo para 0x0079F9A0. Se o tipo não é 3, 0x007A2D31 descarta a cópia. Isto não identifica automaticamente a cópia com o segundo clube.
- Com o marcador global e sem prazo especial, o ramo habilitado testa idade pela virtual +0x88 (0x00C80B80) usando 0x01B1EE1C. Abaixo de 17 grava dia 1 em 0x007A2F76. De 17 a 20 inclusive, com tipo 0 ou 1 e marcador confirmado, usa ano-base +3 em 0x007A3069 e grava em 0x007A3082. O mês vem de 0x008DC5D0 ou do valor interno 6, com fim de mês em 0x00F4ABA0. O mês civil de junho no modelo vem da coleta italiana.
- Fora desse ramo existe um limite dependente de 0x00C60D10 e 0x00C7D920 que pode levar a ano +1 em 0x007A3179. No ramo geral para Player, 0x007A32D3 e 0x007A330E distinguem 35 anos ou mais (+1), 29–34 (+1 mais sorteio de limite 2) e abaixo de 29 (+2). Sem Player há +3 mais sorteio de limite 3. 0x00F56800 chama 0x00F566E0. A gravação é em 0x007A336E. O cálculo de remuneração em 0x007A343C alimenta +16. Não se demonstrou multiplicador direto de reputação ou de divisão simulada sobre os anos. O caminho de 0x007A35B8 grava o início (+20), não o fim (+28).

## Normalização e escritas concorrentes

0x008E741F aplica o [teste de 50 dias](coownership-dates-52395.md). Com referência em junho de 2009, junho de 2008 e junho de 2009 convergem a 29/06/2010. O resultado não identifica o sorteio. Junho de 2010 com dia 30 já supera o limiar. A referência de COOWN_INFO e o ano-base de geração são entradas diferentes.

Chamadas diretas de 0x0058A6A0 no executável (hexadecimal): 58C2A3, 8E741F, 8F73F8, A0BAF9, A0BBB0, A1E808, A1EDAC, A574FC, A696F5, A697EC, A6A0EC, A6A1DA, A6A31B e C36D2D. Em 8F73F8 há extensão se o fim é anterior à data de +0x2C do contexto. A0BAF9 e A0BBB0 usam 0x00C78A40 com modos 2 e 8. São possíveis escritores, sem ordem temporal garantida pelo endereço. Também há escritas diretas de data e cópias que não usam o setter. Não foi observada a última gravação de cada objeto.

## Teste independente da regra simplificada

    py -3 -m tools.coownership_generation FM2008_DB_800.zip italia_integral_2007-07-13.json --save geracao_italia_254.json

Usa o [leitor da amostra](coownership-db800.md) e a data candidata de nascimento a 55 bytes antes da contagem de contratos. A idade civil em 13/07/2007 é uma aproximação. A virtual usa dias ordinais, trata diferenças de até um dia e pode receber outra referência. A simulação assume junho, ano-base 2007, tipo elegível em prazos ausentes, sem reclassificação ou prazo especial. Não usa o vencimento observado para escolher ramo. modeled_before e modeled_after são hipóteses. O campo comparison continua representando o teste anterior sem geração.

203 de 212 vínculos com par e clube correspondentes coincidem (144 de 150 padrões e 59 de 62 explícitos). Dos 42 excluídos, 34 vêm de pessoas com lista única, quatro de clubes sem correspondência e quatro de pessoas sem segmento. O resultado não valida outras builds. Nos padrões, 2/2 até 16 e 115/115 a partir de 21 terminam em 29/06, 24/24 de 19–20 em 30/06. De 17–18, seis terminam em 29/06 e três em 30/06.

## Divergências

Papa Waigo e Vanden Borre têm um contrato na origem. O prazo de 2012 reaparece no primeiro clube do save, respectivamente Fiorentina e Genoa. O antigo clube passa ao segundo lugar. O início de ambos os vínculos é 13/07/2007. Defendi também passa de um a dois, com Atalanta em segundo e AlbinoLeffe em primeiro. Nenhum dos dois fins conserva 30/06/2010. Não há identidade de instância demonstrada.

Carcuro, Lamantia e Poli têm dois registros na origem, mantêm o início do primeiro e terminam ambos em 29/06/2010. O primeiro prazo explícito de 30/06/2010 não passaria no teste de 50 dias. Esses seis resíduos, os dois de Mariani e o segundo de Desenclos exigem distinguir reclassificação, cópia e substituição. Para isso faltam +58, salário, limite nacional e datas imediatamente antes e depois de +0x70, de 0x007A2CF9 e de 0x008E741F por pessoa e clube. Nenhum desses estados intermediários é inferido como fato.

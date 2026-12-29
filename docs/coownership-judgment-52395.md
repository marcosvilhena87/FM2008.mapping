# Julgamento da PA na 52395

Deslocamentos de dados em decimal, virtuais em hexadecimal. Análise estática de fm.exe. Os valores calculados são cenários para a partida pronta.

## CBBE80

Player +4(0) lê PA em +22. +4(1) chama CBBE80. A idade inteira vem de Person +0x88(NULL) sem o desconto de goleiro de D09EE0. Player +0xC lê reputação atual. Person +0x110 passa por C812C0 (Person+112) e C7C7A0 (Team+56 se Team+64 for zero). C61060 usa a primeira equipe +112 ou 1500 em clube sem equipe. Na ausência de clube não há elevação por reputação do clube.

B = CA div 2 + max(reputação atual, reputação do clube div 2) div 100. Truncar cada divisão. As consultas de posição em CBBF44–CBBF9E convergem sem alterar a fórmula visível. A partir de 25 anos limitar B entre CA e 200.

Abaixo de 25 anos, somar a B o truncamento de ((37-idade)×0,05)^4 × 0,1 × B × (25-idade). A ordem dos operandos da potência aparece em 112FEFE e 1136509. C607B0 busca a primeira equipe +84. Se ausente, tentar o clube Person +0x10C (Person+84). O limite L é 8 × (Int16(referência+132)+5), ou 40 sem referência. Se o valor superar L, conservar L mais 35% do excedente, truncar e preservar ao menos B. Aplicar os limites CA e 200. Não se atribuiu rótulo funcional ao campo +132. Python usa binary64, sem garantia de equivalência x87 nos limiares.

## C61EC0 e C62410

Club +0x74(1) tenta C9DE00 na primeira equipe. Team+116 tem prioridade. Na ausência, examina Team+192 (ponteiros +196, contagem +200) e testa o bit 128 via C8C000. Para Team+64 zero a função Person +0x114 resolve Person+116. C9DFA0 testa (função & 126)==20, podendo seguir outra equipe via C9DD70. C62410 também procura o maior retorno de NonPlayer +0x10 (+10, reputação atual), Club+256 e o substituto C6FCA0. C61EC0 ainda tenta C9DFA0 e Club+256 se a virtual falhar. Sem observador no modo 1 retorna PA ajustada div 2 + reputação atual div 100. No outro caminho sem observador substitui PA ajustada por CA.

A ferramenta cobre somente o caminho convencional da primeira equipe. Mantém alternativas sem identificação em vez de simular C6FCA0. Lê candidatos atuais e não registra a execução histórica. A conversão NonPlayer para Person usa o layout de cada classe e valida o índice Staff.

## A60E30

Person +0x2B0 fornece NonPlayer. Sem alvo ou carreira o retorno é zero. O modo 2 consulta o índice 28 em A60EA0 (CoachJudgingCA), inclui reputações, papel e D076C0 para o sentido do erro. A fórmula completa deste modo não foi emulada. O argumento 1 da chamada A3775E segue A61129 e usa o índice 29 em A6114B (CoachJudgingPA). CE1AF0 e B625C0 transformam os bytes +56 e +57 do bloco apontado por NonPlayer+44 com truncamento de (bruto+2)×0,2 e limites 1..20.

D = diferença absoluta entre IDs Person (+20, virtual +0x10). Peso padrão = limitar max(1, julgamento PA div 2) + D mod 4 - 2 a 0..20. Para D mod 100 igual a 49, usar 20. Para 50, usar 1. Combinar PA bruta com peso p e PA ajustada com peso 20-p, dividir por 20, truncar e limitar a 1..200. Não há sorteio nesse trecho. O resultado é um componente de A36D90, sem unidade monetária.

## Validação

    py -3 -m tools.coownership_judgment valores64_italia.json datas_italia.json --live --save julgamento_pa_italia.json

Sem --live o teste compara limite 40 com ausência de redução, fixando o clube do elenco como referência para ambos os lados. Dos 127 jogadores, 86 tinham menos de 25 anos e 60 mudam de resultado. Davide Carcuro varia de 65 a 102. Nenhum dos 254 registros arquivados identifica o avaliador. A saída live estima o componente individual quando o profissional foi resolvido e a PA está na escala. Não representa captura do retorno do motor.

## Segunda coleta dos avaliadores alternativos

A primeira versão limitava a busca à equipe principal. No arquivo italiano de 13/07/2007 há 242 vínculos diretos, todos com código 16, e 12 pendentes em nove clubes. Os códigos são observações de função em Person, sem tradução presumida de cargo. A nova versão segue o caminho de CLUB 015996C4 e LEAGUE_BODY_CLUB 015EB544, com primeira equipe convencional e argumento 1.

1. C62410 chama C9DE00(1) na primeira equipe. C9DE29 desvia para C9DE8D quando a equipe coincide com a primeira. Team+116 precede a lista +192, cujo vetor fica em +196 e a contagem assinada em +200. C8C000 testa o bit 128. As rotas de equipes não principais passam por verificações de competição e categoria, podem delegar à primeira e chamar CD9040 via +0x2AC. O leitor não simula essa delegação fora do caminho primário.
2. C9DFA0 usa Person +0x114 (CBA7A0, C884E0, byte +116) quando Team+64 é zero. Caso contrário usa +0x100 (CBA750, C88450, byte +100). C8C010 aceita 20, 21, 148 e 149. O teste de 21 após máscara 126 é inalcançável. C9DD70 localiza a equipe pela identidade no vetor Club+100 e devolve a seguinte. Para no fim sem retornar ao início. Assim uma função compatível em equipe posterior precede a seleção por reputação na primeira.
3. C62487–C62557 usa NonPlayer +0x10, CDB3F0, Int16 em +10. Escolhe na primeira lista com candidato a maior reputação atual, mantendo o primeiro empate. Não seleciona pela maior capacidade de julgamento.
4. C6251C lê Club+256 como referência direta NonPlayer. C61F2B também ajusta essa referência para Person via tabela de bases. O campo não demonstra um cargo nem que exista um profissional exclusivo do clube. Registrar a igualdade com o ponteiro global separadamente. Leituras inválidas interrompem a resolução daquele clube.
5. C6252D chama C6FCA0. ESI recebe [01B1EE0C]. +0x6C resolve Club+220 via D670C0. Sem global ou contexto o retorno é nulo. Com ambos, atribui o contexto via +0x1D0, limpa estado, atribui a primeira equipe via +0x2D8 e define CA, PA e duas reputações com R div 50, a terceira com R div 100, limitando a 20..180. R vem da primeira equipe +112. O outro ramo usa +268 e +0x2D0. C6FE50–C7006E copia os bytes 156..168 para índices 0,19,3,20,21,5,7,8,10,16,24,17,25, limitados a 1..100. Não cobre 28 e 29. Retorna a vista NonPlayer em C7007F. O leitor usa o ID assinado da vista Person e os atributos atuais do global. Não executa a preparação nem presume o valor padrão 50. A categoria global_projetado é condicional, sem prova do profissional histórico.
6. Se todas as buscas falharem com referências nulas, C61F53 usa metade da PA ajustada mais reputação atual div 100. Um erro de leitura não habilita essa alternativa.

    py -3 -m tools.coownership_judgment valores64_italia.json datas_italia.json --live --against julgamento_pa_italia.json --save julgamento_pa_alternativas.json

Conferir comparison.pending e changed_direct, as fontes e os membros em clubs. O teste exige os mesmos pares, dados de PA e datas. A projeção atual não recupera o valor monetário histórico nem observa o retorno de A36D90.

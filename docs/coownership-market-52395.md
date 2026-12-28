# Ajuste nacional A23130 na build 52395

A23130–A24255 contém 37 identificadores nacionais explícitos, com um segundo teste de 0x303. O RET 14h em A2350A precede várias continuações que retornam ao bloco A233D7. O modelo em tools/coownership_market.py recebe os resultados das consultas virtuais como dados. Não executa métodos no jogo. Domínio de preços não negativos, produtos sem overflow e números finitos. Usa binary64, sem equivalência garantida com intermediários x87 nas fronteiras.

## Caminho

A2314E consulta Person+88h com zero. A23174 e A2319D consultam a nação do clube e o ID. Para x zero ou nação ausente, a saída é trunc(min(x,x*s)). Nos demais casos domestic aplica o ramo nacional. A função depende em ramos específicos da idade, de Player+4(1), Player+8, Club+244 decimal e da comparação com Player em A23D72. Estes parâmetros precisam ser fornecidos quando o ramo os usa. O ajuste financeiro de C5E810 em A37DCD precede a chamada. Não aplicar novamente o código financeiro em A23130.

Para a Itália (776) o valor intermediário y é x até 7.500.000, depois 7.500.000 menos trunc((x-7.500.000) vezes -1,25) até 17.500.000 inclusive, depois trunc(x+2.500.000). A economia nacional não fornece um divisor 2, 4 ou 8 nesta etapa.

A233DF usa o byte assinado Nation+247. Subtrai dois para 771. A reputação mundial W é Player+18 decimal. Calcular a=trunc((W+250)/500) e substituir por trunc(a²/15) se a<15. Se o indicador k excede a, usar trunc((k+a+1)/2). C61060 consulta a primeira equipe e lê Team+112, com padrão 1500 sem equipe. Se trunc(T/500)>k, usar trunc((T+500)/1000)+trunc(k/2). Os truncamentos separados importam.

A234AA indexa 21 inteiros em 018C9668. Em milhões são 1 nos índices 0–5, depois 2, 3, 4, 5, 6, 7.5, 9, 10.5, 12, 14, 17, 35, 75, 100, 100. Para k válido, z=y*s e L=z se z não excede o limiar, senão L=limiar+0,2 vezes o excedente. Para k fora da tabela L=x*s. A234D7 devolve trunc(min(x,y*s,L)), exceto para a nação 125 que substitui o primeiro x por y. Na Itália, com s=1 e entrada inteira, o aumento só pode atenuar o desconto. Para x=10 milhões e limiar de 1 milhão, y=10.625.000 e a saída é 2.925.000.

A3867A passa s=1. A386A4 calcula a perda g entre x e o retorno limitado inferiormente a zero. A reserva r é o valor em A37DA0 menos x. A387B6 é alcançado para a nação 110 do clube consultado por Person+110h ou quando Nation+247>14, Competition+132>10 e r e g superam, cada um, 10% de x. Adiciona min(r,W*g/7500) e limita superiormente a x. O segundo argumento 1 de A36D90 segue para o truncamento em A38EFF. A função reconcile requer esse contexto em separado.

## Controle italiano

    py -3 -m tools.coownership_market valores64_italia.json datas_italia.json --pricing precos_italia.json --save mercado_italia.json

Sem --pricing calcula os pisos de D09EE0 e testa intervalos sem depender de A23130. Com --pricing usa +36 como entrada de controle, sem aplicar a reconciliação por faltar a reserva histórica. Não equivale ao temporário +24. O controle pressupõe o save italiano de 13/07/2007.

Dos 254 vínculos, 20 zeros foram separados. Entre 234 positivos, 229 admitem alguma entrada inteira nos quatro cenários vinculados. Os outros cinco já excedem o observado com preço zero. Todos são do lado do elenco. Os pisos com divisor 8 são 572, 368, 501, 93 e 279 em ordem crescente de ID. Isto exclui resolver esses casos apenas mudando a avaliação não negativa. max_wage_at_min_floor é um limite contrafactual mantendo as outras entradas, sem evidência de salário histórico. Verificar a existência do vínculo, o salário e a duração antes da substituição em D09EE0. Continuam pendentes a reprodução direta, a captura histórica e a validação dos demais países.

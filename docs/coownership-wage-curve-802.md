# A51F80 • DB 802 • executável 52395

Reconstrução parcial, restrita ao ramo de jogador. O relatório preserva as entradas e os resultados inversos de coownership_salary. A leitura opcional usa somente v8_0_2v1. Não houve execução nativa dos métodos nem captura de uma criação de partida.

## Despacho

A51F80 até A54FC4, ret 0x24. A partir de ESP após salvar EDI, +80h Person, +84h Club, +88h referência (-1 em C795C0), +8Ch código inicial, +90h máscara da virtual +114, +94h modo, +98h flags, +9Ch data e +A0h saída opcional. Esses slots são reutilizados. A51FDA consulta os dois relógios se faltar data. A52045 combina bit 0 com +84 virtual. A52086 consulta o primeiro Team. A52254 obtém o contrato via +17C. C8BF20 testa bit 0 e C8BF30 testa 0xFE. A53B7F pode seguir a avaliação da comissão com retorno em A541A9/C9. A54244 usa 120 se ambos os testes falham. A54FB0 devolve zero para entradas insuficientes.

C799A7 e C79A02 passam modo 1 e 2, respectivamente. A5232A permite fornecer papel diretamente. Quando o código não é positivo, A52352–A524E7 infere o papel por reputação atual, Team+112, PA ajustada e idade menos três para +168 >=15. A52514 pode elevar 1–3 e 5 antes de consultar a virtual +28 de Club+284. Não confundir o código de papel em A54E02 com o modo de entrada. A525BD compara 1,1 vezes o retorno de +50h com +54h. O ramo especial exige o primeiro produto inferior ao segundo e filtros de estado do clube. A identidade contábil desses retornos continua aberta.

## Índice e curva

A525D3–A52AD3 usa constantes por modo, idade, papel, posição e personalidade. O modo 2 tem dois caminhos para 65000. No modo 0, papéis 5/6 abaixo de 2500 de reputação usam 1250 antes de 17 e 2500 depois, até 6249 o segundo patamar é 5000. O mínimo anterior ao prêmio é 5 vezes a reputação mundial. No ramo de prêmio com C61060 >8250, IDs 765/776/796 recebem ×1,05 adicional e a faixa mundial multiplica por 1,05 a 1,25. A52837 trata 769/776 no ramo de goleiros. A implementação recebe a condição do prêmio explicitamente.

A52AD3–A52D35. H = trunc(local × (0,375 + int8(Nation+247)/32)), ou trunc(local × 0,65) sem nação. R = max(atual, mundial, H). Modo 1 substitui R por 7250 se R <8250, inclusive reduzindo alguns valores. Modo 2 aplica mínimo 7250. O índice inteiro é (50 × (CA + PA ajustada) + atual + mundial + 4R + H) dividido por 9, truncado. A virtual +4(1) leva a CBBE80. Não usar o campo estimate do observador como substituto automático. Fatores de idade efetiva são 0,9 abaixo de 20, 1 de 20 a 29, 0,95 de 30 a 33, 0,9 de 34 a 36 e 0,8 depois.

A52D48–A52F65 contém ramos adicionais para status 2/3 ou país 40, sem aplicação automática no relatório. A520F4 e A52F6C usam Person+24 mod 40 multiplicado por 4 no status 2 ou 8 nos demais, positivo para ID ímpar e negativo para par. A borda positiva limita a 10000 e a negativa a 1. A53013 pode elevar a 1500 ou multiplicar por 1,05 quando os vínculos geográficos diferem. O relatório omite esse ajuste. Não há chamada direta a F56800 nessa rotina. A52287 fica no caminho sem Player e sem NonPlayer. A ausência de sorteio direto não exclui variação anterior.

Para índice x e base B, A530B6–A5317A mistura B × (x/10000)² e B × (x/10000)³. O peso percentual cúbico é min(100, x div (T div 100)), com T=2500 se o bit 1 estiver ligado, 4000 caso contrário. O resultado é armazenado em float. A5317C aceita salário anterior positivo inferior e pondera a partir de 500 dias até 1500. A5329D reduz o peso da referência após 29 anos e A532DB usa Team+112 + trunc(x/2) frente a 9750. A53367–A537FA aplica a curva por faixas, modulação por papel e mistura com a referência. A53840/97/CE consultam CC5080. Sem esse objeto os mínimos condicionais são 15/90 ou 75/175 na fronteira dos 18 anos. A53924 usa Nation+244, com tratamento próprio para 379. A53A09 limita a 5000 ou 3250 vezes o fator de equipe, exceto IDs 765/796/776. A53A66 mantém 15% do excesso sobre o limiar posicional.

A5425C calcula a sexta potência da reputação da equipe escalada. Após os 29 anos o alvo usa (29/idade)³ e a referência (29/idade)². A544EB faz duas comparações no papel 3 abaixo de 20. A548DE–A54924 inclui coeficientes 0,67, 0,85, 2,5, 3,5 e 7,5 condicionados ao clube diferente e bit 0x10. A54D44 pondera salário anterior superior e abaixo de 125000 usando pesos 20−v224 e 10+v224 sobre 30. A54DC6–A54E98 mistura com a referência em função de C5E810. A54F3B consulta CC5040, que pode limitar a 270 antes de 21 em contexto 775. A54F68 troca valores estritamente acima de 250000 por 50000. Os blocos isolados não simulam a precisão estendida x87 em todas as fronteiras.

## Experimento e limites

Os controles fixam modo 0, opção ligada, referência -1, sem piso, prêmio, contrato anterior ou ajuste geográfico. Offline usam H=atual, v22C=10 e duas posições hipotéticas, máscaras 4 e 64. A opção live substitui H e v22C e acrescenta a máscara das posições observadas. A PA ajustada e o papel inferido são cenários do dia da coleta. O papel coincidiu com +37 em 77/254. A flag inicial, o orçamento, o papel e o contrato disponível na chamada original precisam ser medidos separadamente.

C795C0 aplica adjusted aos 70 zeros e aos três salários de 89 sob hipótese de reinício. Para os outros 28, 7A346F usa o salário original e a proposta sem corte. Na previsão de +64, esses 28 conservam o salário original antes da mistura, os demais fora dos 101 conservam a coleta. O cenário usa +36 e divisor 2. Nenhum controle acertou salário nos 101. Das 11 coincidências em 234, zero estão nos 95 positivos desses 101 vínculos. Não promover esses controles à API. Os intervalos inversos utilizam o resultado observado e não validam a previsão.

    py -3 -m tools.coownership_wage_curve inicializacao_salarial_802.json valores64_italia.json datas_italia.json julgamento_pa_italia.json italia_integral_2007-07-13.json --save curva_offline.json

Para o mesmo save pausado, acrescentar --live e trocar o nome da saída. Não sobrescreve arquivo existente.

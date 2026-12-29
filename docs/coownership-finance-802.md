# CLUB_FINANCE e remuneração na DB 802

Escopo estático x86 52395, análise da coleta italiana de 13/07/2007. Endereços em hexadecimal, deslocamentos sem prefixo em decimal. A ferramenta não chama código nativo.

## Identidade e métodos

Club+284 (0x11C) aponta para a instância. Vftable 015994B4, Complete Object Locator 0173B9C4, descritor 018ACB9C, .?AVCLUB_FINANCE@@. Conferir F+8 de volta para o clube. F+4 é usado como saldo.

* +0x54 C6A7B0 devolve soma de 32 bits de F+184 e F+252. A natureza da parcela adicional continua aberta.
* +0x50 CCA550 usa F+192 se faltar proprietário ou C60760(0) falhar. Caso contrário chama +0xC0 CCC170 e grava o retorno em F+192. C60760 passa pela equipe principal, C9DE00(1) e testes de comissão. Com palavra baixa de C708F0(1) zero, CCC170 limpa +192 e +200 e retorna 1000, que o chamador volta a armazenar. O caminho agregado percorre equipes e usa C819C0, 8E8030 e A45380. A leitura passiva só vê o cache. C5E810 pode ainda substituir o sentinela 100 em Club+420 via +0x20 A45CF0.
* +0x28 A47500 até A4A18A recebe seis argumentos, ret 18h. Sem dono, status 3 ou sem nação, há saídas zero. A476CD pode aproveitar retorno não negativo de +0x138 de objeto obtido via +0xA4 do clube. Não há evidência de uma única tabela por clube suficiente.

## Caminho parcial da referência

A47868 usa reputação da primeira equipe +112 (alternativa 1500), com acréscimo 1250 limitado a 10000 sob F+12. N vem de nação +247 via Club+220, D de divisão +132 via C60810 (equipe +88 ou +84). À metade inteira da reputação somam-se 75N+175D se D<N−3, senão 125(N+D), ou zero sem divisão. O índice intermediário é 2+0,002 vezes o maior entre essa soma e o piso 4750 para saldo acima de dez milhões, 1500 nos demais casos. Ainda há ajustes de nação +472, estado financeiro (−2 e −1 usam 0,8 e 0,9), público e outros ramos. O índice não é diretamente um salário.

Em A48DFD, no caminho modelado, B é +0x54 e U é +0x50. A margem é min(B−U,0,1B). Para papéis 1 a 6 as parcelas são respectivamente 90%, 75%, 50%, 25%, 35%, 15%, demais 5%. A elevação é limitada a 1,5x no papel 1 ou 1,25x. A49390 usa 2 para folga acima de um milhão, senão 1,5 no estado 2 ou 1. Ver band para as faixas descontínuas. A49855 com B>5000 limita a 10%, 7,5% ou 5% de B conforme papel 1, 2 ou demais, com fatores 1,25 e 1,1 nos estados 2 e 1. A49F6D e A4A11E ainda tratam vínculo anterior e limites condicionais. Faltam a entrada de margem, ramos especiais e equivalência de precisão x87. A oferta do controle é substituta experimental dessa entrada em proxy28. Não representa execução integral.

A51F80 em A5232A pode saltar a consulta com papel positivo. No caminho automático, verificar referência −1, finanças e 45CA70 comparando os relógios 01B1EE10 e 01B1EE1C (segundo posterior, incluindo subdia). A5255E passa endereço de byte, Person, 1, papel transformado, 0, 0. Papéis 1/2/3/5 passam a 2/3/4/6. A52587 testa também status 2, saldo positivo e 1,1U<B. cached_test cobre apenas a desigualdade. Os relógios atuais não recuperam a criação. Em A52045 o bit 0 do argumento 7 e Person+0x84 (CBA5A0, CAFEB0) condicionam a negociação. Ver personality_gate. disabled_negotiation varia só a etapa posterior.

## Falsificação parcial

Executar python -m tools.coownership_finance curva_salarial_live_802.json valores64_italia.json --save resultado.json. Acrescentar --live com a partida inicial pausada para ler finanças. O destino deve ser novo. A coleta exige v8_0_2v1 e valida identidade e data. Não transportar offsets a outras builds.

254 vínculos, 101 alterados profissionais. Mantendo a curva anterior, máscara observada e demais hipóteses fixas, variar a referência inteira de 0 a 250000 no estágio intermediate. Busca binária na saída monotônica sem o reset acima de 250000. Não inclui o ajuste final finance ou todos os pisos. Em 70 zero, 28 blend e 3 low, respectivamente 57/23/0 observados abaixo do controle, 1/2/0 iguais e 12/3/3 acima. Só 21 admitem inversão. Dos 17 grupos repetidos, 15 já contêm impossibilidade individual. Nos dois restantes, clube 1139 papel 6 tem intervalos 0–2840 e 2874–2881, clube 1140 papel 6 tem 393–395 e 3264–3273. A referência constante falha sob estas hipóteses. O teste não exclui tabelas usadas como insumo.

Nos segundos vínculos Antonini 4396+4533=8929, Guzmán 8648 e Volpe 293+442=735. As três igualdades deixam intervalos amplos e falham em +64. Nenhuma valida o salário da inicialização. Para validar seria preciso observar no instante original os argumentos, a saída de A47500 se chamada, folha efetiva, negociação e gravação antes da normalização.

## Correção da validação do clube

Na primeira coleta os 63 erros compartilhavam uma mensagem genérica. O filtro aceitava apenas LEAGUE_BODY_CLUB (015EB544). A leitura de RTTI confirma também CLUB (015996C4). A correção usa as duas classes na 52395, mantém a confirmação do proprietário em F+8 e separa os erros. Não inferir orçamento zero de um erro. Conferir club_classes, club_failures e proxy_checked em uma nova coleta. Os relógios observados [2007,193,13] e [2007,193,0] fecham o teste de ordem no instante da leitura.

## Segundo perfil financeiro

RTTI da 52395 para 0159865C, COL 0173AE8C, TypeDescriptor 018ACB7C, .?AVCLUB_FINANCE_BASE@@. Os slots +0x50 e +0x54 apontam ambos para 00EE83E0 (mov eax, 1000 decimal e ret). São retornos constantes, sem evidência de orçamento ou gasto efetivo de 1000. Nunca ler +184, +192 e +252 nesse perfil.

+0x28 despacha para 00CD2B10 com seis argumentos. Retorna zero para pessoa nula ou dono presente com Club+234 igual a 3. Consulta Person+0x88, +0x1F0, +0x29C e +0x2A4, além de Finance+0x118. Com proprietário compara Person+0xCC e Club+0x6C, obtém reputação via C61060 e, se F+12 estiver ativo, acrescenta 1250 com limites 4250 e 10000. Em CD2D91 há consulta de Club+0xA4 e depois +0x138. A rotina completa permanece aberta. base_rep usa a reputação da primeira equipe como hipótese. O leitor exige dono recíproco mesmo que a rotina nativa admita dono nulo.

Na v2 havia 42 clubes completos e 21 com assinatura da base. Dos 254 contratos, 34 pertencem ao segundo grupo. Dos 101 alvos, 20 ficam pendentes (18 zero, 1 blend, 1 low). A aproximação dos 81 restantes não mudou salário algum frente ao controle. Os três acertos preexistentes não validam o cálculo. Reclassificação offline não verifica F+8 ou nação dos 21. Na coleta seguinte conferir finance_classes, club_errors, proxy_checked, proxy_changed e base_pending separadamente.

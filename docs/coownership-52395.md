# Copropriedades na build 52395

Análise estática de fm.exe SHA-256 `157f484be2ead4ab27006d1002c2c666a7228197b88b14c8d026e76f31b1d62d`. Endereços virtuais em hexadecimal. Deslocamentos sem 0x são decimais.

## Armazenamento e ciclo de vida

011FEFE0 inicializa o objeto em 01923EA8 por 008F8B60. A escrita em 008F8B8B instala 0154EF14. Em 008F8CB7–008F8CCD, TRANSFER_MANAGER+0x4A0 (01924348) recebe a tabela 0154ED48 e três inteiros zerados. O RTTI identifica DEL_STEP_ARRAY de COOWN_INFO*, índice long, passo 50. O passo não fixa o número de registros. O descritor contém tabela, buffer de ponteiros, quantidade e capacidade. A API limita a capacidade a 100 mil por precaução e lê só a quantidade.

008E62E0 reserva 32 bytes via 00F479E0. A identificação de COOWN_INFO vem do tipo do vetor e dos acessos. A primeira palavra é uma chave. Não foi encontrada vtable própria na base.

| Offset | Conteúdo observado |
|---|---|
| +0 | i32 de Person+24, comparado em 008DF1A0. -1 marca descarte. Não confundir com ID em Person+20. |
| +4 | i8 da oferta+0x68, padrão 2, decrementado na decisão |
| +8 | Data construída em 00F48180 com tabela 0154E4C0 |
| +12, +14 | Dia de base zero e ano, dois campos de 16 bits |
| +16 | i32 de oferta+0x64 ou -1, usado em comparação financeira. Unidade pendente |
| +20 | Estado de um byte, inicialmente zero |
| +24, +28 | Referências preenchidas em sequência por 00692AB0. Em 00904297 vêm de 00402EB0, primeira Team do Club. Conferir por identidade no índice |

008E6411 insere por virtual +0 e 008DCF60 compara ano e dia na ordenação. Gravação 008F7F60 → 008DCE40 e leitura 008FF7B2 → 008DCED0 usam a ordem +0, +4, +16, data, referências e +20. As referências passam por 00C38680 e 00C50130. A imagem bruta de 32 bytes não é o formato em disco.

008EAA27 e 008F976D buscam o ponteiro e usam a remoção virtual +0x30 (009752F0), com descarte +0x34 e compactação. Na destruição do gestor, 008F8A51 → 008F8790 percorre os itens. 00796ED0 chama 008DB6A0 (tabela da data passa a 0121A4E8), libera por 00F47700 e limpa a entrada. 00F47650 libera o buffer.

## Oferta, vigência e decisão

COOWN_OFFER (012A924C) usa 0x6C bytes e inicialização de base 00A13DE0 em 0090571D–00905740. Em 009058C9 o valor dobrado é comparado com [eax+12]. Se couber, grava o dobro em +0x64, senão -1. +0x68 recebe o contador e 00903270 recebe a oferta. Isso não define a fração de propriedade.

008EFB2B e 008E72D9 chamam a criação. Com oferta, 00A0B830 usa 30 de junho, ano corrente mais contador, subtraindo um quando o retorno de 00F48FE0 é menor que 5. Sem oferta, 008E63B2 usa 2007 mais o contador. No segundo caminho, 008E73C5 filtra pelo virtual +0x28. Para retorno zero, compara a diferença de datas (00F48DC0) com 50. Se menor, 005944B0 multiplica 0x34 por sete, 00F49020 soma os dias e 0058A6A0 grava a data em contrato+28. A condição usa o término anterior à alteração. 30/06/2009 mais 364 dias resulta em 29/06/2010. A coincidência não demonstra que o ramo foi executado.

00906BB3–00906D57 faz passagens com argumentos 0 e 1, reinicializa estado e retira chaves -1. 00904E10 resolve a chave via 00C21650, Person virtual +0x2A4 e Player virtual +0xCC. Após sucesso, 00904E9C decrementa +4, marca +20 e zera as referências. Alterna os clubes nas duas iterações. A primeira equipe e o teste 00C9E720 participam da escolha entre COOWN_DECISION_NEWS (0153E08C, 0153E07C, 0153E070) e 009041B0. Nesta última, contador positivo e esgotado seguem ramos distintos em 00904255. Há consulta a 00893320, comparação com +16, registro de Team ou criação de proposta encaminhada a 00903270 em 00904C1C. TRANSFER_COOWN_CALL_BACK_NEWS (0153DBCC, 0153DBBC, 0153DBB0) aparece em 008EFBFD e 008F9870. A reinstalação das tabelas antes de 00402ED0 também ocorre na desmontagem. Não prova retorno efetivo. Critérios completos de renovação, desempate e destino após resolução ainda pendentes.

## Validação

00CB2DF0 percorre contratos, exige virtual +0x68 (FULL_CONTRACT 0058B8F0, bit 0 de +60), testa Club virtual +0x64 e compara Club com Team+56 via Player+348. 00C7C7A0 exige Team+64 zero. A API cruza também a presença única em Team+180 e a contagem +184. roster_contract_index indica somente o lado do elenco atual, com índice inicial zero. A API não executa os virtuais nem determina direitos jurídicos.

A coleta anterior de 01/06/2007 separou 864 sem contrato, 5485 simples, 861 empréstimos e oito pares FULL distintos. +70 vale 100 também nos simples. Não há percentual confirmado nem data inicial autônoma no registro. As datas dos contratos ficam separadas. A API PlayerCoOwnershipSnapshot.from_id(mem, index, id) expõe o par apenas quando há segundo FULL. info ausente significa chave não encontrada. Referências sem correspondência ficam sem ID. Outras builds recusam a extensão antes de consultar o endereço fixo.

Com a partida pausada, execute `py -3 -m tools.coownership_probe --save copropriedade_2007-06-01.json`. BASE guarda os oito pares de referência. Conferir matched, same_pairs, roster_confirmed, second_plus_52_weeks e other_keys separadamente. Repetir com nomes novos antes e depois de uma decisão e de recarregar. Comparar o clube do elenco, os dois contratos, o contador e as referências. Não usar o slot do vetor como identificador persistente.

## Economia e decisões — revisão após a coleta de 01/06/2007

Oito registros em 50 posições, oito chaves iguais aos slots Person nesta captura, oito pares e oito equipes correspondentes ao primeiro contrato. Todos tinham contador 2, referência 30/06/2009, montante -1, estado zero e ambas as referências nulas. Dezesseis contratos com +60 igual a 1 e +68..71 iguais a 0,1,100,0. Os oito segundos contratos terminam 364 dias depois da referência. Para Maggio o primeiro também termina nessa data. Isso mede a distância entre datas, sem observar a execução do ajuste.

### Quando o gestor age

009099EC e 009099F4 chamam 00906B20 com 1 e 0. D é a data do jogo. A busca por 0045F3C0 usa 008DCF60 e percorre registros de data igual. O segundo alvo parte do primeiro, já modificado. 00F49140 subtrai dias, 005944B0 adiciona semanas.

| Argumento | Primeiro alvo | Segundo alvo |
|---|---|---|
| 1 | D, chamar 00904E10 com 0 | D+364, chamar 00904E10 com 1 |
| 0 | D−1, marcar chave -1 para descarte | D−1+364−1, zerar +20 |

Para R = 30/06/2009, observar D = 01/07/2008 e 30/06/2009. O segundo alvo da limpeza equivale a 03/07/2008 e o descarte a 01/07/2009, se o registro persistir com a mesma data. Não interpretar as duas passagens como dois descontos no mesmo dia. 00904E10 ainda exige pessoa, jogador, ausência do bit impeditivo e dois clubes. Decrementa +4, ativa +20, limpa as duas referências e oferece a decisão aos dois lados. Não há prova de uma prorrogação automática de R.

### Escolha, adiamento e retorno

009041B0 diferencia +4 positivo de contador esgotado. 00904255–009042DD consulta 00893320, testa igualdade de +32 e +28 no resultado e códigos 1 a 4 em +43. Há caminhos de registro de Team por 00692AB0 e caminhos de oferta. Em 0090465C e 00904942, com períodos restantes, valor negativo e jogador resolvido ou recurso abaixo do valor exigido podem levar ao registro da equipe. Em 009046A4 e 00904976 a comparação é assinada. Com contador esgotado há ramos que limitam o preço ao menor entre recurso positivo e +16 (009047C9 e 00904AC3). Outros usam avaliação contextual, inclusive quando +16 é negativo. 008E4048 devolve o código 15 e o montante apenas quando +16 é não negativo.

0069A100 usa o ano fornecido e, conforme o argumento, grava a Team da notícia +56 em +24 se livre, senão em +28. 00692AB0 usa a mesma ordem, sem teste de duplicidade. 00692A90 procura a Team nas duas posições. 0069A1E8 consulta essa presença para atualizar o estado da notícia. Portanto a posição não identifica a ordem dos contratos. 008F949E–008F94CA desvia para 008EFB50 se +20 ativo e qualquer referência presente. Para propostas aceitas pelo predicado 00A14510, a Team +8 é comparada às duas referências. Se ausente de ambas, monta TRANSFER_COOWN_CALL_BACK_NEWS com +24 e envia à Team +8 por 008573A0. Em ambos os ramos chama 00A14910 com estado 0x14 e 008EB490 com código 10. A notícia isolada não comprova mudança de elenco.

### Valor e leilão

O construtor 00A13DE0 instala TRANSFER_OFFER 01578FD4. COOWN_OFFER 012A924C estende essa base. O dobro limitado de 009058C9, a metade em 00904447, 00904731 e 009049FA e os limites de 00904902 e 00904BBB pertencem a ramos específicos. CDQ, SUB e SAR implementam metade truncada em direção a zero. capped_half reproduz apenas min(limite, trunc(avaliação/2)). Nos dois últimos ramos o limite inclui soma de recursos. Não generalizar para um percentual contratual.

00909523 despacha ofertas em estado 0x17 para 008F9460 com argumento 0. 008FCDA8 usa 1 e proposta construída diretamente, sem classificação competitiva. No caminho competitivo, 008F6F60 percorre a lista de índices da pessoa (virtual +0x1A8, 00CBA9B0 → 00C885F0), consulta TRANSFER_MANAGER+8 e filtra pelo estado em +36. A nota deriva do valor +20 por 00F57BF0 e 00F598C0 com argumento 4. Quando 00C9E720 retorna verdadeiro há validação adicional em 008E9970 e possível rejeição por 008F3C90. Em 008F70E7 vence a maior nota assinada. Em igualdade a candidata substitui a líder se Team+56 coincidir com o proprietário da equipe de Person virtual +0x108 (00CBA770 → 00C88490). Caso contrário mantém a líder. O segundo ponteiro é o alternativo, sem garantia de segunda maior nota. select_bid recebe lances elegíveis e normalizados em ordem nativa. A coleta não chama funções do jogo nem classifica valores brutos como notas.

### Fluxo de caixa e vínculo esportivo

008F956B → 008EF5C0 obtém a contraparte por 00A150E0. O jogo pode calculá-la por 00A149E0 e armazená-la em oferta+12. O leitor só observa o cache. 008EF62E envia a 008EA510 o valor +20, o Club de Team +8 como pagador e o Club da contraparte como recebedor. O ramo contábil exige montante positivo e ausência da opção de supressão. CLUB_FINANCE 015994B4 em Club+284 usa virtual +0x64 (00CC7DA0, subtrai do caixa +4) e +0x90 (00CC7B60, soma ao caixa +4). O mesmo valor bruto passa pelos dois lados. Não há divisão automática por dois nesse lançamento.

Há um possível repasse adicional em 008EA60E–008EA6E8. Exige registro auxiliar, terceiro distinto, valor acima de 500 e outros filtros. Deduz a parcela do limite ainda não acumulada e multiplica o restante por um byte assinado em +12 ou +24 do auxiliar e pela constante float 0,01 de 012E0E7C. 0112F26C converte e o resultado negativo é limitado a zero. A chamada recursiva usa o primeiro recebedor como pagador. Essa taxa do auxiliar não comprova fração fixa de COOWN_INFO.

008F95D1 compara o clube vencedor com o atual devolvido por 00CB2DF0. Se coincidem, remove o vínculo do outro clube em 008F9636. No outro caminho há 00DEEB80, 00DF4190, remoção no clube anterior em 008F96C5 e atualização do vínculo em 008F96E4. 008F9713 limpa o bit zero de +60 após conversão de tipo bem-sucedida e 008F9760 procura o registro para remoção. Só confirmar mudança de equipe por nova leitura.

### API e reprodução

PlayerCoOwnershipSnapshot.from_id(..., economics=True) acrescenta offers. None marca coleta desativada e tupla vazia indica ausência de propostas selecionadas. current_club usa Team validada mesmo após perda do par. status distingue par confirmado, registro incompleto, par sem registro e ausência. callback_slots preserva a posição mesmo com Team desconhecida. O caminho opcional verifica Person e deslocamento, descritor, lista, índices, titularidade e classe. O cursor do jogo não é modificado. Limites defensivos de um milhão no descritor e 4096 nós por lista.

Execute tools.coownership_probe com --economics, --against e --save em arquivo novo. --archive permite recalcular o calendário sem jogo. O comparador exige mesma build, IDs e ordem cronológica. Ignora posição física e compara propostas somente quando os dois relatórios as contêm. As capturas precisam vir da mesma carreira. Ainda faltam lances reais, decisões, conciliação de caixa e evidência de eventual direito percentual. A interpretação descreve apenas a simulação do FM 2008.

## Itália — 13/07/2007

O vetor contém 127 entradas para capacidade 200. A consulta dos oito controles resolveu oito pares e deixou 119 chaves distintas fora da seleção. Quatro segundos contratos terminam 364 dias após a referência e quatro terminam 365 dias após ela. Não exigir 364 dias para reconhecer o par. A diferença isolada não demonstra efeito do nível de simulação.

Use `py -3 -m tools.coownership_probe --all --economics --save italia_integral.json` em pausa. O censo usa Person+24 dos jogadores convencionais e registra chaves ausentes ou ambíguas. Os campos records e cases ficam no arquivo. matched conta registros lidos, statuses separa a confirmação dos contratos, same_pairs compara apenas os oito controles brasileiros. full_pair_unconfirmed inclui pares fora do vetor ou cuja captura falhou. Verificar também errors, census_errors e other_keys. Para isolar problemas de propostas, repetir sem --economics em arquivo diferente. Não comparar por --against amostras com conjuntos de IDs distintos.

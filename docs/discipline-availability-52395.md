# Vigência de PLAYER_BAN na 52395

Endereços em hexadecimal, deslocamentos de dados em decimal. Análise estática do fm.exe e leitura de arquivos com suspension_probe. Nenhuma execução de método interno pelo leitor.

## Cinco chamadas diretas de DE86A0

Com +12 assinado >= 0, inclusive em modo misto, F49020 soma o prazo ao início +20. A data em 01B1EE10 precisa ultrapassar o fim, comparando ano +6 e ordinal +4. Na igualdade ainda há vigência. Sem prazo, se +9 assinado >= 0, incrementa +10 e testa se atingiu o total. Sem ambos, retorna falso. A rotina pode alterar o contador. Ela própria não apaga o objeto.

| Chamada | Caminho | Efeito |
|---|---|---|
| DE892B | DE88E0 via 54097D em 540940, alcançada por 54E6A8 e 5500D7 | Antes de emitir a contagem no fluxo de serialização, obtém Player por virtual +0x2A4 e percorre de trás para frente via CB5460 e CAEEE0. Filtra +12 diferente de -1 e solicita remoção se o teste passa. |
| DEAA51 | DEA9D0, virtual +0xF4 | Apenas escopo 26 por prazo. Com gestor remove se expirou. Caso contrário pode consultar DE9CC0 com contexto disponível. |
| DEBB41 | DEBAA0 via DED189 e DED257 | Primeiro registro elegível na ordem direta, DE9CC0 estrito com Fixture+56. No início exige CAFD30, virtual +0x158, palavra +38 não nula. Consome e pode remover. O filtro temporal já rejeita prazos vencidos. |
| DEE830 | DEE640, virtual +0xEC com sequência | Projeta jogos em cópias via D033D0 e 764310, DEL_STEP_ARRAY 01601C4C. Não desconta do registro original. |
| DEE92F | DEE640 sem sequência | Percurso reverso, com gestor e prazo ignora vencidos. Só pede remoção se o quinto argumento permitir em DEE93B. Separa escopo 26. Sem competição só aceita global 25. Com competição usa DE9CC0 não estrito. |

Os dois métodos virtuais estão nas tabelas 015AB414 e 015EA0D4. CB53B0 chama D20330, que procura o ponteiro exato e em D2039F despacha +0x0C sobre o vetor com índice, 1, 1. Quando os conjuntos em +20, +32, +0 e +4 ficam vazios, D21360 permite devolver o bloco ao pool via F56250 e zerar Player+48. Distinguir expiração, saída da lista e liberação do bloco. Uma captura isolada não data o destrutor. Não foi demonstrada varredura diária universal nem passagem por 540940 em todo salvamento.

## Contexto de liga

DEE640 consulta virtual +0x68(1) quando há competição. COMP simples usa A1C3C0, falso. No perfil ACTUAL_COMP, D6D380 aceita se int16 em +240 difere de -3. Essa diferença pode reduzir as oportunidades de limpeza em competições sem simulação. Não classifica sozinha uma liga como jogável. Team+84 indica a liga atual, que pode diferir da competição consultada. O caminho especial 26 tem filtros próprios.

## Agregação

CB5330 chama D201F0 em CB538F. Para entrada não nula, percorre todos os elementos. Compara escopo +32 e os resultados dos resolvedores D030E0 (1), D03130 (15) e D03100 (5, 6, 10). Sem comparação D03150 para 20. Não exige igualdade de +8, motivo, data, +33, partida ou +40. Em contexto igual, se ambos os totais são positivos, soma em +9 (D202C3, byte). Senão, se o prazo antigo é positivo e o novo diferente de zero, soma em +12 (D202E0, palavra, inclusive -1). Mantém início, cumpridas e demais metadados. A soma pode atingir vários registros. Sem soma, inclui a entrada. AL indica ausência de contexto igual, mesmo quando um contexto igual não permitiu somar. project_merge reproduz a aritmética com truncamento e exige comparação de referências resolvidas na mesma sessão quando necessária.

## Coletas de 2007

| Data | Registros | Prazo vigente | Saldo positivo | Expirados |
|---|---:|---:|---:|---:|
| 08/03 | 59 | 14 | 45 | 0 |
| 14/03 | 68 | 14 | 54 | 0 |
| 14/05 | 54 | 13 | 40 | 1 |

Rybka 5323582, Dinamo Kiev 1885, global 25 desde 01/08/2006 por 252 dias. Fim inclusivo 10/04. Presente em 11/04 (amostra de três) e 14/05. Sem impedimento por este registro. A permanência é compatível com limpeza condicional. Falta observar a liga e o chamador efetivamente percorrido.

Misomar 2001652 (24/02) e Daniel 1394641659 (11/03) mantêm início, escopo 6, índice 189, regra 13 e motivo 2. De 14/03 a 14/05 passaram de total/cumpridas 1/0 para 2/1. Uma soma e um cumprimento explicam o saldo 1. Não identificam o lance, a ordem, a identidade física do objeto ou decisão de tribunal. Em maio há seis cumprimentos parciais e 15 inícios padrão entre 40 por jogos.

## Uso

PlayerDisciplineAvailability.from_id(source, index, player_id) usa a leitura protegida da 52395. from_snapshot aceita PlayerSuspensionSnapshot da mesma data. present indica lista não vazia, active agrega prazo ou saldo, blocked agrega impedimento disciplinar na competição. None representa evidência insuficiente. Uma decisão positiva prevalece sobre desconhecidas. Sem contexto uma pena vigente não determina impedimento. A data padrão de 1900 não impede avaliar saldo por partidas. Contadores inconsistentes ficam indeterminados. Falha de leitura se propaga.

Para consultar uma competição, forneça competition_id, gate (resultado de +0x68) e facts, função que recebe cada suspensão e devolve FixtureFacts da competição e equipe na data da captura, incluindo a existência da regra daquele registro. O ID identifica a consulta, não resolve os fatos automaticamente. O escopo 26 por prazo usa o caminho separado. Pressupõe gestor disponível. Não prevê escalabilidade, lesões, recursos futuros ou jogos ainda não processados.

Execute python -m tools.ban_audit arquivo.json --live para verificar as ligas dos registros por prazo e controles na mesma data. Com vários arquivos, apenas o último é usado ao vivo. A opção --save cria arquivo novo. Para medir remoção, repetir suspension_probe antes e depois do vencimento, da consulta de escalação e da recarga, mantendo uma cópia por etapa. Registrar a configuração de simulação separadamente.

## Limpeza sob demanda e consulta de interface

Executável 52395, SHA-256 157f484be2ead4ab27006d1002c2c666a7228197b88b14c8d026e76f31b1d62d. Endereços virtuais preferenciais. Desmontagem x86 e RTTI MSVC. As tabelas 015AB414 (ACTUAL_PLAYER) e 015EA0D4 (ACTUAL_PLAYER_AND_NON_PLAYER) apontam ambas para DEE640 em +0xEC, DEA9D0 em +0xF4 e DB4E90 em +0x130.

### Consulta de estado

PLAYER_STATUS_BUTTON em 6BA540 chama 7735E0 que solicita Psty (50737479) em 773603. A variante 6BA940 consulta a mesma chave em 6BA9EA. As chamadas +0xEC em 6BA7B6 e 6BAB30 têm o botão como receptor e não recebem os cinco argumentos de Player. Não contá-las como chamadas disciplinares.

No produtor da propriedade, A78B2D seleciona A79ABE. A79AD3 chama A72390 com contexto obtido por C927E0 e C927B0. Sem equipe explícita, A72400 tenta +0x108. A72500 pode obter uma partida em A72513. Modos de interface podem zerá-la em A72442. Sem partida o salto A7245E pula a consulta. Com partida, A7247A despacha +0x130 com equipe, data global, partida, zero, saída do motivo e zero. Há outros chamadores de A72390 em 433FF2, 436469, 438ECA, 4531EB, 4584B8, 6D10A6 e A793F8. A leitura de uma propriedade já em cache não prova nova execução do produtor.

DB4E90 verifica Competition em Fixture+8. DB4EFC chama +0x68(0). Se falso, devolve sucesso antes das verificações. Com competição presente e filtro aceito, DB4F6B chama +0xEC com autorização de limpeza e eventual sequência. Se verdadeiro, devolve falha com motivo 5. Caso contrário, DB4FA1 chama +0xF4 e pode devolver falha com motivo 19. O salto A72497 usa A73C98[(motivo-1)] e converte 5 em 0x8000 (A7254B) e 19 em 0x4000 (A725C4). Outros testes podem alterar a máscara final. Não confundir esses motivos internos com os códigos de cartão.

| Chamada | Efeito potencial na lista original |
|---|---|
| 40DBD3 e 40E374 | Assinatura compatível com +0xEC, quinto argumento zero. Ignora vencidos sem pedir baixa. |
| 80E4CD, 892FD7, 8A1A83, DA5885, DDCA75 | Assinatura de +0xEC, sem sequência e com autorização. A competição fornecida ainda precisa passar em +0x68(1). |
| A834FD e DE1783 | +0xEC com competição nula e limpeza habilitada. Não há o filtro da liga. |
| DB4F6B | Quando há sequência, o desconto projetado ocorre em cópias. Sem sequência, pode limpar o original. |
| DB4FA1 | +0xF4 verifica prazos de escopo 26 com gestor, independentemente da opção de +0xEC. |

A lista identifica pontos por assinatura e fluxo estático. Despachos indiretos dependem do receptor. Em DEE640 o teste DEE92F e a possível remoção DEE946 **precedem** a exclusão de 26 em DEE94D. Logo, o escopo de Jevric não identifica sozinho o chamador. Em COMP simples A1C3C0 rejeita inclusive o filtro externo. No perfil D6D380, +0x68(0) aceita mesmo com +240 igual a -3, enquanto +0x68(1) rejeita nesse caso. A competição de uma partida não precisa ser a liga atual do clube.

### Destruição

CB53B0 chama D20330, que compara ponteiros em D20362. Em caso de ausência segue para diagnóstico D20384. Em caso de igualdade chama o método +0x0C de DEL_ARRAY<PLAYER_BAN*,signed char> (015E9884) com índice, 1, 1. 9226D0 chama +0x34 em 9226EE. F4E8F0 invoca a primeira virtual com argumento 1 e zera o slot. 015CAEFC usa o ajuste de -4 em D033C0 e 015CAF08 chega diretamente a D03490. D02ED0 destrói a referência opcional +36 via virtual zero com argumento 1 e restaura tabelas de base. O bit 0 habilita F47700, salto para 011304E4. Depois 922750 desloca os elementos seguintes preservando a ordem e 922769 decrementa a contagem. O vetor temporário 01601C4C usa os mesmos métodos sobre cópias.

A destruição do bloco auxiliar é separada. CB53C5 verifica as duas contagens e os campos iniciais. Se tudo vazio, chama D21360, 7CB290 e F56250, depois zera Player+48 em CB53FA. Uma lista vazia não prova liberação do bloco. O leitor continua recusando bloco ausente ou instável. Também existem chamadas de baixa em DEBCBD (ramo de código 1) e DEC683 (percurso reverso em massa). Não atribuí-las à tela sem evidência.

### Experimento de 01/06/2007

Jevric 7200117, slots 3920/5746, equipe 1097, escopo 26, início 01/08/2006, 303 dias, último dia 31/05. Os quatro controles coincidiram antes de salvar, após salvar e após recarregar. O registro expirado estava presente nas três leituras. A primeira leitura após abrir a ficha encontrou lista vazia, assim como a leitura posterior do elenco e a de 02/06. O experimento localiza o intervalo da baixa. Não identifica qual função executou, nem mede o instante de liberação. O caminho 540940 aparece via 50FD74 em INTERNATIONAL_PLAYER_RC_HELPER e via 4CE294 em outro fluxo. A emissão de dados nesse caminho não demonstra limpeza obrigatória no save comum.

### API e repetição

PlayerDisciplineAvailability.expired_count conta prazos vencidos ainda na lista. Para o percurso com partida e competição informe fixture_gate para +0x68(0) e gate para +0x68(1). Omitir fixture_gate mantém o modelo individual anterior. BanDecision.status_mask representa a contribuição isolada no ramo de interface. cleanup_if_visited(0xEC, manager=True, remove=True, competition_gate=False) retorna falso. Para um item vencido de escopo 26, cleanup_if_visited(0xF4, manager=True) retorna verdadeiro se alcançado. competition_gate=None representa ausência de competição nesse método. A projeção não simula interrupções por elementos anteriores nem executa métodos nativos.

Com o save anterior à abertura, execute python -m tools.ban_timeline --player 7200117 --save perfil.jsonl. Mantenha a data fixa. Espere present=true e expired=1. Anote o tempo de cada ação. Separe espera, busca, abertura e elenco. Em novas recargas, reinicie o monitor com nomes diferentes para controle sem navegação e elenco primeiro. Uma falha de leitura gera erro, nunca uma baixa. previous_valid_s e end_s delimitam observações em segundos relativos. events inclui o estado inicial. A amostragem pode perder transições rápidas e não captura a pilha nativa.

### Mudança dos vetores durante a navegação

Em 01/06, a execução do perfil mostrou a pena vencida no início e 73 rejeições entre 18,951 e 37,031 segundos antes da interrupção. Snapshot.validate detectou ponteiro ou tamanho divergente. Não há identificação da lista na versão original, nem evidência de remoção nessa execução.

ban_timeline compara os cabeçalhos antes da leitura e reconstrói o índice ao detectar alteração. Confere build, data, ID, endereço, slot, categoria e papel do jogador e revalida após a captura. Não recarregue o jogo. A reconstrução pode ampliar o intervalo de observação. header_changes identifica vetor, contagem anterior e atual e mudança de endereço. Uma recuperação sem alteração da lista disciplinar gera diagnóstico sem aumentar events. O resumo registra rebuilds e last_valid_s. O monitor encerra com stopped se houver troca de identidade, mudança de data, oito falhas consecutivas, limite de cinco reconstruções excedido ou interrupção. Nenhuma falha equivale a lista vazia.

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

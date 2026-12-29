# Abertura do clube e consulta disciplinar na 52395

## O que as capturas demonstram

Em 01/06/2007, o controle de perfil teve 476 amostras e um estado. A consulta independente encontrou Jevric 7200117, Player 3920, Person 5746, clube e equipe 1097, escopo 26, último dia 31/05, 303 dias. O monitor de elenco observou 714 leituras válidas, zero rejeições e nenhuma reconstrução do índice. O último término de leitura com registro ocorreu em 32,808007 s. A primeira leitura sem ele começou em 33,058410 s e terminou em 33,059931 s. A diferença entre os términos foi de 251,924 ms. Não é a duração do destrutor. O primeiro log não contém o instante inicial da última leitura positiva nem um marcador do clique. A ação relatada foi abrir o Maccabi Tel-Aviv.

A vigência ficou falsa antes e depois. A ausência na lista não permite observar diretamente a liberação do bloco nem distinguir painel, atualização assíncrona e consulta de outro componente.

## Classes de interface

Verificação reproduzível com python -m tools.club_ban_probe --exe caminho_do_fm.exe. O verificador exige SHA-256 da imagem estudada, valida o descritor de tipo e os deslocamentos dos quatro Complete Object Locators por classe e confere as duas vtables de Player. Endereços e deslocamentos virtuais abaixo em hexadecimal.

| Classe | Vtable | Base imediata |
|---|---|---|
| TEAM_PANEL | 015714F4 | CONTAINER |
| TEAM_SQUAD_PANEL | 01572524 | PERSON_LIST_PANEL |
| TEAM_SQUAD_INFO_PANEL | 0157233C | CONTAINER |
| TEAM_SELECTION_PANEL | 01521CFC | CONTAINER |
| TEAM_INFORMATION_PANEL | 01570164 | CONTAINER |
| TEAM_FIXTURES_PANEL | 0156FFFC | CONTAINER |
| PERSON_LIST_PANEL | 01564F94 | CONTAINER |
| PERSON_LIST_TABLE | 0156624C | TABLE |
| PLAYER_STATUS_BUTTON | 0150AFDC | LABELLED_BUTTON |

As fábricas CLASS_INFO_TEMPLATE em 49D950 e 49E0D0 chamam 9D79C0 e 9E1550 em 49D990 e 49E110. TEAM_PANEL instala a tabela em 9D79F9 e usa a chave file com o recurso team panel. TEAM_SQUAD_PANEL inicializa PERSON_LIST_PANEL em 9E1570 via 990A20, instala a tabela em 9E1578 e associa team squad em 9E15C4..9E15F1. O membro +A8 inicia nulo. O método +4C em 9DFCD0 chama a base 990920 e pode encaminhar ao virtual +24 do membro. O método +104 em 9E06A0 consulta +54 desse membro quando disponível e chama a base 990DB0 em 9E0739. O destrutor 9DFC50 libera o membro e chama 98F910. Não há prova de que +A8 seja Team ou o vetor esportivo.

## Elenco e estado

No modelo de dados, Club+0x68 e +0x6C dão o vetor e quantidade de equipes. Team+0x38 deve retornar ao clube. Team+0x3C é a categoria. Team+0xB4 e +0xB8 dão o vetor de jogadores e quantidade. A sonda revalida índice, dono, marcador e slot e exige exatamente uma ocorrência da base esportiva. A posição observada no vetor não determina a posição após filtros da tela.

Há outro caminho para A72390 além de Psty. Em 747640..747680, 23 referências de quatro bytes passam por C21650 e 6D1E20 para entradas com passo 0x80. É uma estrutura de seleção e não um limite do elenco. 6D1E20 armazena a referência em +08. A consulta em 6D1EA4 depende de 01B1EDE4 e do argumento testado em 6D1E8F. 6D12D0 consulta +298, testa a referência e pode chamar 6D1010 em 6D144A. Outra chamada ocorre em 727489. Em 6D109A há conversão dinâmica para TEAM. 6D10A6 chama A72390, guarda EAX e EDX em +50/+54 e o resultado de CBEA20 em +4C. Não foi demonstrado que a tela inicial do clube execute o laço de 23 posições.

No caminho de Psty, A79AD3 também chama A72390. A ausência de partida pode pular A7247A. As duas classes de jogador têm +130 = DB4E90, +EC = DEE640 e +F4 = DEA9D0. DB4EFC testa Competition+68(0) da partida. Se falso, não chega aos dois testes. DB4F6B solicita +EC com limpeza e DB4FA1 chama +F4 se o primeiro não bloqueou. A liga simples de Jevric não explica sozinha esse percurso. Outras possibilidades incluem outra competição ou +EC sem competição em A834FD ou DE1783. DEE946 pode remover antes do filtro de escopo 26. DEAA60 remove por prazo no escopo 26. Ver discipline-availability-52395.md para a cadeia de destruição. Não se executam rotinas nativas pelo leitor.

## Repetição controlada

Use a cópia anterior à baixa e mantenha a data. Execute python -m tools.club_ban_probe --save ensaio.jsonl. A ferramenta espera Enter antes de cada ação. Só execute a ação ao aparecer action. Aguarde o próximo aviso antes de prosseguir. Se a tela padrão já for o elenco, anote isso. O teste para após a primeira mudança confirmada. Em nova carga, use --steps controle clube para abrir por um link já disponível, sem pesquisa. Para isolar a pesquisa use --steps controle busca. Não recarregue dentro do monitor.

As varreduras usam GameMemory.blocks, abaixo de 0x1F000000. Cada candidato requer as tabelas em +0, +10, +14 e +18. Os valores added e gone representam diferenças de endereços entre varreduras na mesma sessão. Objetos em cache, memória reutilizada e instâncias invisíveis impedem concluir visibilidade a partir dessas diferenças. O teste não grava conteúdo bruto. As varreduras são separadas da amostragem de 200 ms mais o custo de leitura. Uma mudança durante a varredura ou antes do sinal é inconclusiva. A leitura não captura a pilha de execução. Os testes sintéticos repetem a sequência observada, sem simular a interface.

## Segunda execução em 01/06/2007

Quatro etapas com 149 leituras cada, zero erros e nenhuma baixa. Na busca apareceu uma assinatura adicional de TEAM_INFORMATION_PANEL. Na abertura do clube o vetor passou de 3 para 23 entradas, mantendo Jevric no slot 1. Houve uma reconstrução do índice e mais 23 PLAYER_STATUS_BUTTON, 15 TEAM_SQUAD_PANEL, 1 TEAM_SQUAD_INFO_PANEL, 5 TEAM_FIXTURES_PANEL e 3 PERSON_LIST_TABLE. O elenco não apresentou mudança posterior. A criação aparente desses componentes não permite prever a remoção. A diferença de 20 é líquida. Não há prova de que sejam todos virtuais ou de que houve 20 inclusões sem saídas.

A sonda agora emite header_changes, classes e members. roster_delta compara multiconjuntos por classe e ID dentro da etapa e exclui itens sem identidade comprovada. Para virtual exige assinatura da base, cinco tabelas Person, equipe, slot único e ID válido. Não lê nome nem aciona criação de cópia. Para confirmar a composição atual sem recarregar, use --steps controle. Para comparar entradas e saídas, volte à cópia anterior à abertura e repita as etapas. Um cabeçalho alterado não prova o que iniciou a atualização.

## Diagnóstico do slot 22

A coleta de controle encontrou três indexados, 19 virtuais de IDs 2000011299 a 2000011317 e o marcador 015B0E64 no slot 22. A versão anterior excluía incondicionalmente a última posição de Person. O slot de Team é independente do índice de Person. A causa permanece aberta até a nova leitura.

Com o elenco expandido, use python -m tools.club_ban_probe --roster-only --save jevric_slot22.json. O arquivo contém o elenco completo. A saída mostra o resumo e o slot alvo ou divergências. A categoria virtual_tail exige a mesma assinatura, vínculo com Team, ID válido e ocorrência única com ponteiro relido que virtual. Diferencia apenas a posição terminal do vetor Person. Não altera a política do índice geral. raw_id é diagnóstico, nunca uma extrapolação da sequência. Se failed não estiver vazio a identidade permanece sem resolução.

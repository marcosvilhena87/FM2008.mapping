# Revisão das 59 funcionalidades

Gerada por `python -m tools.completude --gerar`. Veja o [plano](completude.md).

A classe histórica descreve o teste principal. A rota considera também a sessão e os lotes. Planos compostos exigem integrar a prévia aos campos aceitos. Nenhuma rota prova persistência em disco.

| Rota | Itens |
|---|---:|
| Consulta e navegação | 14 |
| Janela | 2 |
| Configuração | 2 |
| Plano por painel | 12 |
| Plano parcial ou composto | 7 |
| Só via lote ou cópia para parte dos dados | 8 |
| Lote dedicado | 4 |
| Prévia sem plano próprio | 10 |

Builds previstas: 8.0/44497, 8.0.1/48774, 8.0.2/52395, 8.0.2/52512.

Dos 21 nós distintos, 10 despacham planos individuais. Os demais podem servir à leitura, seleção ou operação coletiva.

Sem despacho individual: cloneCenter, clubAffiliations, clubPlayers, playerAndStaffRelations, playerContract, playerRelations, playerStaffPrefMoves, playersPrefMoves, staffContract, staffDetails, staffRelations.

Ordem possível pelas dependências declaradas, sem impor prioridade entre itens independentes.

1. 002, 022, 025, 026
2. 001, 023, 024
3. 003, 015, 027
4. 004, 009, 016, 017, 018, 019
5. 005, 006, 010, 020, 028, 029, 030, 031, 033, 034, 035, 057
6. 007, 008, 011, 012, 013, 021, 032, 036, 037, 038, 048, 049, 050, 052, 056, 058
7. 014, 039, 040, 041, 042, 043, 044, 051, 053, 054, 059
8. 045, 047, 055
9. 046

As contagens abaixo incluem apenas chamadas diretas aos RIDs 602–605 nos métodos citados. O mesmo método pode atender a várias funções. Zero não exclui chamadas indiretas. O teste indicado é uma âncora, não prova de todos os critérios.

## FM-001 · Carregamento

**consulta** · Consulta e navegação · Dependências FM-002

- Original — 132 frmMain.btnLoad_Click, 585 ScanFunctions.loadFMProcess, 137 frmMain.ScanFunctions_ScanProgressCompleted, 584 ScanFunctions.listProcesses, 586 ScanFunctions.startLoadingPersons, 587 ScanFunctions.startLoadingPlayers, 590 ScanFunctions.startLoadingTeams, 591 ScanFunctions.startLoadingLeagues, 607 ScanFunctions.startLoadingTeams_ScanCompleted, 608 ScanFunctions.startLoadingLeagues_ScanCompleted, 609 ScanFunctions.startLoadingPersons_ScanCompleted, 1176 Persons.listAllStaffIds. Chamadas diretas de escrita no recorte: 0.
- Atual — [`select_pid`](../src/fm2008/windows.py) · [`test_process`](../tests/test_loader.py)
- Revisão — A janela com --jogo carrega antes de abrir. Faltam comando de carga e recarga visíveis.
- Aceite — Comparar jogo fechado, dois processos e recarga sem manter ponteiros

## FM-002 · Versão

**consulta** · Consulta e navegação · Dependências -

- Original — 960 GameSetup.SetGameVersion. Chamadas diretas de escrita no recorte: 0.
- Atual — [`identify`](../src/fm2008/loader.py) · [`test_version`](../tests/test_loader.py)
- Revisão — Versão desconhecida é recusada. Preservar a recusa e documentar o fallback original.
- Aceite — Reconhecer quatro assinaturas e bloquear a quinta

## FM-003 · Pesquisa principal

**consulta** · Consulta e navegação · Dependências FM-001

- Original — 89 frmMain.btnSearch_Click, 94 frmMain.searchByID, 95 frmMain.searchByName, 104 frmMain.searchStaffBy, 106 frmMain.searchPlayers, 107 frmMain.searchClubs, 764 Players.checkNamesMatchingAtIndex, 770 Players.getCompareNameAtPtr, 774 Players.searchPlayerById, 775 Players.searchPlayerByName, 982 Clubs.searchTeamByName, 984 Clubs.searchTeamByID, 997 Teams.getClubIdAtIndex, 1184 Persons.searchCoachById, 1185 Persons.searchStaffByName. Chamadas diretas de escrita no recorte: 0.
- Atual — [`Index.search`](../src/fm2008/search.py) · [`test_prefix_and_homonyms`](../tests/test_search.py)
- Revisão — Prefixo literal normalizado difere de expressão. Definir compatibilidade para metacaracteres.
- Aceite — Comparar IDs, homônimos, acentos e metacaracteres por categoria

## FM-004 · Identificação do jogador

**consulta** · Consulta e navegação · Dependências FM-003

- Original — 422 personInformation.load, 423 personInformation.save, 723 Player.get_PlayerID, 735 Player.get_FirsName, 737 Player.get_SecondName, 739 Player.get_CommonName, 744 Player..ctor, 745 Player..ctor, 746 Player..ctor, 747 Player.loadPlayer, 748 Player.reloadPlayerNames, 787 Players.checkIfPtrIsPlayer. Chamadas diretas de escrita no recorte: 0.
- Atual — [`Player.from_id`](../src/fm2008/player.py) · [`test_all_builds_and_roles`](../tests/test_player.py)
- Revisão — A sessão abre a ficha por entidade. Faltam seleção visual e indicação do papel híbrido.
- Aceite — Distinguir ID, slot e endereço em jogador comum e híbrido

## FM-005 · Goleiros e posições

**prévia** · Plano por painel · Dependências FM-004

- Original — 394 playersPositions.load, 395 playersPositions.save, 1133 playersAttributes.load, 784 Players.getStaffPlayerAttributesAndPositions, 785 Players.getPlayerAttributesAndPositions, 843 Positions..ctor, 844 Positions.loadPositions, 957 PlayerAttributes..ctor, 958 PlayerAttributes.loadAttributes, 792 Positions.get_NewPosAtcMidRight, 841 Positions.set_PosGK, 842 Positions..ctor, 845 Positions.savePositions. Chamadas diretas de escrita no recorte: 25.
- Atual — [`Positions`](../src/fm2008/positions.py) · [`test_four_builds`](../tests/test_positions.py)
- Revisão — Posições e atributos gravam em painéis distintos. Falta reunir goleiro e posições na mesma vista.
- Aceite — Reabrir ficha e conferir goleiro, lados e posição livre

## FM-006 · Movimentos preferidos

**prévia** · Só via lote ou cópia para parte dos dados · Dependências FM-004

- Original — 17 playersPrefMoves.fillPrefMoves, 19 playersPrefMoves.load, 20 playersPrefMoves.save. Chamadas diretas de escrita no recorte: 0.
- Atual — [`PreferredMoves.with_move`](../src/fm2008/preferred_moves.py) · [`test_all_bits`](../tests/test_preferred_moves.py)
- Revisão — A máscara individual é prévia. A cópia extra em lote não substitui a edição de um bit.
- Aceite — Alternar cada bit sem tocar nos demais blocos

## FM-007 · Contrato

**prévia** · Prévia sem plano próprio · Dependências FM-004 FM-010 FM-027

- Original — 279 contractsInformation.load, 281 contractsInformation.save, 357 Contract.saveContract, 356 Contract.loadContract, 365 Contracts.loadOffsets_8_0_2v2, 366 Contracts.initContracts, 367 Contracts.getDirectContractPlayerPtr, 747 Player.loadPlayer, 1181 Persons.getDirectContractCoachPtr, 1232 Coach.loadCoach. Chamadas diretas de escrita no recorte: 12.
- Atual — [`Contract`](../src/fm2008/contracts.py) · [`test_builds`](../tests/test_contracts.py)
- Revisão — Não há painel gravável de contrato. Validar titularidade e campos opcionais antes de editar.
- Aceite — Conferir vínculo, datas e ausência de contrato

## FM-008 · Relações

**prévia** · Prévia sem plano próprio · Dependências FM-004 FM-010

- Original — 553 relation.load, 557 relation.save, 1155 relations.save. Chamadas diretas de escrita no recorte: 0.
- Atual — [`Relations`](../src/fm2008/relations.py) · [`test_four_builds`](../tests/test_relations.py)
- Revisão — Não há painel gravável de relações. Preservar ordem e tamanho do vetor ao trocar o alvo.
- Aceite — Editar uma relação sem modificar ordem ou registros vizinhos

## FM-009 · Nações

**prévia** · Plano por painel · Dependências FM-003

- Original — 1161 nationsInformation.load, 1162 nationsInformation.save, 541 NationInformation.saveNationInfo, 504 Nations.loadNationsOffsets_8_0_2v2, 505 Nations.getNationsListsOffset, 507 Nations.getNationIdAtIndex, 509 Nations.getNationNameAtPtr, 513 Nations.searchNationByName, 514 Nations.searchNationByID, 515 Nations.getNationIndexByPtr, 487 searchForm.searchNationsByID, 984 Clubs.searchTeamByID, 518 Nation..ctor, 519 Nation.loadNation, 540 NationInformation.loadNationInfo, 1004 Teams.isTeamANation. Chamadas diretas de escrita no recorte: 6.
- Atual — [`NationSnapshot`](../src/fm2008/nation.py) · [`test_four_builds`](../tests/test_nation.py)
- Revisão — A árvore da API inclui nação e elenco. Falta distinguir seleção e clube na tela.
- Aceite — Distinguir país, seleção e clube com identificadores coincidentes

## FM-010 · Clubes

**prévia** · Plano por painel · Dependências FM-003 FM-009

- Original — 577 clubInformation.load, 578 clubInformation.save, 1054 Club.saveClubInfo, 967 Clubs.loadClubsOffsets_8_0_2v2, 982 Clubs.searchTeamByName, 984 Clubs.searchTeamByID, 997 Teams.getClubIdAtIndex, 1052 Club..ctor, 1053 Club.loadClubInfo. Chamadas diretas de escrita no recorte: 10.
- Atual — [`ClubSnapshot`](../src/fm2008/club.py) · [`test_four_builds`](../tests/test_club.py)
- Revisão — Detalhes do clube despacham três painéis. Falta exibir o escopo de cada confirmação.
- Aceite — Distinguir clube, reservas e seleção e testar proprietário inválido

## FM-011 · Filiações

**prévia** · Prévia sem plano próprio · Dependências FM-010 FM-018

- Original — 216 clubsAffiliations.load, 217 clubsAffiliations.save, 228 clubsAffiliations.btnSearchMainClub_Click, 229 clubsAffiliations.btnSearchOtherClub_Click, 1056 Affiliations.loadAffiliations, 1059 Affiliation.loadAffiliation. Chamadas diretas de escrita no recorte: 0.
- Atual — [`ClubLink.select`](../src/fm2008/club.py) · [`test_previews`](../tests/test_club.py)
- Revisão — Seleção local sem diálogo ou gravação do vínculo. Impedir autorreferência e duplicação.
- Aceite — Confirmar ou cancelar matriz e afiliado sem autorreferência

## FM-012 · Ajustes de atributos

**prévia** · Plano parcial ou composto · Dependências FM-035

- Original — 1122 playersAttributes.incPlayerAttributes, 1131 playersAttributes.btnPlayerIncOne_Click, 1132 playersAttributes.btnPlayerDecOne_Click, 1117 playersAttributes.txt_validatedEvent, 1121 playersAttributes.changePlayerAttributes. Chamadas diretas de escrita no recorte: 0.
- Atual — [`PlayerAttributes.adjust`](../src/fm2008/player_attributes.py) · [`test_steps`](../tests/test_player_attributes.py)
- Revisão — Escala já persistida. Ligar ajustes à prévia de atributos e testar saturação e resíduos.
- Aceite — Verificar limites e repetição nas duas escalas

## FM-013 · Perfis de jogador

**prévia** · Plano parcial ou composto · Dependências FM-035 FM-029

- Original — 1123 playersAttributes.btnPlayerLegend_Click, 1124 playersAttributes.changeCAandPA, 1130 playersAttributes.btnPlayerVeryPoor_Click, 1121 playersAttributes.changePlayerAttributes, 1125 playersAttributes.btnPlayerWClass_Click, 1126 playersAttributes.btnPlayerInter_Click, 1127 playersAttributes.btnPlayerPro_Click, 1128 playersAttributes.btnPlayerAverage_Click, 1129 playersAttributes.btnPlayerPoor_Click, 1134 playersAttributes.save. Chamadas diretas de escrita no recorte: 0.
- Atual — [`PlayerAttributes.profile`](../src/fm2008/player_attributes.py) · [`test_profiles`](../tests/test_player_attributes.py)
- Revisão — Atributos e CA/PA têm planos distintos. Definir quais efeitos temporários do perfil confirmar.
- Aceite — Conferir cada perfil e documentar quais campos persistem

## FM-014 · Insatisfação

**prévia** · Só via lote ou cópia para parte dos dados · Dependências FM-007

- Original — 269 contractsInformation.fillUnhappyCheckList, 275 contractsInformation.btnClearUnhappy_Click, 276 contractsInformation.btnSetAllUnhappy_Click, 271 contractsInformation.getUnhappyCksValue, 272 contractsInformation.setUnhappyCksValue, 274 contractsInformation.BitArrayToByteArray, 281 contractsInformation.save. Chamadas diretas de escrita no recorte: 0.
- Atual — [`Contract.with_reasons`](../src/fm2008/contracts.py) · [`test_flags`](../tests/test_contracts.py)
- Revisão — Motivos individuais sem painel de contrato. Inspirar em lote não substitui seleção bit a bit.
- Aceite — Marcar e limpar preservando bits desconhecidos

## FM-015 · Progresso e erros

**consulta** · Consulta e navegação · Dependências FM-001

- Original — 133 frmMain.ScanFunctions_ScanProgressChanged, 134 frmMain.initLoadingBar, 135 frmMain.finishLoadingBar, 136 frmMain.scanProgressBarDisable, 137 frmMain.ScanFunctions_ScanProgressCompleted, 583 ScanFunctions.initVars, 611 ScanFunctions.incZonesLoaded. Chamadas diretas de escrita no recorte: 0.
- Atual — [`load`](../src/fm2008/loader.py) · [`test_four_builds`](../tests/test_loader.py)
- Revisão — A CLI emite progresso. A janela abre após a carga e não exibe progresso ou erro recuperável.
- Aceite — Interromper carga parcial e conferir erro, progresso e recuperação

## FM-016 · Salvar painel

**parcial** · Plano por painel · Dependências FM-001 FM-015

- Original — 131 frmMain.btnSave_Click, 5 commonUserControl.save. Chamadas diretas de escrita no recorte: 0.
- Atual — [`EditSession.save`](../src/fm2008/editing.py) · [`test_every_allowed_field_in_four_builds`](../tests/test_editing.py)
- Revisão — A seção resolve o painel na API. Falta expor a recuperação parcial na tela e confirmar persistência em disco.
- Aceite — Simular erro intermediário, impedir sucesso falso e conferir releitura

## FM-017 · Selecionar e limpar resultados

**consulta** · Consulta e navegação · Dependências FM-003

- Original — 108 frmMain.listSearchResult_SelectedIndexChanged, 166 frmMain.btnClearList_Click, 167 frmMain.listItems_SelectedIndexChanged. Chamadas diretas de escrita no recorte: 0.
- Atual — [`EditorSession.add`](../src/fm2008/session.py) · [`test_shared_list`](../tests/test_session.py)
- Revisão — Lista compartilhada na sessão sem controle gráfico para adicionar, selecionar ou limpar.
- Aceite — Adicionar A e B, reabrir A e limpar ambas as listas

## FM-018 · Seletor auxiliar

**consulta** · Consulta e navegação · Dependências FM-003

- Original — 484 searchForm.btnSearch_Click, 485 searchForm.searchByName, 486 searchForm.searchByID, 495 searchForm.btnOK_Click, 496 searchForm.btnReject_Click, 513 Nations.searchNationByName, 514 Nations.searchNationByID, 777 Players.searchPlayerFirstName, 778 Players.searchPlayerLastName, 779 Players.searchPlayerCommonName. Chamadas diretas de escrita no recorte: 0.
- Atual — [`Selection`](../src/fm2008/search.py) · [`test_selection`](../tests/test_search.py)
- Revisão — Seletor de API sem diálogo modal. Revalidar o alvo na confirmação após mudança do índice.
- Aceite — Cancelar sem alterar alvo e confirmar um homônimo por identidade

## FM-019 · Objeto atual do jogo

**consulta** · Consulta e navegação · Dependências FM-003

- Original — 169 frmMain.btnCurrentPerson_Click, 1098 Common.getCurrentScreenID, 297 Leagues.getLeagueIndexByPtr, 515 Nations.getNationIndexByPtr, 773 Players.getPlayerIndexByPlayerUsedPtr, 781 Players.getPlayerPtrUsedAtIndex, 1003 Teams.getTeamIndexByTeamPtr, 1005 Teams.getTeamTypeAtIndex. Chamadas diretas de escrita no recorte: 0.
- Atual — [`EditorSession.open_current`](../src/fm2008/session.py) · [`test_current_team_context`](../tests/test_session.py)
- Revisão — Tela atual resolvida pela sessão sem botão ou feedback de referência inválida.
- Aceite — Resolver mudança de tela, referência nula e tipo desconhecido

## FM-020 · Árvore e navegação

**parcial** · Consulta e navegação · Dependências FM-017 FM-019

- Original — 109 frmMain.mantainCurrentScreen, 110 frmMain.fillTreeView, 116 frmMain.treeView_AfterSelect, 170 frmMain.btnNextNode_Click, 171 frmMain.btnPrevNode_Click. Chamadas diretas de escrita no recorte: 0.
- Atual — [`EditorSession.step`](../src/fm2008/session.py) · [`test_history`](../tests/test_session.py)
- Revisão — Nós e histórico sem árvore gráfica. Desabilitar ações que não têm painel de edição.
- Aceite — Testar anterior, próximo, extremos e invalidação após recarga

## FM-021 · Links de contexto

**parcial** · Consulta e navegação · Dependências FM-020 FM-009 FM-010

- Original — 1090 Common.setTopPanelClickable, 1091 Common.setNationClickable, 1092 Common.setClubClickable. Chamadas diretas de escrita no recorte: 0.
- Atual — [`EditorSession.follow`](../src/fm2008/session.py) · [`test_links`](../tests/test_session.py)
- Revisão — Destinos resolvidos sem cabeçalho clicável. Não oferecer vínculo ambíguo.
- Aceite — Abrir vínculos válidos e desabilitar destino ausente

## FM-022 · Janela e bandeja

**parcial** · Janela · Dependências -

- Original — 138 frmMain.frmMain_MouseMove, 142 frmMain.picClose_Click, 147 frmMain.picMinimize_Click, 165 frmMain.trayIcon_MouseDoubleClick. Chamadas diretas de escrita no recorte: 0.
- Atual — [`Desktop.restore`](../src/fm2008/desktop.py) · [`test_window`](../tests/test_desktop.py)
- Revisão — Teste nativo cobre mensagem e destruição. Conferir foco e ícone visível após reinício do Explorer.
- Aceite — Minimizar restaurar e fechar sem sessão residual

## FM-023 · Página ajuda e erros

**parcial** · Janela · Dependências FM-022

- Original — 172 frmMain.btnHomePage_Click, 173 frmMain.btnHelp_Click, 174 frmMain.btnBugReport_Click. Chamadas diretas de escrita no recorte: 0.
- Atual — [`Desktop.navigate`](../src/fm2008/desktop.py) · [`test_links`](../tests/test_desktop.py)
- Revisão — URLs originais com confirmação e aviso de falha. Aceite pelo navegador não prova destino ativo.
- Aceite — Simular confirmação cancelamento e falha sem acesso automático

## FM-024 · Idioma

**parcial** · Configuração · Dependências FM-025

- Original — 66 frmOptions.loadAllLangNames, 115 frmMain.loadLanguage, 168 frmMain.btnOptions_Click. Chamadas diretas de escrita no recorte: 0.
- Atual — [`Settings.label`](../src/fm2008/settings.py) · [`test_languages`](../tests/test_settings.py)
- Revisão — Catálogos aplicados na abertura. Botões adicionais usam dois idiomas fixos sem atualização ao vivo.
- Aceite — Alternar EN e PT e definir fallback para chaves ausentes

## FM-025 · Opções e persistência

**parcial** · Configuração · Dependências -

- Original — 65 frmOptions.frmOptions_Load, 68 frmOptions.btnOtpOk_Click, 69 frmOptions.btnOpCancel_Click, 639 AppConfig.saveConfig. Chamadas diretas de escrita no recorte: 0.
- Atual — [`Settings.confirm`](../src/fm2008/settings.py) · [`test_roundtrip`](../tests/test_settings.py)
- Revisão — Preferências persistidas na API e CLI. Falta diálogo com prévia, cancelamento e recarga.
- Aceite — Testar padrão, confirmar, cancelar, reiniciar e XML inválido

## FM-026 · Moeda

**consulta** · Consulta e navegação · Dependências -

- Original — 67 frmOptions.loadAllCurrenciesNames, 1093 Common.poundToEuro, 1094 Common.poundToDollar, 1095 Common.euroToPound, 1096 Common.dollarToPound, 1101 Common..cctor, 422 personInformation.load, 423 personInformation.save. Chamadas diretas de escrita no recorte: 0.
- Atual — [`convert`](../src/fm2008/player_info.py) · [`test_rates`](../tests/test_player_info.py)
- Revisão — Moeda persistida e conversão de exibição disponível. Falta sinalizar arredondamento na tela.
- Aceite — Comparar GBP, EUR e USD em meios, negativos e limites

## FM-027 · Datas e idade

**consulta** · Consulta e navegação · Dependências FM-001

- Original — 1097 Common.dataCalculation, 1099 Common.getCurrentTimeStamp, 110 frmMain.fillTreeView, 422 personInformation.load, 423 personInformation.save, 1141 clubsPlayers.cmbTeams_SelectedIndexChanged. Chamadas diretas de escrita no recorte: 0.
- Atual — [`age_on`](../src/fm2008/player_info.py) · [`test_age`](../tests/test_player_info.py)
- Revisão — Expor distinção entre cálculo legado e idade civil antes de permitir editar nascimento.
- Aceite — Conferir aniversário, virada de ano e 29 de fevereiro

## FM-028 · Nome de jogador

**prévia** · Só via lote ou cópia para parte dos dados · Dependências FM-004 FM-018

- Original — 416 personInformation.btnPlayerFirstName_Click, 417 personInformation.btnPlayerLastName_Click, 418 personInformation.btnPlayerCommonName_Click. Chamadas diretas de escrita no recorte: 0.
- Atual — [`preview_names`](../src/fm2008/player_names.py) · [`test_selection`](../tests/test_player_names.py)
- Revisão — Cópia de referências disponível em lote. Falta editor individual com validação do nome e doador.
- Aceite — Testar apelido vazio, tamanho UTF-16 e doador obsoleto

## FM-029 · Dados físicos e esportivos

**consulta** · Plano parcial ou composto · Dependências FM-004 FM-009 FM-027

- Original — 422 personInformation.load, 716 PlayerInfo.savePlayerInfo, 714 PlayerInfo..ctor, 715 PlayerInfo.loadPlayerInfo, 397 personInformation.InitializeComponent, 408 personInformation.txtMAX200_validatedEvent, 410 personInformation.txtMAX10000_validatedEvent. Chamadas diretas de escrita no recorte: 40.
- Atual — [`PlayerInfo`](../src/fm2008/player_info.py) · [`test_all_fields_against_reference`](../tests/test_player_info.py)
- Revisão — CA/PA e reputações graváveis. Altura, peso e internacionais só têm cópia em lote, sem ajuste livre.
- Aceite — Isolar cada campo incluindo nascimento e referência nacional

## FM-030 · Condição e moral

**consulta** · Plano por painel · Dependências FM-004

- Original — 422 personInformation.load, 716 PlayerInfo.savePlayerInfo, 715 PlayerInfo.loadPlayerInfo, 397 personInformation.InitializeComponent, 407 personInformation.txtMAX20_validatedEvent, 409 personInformation.txtMaxMin1000_validatedEvent, 410 personInformation.txtMAX10000_validatedEvent. Chamadas diretas de escrita no recorte: 40.
- Atual — [`PlayerInfo`](../src/fm2008/player_info.py) · [`test_raw_values`](../tests/test_player_info.py)
- Revisão — Condição, ritmo, desgaste e moral graváveis individualmente. Falta editor visual com limites.
- Aceite — Comparar condição, ritmo, desgaste e moral nos limites

## FM-031 · Personalidade

**prévia** · Só via lote ou cópia para parte dos dados · Dependências FM-004

- Original — 238 staffInformation.InitializeComponent, 248 staffInformation.txtMAX20_validatedEvent, 263 staffInformation.load, 397 personInformation.InitializeComponent, 407 personInformation.txtMAX20_validatedEvent, 422 personInformation.load, 653 Personality..ctor, 672 Personality.loadPersonality, 673 Personality.savePersonality, 747 Player.loadPlayer, 749 Player.savePlayer, 786 Players.getPlayerPersonalityPtr, 1085 cloneCenter.btnClone_Click, 1178 Persons.getCoachPersonalityPtr, 1232 Coach.loadCoach, 1233 Coach.saveCoach. Chamadas diretas de escrita no recorte: 40.
- Atual — [`Personality`](../src/fm2008/personality.py) · [`test_edits`](../tests/test_personality.py)
- Revisão — Traços copiáveis em lote. Não há painel individual de personalidade nem validação visual do híbrido.
- Aceite — Alterar cada traço e conferir base de híbrido

## FM-032 · Lesão individual

**prévia** · Só via lote ou cópia para parte dos dados · Dependências FM-004 FM-028

- Original — 397 personInformation.InitializeComponent, 422 personInformation.load, 423 personInformation.save, 425 personInformation.chk_Injury_CheckedChanged, 717 Player.get_IsInjured, 718 Player.set_IsInjured, 747 Player.loadPlayer, 749 Player.savePlayer. Chamadas diretas de escrita no recorte: 6.
- Atual — [`PlayerStatus`](../src/fm2008/player_status.py) · [`test_independent_and_combined`](../tests/test_player_status.py)
- Revisão — O lote altera marcador. No híbrido
- Aceite —  bloquear +48 (sobrenome) até localizar o bloco correto.

## FM-033 · Suspensão individual

**prévia** · Só via lote ou cópia para parte dos dados · Dependências FM-004

- Original — 397 personInformation.InitializeComponent, 422 personInformation.load, 423 personInformation.save, 424 personInformation.chk_Ban_CheckedChanged, 719 Player.get_IsBaned, 720 Player.set_IsBaned, 747 Player.loadPlayer, 749 Player.savePlayer. Chamadas diretas de escrita no recorte: 6.
- Atual — [`PlayerStatus`](../src/fm2008/player_status.py) · [`test_independent_and_combined`](../tests/test_player_status.py)
- Revisão — O lote remove marcador. Falta ação individual e prova de efeito após avançar a partida.
- Aceite — Remover suspensão mantendo lesão e demais dados

## FM-034 · Valor e preço pedido

**consulta** · Plano por painel · Dependências FM-004 FM-026

- Original — 422 personInformation.load, 423 personInformation.save, 698 PlayerInfo.get_Value, 700 PlayerInfo.get_AskValue, 1093 Common.poundToEuro, 1094 Common.poundToDollar, 1095 Common.euroToPound, 1096 Common.dollarToPound. Chamadas diretas de escrita no recorte: 0.
- Atual — [`PlayerInfo.prices`](../src/fm2008/player_info.py) · [`test_rates`](../tests/test_player_info.py)
- Revisão — Valor e preço graváveis no painel jogador. Conferir isolamento dos montantes na moeda exibida.
- Aceite — Alterar preço pedido e preservar valor com moeda convertida

## FM-035 · Atributos de jogador

**prévia** · Plano por painel · Dependências FM-004

- Original — 1133 playersAttributes.load, 1134 playersAttributes.save, 959 PlayerAttributes.saveAttributes, 846 PlayerAttributes.get_Concentration, 953 PlayerAttributes.set_GkHandling, 957 PlayerAttributes..ctor, 958 PlayerAttributes.loadAttributes, 1117 playersAttributes.txt_validatedEvent, 1119 playersAttributes.colorizeTextBox. Chamadas diretas de escrita no recorte: 54.
- Atual — [`PlayerAttributes.with_values`](../src/fm2008/player_attributes.py) · [`test_isolation`](../tests/test_player_attributes.py)
- Revisão — 54 campos graváveis. Preservar resíduos de escala em atributos não modificados pela tela.
- Aceite — Comparar campos de linha e goleiro inclusive bruto 99 sem edição

## FM-036 · Atalhos de posição

**prévia** · Plano parcial ou composto · Dependências FM-005

- Original — 379 playersPositions.btnPositionAC_Click, 392 playersPositions.btnPositionSw_Click, 393 playersPositions.btnPositionGK_Click, 395 playersPositions.save, 371 playersPositions.InitializeComponent, 376 playersPositions.txt_validatedEvent, 377 playersPositions.colorizeTextBox, 380 playersPositions.btnPositionMAE_Click, 381 playersPositions.btnPositionMAC_Click, 382 playersPositions.btnPositionMAD_Click, 383 playersPositions.btnPositionME_Click, 384 playersPositions.btnPositionMC_Click, 385 playersPositions.btnPositionMD_Click, 386 playersPositions.btnPositionAlaE_Click, 387 playersPositions.btnPositionAlaD_Click, 388 playersPositions.btnPositionMDC_Click, 389 playersPositions.btnPositionDE_Click, 390 playersPositions.btnPositionDD_Click, 391 playersPositions.btnPositionDC_Click, 394 playersPositions.load, 844 Positions.loadPositions, 845 Positions.savePositions. Chamadas diretas de escrita no recorte: 25.
- Atual — [`Positions.shortcut`](../src/fm2008/positions.py) · [`test_shortcuts`](../tests/test_positions.py)
- Revisão — 25 posições graváveis. Manter a correção MAC/MAD e validar os atalhos na interface.
- Aceite — Acionar os 15 atalhos e comparar MAC e MAD assimétricos

## FM-037 · Movimentos em lote

**prévia** · Só via lote ou cópia para parte dos dados · Dependências FM-006

- Original — 11 playersPrefMoves.btnSelectAllPrefMoves_Click, 12 playersPrefMoves.btnDeselectAllPrefMoves_Click, 15 playersPrefMoves.getPrefMovesValue, 16 playersPrefMoves.setPrefMovesValue. Chamadas diretas de escrita no recorte: 0.
- Atual — [`PreferredMoves.select_all`](../src/fm2008/preferred_moves.py) · [`test_batch`](../tests/test_preferred_moves.py)
- Revisão — Seleção em massa local. Confirmar apenas os bits expostos e preservar os demais.
- Aceite — Marcar e limpar 48 opções sem alterar posições

## FM-038 · Perfis de movimentos

**prévia** · Só via lote ou cópia para parte dos dados · Dependências FM-006

- Original — 22 playersPrefMoves.btnPresetIker_Click, 23 playersPrefMoves.btnPresetDaniAlves_Click, 24 playersPrefMoves.btnPresetCarvalho_Click, 25 playersPrefMoves.btnPresetTerry_Click, 26 playersPrefMoves.btnPresetFabregas_Click, 27 playersPrefMoves.btnPresetKaka_Click, 28 playersPrefMoves.btnPresetRonaldo_Click, 29 playersPrefMoves.btnPresetMessi_Click, 30 playersPrefMoves.btnPresetRooney_Click. Chamadas diretas de escrita no recorte: 0.
- Atual — [`PreferredMoves.preset`](../src/fm2008/preferred_moves.py) · [`test_profiles_accumulate`](../tests/test_preferred_moves.py)
- Revisão — Perfis cumulativos sem confirmação de máscara individual. Exibir diferenças antes de aplicar.
- Aceite — Combinar os nove perfis e preservar escolhas anteriores

## FM-039 · Salário e bônus

**prévia** · Prévia sem plano próprio · Dependências FM-007 FM-026

- Original — 279 contractsInformation.load, 281 contractsInformation.save, 357 Contract.saveContract, 1093 Common.poundToEuro, 1094 Common.poundToDollar, 1095 Common.euroToPound, 1096 Common.dollarToPound. Chamadas diretas de escrita no recorte: 12.
- Atual — [`_Terms.with_amounts`](../src/fm2008/contracts.py) · [`test_money`](../tests/test_contracts.py)
- Revisão — Salário e bônus convertidos na prévia sem plano de contrato. Separar periodicidade e câmbio.
- Aceite — Conferir salário e cada bônus em três moedas

## FM-040 · Transferência e empréstimo

**prévia** · Prévia sem plano próprio · Dependências FM-007

- Original — 284 contractsInformation.cmbContrTransfStatus_SelectedIndexChanged, 357 Contract.saveContract, 266 contractsInformation.InitializeComponent, 279 contractsInformation.load, 282 contractsInformation.readPlayerTransfStatus, 283 contractsInformation.fillPlayerStatusCombos. Chamadas diretas de escrita no recorte: 12.
- Atual — [`Contract`](../src/fm2008/contracts.py) · [`test_status`](../tests/test_contracts.py)
- Revisão — Estados de transferência na prévia. Falta gravar flags sem alterar bits desconhecidos.
- Aceite — Combinar estados e preservar bits alheios

## FM-041 · Contrato de empréstimo

**prévia** · Prévia sem plano próprio · Dependências FM-007 FM-026 FM-027

- Original — 281 contractsInformation.save, 364 LoanContract.saveContract, 279 contractsInformation.load, 363 LoanContract.loadContract, 368 Contracts.getDirectLoanPlayerPtr, 747 Player.loadPlayer, 749 Player.savePlayer. Chamadas diretas de escrita no recorte: 12.
- Atual — [`LoanContract`](../src/fm2008/contracts.py) · [`test_builds`](../tests/test_contracts.py)
- Revisão — Contrato de empréstimo opcional sem plano próprio. Revalidar clubes, datas e endereço na confirmação.
- Aceite — Testar preço, salário, datas e contrato inexistente

## FM-042 · Número e papel no elenco

**prévia** · Prévia sem plano próprio · Dependências FM-007

- Original — 279 contractsInformation.load, 281 contractsInformation.save, 283 contractsInformation.fillPlayerStatusCombos, 356 Contract.loadContract, 357 Contract.saveContract. Chamadas diretas de escrita no recorte: 12.
- Atual — [`Contract`](../src/fm2008/contracts.py) · [`test_status`](../tests/test_contracts.py)
- Revisão — Camisa e função em prévia. Falta conferir reflexos no elenco e contrato após gravação.
- Aceite — Reabrir função e camisa e verificar contrato vizinho

## FM-043 · Seleção de relações

**prévia** · Prévia sem plano próprio · Dependências FM-008 FM-018

- Original — 549 relation.btnSelect_Click, 550 relation.searchPlayer, 551 relation.searchNation, 552 relation.searchClub, 557 relation.save. Chamadas diretas de escrita no recorte: 0.
- Atual — [`Relation.preview`](../src/fm2008/relations.py) · [`test_choices`](../tests/test_relations.py)
- Revisão — Seleção de pessoa ou clube sem plano de relação. Investigar códigos altos antes de liberar.
- Aceite — Trocar pessoa e clube, cancelar e preservar tipo desconhecido

## FM-044 · Comissão técnica

**prévia** · Plano parcial ou composto · Dependências FM-003 FM-007 FM-031

- Original — 1177 Persons.getCoachTypeByIndex, 1181 Persons.getDirectContractCoachPtr, 1232 Coach.loadCoach, 356 Contract.loadContract, 257 staffInformation.btnPlayerFirstName_Click, 258 staffInformation.btnPlayerLastName_Click, 259 staffInformation.btnPlayerCommonName_Click, 263 staffInformation.load, 264 staffInformation.save, 1233 Coach.saveCoach. Chamadas diretas de escrita no recorte: 26.
- Atual — [`StaffSnapshot`](../src/fm2008/staff.py) · [`test_all_layouts`](../tests/test_staff.py)
- Revisão — Árvore diferencia papéis. Dados pessoais e contrato da comissão sem painel gravável.
- Aceite — Distinguir técnico comum, humano e híbrido na releitura

## FM-045 · Atributos técnicos da comissão

**prévia** · Plano por painel · Dependências FM-044

- Original — 184 staffAttributes.InitializeComponent, 189 staffAttributes.txt_validatedEvent, 210 staffAttributes.txtMAX20_validatedEvent, 1315 CoachAttributes.loadCoachAttributes, 205 staffAttributes.load, 206 staffAttributes.save, 1316 CoachAttributes.saveCoachAttributes. Chamadas diretas de escrita no recorte: 40.
- Atual — [`StaffSnapshot.preview`](../src/fm2008/staff.py) · [`test_edit_one_and_personal_data`](../tests/test_staff.py)
- Revisão — 40 atributos graváveis. Conferir os 15 escaláveis e preservar campos pessoais na interface.
- Aceite — Editar um atributo e preservar reputações e contrato

## FM-046 · Perfis e ajustes da comissão

**prévia** · Plano parcial ou composto · Dependências FM-045

- Original — 193 staffAttributes.changePlayerAttributes, 194 staffAttributes.incPlayerAttributes, 1233 Coach.saveCoach, 195 staffAttributes.btnPlayerLegend_Click, 196 staffAttributes.changeCAandPA, 197 staffAttributes.btnPlayerWClass_Click, 198 staffAttributes.btnPlayerInter_Click, 199 staffAttributes.btnPlayerPro_Click, 200 staffAttributes.btnPlayerAverage_Click, 201 staffAttributes.btnPlayerPoor_Click, 202 staffAttributes.btnPlayerVeryPoor_Click, 203 staffAttributes.btnPlayerIncOne_Click, 204 staffAttributes.btnPlayerDecOne_Click. Chamadas diretas de escrita no recorte: 26.
- Atual — [`StaffSnapshot.preview`](../src/fm2008/staff.py) · [`test_profiles_and_adjustment`](../tests/test_staff.py)
- Revisão — Ajustes e perfis em prévia. Ligar diferenças ao plano de comissão e verificar saturação.
- Aceite — Aplicar sete perfis e testar saturação dos ajustes

## FM-047 · Jogador e técnico simultâneo

**prévia** · Plano parcial ou composto · Dependências FM-044 FM-004

- Original — 110 frmMain.fillTreeView, 116 frmMain.treeView_AfterSelect, 205 staffAttributes.load, 206 staffAttributes.save, 715 PlayerInfo.loadPlayerInfo, 716 PlayerInfo.savePlayerInfo, 784 Players.getStaffPlayerAttributesAndPositions, 1124 playersAttributes.changeCAandPA, 1177 Persons.getCoachTypeByIndex, 1232 Coach.loadCoach, 1233 Coach.saveCoach, 1315 CoachAttributes.loadCoachAttributes, 1316 CoachAttributes.saveCoachAttributes. Chamadas diretas de escrita no recorte: 106.
- Atual — [`CoachCareer`](../src/fm2008/coach.py) · [`test_careers`](../tests/test_hybrid.py)
- Revisão — Bases distintas para as duas carreiras. Falta provar isolamento dos contratos e relações no híbrido.
- Aceite — Comparar ambas as carreiras após edição isolada de cada uma

## FM-048 · Finanças de clube

**prévia** · Plano por painel · Dependências FM-010 FM-026

- Original — 578 clubInformation.save, 1023 ClubFinances.saveFinances, 1022 ClubFinances.checkAndLoadClubFinances, 1024 ClubFinances.loadClubFinances, 1093 Common.poundToEuro, 1094 Common.poundToDollar, 1095 Common.euroToPound, 1096 Common.dollarToPound. Chamadas diretas de escrita no recorte: 5.
- Atual — [`Finances.preview`](../src/fm2008/club.py) · [`test_previews`](../tests/test_club.py)
- Revisão — Cinco campos graváveis. Manter folha usada somente leitura até evidência de gravação original.
- Aceite — Conferir caixa, verbas, percentual e folha usada intacta

## FM-049 · Estrutura e público

**prévia** · Plano por painel · Dependências FM-010

- Original — 577 clubInformation.load, 1054 Club.saveClubInfo, 563 clubInformation.InitializeComponent, 572 clubInformation.txtMAX200000_validatedEvent, 573 clubInformation.txtMAX20_validatedEvent, 576 clubInformation.fillClubsCombos, 578 clubInformation.save, 1053 Club.loadClubInfo. Chamadas diretas de escrita no recorte: 10.
- Atual — [`ClubSnapshot.preview`](../src/fm2008/club.py) · [`test_previews`](../tests/test_club.py)
- Revisão — Clube e equipe graváveis separadamente. Conferir escala da moral e não repetir releitura destrutiva.
- Aceite — Isolar moral, instalações, academia e públicos mínimo, médio e máximo

## FM-050 · Estádio

**prévia** · Prévia sem plano próprio · Dependências FM-009 FM-010

- Original — 577 clubInformation.load, 1161 nationsInformation.load, 1076 Stadium.saveStadium, 1053 Club.loadClubInfo, 1075 Stadium.loadStadium. Chamadas diretas de escrita no recorte: 6.
- Atual — [`Stadium.preview`](../src/fm2008/club.py) · [`test_four_builds`](../tests/test_club.py)
- Revisão — Estádio compartilhável sem painel gravável. Exibir entidades afetadas antes de confirmar.
- Aceite — Confirmar impacto entre clube e seleção e tratar estádio nulo

## FM-051 · Benefícios de filiação

**prévia** · Prévia sem plano próprio · Dependências FM-011 FM-026 FM-027

- Original — 218 clubsAffiliations.getMainBenefictVal, 219 clubsAffiliations.getBenefitsVal, 223 clubsAffiliations.fillBenefitsList, 224 clubsAffiliations.fillMainBenefitCombo, 1060 Affiliation.saveAffiliation, 215 clubsAffiliations.showAff, 217 clubsAffiliations.save, 220 clubsAffiliations.selectMainBenefit, 221 clubsAffiliations.selectBenefits, 1057 Affiliations.saveAffiliations, 1059 Affiliation.loadAffiliation. Chamadas diretas de escrita no recorte: 7.
- Atual — [`Affiliation.preview`](../src/fm2008/club.py) · [`test_multiple_links_and_shared_stadium`](../tests/test_club.py)
- Revisão — Benefícios sem plano de filiação. Revalidar vínculo, taxa, datas e flags por registro.
- Aceite — Editar taxa, data e sinalizadores sem afetar outra filiação

## FM-052 · Elenco por equipe

**consulta** · Consulta e navegação · Dependências FM-010 FM-004 FM-017

- Original — 1138 clubsPlayers.load, 1141 clubsPlayers.cmbTeams_SelectedIndexChanged, 1142 clubsPlayers.dataPlayers_CellDoubleClick, 1143 clubsPlayers.btnListAll_Click, 1053 Club.loadClubInfo, 1078 PlayersList.loadList. Chamadas diretas de escrita no recorte: 0.
- Atual — [`EditorSession.add_roster`](../src/fm2008/session.py) · [`test_roster`](../tests/test_session.py)
- Revisão — Elenco integrado à lista sem grade gráfica. Expor linhas não resolvidas e seleção de equipe.
- Aceite — Comparar seleção e inclusão de todos com linhas não resolvidas

## FM-053 · Curar elenco

**parcial** · Lote dedicado · Dependências FM-052 FM-032 FM-030

- Original — 787 Players.checkIfPtrIsPlayer, 1052 Club..ctor, 1053 Club.loadClubInfo, 1078 PlayersList.loadList, 1138 clubsPlayers.load, 1141 clubsPlayers.cmbTeams_SelectedIndexChanged, 1144 clubsPlayers.btnHealAll_Click, 749 Player.savePlayer. Chamadas diretas de escrita no recorte: 6.
- Atual — [`EditorSession.prepare_squad`](../src/fm2008/session.py) · [`test_squad`](../tests/test_batch.py)
- Revisão — Lote remove marcador de lesão. Verificar recuperação clínica e vizinhança em partida real.
- Aceite — Verificar primeiro, último e elenco unitário sem trocar posições

## FM-054 · Remover suspensões

**parcial** · Lote dedicado · Dependências FM-052 FM-033

- Original — 787 Players.checkIfPtrIsPlayer, 1052 Club..ctor, 1053 Club.loadClubInfo, 1078 PlayersList.loadList, 1138 clubsPlayers.load, 1141 clubsPlayers.cmbTeams_SelectedIndexChanged, 1145 clubsPlayers.btnUnbanAll_Click, 749 Player.savePlayer. Chamadas diretas de escrita no recorte: 6.
- Atual — [`EditorSession.prepare_squad`](../src/fm2008/session.py) · [`test_marker_and_roster`](../tests/test_batch.py)
- Revisão — Lote de suspensão com restauração simulada. Conferir elegibilidade após avançar a data.
- Aceite — Testar elenco vazio, unitário e parcial preservando lesões

## FM-055 · Inspirar equipe

**parcial** · Lote dedicado · Dependências FM-052 FM-014 FM-030

- Original — 787 Players.checkIfPtrIsPlayer, 1052 Club..ctor, 1053 Club.loadClubInfo, 1078 PlayersList.loadList, 1138 clubsPlayers.load, 1141 clubsPlayers.cmbTeams_SelectedIndexChanged, 1146 clubsPlayers.btnInspireTeam_Click, 749 Player.savePlayer. Chamadas diretas de escrita no recorte: 6.
- Atual — [`EditorSession.prepare_squad`](../src/fm2008/session.py) · [`test_receipt_reopened_and_read_only`](../tests/test_batch.py)
- Revisão — Lote altera moral bruta e contrato quando presente. Validar efeitos da moral 100 após recarga.
- Aceite — Auditar resultado por atleta incluindo ausência de contrato

## FM-056 · Classificação da liga

**prévia** · Plano por painel · Dependências FM-010 FM-009

- Original — 110 frmMain.fillTreeView, 231 leagueStandings.InitializeComponent, 233 leagueStandings.loadLang, 234 leagueStandings.load, 235 leagueStandings.save, 291 Leagues.loadLeaguesOffsets_8_0_2v2, 293 Leagues.getLeaguesListsOffset, 297 Leagues.getLeagueIndexByPtr, 305 League.loadLeague, 306 League.saveLeague, 310 Standing.get_TeamName, 326 Standing.loadStanding, 327 Standing.saveStandings, 1001 Teams.getClubNameByTeamPTR. Chamadas diretas de escrita no recorte: 7.
- Atual — [`LeagueSnapshot`](../src/fm2008/league.py) · [`test_seven_fields_roundtrip`](../tests/test_league.py)
- Revisão — Sete campos graváveis por linha. Falta demonstrar recálculo de posição e persistência no jogo.
- Aceite — Reler linha de 80 bytes, pontos negativos e posição sem reordenar

## FM-057 · Lista de clonagem

**consulta** · Consulta e navegação · Dependências FM-017 FM-004

- Original — 1080 cloneCenter.cloneCenter_Load, 1083 cloneCenter.load, 1084 cloneCenter.btnCloneCentAddPlayer_Click, 1086 cloneCenter.btnCloneCentRemPlayer_Click. Chamadas diretas de escrita no recorte: 0.
- Atual — [`EditorSession.add_targets`](../src/fm2008/session.py) · [`test_targets`](../tests/test_batch.py)
- Revisão — Origem e alvos na sessão sem controles gráficos. Indicar invalidação após reindexação.
- Aceite — Adicionar, remover, trocar alvo e invalidar referências antigas

## FM-058 · Clonagem seletiva

**parcial** · Lote dedicado · Dependências FM-057 FM-016 FM-005 FM-006 FM-028 FM-029 FM-031 FM-034 FM-035

- Original — 1081 cloneCenter.fillChkSettings, 1085 cloneCenter.btnClone_Click, 749 Player.savePlayer. Chamadas diretas de escrita no recorte: 6.
- Atual — [`EditorSession.prepare_clone`](../src/fm2008/session.py) · [`test_each_group_isolated`](../tests/test_batch.py)
- Revisão — Quinze exclusões e opção extra na API. Exibir diferenças por destino e provar isolamento em jogo.
- Aceite — Comparar cada opção e combinações preservando doador e grupos excluídos

## FM-059 · Indicadores nacionais

**prévia** · Plano por painel · Dependências FM-009 FM-050

- Original — 1161 nationsInformation.load, 1162 nationsInformation.save, 541 NationInformation.saveNationInfo, 504 Nations.loadNationsOffsets_8_0_2v2, 520 Nation.saveNation, 540 NationInformation.loadNationInfo, 1159 nationsInformation.fillNationsCombos. Chamadas diretas de escrita no recorte: 6.
- Atual — [`NationSnapshot.preview_panel`](../src/fm2008/nation.py) · [`test_panel_roundtrip`](../tests/test_nation.py)
- Revisão — Seis indicadores graváveis. Ranking e pontos FIFA são rótulos. Conferir recarga na seleção correta.
- Aceite — Isolar reputação, economia, UE, importância, desenvolvimento e padrão. Ranking e pontos FIFA sem campo confirmado

# Fase 14.5.1 — Consolidação do PR #18

Recorte de revisão de 30cfda5 a ec8f452. [Inventário](revisao.csv) com 164 arquivos, 18.236 adições e 133 remoções. A contagem de testes considera definições Python, não casos parametrizados. A revisão automatizada percorreu o diff e analisou a sintaxe de todos os arquivos Python alterados. A inspeção manual concentrou-se em identidade, efeitos de escrita, contratos, finanças e validação das coletas. Isso não certifica todos os ramos.

## Rastreabilidade e limites

- [59 funcionalidades](funcionalidades.csv) complementam a [matriz histórica](../matriz.csv). A via principal descreve o que se pode testar. Prévia local não implica comando de gravação. O RID 87 continua com chamadas externas simuladas. O carregamento usa o RID 132.
- [158 campos](campos.csv) usam deslocamentos decimais relativos ao bloco resolvido e formatos struct little-endian. Os limites técnicos não garantem valores plausíveis em jogo. Os nove painéis têm o mesmo esquema em 44497, 48774, 52395 e 52512. A resolução ainda depende do perfil e do proprietário.
- [236 cenários](homologacao.csv) iniciam pendentes. Conservar evidência por ID e build com o resultado observado. Cada alteração de estado exige referência e resultado. A aprovação de uma consulta não autoriza gravação.
- As planilhas usam UTF-8 e separador ponto e vírgula. test_traceability valida origem, cobertura e layout das 632 combinações, inclusive sobreposição interna. Executar python -m unittest discover -s tests -v e python tools/validar.py. Com referência local, definir FMRTE_EXE e executar também python -m tools.auditoria_global --original PASTA_ORIGINAL. O CI padrão não inclui os binários originais.

## Revisão das alterações

|Grupo|Decisão e risco residual|
|---|---|
|28 módulos em src|Carregamento, índice e propriedade devem concordar sobre slots ocupados. Preservar a última nação e diferenciar o segundo contrato completo do empréstimo na 52395. Um marcador ilegível não prova ausência. O escritor em memory_integrity.py já existia. Não foi acrescentado painel gravável.|
|54 ferramentas|Manter sondas e hipóteses financeiras fora da sessão de escrita. Rejeitar linhas extras antes da indexação de amostras e verificar chaves únicas.|
|48 arquivos de testes|Exigir controles de identidade, falha parcial, recarga e limites. O teste de proprietário inclui alteração após preparar, sem chamada ao escritor.|
|33 documentos e README|As contagens de 379 testes e zero coletas no início de 14.5 são históricas. Usar os resultados por SHA e distinguir observação de homologação.|

## Evidências organizadas

|Origem|Constatação|Uso permitido pelo estado da evidência|
|---|---|---|
|FMRTE original cac57ca, SHA-256 e7ba25394eb1f69fc73814a4cbe198a45a5681670f7472a07d9ba9f2a0b3fb07|1.375 corpos CIL, 316 RIDs na matriz, 199 candidatos a eventos, 262 chamadas de escrita|Referência estática. Preservar correção MAC/MAD frente ao RID 845.|
|[Coleta 52395](../fase14-5.md)|Prêmio por gol +76 correlacionado em Tardelli e controle de Leonardo com arredondamento incerto. Ranking observado após ativação da tela.|Leitura experimental. Repetir após recarga e em outras builds.|
|[Dupla carreira](../player-hybrid-52395.md), [lesão](../player-injury-52395.md), [suspensão](../player-ban-52395.md)|Metadados nativos verificados na imagem 157f484be2ead4ab27006d1002c2c666a7228197b88b14c8d026e76f31b1d62d|Manter híbridos vinculados em leitura. Conferir histórico, competição e elegibilidade além dos marcadores.|
|[Finanças](../coownership-finance-802.md) e [base](../coownership-base-802.md)|Falhas em 63, 21 e 0 clubes nas três coletas. V3 com 42 completos e 21 básicos. Regra de competição concordou com 63/63 registros.|Estado observado, sem prova da transição. Somente perfil completo no painel. Na 52395 exigir F+8 recíproco na preparação e revalidação. Não extrapolar para 52512.|
|Curva salarial, Itália DB 802|254 contratos, 101 alvos, 81 completos e 20 básicos. Controle e referência acertaram 3/101 cada. Piso posterior de 100 acertou 9/101.|Pesquisa moderna de copropriedade, sem automatizar salário nem condicionar a GUI.|

Reprodução offline com entradas privadas preservadas fora do Git. A curva offline usa as cinco entradas de entradas_italia_802.zip. Para coownership_finance usar curva_salarial_live_802.json e valores64_italia.json. Para coownership_base usar financeiro_live_802_v3.json, a curva live e os valores. As 101 linhas coincidiram com financeiro_base_802.json. O modo offline omite competition e seu resumo, verificados separadamente pelos valores registrados. Nenhuma partida foi alterada nesta revisão.

## Piloto Windows e interface

1. Trabalhar em cópia descartável pausada na 52395. Registrar versão privada, hash, partida, data interna, ID, papel e tela. Comparar a mesma entidade no original, no jogo e na sessão de leitura. Confirmar que recarregar remove referências antigas.
2. Para FM-005 escolher jogador comum e variar apenas MAC, mantendo MAD como controle. Conferir prévia, cancelar e confirmar ausência de mudança. Em nova prévia testar conflito por mudança de identidade em simulação antes de autorizar edição real.
3. Em sessão explicitamente gravável, confirmar um valor válido, reler os dois campos e guardar recibo. Salvar no FM, fechar, recarregar e verificar por ID em nova sessão. Restaurar com novo plano conferido, salvar e verificar novamente. Em falha parcial registrar mudanças confirmadas e tentativa incerta, sem repetição automática.
4. Para FM-048 observar dono, classe e moeda. Testar proprietário divergente somente em simulação. Repetir cada cenário nas demais builds com evidência própria e preencher a matriz. Não incluir binários ou saves no Git.
5. Construir primeiro carga, pesquisa, árvore, histórico e preferências no Desktop sobre EditorSession. Expor disponibilidade por build e papel. Encaminhar prévias e confirmações a EditSession, mostrar diferenças, conflitos e recibos. Integrar os nove painéis antes de ampliar contratos, relações, estádio e filiações. Testar idiomas, bandeja, encerramento e instalação limpa em Windows.

Recibos, verificações de integridade e diagnósticos são extensões modernas. O critério de paridade continua sendo o comportamento observável de cada função original.

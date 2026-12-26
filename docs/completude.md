# Fase 14 · O que falta para preservar o FMRTE 2008

Base [e11d52c](https://github.com/marcosvilhena87/FM2008.mapping/commit/e11d52cd22d33cb7f00aa63795c0e3cb92b4944f), após o PR 12. [Revisão por funcionalidade](revisao-59.md) · [Matriz](matriz.csv) · [Critérios e dependências](cobertura.csv).

**Prioridade imediata: permitir localizar, abrir e conferir uma ficha pela janela antes de habilitar gravações gráficas.** O comando janela --jogo abre uma sessão de leitura, mas o usuário ainda não consegue percorrer pela janela o caminho da busca à ficha e ao salvamento. Implementar novamente os 158 campos já testados na API duplicaria trabalho.

## Como interpretar a cobertura

| Classe de origem | Itens | Resultado da revisão |
|---|---:|---|
| Consulta | 15 | 14 ações de navegação, consulta ou conversão no conjunto total, incluindo 020 e 021 antes classificados como parciais. Entre as consultas históricas, 029, 030 e 034 também permitem alterar parte ou todos os valores pela API. |
| Prévia | 33 | 10 sem plano próprio, 8 com cobertura indireta em lote, 15 com planos individuais disponíveis ou componíveis. Isso não demonstra que o comando original já percorre todas as etapas. |
| Parcial | 11 | 016 despacha planos, 020 e 021 navegam, 022–025 cobrem janela e configuração, 053–055 e 058 executam lotes. A maturidade é diferente em cada caso. |

A classificação anterior é mantida para rastrear a evidência da fase 08. O novo agrupamento é uma revisão manual do caminho disponível em cada item, conferida contra os símbolos, testes e vínculos CIL. Os 59 itens estão representados. Nenhum recebe homologação em partida real nesta auditoria.

## Comparação com o original

Foram conferidos os hashes do executável, dos dois XML de idioma e da configuração em [auditoria_global.py](../tools/auditoria_global.py). A comparação dos 1.375 corpos valida nomes, quantidade de instruções e relações de chamada e delegado no inventário. A matriz cita 316 RIDs distintos. Entre 199 candidatos a eventos há 106 diretos, 72 contextuais, 20 vazios e um sem vínculo. Essas categorias não contam funcionalidades extras.

Nos [registros de gravação](indices/auditoria.csv), 259 pares são simétricos, dois invertem campos e um relê o valor antes da escrita. As 262 chamadas diretas aos RIDs 602–605 descartam o retorno com pop. Outros 22 registros não têm escrita direta associada. Uma chamada pode aparecer em vários cenários. Comparar 262 chamadas com 158 campos por subtração daria um número enganoso de lacunas.

| Evidência | Decisão de preservação |
|---|---|
| RIDs 844/845, MAC e MAD invertidos | Preservar os dois valores assimétricos no editor. Manter a simulação da inversão para comparação. |
| RIDs 1053/1054, moral relida antes da escrita | Conservar o valor solicitado e verificar novamente. Testar moral de clube separadamente da moral individual. |
| Finanças, folha usada | Manter somente leitura. Ausência de escrita direta não autoriza inventar operação. |
| Híbrido e bloco +48 | A leitura normal usa +48 para estados. No híbrido esse endereço referencia sobrenome. Preservar bloqueio para lesão e suspensão até comprovar outra base. |
| RIDs 172–174 | Manter URLs literais, confirmação e erro local. Não testar a disponibilidade enviando relatos. |
| Pesquisa e versão | Registrar prefixo literal em vez da expressão legada e recusa de builds desconhecidas. Usar pares com acentos, homônimos e metacaracteres para decidir o comportamento de compatibilidade. |

### RID 87 · button1_Click

O método de 68 instruções consulta Debug, inicia o cronômetro quando habilitado e chama loadFMProcess. Em sucesso acrescenta a versão ao título com a chave 0004. Em −2 usa 0001 duas vezes. Em −1 usa 0005 e 0006. O fluxo não trata −3 explicitamente.

O método ativo btnLoad_Click (132, 105 instruções) é associado por InitializeComponent (84). Ele limpa gameLoaded, inicializa a barra, registra progresso, atualiza lblGameVersion, trata −3 e desativa a barra nas falhas. Há duas inscrições de ScanProgressCompleted no caminho de sucesso. Instrumentar a contagem de notificações antes de atribuir efeito duplicado em execução.

Não foi encontrada referência ao token MethodDef 0x06000057 nem ao nome button1_Click nos operandos CIL. Isso não exclui associação dinâmica por reflexão. Classificar como variante de carga sem entrada estática demonstrada em FM-001/015. No original, observar entradas em 87 e 132 ao carregar por botão, teclado e recarga, com Debug ligado e desligado. Registrar qual método entra, título, mensagens e contagem de eventos. Só criar um comando separado se houver acionamento distinto comprovado.

## Dependências e sequência de implementação

A [revisão](revisao-59.md) ordena as dependências declaradas por níveis. As entregas abaixo acrescentam pré-requisitos de integração. Em particular, todas as novas escritas passam por FM-016 e pelas preferências confirmadas. O grafo histórico descreve dependências de domínio e sozinho não garante esse percurso.

| Etapa proposta | Escopo e execução | Critério para avançar |
|---|---|---|
| 15.1 · Janela de consulta | 001–004, 015, 017–025. Abrir a janela antes da carga, expor progresso e falha, ligar busca, seletor, lista, histórico, árvore, tela atual e preferências à mesma sessão. | Sem jogo, processo duplicado, recarga e índice obsoleto não deixam seleção ativa inválida. Confirmar e cancelar idioma sem perder a ficha. |
| 15.2 · Primeira edição integrada | 016, 026–027, 029–030, 034. Usar displayed_values e prepare_displayed do jogador. Exibir identidade, valor anterior, novo e unidade. Separar leitura padrão de escrita explícita. | Cancelar sem efeito, salvar só preço pedido, reler, restaurar, verificar recibo em sessão nova. Simular alteração concorrente e falha parcial antes de ampliar. |
| 15.3 · Painéis existentes | 005, 009–010, 012–013, 035–036, 045–046, 048–049, 052, 056, 059. Reutilizar os nove painéis e mostrar destinos separados para clube, equipe e finanças. | Repetir limites e isolamento por campo, preservar resíduos de escala e testar classificações com equipe repetida ou linha alterada. |
| 16.1 · Pessoa e habilidades | 006, 028–033, 037–038, 044, 047. Completar identidade, internacionais, personalidade, máscara e estados. Separar pessoa e base esportiva. | Provar proprietário, limites, marcadores e bytes vizinhos. Testar cada papel, inclusive humano e híbrido. Manter indisponível o que não tiver base comprovada. |
| 16.2 · Contratos | 007, 014, 039–042, 044, 047. Criar planos distintos para vínculo principal e empréstimo, reutilizando conversão monetária e calendário. | Rejeitar contrato substituído, preservar flags desconhecidas e contrato vizinho. Testar ausência de empréstimo, camisa e função no elenco. |
| 16.3 · Vínculos compartilhados | 008, 011, 043, 050–051. Resolver alvos por tipo e identidade. Listar proprietários afetados antes de alterar relações, filiação ou estádio. | Rejeitar ambiguidade e autorreferência. Atualizar apenas registro escolhido e conferir todas as fichas que compartilham o objeto. |
| 17 · Lotes e clonagem | 052–055, 057–058. Exibir origem, destinos, exclusões e valores por atleta. Separar opção extra dos 15 grupos. | Testar seleção vazia, unitária e completa, falha após primeiro destino, restauração do prefixo confirmado e reindexação. Origem e excluídos devem permanecer intactos. |
| 18 · Comparação em partida | Reexecutar os 59 critérios por build, incluindo interface, cancelamento e recarga. | Publicar evidências por combinação e classificar cada diferença como correção, extensão ou pendência. |

## Protocolo nas quatro builds

| Versão | Identificador | Controle específico |
|---|---:|---|
| 8.0 | 44497 | Verificar âncora de jogadores 39714916 e tipos de comissão da primeira versão. |
| 8.0.1 | 48774 | Verificar âncora 28339108 e resolver novamente todos os objetos. |
| 8.0.2 | 52395 | Âncora 28437836, primeiro tipo de comissão 22742756. Rejeitar a tabela de 52512. |
| 8.0.2 | 52512 | Mesma âncora, primeiro tipo 22742772. Rejeitar a tabela de 52395. |

Para cada uma das 236 combinações planejadas, registrar build, item, cópia da partida, papel, identidade lógica, entrada, resultado original, reconstrução, diferença, evidência e decisão. Para itens independentes de partida, indicar essa condição e vincular a evidência comum. Sem execução, manter pendente.

1. Usar cópias independentes do mesmo estado pausado para original e reconstrução. Não reutilizar endereços entre processos.
2. Capturar estado inicial e entidades vizinhas. Cancelar uma vez antes da confirmação. Para operações de leitura, comparar resultado, ordem e mensagens.
3. Para edições, verificar imediatamente memória, ficha reaberta e impacto em objetos compartilhados. Em falha, distinguir tentativa incerta de alteração confirmada.
4. Salvar pelo próprio jogo em nova cópia, encerrar, recarregar e resolver os IDs de novo. Separar persistência de recálculo após avançar a data. Testar restauração em cópia separada.
5. Registrar a evidência visual de foco e bandeja no Windows. A entrega automatizada de mensagem não prova que o ícone permaneceu acessível.

## Reprodução

Na raiz, com o original em pasta separada, execute

```sh
python -m tools.auditoria_global --original ../orig
python -m tools.completude --original ../orig
python tools/validar.py
FMRTE_EXE=../orig/FMRTE.exe python -m unittest discover -s tests -v
```

Sem a pasta original, use python -m tools.completude para conferir a revisão contra os índices versionados. O teste de edição de limites em [test_editing.py](../tests/test_editing.py) percorre 158 campos por build em memória sintética. Os testes de [lotes](../tests/test_batch.py), [preferências](../tests/test_settings.py) e [janela](../tests/test_desktop.py) complementam a cobertura. Nenhum desses resultados comprova gravação do arquivo de partida.

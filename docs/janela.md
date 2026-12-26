# Fase 13 · Janela e comandos externos

No Windows com Python e Tk, execute na raiz do projeto

```powershell
py -3 -m pip install pywin32
py -3 -m src.fm2008 janela --config-dir .
py -3 -m src.fm2008 janela --config-dir . --jogo
```

Escolha uma das duas formas de inicialização. A primeira lê as preferências sem exigir partida. A segunda carrega o índice e mantém a conexão de leitura aberta até o fechamento. A janela cobre FM-022 e FM-023. As fichas e os demais fluxos da API ainda não têm representação gráfica aqui. Sem pywin32, use a barra de tarefas para restaurar. Os outros comandos da CLI continuam independentes de Tk e pywin32.

## Evidência estática

O blob Git do FMRTE.exe analisado é `2b156045198cc43e6314301a3799ef6d15756a7d`. Para repetir a leitura, use `CILReader.from_file(caminho).method(rid).instructions` de tools.cil.

| RID | Comportamento original e implementação |
| --- | --- |
| 84 | NotifyIcon visível desde a inicialização, texto Football Manager - Real Time Editor e evento MouseDoubleClick. Usamos o ícone padrão do Windows e registramos novamente após TaskbarCreated. |
| 138 | MouseMove com botão esquerdo guarda o ponto local, soma a diferença à posição e alterna toBlock, atualizando o ponto mesmo no movimento bloqueado. Sem o botão, reinicia a referência. A área livre da janela, o cabeçalho e a barra inferior também reiniciam a referência ao soltar o botão. |
| 142 | Close encerra a janela. A reconstrução remove o ícone, cancela rascunhos e encerra a sessão sem gravar. |
| 147 | WindowState recebe 1 (minimizada). A janela permanece na barra de tarefas. |
| 165 | Activate e BringToFront. O original não atribui WindowState aqui. No Tk restauramos explicitamente se minimizada e solicitamos foco no duplo clique esquerdo, direito ou central. |
| 172–174 | Process.Start recebe uma URL fixa por botão, com exceção suprimida. Os endereços literais estão em LINKS e são comparados ao CIL no teste opcional. Reportar Bug abre o formulário histórico, sem enviar dados. |

## Extensões e homologação

Os títulos dos três comandos usam tipHomePage, tipHelp e tipBugReport do catálogo confirmado na abertura. Para mudar o idioma, execute o comando [opcoes](opcoes.md) e reabra a janela. Textos adicionais de confirmação e erro usam português para portugues.xml e inglês nos demais casos. Nenhum XML original mudou.

O usuário vê a URL HTTP e pode cancelar antes de chamar o navegador. Falha local de abertura gera aviso. A abertura não confirma disponibilidade nem propriedade atual do domínio. Os testes não fazem requisições.

Para conferir no Windows, abra com cada idioma, arraste pelo cabeçalho, minimize e restaure pela barra e pela bandeja. Verifique o foco, o ícone único e a remoção ao fechar pelo botão e por Alt+F4. Cancele cada destino na prévia. Repita com --jogo nas quatro builds e confira a liberação do processo. Essa verificação manual permanece pendente. A matriz registra implementação e a cobertura permanece parcial até validação nativa.

## Revisão do PR 12

O RID 84 liga o movimento a panelTopBar, panelToolBar, topBarSubPanel, clickTitle e ao formulário. O Tk usa a área livre equivalente e exclui botões. A geometria de referência inclui a moldura nativa para evitar deslocamento vertical acumulado.

O teste de Windows envia uma mensagem de duplo clique à janela da bandeja quando pywin32 está instalado e verifica que o identificador foi destruído ao fechar. A simulação cobre a recriação da barra de tarefas e o descarte repetido. O teste automatizado não mede foco real, visibilidade física do ícone ou disponibilidade dos sites.

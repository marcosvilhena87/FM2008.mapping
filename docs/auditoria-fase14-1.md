# Fase 14.1 — Auditoria pós-PR #12

## Resultado e limite

Auditoria estática e de testes simulados realizada em 26/12/2026. A
[matriz individual da Fase 14.1](auditoria-fase14-1.csv) contém os 59 cenários,
incluindo os RIDs e as chaves XML da referência, nomes e contagens dos corpos
CIL conferidos, localização do símbolo Python e teste na revisão auditada,
dependências, lacuna histórica, parecer atualizado, aceite e fase proposta.
As linhas de código são da revisão de referência; não são posições permanentes.

**A auditoria não homologa partidas reais.** Nenhum dos 236 cenários
(59 × 4 builds) foi executado em uma partida real nesta revisão. O binário foi
lido como dados, nunca executado. Não houve conexão a fm.exe, gravação em
partida, abertura da interface original nem visita a endereços históricos.

| Referência | Identificação verificada |
| --- | --- |
| FM2008.mapping | `e11d52cd22d33cb7f00aa63795c0e3cb92b4944f` (merge do PR #12) |
| FMRTE2008 | `cac57cad924126c40d4a7afdcc79fb1e4ffe22de` |
| FMRTE.exe | 649.728 bytes; blob Git `2b156045198cc43e6314301a3799ef6d15756a7d` |
| SHA-256 do EXE | `e7ba25394eb1f69fc73814a4cbe198a45a5681670f7472a07d9ba9f2a0b3fb07` |

Foram recuperados 140 arquivos do mapping pelo GitHub e comparados os
respectivos hashes Git com a árvore da revisão: zero divergências.
No repositório original, EXE, config.xml e os dois catálogos foram recuperados
e conferidos pelos hashes Git e SHA-256 de tools/auditoria_global.py.
Os arquivos de imagem não foram necessários para esta análise funcional.
Não publicamos cópia do executável nem alteramos o repositório de referência.

## Metodologia e resultado verificável

1. O verificador existente cruzou as matrizes, símbolos, dependências,
   chaves e testes e validou o grafo de dependências.
2. Foi executado o leitor CIL sobre todos os métodos do executável, com
   comparação dos índices, dos eventos e das chamadas de escrita.
3. Para cada um dos 59 IDs, foram conferidos todos os RIDs citados, e
   localizados o símbolo de implementação e o caso de teste no AST Python.
   Os resultados foram cruzados com o log da nova execução; os 59 casos
   referenciam 52 testes distintos, todos aprovados.
4. Foi revista a cobertura à luz dos módulos de domínio, dos nove painéis
   editáveis, da sessão, das opções e de Desktop.build. O parecer por item
   distingue o comportamento já disponível do que ainda exige integração.
   A conferência dos corpos CIL e o parecer documental não constituem uma
   prova semântica instrução por instrução de todos os percursos possíveis.

| Indicador | Resultado |
| --- | ---: |
| Cenários da matriz | 59 |
| RIDs distintos referenciados na matriz | 316 |
| Corpos CIL confrontados com o índice | 1.375 |
| Candidatos a eventos | 199 |
| Chamadas de escrita 602–605 | 262 |
| Chaves distintas de idiomas | 550 |
| Testes coletados na base | 346 |
| Testes aprovados na base | 343 |
| Testes ignorados na base | 3 |
| Falhas na base | 0 |
| Testes pós-auditoria (inclui 2 novos testes) | 348 |
| Aprovados pós-auditoria | 345 |
| Ignorados pós-auditoria | 3 |
| Homologação real | 0/236 |

Ambiente local Linux, Python 3.12.16, FMRTE_EXE definido. Os três testes
ignorados são test_desktop.DesktopTests.test_native_window,
test_loader.NativeTests.test_local_buffer e test_loader.NativeTests.test_version_resource.
Resultados da nova execução não substituem o CI da main ou do novo PR.
Os testes de referência CIL foram executados, não ignorados.
A suíte de edição exercita os 158 campos em memória sintética nas quatro
builds (632 combinações campo/build); isso não prova 236 cenários completos
nem a validade de cada endereço em uma partida real.

## RID 87: carregamento legado sem ligação estática

RID decimal 87, token MethodDef 0x06000057, FMRTE.frmMain.button1_Click:
68 instruções, MaxStack 5, três locais (string, int32, string[]).

| Offset CIL | Evidência observada |
| --- | --- |
| IL_0000–001B | Consulta Debug e inicia Stopwatch se ativo. |
| IL_0022 | Chamada a ScanFunctions.loadFMProcess, RID 585, token 0x06000249. |
| IL_0028–004D | Se retorno 1, atualiza texto do formulário com versão e chave 0004. |
| IL_004E–0094 | Se -2, exibe mensagem localizada (0001) e versão. |
| IL_0095–00B6 | Se -1, exibe diálogo com 0005 e 0006; outros retornos encerram sem mensagem adicional. |

Confronto com RID 132 (btnLoad_Click, 105 instruções): ambos chamam RID 585
(IL_0022 em 87, IL_0051 em 132); o 132 redefine gameLoaded, inicializa barra,
registra eventos de progresso, atualiza lblGameVersion e trata também -3.
O RID 84, InitializeComponent, contém ldftn para 132 em IL_199C.
A varredura de todos os operandos de token nos 1.375 corpos não encontrou
referência a 0x06000057; também não encontrou nome button1 em Field ou
MemberRef. O único MethodDef com esse nome é 87. Portanto, é plausível
que se trate de um manipulador antigo que permaneceu no binário, não de
uma função acessível adicional. Não se prova ausência de reflexão ou
ligação dinâmica com esta análise.

Decisão proposta: manter os 59 requisitos, sem inventar FM-060 nem ligar
artificialmente o manipulador 87. Registrar evidência contextual para
FM-001, FM-002 e FM-015; manter a linha histórica sem vínculo no mapa de
eventos até observar o formulário em execução. O aceite em Windows deve
confirmar se existe comando independente inacessível ao índice estático.
O comportamento útil (carga, identificação, diagnóstico, mensagens de
falha) pertence ao fluxo principal de carregamento.

## As categorias da Fase 13 não são notas de qualidade

| Categoria histórica | Total | Interpretação atual |
| --- | ---: | --- |
| Consulta | 15 | Leitura/conversão/navegação detectada; algumas linhas já ganharam edição ou persistência local. |
| Prévia | 33 | Transformação local ou painel gravável parcial em simulação; não significa que toda escrita esteja ausente. |
| Parcial | 11 | Fluxo de API disponível com lacunas gráficas, nativas ou de persistência real. |

Não alteramos as categorias históricas de cobertura.csv para manter uma
base comparável. O CSV desta auditoria registra as diferenças. Destaques:

- FM-029/030/034: SPORT já grava 11 campos esportivos, incluindo condição,
  moral, CA/PA, reputações, valor e preço pedido; falta completar os dados
  pessoais e a experiência de edição. FM-029 não é integral só por haver
  campos graváveis. FM-034 ainda precisa de editor e teste em partida.
- FM-012/026/035: a Fase 12 já integra preferências de moeda/escala e
  prepare_displayed; o resíduo bruto não modificado deve ser preservado.
  A classificação de FM-026 como consulta não implica ausência de configuração.
- FM-005/009/010/044/045/048/049/056/059: a API de painéis já escreve parte
  dos campos em memória sintética. Não confundir prévia histórica com
  ausência total de gravação.
- FM-006–008/014/028/031–033/037–043/050–051: não há painel específico
  abrangente para máscara, contratos, relações, nomes, personalidade,
  marcadores médicos, estádio e filiações. Certos grupos existem na
  clonagem ou em operações coletivas, mas não substituem edição individual.
- FM-016/020/021/022/023/024/025/053/054/055/058: a infraestrutura parcial
  está integrada, mas não apresenta o fluxo original completo de seleção,
  abas, confirmação, batch e persistência em jogo.

## Divergências de maior risco e decisões

| Grupo | Evidência/risco | Requisito para fechamento |
| --- | --- | --- |
| A01/A02/A10; FM-005/016/035/036/053–058 | Original chama rotinas amplas e ignora os 262 retornos de escrita; posições MAC/MAD podem se inverter. | Isolamento por campo, sentinelas assimétricas, falha parcial explícita, releitura e restauração comprovadas. Não reproduzir corrupção. |
| FM-028/032/047 | Possível sobreposição de marcador médico com sobrenome e bases diferentes em híbridos. | Não ampliar escrita enquanto a estrutura estiver ambígua; comparar nome, estado, ambas as carreiras e bytes adjacentes. |
| FM-048/049 | WageUsed sem escrita equivalente; moral relida em vez de gravada pelo legado. | Manter folha usada protegida; registrar correção de moral, validar efeito real. |
| FM-013/035/055 | CA/PA temporárias em perfil, quantização de atributos e moral 100 no lote. | Guardar valores brutos, distinguir perfil temporário de edição persistente, reabrir a partida. |
| FM-003/018/019/020 | Prefixo literal e identidade explícita diferem de pesquisa legada/seleção implícita. | Comparar homônimos, metacaracteres, IDs cruzados, histórico e recarga. |
| FM-008/043/051 | Vetores, ponteiros e tipos desconhecidos. | Revalidar destino, preservar bytes desconhecidos, bloquear contagens/links inválidos. |
| FM-059 | Ranking e pontos FIFA têm rótulos sem campo comprovado. | Investigar em cada build; não expor campo gravável por inferência. |
| FM-016/053–058 | Escrita não atômica; recibo não autentica o save e restauração não é automática para falha incerta. | Registrar tentativas, prefixo confirmado e identidade; revalidar e recuperar cópia se necessário. |

### Limites da interface

Desktop.build cria cabeçalho, três botões externos, minimizar/fechar e
bandeja opcional. A sessão pode ser aberta em leitura pelo comando janela,
mas não há interface de carga/reload, status, pesquisa, árvore, fichas,
diálogos, editor de campos, salvar, preferências, grade de elenco ou
central de clonagem. Esses fluxos existem em graus diferentes na API/CLI.
A futura UI será funcionalmente equivalente, com design visual próprio,
sem copiar a interface ou seus ativos visuais.

## Plano de implementação integral

Os números das fases são propostas e os IDs individuais estão na matriz.
Prioridade transversal: identidade e edição segura antes de ampliar a UI.
FM-016 deve ser consolidado antes dos novos editores de 14.4, ainda que
seu fechamento de interface esteja na 14.5.

| Fase | Escopo | Critério de saída |
| --- | --- | --- |
| 14.2 | RID 87, divergências estruturais e protocolos de captura | Confirmar alcance visual do 87, sobreposições, bases híbridas, marcadores, campos desconhecidos; manter bloqueios se inconclusivo. |
| 14.3 | 15 consultas (incluindo edição já existente em 029/030/034), sessão e resolução | Fixar build/identidade, estado de carga, pesquisa, moeda/data, listas, contexto; separar leituras puras de alterações. |
| 14.4 | 33 prévias e editores de domínio | Criar planos específicos para campos confirmados e compor os existentes: máscara, personalidade, contratos, relações, dados pessoais, estádio e filiação. Testar isolamento, cancelamento e releitura. |
| 14.5 | 11 parciais, sessão e operações coletivas | Fechar FM-016 primeiro na API; integrar abas, navegação, opções e lotes; validar proteção de origem/destino, 15 exclusões, recibos e recuperação. |
| 14.6 | Interface gráfica integrada | Implementar fluxo de carga → pesquisa → ficha → edição → prévia → confirmação → releitura, com status, diálogos, abas, teclado e idioma. UI própria e sem cópia visual. |
| 14.7 | Homologação real nas quatro builds | Executar 236 cenários, mais variantes de falha, em cópias independentes do mesmo save para legado e reconstrução; registrar resultado de memória e de save reaberto. |
| 14.8 | Auditoria final | Matriz completa, evidências por build, divergências classificadas como equivalência, correção, extensão, falha, inaplicável justificada ou inconclusiva. |

Não avançar para escrita real de campos críticos sem confirmar estrutura,
identidade e largura. Evitar modificar campos protegidos para igualar um
defeito do original. Antes de cada merge: testes de regressão, CI, comparação
de matriz e atualização de evidência; não promover automaticamente status
só por passar um teste sintético.

### Protocolo de homologação real

Builds: 44497 (8.0.0), 48774 (8.0.1), 52395 (8.0.2 v1), 52512
(8.0.2 v2). Por combinação de ID/build: registrar hashes e versões do
executável e código, ambiente Windows, identificação da cópia da partida,
idioma/moeda/escala, entidade e papel, cenário e entrada, estado inicial,
resultado do legado, resultado da reconstrução, comparação de campos
adjacentes, releitura imediata e após salvar/reabrir pelo jogo, resultado de
cancelamento/restauração quando aplicável, evidências e veredito.
Sem essa evidência, deixar como pendente; não extrapolar entre builds.

## Reproduzir

Na raiz da revisão de auditoria, com o original recuperado na pasta irmã:

```sh
python tools/validar.py
python -m tools.auditoria_global --original ../FMRTE2008
python -m tools.cil ../FMRTE2008/FMRTE.exe 87 132 585
FMRTE_EXE=../FMRTE2008/FMRTE.exe python -m unittest discover -s tests -v
```

Os dois testes adicionais em tests/test_fase14.py protegem o registro de
auditoria e a evidência estática do RID 87. O segundo exige FMRTE_EXE.
O CSV é um registro histórico da base e não deve ser reescrito para
simular resultados de novas revisões. Atualizações de cobertura, código
funcional e homologação serão feitas nas fases seguintes.

# Fase 08 · Preservação funcional do FMRTE 2008

Para a implementação posterior de FM-016, consulte a [fase 09](edicao.md). As contagens abaixo são históricas.

**A reconstrução permite consultar dados e simular edições. A preservação integral permanece em aberto.** O primeiro fluxo a completar é pesquisar dois jogadores, alternar entre eles, editar um painel e provar que somente a alteração pretendida persistiu. Sem esse fluxo, um teste de conversão ou uma cópia local correta pode esconder falhas de seleção, endereço ou gravação.

Base auditada [e72efa0](https://github.com/marcosvilhena87/FM2008.mapping/tree/e72efa0b69c4c6ebd3e5d2012ad0365c2bbea7d3), após o PR #6. Referência [FMRTE2008 cac57ca](https://github.com/marcosvilhena87/FMRTE2008/tree/cac57cad924126c40d4a7afdcc79fb1e4ffe22de). SHA-256 do FMRTE.exe `e7ba25394eb1f69fc73814a4cbe198a45a5681670f7472a07d9ba9f2a0b3fb07`. O executável foi lido como dados. Não houve execução do editor nem acesso a uma partida.

## Como conferir os 59 itens

Cruze o ID da [matriz original](matriz.csv) com a [revisão individual](cobertura.csv). A primeira fornece os RIDs, chaves XML, cenário, módulo e arquivo de teste. A segunda identifica o símbolo Python, um teste de referência, dependências de consolidação, etapa, lacuna e critério de aceite futuro. O teste citado cobre uma parte do comportamento e pode servir a vários itens. Os estados históricos permanecem intactos.

| Alcance demonstrável | Itens | Interpretação |
|---|---:|---|
| Consulta | 12 | Leitura, busca, seleção auxiliar ou conversão. Inclui dados de painéis ainda sem edição completa. |
| Prévia | 36 | Há transformação ou escolha local no domínio. Pode faltar integração entre controles, validação ou persistência. |
| Parcial | 2 | A operação de seleção existente omite uma etapa explícita do próprio cenário. |
| Ausente | 9 | Falta o fluxo correspondente, ainda que existam componentes reutilizáveis. |

Os 50 registros históricos com estado implementado correspondem às três primeiras linhas. Nenhum dos 59 tem homologação em jogo registrada. As categorias são exclusivas por cenário. Os totais não medem proporção do código, esforço ou equivalência funcional.

## Conferência independente do inventário

O leitor CIL do projeto conferiu os 1.375 corpos gerenciados por RID, tipo, nome, quantidade de instruções, referências de delegados e de chamadas internas contra [metodos.csv](indices/metodos.csv). A matriz cita 316 RIDs distintos. Métodos auxiliares, acessores e inicializadores podem servir a vários cenários. A contagem de referências diretas não mede alcance em execução. Por exemplo, o contrato de empréstimo reutiliza um método virtual da base. Procurar apenas chamadas nominais a 364 perderia esse caso.

O [mapa dos 199 candidatos a eventos](eventos-cobertura.csv) aplica o critério do [inventário](inventario.md) e separa a evidência de interface da implementação Python.

| Grupo | Total | Destino da revisão |
|---|---:|---|
| Referência direta | 106 | O RID com corpo aparece na matriz. Pode ter vários IDs. |
| Associação contextual | 72 | Vínculo editorial pelo controle ou família, incluindo conclusão de tarefas, foco e validação. Exigir teste de interface antes de considerar coberto. |
| Apenas ret | 20 | Nenhuma ação no corpo. Não deduzir uma função faltante pelo nome. |
| Sem vínculo | 1 | RID 87, button1_Click, mostra mensagens e não tem chamada ou delegado no índice. Investigar visibilidade em execução antes de criar novo requisito. |

Os RIDs 37 e 38 são acessores de Clickable. O filtro textual também os encontra. Isso explica por que os 199 candidatos não equivalem a 199 botões. O índice não detecta todo despacho por reflexão ou código nativo.

A conferência de hashes incluiu os dois arquivos de idioma e config.xml. Foram comparadas as chaves com [idiomas.csv](indices/idiomas.csv), com 546 em inglês, 544 em português, 540 comuns e 550 na união. Entre as dez exclusivas estão btnClearList só em inglês e 6019 só em português. Há uma chave vazia em português. Igualdade de chaves não prova tradução correta. Os rótulos nacionais 0032 e 0033 coincidem em português apesar de códigos distintos.

## Fluxos ausentes e recortes incompletos

| ID | Evidência no original | Consequência na reconstrução |
|---|---|---|
| FM-016 | 131 percorre os controles do painel e despacha save virtual. O corpo base 5 apenas retorna. | Não existe comando equivalente de persistência. A unidade de alteração varia por painel. |
| FM-017 e FM-052 | 108 adiciona a listItems, 166 esvazia as duas listas e 167 reage à escolha. 1142 e 1143 também adicionam à mesma lista. | Selection e SquadSnapshot.selection não compartilham essa lista. O teste do elenco com um único jogador não distingue selecionar um de selecionar todos. |
| FM-020 e FM-021 | 109, 110, 116, 170 e 171 tratam árvore e deslocamento. 1090–1092 tratam vínculos. | Falta manter nó, anterior, próximo e alvos de contexto entre fichas. Resolver um endereço é só uma parte. |
| FM-022 e FM-023 | 138, 142, 147 e 165 controlam a janela. 172–174 encaminham para página, ajuda e relato de erro. | Faltam ciclo da bandeja e três comandos externos. Os endereços HTTP históricos foram examinados sem abri-los. Disponibilidade desconhecida. |
| FM-024 e FM-025 | 65–69, 115, 168 e 639 ligam opções, idioma e gravação de configuração. | Faltam confirmação, cancelamento e recarga global. Referência inicial com english.xml, Pound, Debug desativado e multiplicador 5. |
| FM-029, FM-030 e FM-034 | 422 popula campos, 423 encaminha a gravação e 716 trata dados esportivos. | PlayerInfo lê e converte. Faltam edição individual integrada e testes de ida e volta de valores brutos, inclusive campos que não passam pelos perfis. |
| FM-057 e FM-058 | 1080–1086 mantêm destinos e aplicam exclusões. | Não há central de clonagem. Personality.clone_from não coordena identidade, atributos, posições e informações. |

### Efeitos indiretos e risco de perda de dados

O verificador recontou as chamadas a 602–605 por método chamador, largura e instrução seguinte. As 262 chamadas em 16 métodos são seguidas de pop. A [análise simbólica prévia](indices/auditoria.csv) classifica 259 pares simétricos, duas inversões e uma releitura destrutiva. Há ainda 22 leituras selecionadas sem gravação direta pareada. Essas leituras incluem campos protegidos. A nova contagem não reconstitui por si só bases, condições, permissões ou o resultado da chamada.

| Risco e IDs da [auditoria anterior](auditoria.md) | Decisão de consolidação |
|---|---|
| A01, A02 e A10 · 20, 423, 1085 e 1144–1146 chegam a 749, que pode chamar 845. | Isolar mudanças por campo. Usar MAC e MAD diferentes como sentinelas mesmo ao editar movimentos, clonar ou curar. Comparar o legado em simulação. Interromper e registrar falha parcial sem anunciar sucesso. |
| A03, A04 e A09 · bases pessoais de híbridos diferem em 236 bytes, o marcador médico pode coincidir com sobrenome e 1233 omite dados do tipo 1. | Bloquear alterações ambíguas. Capturar carreiras separadas, sobrenome e estados antes e depois. Desconhecido não equivale a saudável. |
| A05 e A06 · 1054 relê moral e 1023 omite WageUsed. | Separar valor mostrado, solicitado e persistido. Confirmar eventual recálculo da folha antes de permitir edição. |
| A07, A08 e A12 · último atleta omitido, lacunas, ausência de contrato e moral 100 frente a 1–20. | Mostrar resultado por slot inclusive em elenco unitário. Comparar 100 com a escala individual sem aplicar conversão presumida. |
| A11 e A17 · versão de contingência, PID ambíguo e diferença entre legenda e despacho. | Manter recusa de identificação incerta. Comparar resultados por tipo e ID, inclusive nações do seletor auxiliar e metacaracteres da busca. |
| A13–A16 · capacidades temporárias, quantização, idade e limite de relações. | Verificar CA e PA após reabrir, preservar 99 sem reedição, distinguir idade civil e testar contagens 199 e 200. |

Em 1085, o registrador local 3 recebe currentP e os ponteiros são redirecionados antes de savePlayer. Há risco de reutilizar estado entre alvos. A análise estática não prova corrupção. As 15 opções marcadas **excluem** grupos da cópia. Na ordem do switch, são nome e sobrenome, apelido, nacionalidade, nascimento, personalidade, atributos, posições, valor, preço pedido, jogos internacionais, gols internacionais, jogos de base, gols de base, altura e peso. Testar nenhuma, todas, cada uma isolada e combinações com dois destinos distintos. Repetir em ordem inversa, comparar o doador e recusar identidade obsoleta. Verificar separadamente o efeito nos contratos alcançados por 749.

## Dependências entre entidades

| Percurso | Invariante a demonstrar |
|---|---|
| [Player](player-final.md) e [Staff](staff.md) → identidade, personalidade, contrato e [dupla carreira](player-staff.md) | Uma pessoa híbrida pode ter dois blocos de capacidade. Uma alteração técnica não pode atingir o bloco esportivo. Validar também treinador humano e pessoa sem contrato. |
| Player e Staff → contrato → Club e Team | Distinguir empregador, equipe atual e empréstimo. Recarregar o índice após troca de partida. Não reutilizar um slot só porque o nome coincide. |
| [Club](club.md) → Team → [elenco](squad.md) → Player | Conferir proprietário, categoria e jogadores antes de qualquer lote. A equipe reserva não deve receber alterações da principal. |
| [Nation](nation.md) → seleções → estádio e pessoas | Separar nacionalidade, seleção e clube. Conferir estádio ausente e compartilhado, códigos de UE 1 e 2 e conversão de índice do painel. |
| [League](league.md) → Standing → Team → Club ou Nation | Preservar linha física, posição exibida e última posição histórica. Conferir sete campos editáveis, pontos com sinal e ponteiro intacto. Testar jogos contra vitórias, empates e derrotas. Só exigir balanço global em tabela fechada e não impor fórmula de pontos. |

## Plano de consolidação

O campo depende no CSV define pré-requisitos de trabalho, não um grafo completo de chamadas. A sequência abaixo trata primeiro os componentes compartilhados. O contrato de persistência da etapa B precisa ser aplicado a cada edição das etapas seguintes.

| Etapa | Escopo | Critério de saída |
|---|---|---|
| A · 11 itens | Fixar a sessão de leitura, build, data, moeda e resolução de identidades. Capturar referências antes de editar. | Quatro conjuntos reproduzíveis. Versão desconhecida, leitura truncada, recarga e homônimos não deixam seleção inválida ativa. |
| B · 8 itens | Implementar FM-017 e FM-016 primeiro com memória simulada. Integrar árvore, links, janela, opções e idiomas. | Duas fichas, uma alteração, cancelamento, recarga, falha intermediária e releitura. Relatar o que já mudou. Testar comandos externos com substitutos locais. |
| C · 35 itens | Completar editores individuais, vínculos, comissão, seleção de elenco, nações e classificação. | Para cada linha do CSV, verificar edição isolada, limites, bytes vizinhos e referências compartilhadas. Suspender campos com endereço não comprovado. |
| D · 5 itens | Integrar FM-053–055 e FM-057–058 após estabilizar edição individual. | Execução por alvo, origens intactas, exclusões verificadas, relatório de falhas e reabertura de todos os afetados. |

**Homologação transversal.** Executar os 59 cenários nas builds 44497 (8.0.0), 48774 (8.0.1), 52395 (8.0.2 v1) e 52512 (8.0.2 v2). São 236 combinações planejadas antes das variantes. As duas últimas compartilham o descritor nacional e divergem em 16 no tipo da seleção. Não extrapolar um resultado entre elas. Partir de cópias independentes da mesma partida por build para original e reconstrução. Registrar ID, build, revisão, idioma, configuração, entidade, passos, valores antes e depois, releitura e reabertura, evidência e veredito. Distinguir equivalência, correção documentada, extensão, falha e inconclusivo. Fechar cada cenário apenas quando houver evidência para as quatro builds ou justificativa verificável de inaplicabilidade. Nenhuma dessas 236 combinações foi executada em partida nesta revisão.

## Reprodução

Na raiz, com Python 3.9 ou posterior, execute a conferência local. O terceiro comando exige a pasta original na revisão indicada. Para regenerar o mapa de eventos acrescente `--gerar-eventos` ao verificador.

```sh
python tools/validar.py
python -m tools.auditoria_global
python -m tools.auditoria_global --original ../FMRTE2008
FMRTE_EXE=../FMRTE2008/FMRTE.exe python -m unittest discover -s tests -v
```

Sem o executável, a suíte valida os índices versionados, os vínculos por nome, o plano sem ciclos e os cenários sintéticos. Definir FMRTE_EXE habilita também a conferência binária. A conferência XML exige a opção --original. O verificador detecta mudanças estruturais. A interpretação funcional, os critérios de aceite e as associações contextuais exigem nova revisão quando o código mudar.

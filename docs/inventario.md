# Inventário funcional do FMRTE 2008

**Fase 00.2 · Análise estática da [revisão cac57ca](https://github.com/marcosvilhena87/FMRTE2008/tree/cac57cad924126c40d4a7afdcc79fb1e4ffe22de)**

A [matriz](matriz.csv) reúne 59 cenários para reproduzir na versão original. A unidade de contagem é um comportamento testável ou uma família de ações relacionadas. Um botão pode participar de vários cenários. Todos aguardam validação com o FM 2008. A análise cobriu os corpos gerenciados do executável PE32, os dois idiomas, a configuração e os nomes dos recursos. Não houve execução do editor, leitura de partida ou alteração de dados do jogo.

## Como conferir as evidências

Os números entre parênteses são RIDs decimais da tabela MethodDef do executável fixado. Para examinar uma ação, localize o RID nos [métodos](indices/metodos.csv), veja o manipulador nos [eventos](indices/eventos.csv) e procure os campos e propriedades usados. Por exemplo, o botão de cura (1144) é associado pelo inicializador 1136, altera IsInjured (718) e chama savePlayer (749). A matriz reserva FM-053 para comparar a equipe selecionada com outra equipe.

| Índice | Registros | Interpretação |
| --- | ---: | --- |
| [Métodos](indices/metodos.csv) | 1.375 | Dos 1.421 registros, 46 não têm corpo com RVA. Chamadas e delegados diretos são indexados pelo token MethodDef. |
| [Eventos](indices/eventos.csv) | 199 | Alvos de delegados em tipos de interface e candidatos por sufixo de clique. Vinte contêm apenas retorno. |
| [Campos da interface](indices/campos_ui.csv) | 674 | Campos atribuídos no inicializador, incluindo componentes auxiliares. A coluna usos inclui a inicialização. |
| [Propriedades](indices/propriedades.csv) | 301 | Acessores get/set e ocorrências literais do nome. Setter não garante edição pela tela. |
| [Idiomas](indices/idiomas.csv) | 550 | União das chaves, presença em cada arquivo, literais e campos homônimos. |
| [Recursos](indices/recursos.csv) | 21 | Nomes do manifesto, sem extração das imagens incorporadas. |
| [Barra](indices/barra.csv) | 19 | Arquivos externos e ocorrências literais do caminho relativo. |
| [Atalhos](indices/atalhos.csv) | 24 | Alvos dos perfis de movimentos e dos botões de posição. |

Um traço indica ausência de correspondência pelo critério da coluna. Chamadas virtuais podem apontar para a classe base. Reflexão, nomes construídos em execução, tradução automática pelo nome do controle e referências externas podem escapar desses índices. A presença de um manipulador não estabelece visibilidade, permissões ou efeito final.

## 1. Inicialização, opções e salvamento

A abertura lê configuração, idioma e botões (86). As opções enumeram idiomas e moedas e permitem confirmar ou cancelar (65–71). O config.xml distribuído usa english.xml, libra, depuração desligada e multiplicador 5. A confirmação admite multiplicadores 1 e 5. As conversões históricas usam 1 libra para 1,45 euro ou 1,93 dólar, multiplicam ou dividem e arredondam para inteiro (1093–1096, 1101). Conferir cada tela separadamente. A rotina de calendário soma dias a 1º de janeiro do ano informado (1097).

Carregar (132, 585) procura o processo, inicializa estruturas, seleciona versão e aciona rotinas de contratos, equipes, ligas, jogadores e pessoas. Há tratamento de jogo ausente, falha de carga, progresso e conclusão (133–137). Os métodos independentes de carga de nações e clubes (588–589) não têm chamada direta no índice.

| Texto de versão | Build comparada em SetGameVersion (960) | Identificador |
| --- | --- | --- |
| 8.0 | 44497 | v8_0_0 |
| 8.0.1 | 48774 | v8_0_1 |
| 8.0.2 | 52395 | v8_0_2v1 |
| 8.0.2 | 52512 | v8_0_2v2 |

**Versão desconhecida.** O original exibe um aviso e ainda pode prosseguir. Para 8.0 e 8.0.1 escolhe a família correspondente. Para 8.0.2 desconhecida e versão sem correspondência usa v8_0_2v2. Isto merece teste isolado somente de leitura. Uma proteção adicional contra gravação seria uma decisão da reconstrução.

**Salvar (131)** verifica se o jogo foi carregado e percorre os controles do painel de edição. O método virtual da tela define o alcance. Atributos (1134) e posições (395) delegam a grupos específicos. Dados pessoais (423) e movimentos (20) chamam savePlayer, que também alcança personalidade, informações, posições, atributos e contratos (749). O indicador de sucesso não prova persistência. Clonagem e ações coletivas chamam savePlayer dentro do clique.

## 2. Busca e navegação

- A busca principal (89, 94–95) separa ID de nome. Por ID consulta jogador, clube e comissão técnica. Por nome registra três tarefas para essas famílias. Os métodos dedicados a nações (90, 97, 100, 105) não aparecem nesse despacho. O texto 0034 é insuficiente para afirmar busca nacional na janela principal.
- O seletor auxiliar (484–496) tem rotas por nome e ID para clubes, jogadores e nações, além de seleção de nomes e confirmação ou cancelamento. As relações usam seletores de pessoa, nação e clube (549–552).
- A seleção alimenta a árvore e as listas (108–110, 166–167). A tela atual do jogo (169) tenta resolver equipe, jogador, nação ou liga. Os botões anterior e próximo percorrem nós irmãos (170–171). O cabeçalho contém links contextuais (60, 1090–1092).
- A janela pode ser movida, minimizada, restaurada pela bandeja e fechada (138, 142, 147, 165). Há ações externas de página inicial, ajuda e relato de falha (172–174). Os destinos históricos não foram acessados.

## 3. Pessoas, atributos e posições

A montagem e a seleção da árvore (110, 116) distinguem jogador, profissional da comissão e pessoa com papel duplo. Os ramos variam conforme o tipo. A comissão possui dados pessoais, atributos próprios, contrato e relações conforme o ramo. O perfil duplo combina painéis de atleta e comissão.

- **Identidade e condição (416–425)** — seleção de nomes, nacionalidade, nascimento, altura, peso, capacidade atual (CA), potencial (PA), três reputações, valor, preço pedido, jogos e gols principais e de base, fadiga, ritmo, condição e moral. Lesão e suspensão têm eventos próprios (424–425).
- **Personalidade (422, 673)** — adaptação, ambição, controvérsia, lealdade, pressão, profissionalismo, espírito esportivo e temperamento.
- **Atributos (205–206, 1133–1134)** — PlayerAttributes possui 55 propriedades incluindo PID, com campos técnicos, mentais, físicos, pés e goleiro. CoachAttributes possui 40, incluindo treinamento, avaliação, gestão e tendências táticas. Os nomes originais constam no índice de propriedades, inclusive grafias irregulares. Há validação, coloração e ajustes unitários em lote (1117–1122, 1131–1132).
- **Posições (379–395)** — quinze atalhos atribuem 20. Goleiro e líbero usam um campo cada. Os outros treze alteram dois campos cada. O índice de atalhos discrimina os pares.
- **Movimentos preferidos (11–30)** — 48 opções, chaves 4000–4047, seleção total, limpeza total e nove perfis. A rotina 16 marca bits ativos sem limpar os demais explicitamente. Testar aplicação cumulativa. O índice registra as chaves associadas a Iker, Dani Alves, Carvalho, Terry, Fabregas, Kaka, Ronaldo, Messi e Rooney.

### Perfis de atributos

Valores passados pelos manipuladores 195–202 e 1123–1130. A coluna de lesão mostra a substituição explícita do texto InjuryProne após o ajuste coletivo. O traço indica ausência dessa substituição. CA e PA são argumentos dos auxiliares 196 e 1124. Este último altera um objeto local sem chamar savePlayer, por isso é importante reler os valores.

| Perfil | Jogador com multiplicador 1 | Jogador com multiplicador 5 | Comissão | CA | PA | Lesão |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Legend | 100 | 20 | 20 | 200 | 200 | 1 |
| World Class | 80 | 16 | 16 | 160 | 190 | 2 |
| International | 70 | 14 | 14 | 140 | 170 | 3 |
| Pro | 60 | 12 | 12 | 120 | 150 | 4 |
| Average | 50 | 10 | 10 | 100 | 130 | 4 |
| Poor | 25 | 5 | 5 | 50 | 100 | — |
| Very Poor | 5 | 1 | 1 | 1 | 50 | — |

## 4. Contratos e relações

O painel (279–284) trata salário, bônus de presença, gol e partida sem sofrer gol, datas, número, papel no elenco e felicidade. A lista de insatisfações contém 64 entradas (269, 2000–2063), com ações de limpar e marcar todas (275–276). O evento 284 combina situação de transferência e empréstimo. Editar essa situação não demonstra movimentação direta de atleta entre clubes.

O empréstimo possui salário, datas e preço acordado. As chamadas virtuais de 281 e 749 referenciam Contract.saveContract (357). LoanContract redefine esse método (364). Testar separadamente contrato comum, empréstimo e ausência de vínculo. As relações (543–557, 1152–1155, 1332) envolvem seleção de entidade, tipos e intensidade. Verificar também alvo ausente e pessoa desconhecida.

## 5. Clubes, nações e competições

| Tela | Evidência funcional | RIDs |
| --- | --- | --- |
| Clube | Status profissional, reputação, posição anterior, moral, instalações, base, academia, públicos mínimo, médio e máximo | 577–578, 1054 |
| Finanças | Caixa, orçamento restante, transferências, salários usados e previstos, percentual disponível | 578, 1023 |
| Estádio | Capacidade, assentos, uso, expansão e dimensões do campo em telas de clube e nação | 577, 1076, 1161 |
| Filiações | Seleção dos clubes, data, pagamento anual, sete benefícios adicionais e seis opções principais | 214–224, 228–229, 1060 |
| Nação | Desenvolvimento, participação na UE, importância, economia, padrão da liga e reputação | 541, 1161–1162 |
| Elenco | Equipe, categorias de base, B e C. Grade com nome, CA, PA, nação, idade e estatísticas internacionais. Duplo clique e inclusão coletiva na lista | 1138–1143 |
| Liga | Posição e equipe na grade. A gravação alcança jogos, vitórias, empates, derrotas, gols pró, gols contra e pontos | 233–235, 306, 327 |

### Ações que exigem cópia descartável para teste

- Curar (1144) e remover suspensões (1145) percorrem o grupo selecionado, definem o respectivo indicador como falso e chamam savePlayer para cada jogador.
- Inspirar (1146) atribui felicidade 100, insatisfação 0, condição 10000, moral 100 e ritmo 10000 antes da gravação. São valores internos. Conferir o caso sem contrato e verificar se outros campos mudam.
- A central de clonagem (1080–1086) adiciona e remove destinos e processa uma lista. As 15 opções indicam **o que excluir da cópia** — nome e sobrenome, apelido, nacionalidade, nascimento, personalidade, atributos, posições, valor, preço pedido, jogos e gols internacionais, jogos e gols de base, altura e peso. Confirmar preservação da origem e de cada destino após releitura. Não presumir reversão automática em caso de falha.

## 6. Divergências e itens sem confirmação

Há 546 chaves em inglês, 544 em português e 540 compartilhadas. Nenhum dos arquivos repete chaves. O índice compara presença, sem avaliar qualidade linguística.

| Exclusividade | Chaves | Consequência para teste |
| --- | --- | --- |
| Inglês | btnClearList, tabPagNations, tabPagPlContract, tabPagPlayers, tabPage1, tabPage13 | Conferir limpeza da lista em português. As cinco chaves de abas não têm campo homônimo no índice. |
| Português | chave vazia, 0107, 6019, btnPlayerTransfer | 6019 é usada em relação com pessoa desconhecida (553). btnPlayerTransfer contém texto genérico e não tem campo homônimo. |

Os cliques 88, 139, 236 e 1139 são vazios. O duplo clique 1142 tem implementação própria. O botão de diagnóstico 87 não tem associação direta de delegado identificada. Classes auxiliares de varredura e congelamento não comprovam comandos disponíveis ao usuário. A investigação dinâmica deve registrar visibilidade, edição efetiva, efeitos indiretos, erros e diferenças entre builds antes de promover qualquer item a observado.

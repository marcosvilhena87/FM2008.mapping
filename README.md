# FM2008.mapping

Reconstrução modernizada do editor FMRTE 2008 para Football Manager 2008. O objetivo é preservar os comportamentos observáveis por versão e identificar separadamente cada extensão.

**Fase 14.5 · [Coleta dinâmica de campos candidatos](docs/fase14-5.md)** — Registro pareado antes/depois somente leitura; controles e validação de evidências. Aguardando partidas reais.

**Fase 14.4 · [Campos sem endereçamento comprovado](docs/fase14-4.md)** — Inventário CIL de 320 símbolos, correção da consulta de bônus por gol e diagnósticos somente leitura. Nenhum novo campo gravável; confirmação em jogo real pendente.

**Fase 14.3 · [Segurança e integridade de memória](docs/fase14-3.md)** — Propriedade centralizada, validação cruzada individual/coletiva e rechecagem por escrita. Homologação em jogo real pendente.

**Fase 14.2 · [Divergências estruturais e comportamentais](docs/fase14-2.md)** — Proteção adicional de nomes e carreiras em lotes, simulação controlada do RID 87 e limites de endereçamento. Homologação real pendente.

**Fase 14.1 · [Auditoria pós-PR #12](docs/auditoria-fase14-1.md)** — Revisão dos 59 cenários, [matriz individual](docs/auditoria-fase14-1.csv), investigação do RID 87 e plano de consolidação. Testes simulados não equivalem à homologação em partidas reais.

**Fase 13 · [Janela e bandeja](docs/janela.md)** — No Windows, instale `py -3 -m pip install pywin32` para a bandeja e execute `py -3 -m src.fm2008 janela`. Acrescente `--jogo` para conectar a sessão de leitura.

**Fase 12 · [Opções e idiomas](docs/opcoes.md)** — Consulte as preferências com `py -3 -m src.fm2008 opcoes`. Para aplicar português, use `py -3 -m src.fm2008 opcoes --idioma portugues.xml --confirmar`.

**Fase 11 · [Elencos e central de clonagem](docs/lotes.md)** — A sessão integrada prepara, confere e restaura lotes por jogador. Leia os limites antes de usar uma cópia de partida.

**Fase 10 · [Sessão, seleção e navegação](docs/sessao.md)** — A pesquisa e os elencos alimentam a mesma lista. A ficha ativa determina o destino da edição.

**Fase 09 · [Edição, salvamento e verificação](docs/edicao.md)** — A API prepara planos por entidade e compara os valores após gravar. A CLI continua em leitura. A escrita no Windows exige ativação explícita e ainda aguarda testes em partidas reais.

**Fase 08 · [Auditoria dos 59 cenários e plano de consolidação](docs/auditoria-global.md)** — Consulte a [cobertura por funcionalidade](docs/cobertura.csv) e o [mapa de eventos](docs/eventos-cobertura.csv). A homologação em partida continua pendente.

**Fase 07 · League e Standings** — Pesquise com `py -3 -m src.fm2008 --buscar "Liga" --tipo liga`. Consulte a classificação por ID com `--liga` ou pelo ID da equipe com `--liga-da-equipe`. Use `--previa-liga` para simular mudanças sem gravar na partida.

**Fase 06 · Nation** — No Windows, com uma partida aberta, pesquise com `py -3 -m src.fm2008 --buscar "Brasil" --tipo nacao`. Consulte o ID do país com `--nacao` ou o ID da equipe nacional com `--selecao`. A ficha mostra indicadores, convocações e estádios por seleção.

**Club e Team** — Consulte `py -3 -m src.fm2008 --buscar "Porto" --tipo clube` e use o ID do clube em `py -3 -m src.fm2008 --clube 77 --moeda EUR`. A ficha reúne as equipes, os estádios, as finanças e as filiações. O ID é ilustrativo. As prévias da API são locais.

**Fase 04.1 · Auditoria da comissão técnica** — No Windows com uma partida aberta, use `py -3 -m src.fm2008 --buscar "João" --tipo comissao` e depois `py -3 -m src.fm2008 --staff 12345` com o ID encontrado. Requer Python 3.9+. A homologação no jogo permanece pendente.

## Guia do projeto

- [Competições, classificação e prévias das sete estatísticas](docs/league.md)
- [Países, seleções e indicadores de Nation](docs/nation.md)
- [Club, Team, finanças, estádios e filiações](docs/club.md)
- [Comissão técnica, contratos e perfis](docs/staff.md)
- [Auditoria final de Player e limites da validação](docs/player-final.md)
- [Escolha da equipe e prévias coletivas](docs/squad.md)
- [Dupla carreira, atributos técnicos e endereçamento](docs/player-staff.md)
- [Lesões e suspensões individuais, marcadores e prévias](docs/player-status.md)
- [Nomes de jogadores, seleção e recarga](docs/player-names.md)
- [Movimentos preferidos, perfis e conversão da máscara](docs/preferred-moves.md)
- [Captura integrada e cobertura funcional de Player](docs/player-snapshot.md)

- [Relações, destinos e prévias em cópias](docs/relations.md)

- [Contratos, empréstimos e insatisfação](docs/contracts.md)
- [Personalidade de jogadores e comissão técnica](docs/personality.md)
- [Auditoria de leitura, gravação e ações coletivas](docs/auditoria.md)

- [Posições, função livre e 15 atalhos](docs/positions.md)
- [Atributos, escalas e simulação dos sete perfis](docs/player-attributes.md)
- [PlayerInfo, calendário, idade e moedas](docs/player-info.md)
- [Classe Player, dependências e diferenças entre builds](docs/player.md)
- [Pesquisa por nome, ID e tela atual](docs/pesquisa.md)
- [Uso e investigação do carregador](docs/carregamento.md)
- [Inventário funcional e índices de evidência](docs/inventario.md)
- [Referência e escopo](docs/referencia.md)
- [Matriz de rastreabilidade](docs/matriz.csv)
- [Método de investigação](docs/metodo.md)
- [Arquitetura proposta](src/README.md)
- [Validação e testes](tests/README.md)

## Plano de trabalho

| Fase | Entrega | Critério de conclusão |
| --- | --- | --- |
| 00.2 | Inventário estático concluído | Conferir os índices e as divergências documentadas |
| 01 | Carregamento | Reproduzir detecção e falhas por versão em modo de leitura |
| 02 | Pesquisa | Comparar resultados por nome e ID para cada entidade |
| 03 | Entidades | Conferir campos, relações e conversões por versão |
| 04 | Edição | Validar alterações isoladas, releitura e recuperação em cópias |
| 05 | Interface e homologação | Reexecutar cenários e listar diferenças residuais |

Execute `python3 tools/validar.py` na raiz para conferir a matriz.

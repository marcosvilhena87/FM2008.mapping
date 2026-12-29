# Base 800 e copropriedade na build 52395

O XML declara versão 8.0.0. Os três arquivos têm prefixo 02 01 74 61 64 2E 75 04 00 e fluxo zlib a partir do byte 9. A palavra em +6 é 0x475. Os fluxos de pessoas, servidor e cliente descompactam para 128084058, 31837286 e 15619342 bytes. O leitor aceita apenas os três hashes auditados. O executável e a base têm versões independentes.

    py -3 -m tools.coownership_db800 FM2008_DB_800.zip italia_integral_2007-07-13.json --save cruzamento_db800.json

O arquivo de destino deve ser novo. A execução não requer FM aberto. Não há extração para disco. O JSON contém rows por vínculo do save e sources por ID, com posições no fluxo descompactado, inclusive para clubes sem correspondência.

## Evidência e limites

A busca é dirigida pelo censo, não um parser integral da base. O mesmo ID ocorre em tabelas distintas. Para cada ocorrência, procurar nos 600 bytes anteriores uma lista de um ou dois FULL com referência pessoal igual à palavra anterior ao ID. Exigir tipo de proprietário zero, +60 igual à contagem menos um nesta amostra e datas válidas. O localizador cobre zero ou um auxiliar no primeiro contrato e nenhum no segundo. Os pares de 131 bytes validam o [leitor](coownership-source-52395.md) em dados reais. Rejeitar segmentos concorrentes. Conferir a sequência referência interna e ID público de clube nos dois catálogos. Trata-se de correspondência estrutural e não prova de identidade de instância ao longo do tempo.

Dos 127 jogadores, 108 apresentam dois contratos, 17 um e dois ficam sem segmento (Giorgio Di Vicino e Stefano Procida). Dos 233 registros encontrados, quatro apontam para outros clubes (Corrado Colombo, Andrea Bracaletti, Giampietro Perrulli e Marco Iovine). Portanto 229 correspondências para 254 vínculos. A ausência de segmento não prova ausência da pessoa. O campo inverse é condicional à passagem pelo bloco. Os campos original e original_checks continuam reservados à entrada imediata do bloco. Consultar db e comparison para o banco.

| Fim no save | Ajuste compatível | Preservação compatível | Padrão | Divergente | Sem par |
|---|---:|---:|---:|---:|---:|
| 29/06/2010 | 20 | 0 | 127 | 5 | 17 |
| Outros | 0 | 47 | 29 | 1 | 8 |

Os 20 casos vêm de 30/06/2008 (5) e 30/06/2009 (15). A data padrão 01/01/1900 aparece em 156 vínculos e não é prazo civil comprovado. Todos os 108 segundos contratos dos pares físicos carregam essa data. Nos controles do Empoli os primeiros vencem em 30/06/2010. Os segundos têm início e fim padrão, mesmo com saídas diferentes em Antonini/Piccolo e Abate/Volpato.

O modelo que aplica somente o ajuste de 52 semanas diretamente ao banco não reproduz os 29 padrões que terminam em 30/06/2010 nem os seis prazos explícitos divergentes. Estes envolvem Papa Waigo, Vanden Borre, Carcuro, Lamantia, Poli e Defendi. Investigar geração de datas ausentes, substituição de vínculos e outras escritas. As duas fontes disponíveis não registram o valor imediatamente antes da chamada.

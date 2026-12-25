# FM2008.mapping

Reconstrução modernizada do editor FMRTE 2008 para Football Manager 2008. O objetivo é preservar os comportamentos observáveis por versão e identificar separadamente cada extensão.

**Fase 00.1 · Estrutura inicial** — 14 itens com evidência de interface, nenhum comportamento homologado. Ainda não há editor executável.

## Guia do projeto

- [Referência e escopo](docs/referencia.md)
- [Matriz de rastreabilidade](docs/matriz.csv)
- [Método de investigação](docs/metodo.md)
- [Arquitetura proposta](src/README.md)
- [Validação e testes](tests/README.md)

## Plano de trabalho

| Fase | Entrega | Critério de conclusão |
| --- | --- | --- |
| 00.2 | Inventário completo | Classificar menus, ações e recursos dos dois idiomas e registrar divergências |
| 01 | Carregamento | Reproduzir detecção e falhas por versão em modo de leitura |
| 02 | Pesquisa | Comparar resultados por nome e ID para cada entidade |
| 03 | Entidades | Conferir campos, relações e conversões por versão |
| 04 | Edição | Validar alterações isoladas, releitura e recuperação em cópias |
| 05 | Interface e homologação | Reexecutar cenários e listar diferenças residuais |

Execute `python3 tools/validar.py` na raiz para conferir a matriz.

# Arquitetura proposta

- Aplicação coordena abertura da sessão, pesquisa e captura de dados. A interface consome esses serviços.
- Domínio representa jogador, clube, nação e relações por identificador. Capturas imutáveis permitem comparar estados.
- Adaptadores isolam leitura, conversão e diferenças entre versões. Uma sessão nova invalida índices e referências anteriores.
- Edição fica em serviço separado com validação de versão, conferência do valor anterior e releitura. Em divergência, interromper e registrar o resultado.

Capturas e serviços são escolhas de arquitetura. A paridade funcional será avaliada pelos cenários da matriz. O carregador usa Python e Win32. Consulte o [guia](../docs/carregamento.md).

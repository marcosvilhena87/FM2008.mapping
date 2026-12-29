# Origem dos vencimentos na build 52395

## Separação das rotinas

O CALL em 0x00909733 entra em 0x008E6F00. O CALL em 0x0090973A entra em 0x008E7180. A proximidade das chamadas não implica compartilhamento de registros.

O construtor 0x008F8C8F instala 0x0154ECD0 em TRANSFER_MANAGER+0x480. O descritor RTTI recuperado da tabela é `.?AV?$DEL_STEP_ARRAY@PAVWORK_PERMIT@@J$0BO@@@`. Em +0x4A0 fica outra tabela (0x0154ED48, COOWN_INFO).

0x008E6F00 percorre o vetor da base +0x78 (contagem +0x80, 0x00C1D590 e 0x00C1D4E0). Obtém equipe via +0x18C(0), testa +0x298 e resolve Nation com 0x00C7C7B0. Após 0x008DA440 e 0x00D57BC0 consulta +0x118 e 0x00CAA9D0. Um ramo chama 0x00C80A50 e 0x0079D6D0. O outro aloca 16 bytes com chave pessoal, zeros em +4/+6, palavra de +0x118()->+6 em +8 e nação em +12. Insere em +0x480 e aplica OR 4 no byte pessoal +0x1C. O fluxo comum chama 0x00DD6900 e termina ordenando duas listas quando há pelo menos dois elementos (comparadores 0x008DC9B0 e 0x00DD69B0). Não há escrita direta do vencimento contratual nesse corpo. Não se excluem efeitos indiretos em funções chamadas.

## Do fluxo serializado ao contrato

- 0x00C85B1A lê a contagem, 0x00C85B47 o discriminador e 0x00C85B59 chama a fábrica 0x00C7BE10. A tabela 0x00C7BF14 envia os tipos 0 e 5 ao mesmo construtor FULL_CONTRACT via 0x0058AD80, 0x00F55FE0 e 0x0058B850. O tipo sozinho não prova copropriedade.
- 0x00C75BE0 instala CONTRACT (0x0159A8E4). Inicializa as datas +20 e +28 via 0x00F48180 com dia zero e ano 1900. 0x0058B85A instala FULL_CONTRACT (0x012A7F74), zera +60 e +64 e grava 100 em +70. O 100 já existe antes da leitura de qualquer quota.
- 0x00C85B6F chama +0x0C → 0x00D09BC0. O prefixo contém 23 bytes antes da contagem auxiliar, mais quatro se versão < 0x46A. Cada item ocupa cinco bytes no fluxo (0x00C790F0). Seguem dois bytes extras abaixo de 0x469 e o byte +70 desde 0x10E. Versão aqui é a palavra da base +0x116, não o número da build.
- 0x00D09D7E chama 0x00C75C70. Para versões desde 0x10E, o vencimento começa 13 bytes após o início da parte comum, o início contratual em 27 ou 28 (a partir de 0x410). 0x00F48240 lê dia de base zero e ano em duas palavras. A ordem de bytes depende do fluxo. O código verifica o tipo do proprietário e pode descartar o contrato antes de inserir em 0x00C85BD8. A resolução posterior de referências passa por 0x00D090C0 → 0x00C75DF0. Não comparar referências serializadas diretamente com IDs públicos.
- O leitor experimental decode_pair aceita apenas fragmentos lógicos delimitados com dois contratos completos, versão conhecida e ordem explícita. Os testes são sintéticos. Ainda falta demonstrar qual contêiner da base inicial alimenta esse caminho e validar os limites em dados originais. Uma gravação posterior pode usar o mesmo leitor com valores já substituídos.

## Criação do registro e perda de informação

Após a identificação dos vínculos, 0x008E72D9 chama 0x008E62E0 sem oferta. O registro de 32 bytes contém a chave Person+24, contador 2 e referência 30/06/2009 nessa coleta. A inserção em 0x008E6411 precede o ajuste dos contratos. O registro não armazena os dois vencimentos anteriores. Ver [layout](coownership-52395.md) e [limite de 50 dias](coownership-dates-52395.md).

Para qualquer uma das 169 linhas ambíguas, tanto 30/06/2009 quanto 29/06/2010 na entrada produzem 29/06/2010 na saída. Logo 0 a 169 alterações são compatíveis com o teste isolado. As outras 85 datas requerem preservação sob a hipótese de passagem sem escrita posterior.

## Comparação independente por jogador e clube

    py -3 -m tools.coownership_source italia_integral_2007-07-13.json copropriedade_2007-06-01.json --save cruzamento.json

O relatório inclui os 254 contratos italianos. Os 16 controles brasileiros têm 13 inícios e quatro fins diferentes. Os segundos contratos de De Ceglie, Acquafresca, Vanden Borre e Forestieri terminam em 29/06/2010 no Brasil e 30/06/2010 na Itália. Os 16 contratos do recorte italiano inicial coincidem com o censo italiano. Ambos os saves já passaram pela inicialização. Nenhum controle autoriza substituir o original ausente.

Para fechar a auditoria, obter a base usada na criação, inclusive eventuais edições, mapear referências de pessoa e clube e confrontar com a entrada imediata de 0x008E7180. O modo --originals de tools.coownership_dates espera esta última etapa. Manter separadas data de banco, data de entrada e data observada.

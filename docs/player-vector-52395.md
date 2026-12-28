# Player no DATABASE da 52395

Imagem e hash em global-vectors.md. Endereços virtuais em hexadecimal.
A inicialização 01202EB0 passa 01B1ECD0 a 00C547B0, instala DATABASE
(015982EC) e inicializa em +78 o STEP_ARRAY<ACTUAL_PLAYER*,long,50>
(0154E4F8, RTTI .?AV?$STEP_ARRAY@PAVACTUAL_PLAYER@@J$0DC@@@).
00C1AEC0 retorna this+78. A base explica a ausência de referências absolutas
ao cabeçalho do RID 757. Dados em 01B1ED4C, contagem em 01B1ED50 e
capacidade em 01B1ED54, inicialmente zero. Somente count ponteiros são lidos.

## Operações observadas

* Virtual +0, 00595150. Quando cheio, para capacidades normais menores
  que 50 soma 50, a partir de 50 dobra. 00595167 trata resultado não positivo
  com limite INT_MAX e saída -1 se esgotado. 00F479A0 recebe o bloco e
  quatro vezes a nova capacidade. Atualiza os dados e chama 00F47690
  sobre a faixa adicional. Grava no índice count, incrementa e retorna o índice.
  A sequência 50, 100, 200, ..., 12800 é possível por anexação exclusiva.
  Reservas e inserções impedem deduzir a capacidade real pela contagem.
* Virtual +4, 00C24750. Inserção indexada cresce 50 se cheia, desloca
  do final para o índice e grava. A existência do método não prova uso em cada carga.
* 00C1C470 consulta Person virtual +2A4, anexa o retorno se presente,
  registra a pessoa pelo gerente em DATABASE+38 e salva o slot em Person+18.
  00840BA0 também registra Person e chega à anexação em 00840C15.
* Em 00C2BE20 o retorno antigo de +2A4 passa a 00C276D0 com flags 1,0.
  O ramo 00C27726 procura de trás para frente. Virtual +0C (0051B590)
  troca com o último se necessário e remove a cauda, decrementando count
  em 0051B5F9. Não reduz capacidade nesse caminho. O outro ramo preserva
  ordem deslocando elementos. 00C2BE49 consulta a nova pessoa e 00C2BE62
  anexa seu jogador se presente. A contagem pode permanecer idêntica.
* 00C558AF chama +18 (009FA980) com 1,1 para liberar dados e zerar
  contagem e capacidade. 01215150 chama por salto 00C57C70 que em
  00C57DAB invoca 008ED040. Libera o bloco por 00F47650 e restaura
  a tabela ARRAY 012A18E8. O DEL_STEP_ARRAY 01597C68 de 00C52158
  é outro contêiner. Seu destrutor 00C53D70 percorre os elementos.
* Em 00881CEB e 0090E393 há alocação de 0x1F4 por 00C933F0
  antes do construtor 00CB9FF0 que instala 015AB414 em 00CBA0B3.
  00CBB820 ajusta a vista Person por -0xEC, chama 00CBB610 e outros
  destruidores e, com bit 0 ativo, libera por 00C93280. Não se aplica
  esse tamanho ao híbrido. A saída do vetor não prova destruição.

## Protocolo

Executar tools.player_vector com a partida pausada. Verificar a identidade
2000001614 observada no slot 7226 em 01/06/2007. Validar Person por ponteiro
único, ID e índice interno. Buscar a base esportiva nos elencos Team+180
(contagem em +184, decimal). Ausência em elenco não define contrato.
Comparar arquivos da mesma carreira com --against. Os eventos são diferenças
líquidas de IDs e posições entre capturas, sem inferir a sequência entre elas.
O carregador relê o vetor nas quatro builds. A API player_capacity valida
as duas assinaturas na 52395 e retorna None nos demais perfis.

## Retorno de 01/06/2007

A captura de 6a9c786 confirmou 7227 vínculos Person, 5194 equipes verificadas
e capacidade 27503 (20276 posições livres). A sequência de anexações a partir
de zero não explica sozinha esse valor. Havia 27523 pessoas após a inclusão
observada de 20 virtuais no elenco 1097. A igualdade 27523 - 20 = 27503
motiva testar reserva baseada na população Person durante a carga. Ainda falta
observar a reserva ou comparar antes e depois de uma recarga controlada.

Juan Gabriel Pérez Rojo, 2000001614, ACTUAL_PLAYER 015AB414, Player[7226],
Person[17833], equipe principal 1450 C Universitario D no slot 3. A ficha
detalhada acusou ponteiro de contrato inválido. A presença no elenco não
comprova contrato. tools.player_contract_probe --all separa o vínculo em
Player+396 decimal, a palavra principal e a segunda palavra candidata a
empréstimo. O censo compara jogadores convencionais por faixa numérica,
sem declarar que um endereço candidato representa um contrato válido.

## Segunda palavra contratual em 01/06/2007

O censo de 77fd48c abrangeu 7218 convencionais. Houve 864 vínculos nulos,
5114 segundos valores nulos em vínculos presentes, 1142 valores na faixa
de endereços candidatos e 98 fora dela. Os candidatos não foram validados
como empréstimos. Para 2000001614 o contrato principal foi lido e resolve
o clube 1450. A segunda palavra vale 2005, insuficiente para inferir um ano
ou uma referência. O RTTI de 0154CF9C confirma LOAN_CONTRACT na imagem.
A consulta simples --player usa a captura diagnóstica e explicita incerteza.
O caminho estrito de edição continua independente. A coleta estendida compara
o byte Person+164 decimal com o estado da segunda palavra. Não há contagem
homologada nesse deslocamento. O censo antigo leu link+4 mesmo sem comprovar
a existência de um segundo elemento lógico.

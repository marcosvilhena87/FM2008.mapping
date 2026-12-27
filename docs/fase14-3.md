# Fase 14.3 — Segurança e integridade de memória

Base: PR #15, main `8c9e2c39571b5ea23d5564fc7cdbfdeff5849ad2`.
Original verificado: FMRTE2008, SHA-256
`e7ba25394eb1f69fc73814a4cbe198a45a5681670f7472a07d9ba9f2a0b3fb07`.
Esta fase é uma extensão arquitetural defensiva, não uma nova funcionalidade
do editor original. Não há novos campos graváveis, offsets inferidos,
alteração de escala, conversão ou política de CA/PA.

## 1. Lacunas e correções

| Lacuna após a Fase 14.2 | Consolidação |
| --- | --- |
| Auditoria de propriedade existente apenas em lotes | `memory_integrity.audit_ownership` aplicada aos nove painéis individuais e a todas as operações coletivas, inclusive restauração. |
| Rechecagem de lotes apenas na transição de jogador/bloco | Revalidação antes de cada escrita posterior, mesmo entre dois atributos do mesmo jogador, e no final. |
| Ausência de proteção do descritor/vetor de relações | Proteção de +208 da pessoa, descritor de 12 bytes (ponteiro +4 e quantidade +8), vetor de registros de 8 bytes; quantidade inferior a 200, conforme o leitor existente. Humanos continuam sem relações comprovadas. |
| Vetores globais protegidos parcialmente | Cabeçalhos, tipos conhecidos, cinco vetores, data da partida e ponteiro de entidade atual; conteúdo dos vetores deve coincidir com a captura. Reclassificação da comissão invalida o plano. |
| Propriedade não cruzada entre pessoas e outras entidades | Equipes, clubes, países, ligas, finanças, estádios, filiações, listas de equipes/seleções/elencos e classificação com intervalos mapeados. Finanças identificadas pelo clube proprietário, não pelo próprio endereço do objeto; classificação pela liga. |
| Releitura de escrita com lógica duplicada | `verify_write` verifica valor anterior, número exato de bytes e releitura imediata, para ambos os fluxos. Nunca retenta gravação incerta. |

## 2. Contrato da proteção central

Cada gravação privada possui endereço, tamanho, proprietário e espécie do
bloco. A lista de endereços é ordenada, e interseções são localizadas com
busca binária. São recusados intervalos inválidos, sobrepostos entre
patches, sem proprietário conhecido ou que atinjam qualquer intervalo
protegido cujo proprietário/espécie seja diferente. A cobertura precisa
incluir **todos** os bytes da escrita. Os limites são inferiores
derivados dos campos já mapeados, não tamanhos comprovados de alocação.

| Estrutura conhecida | Faixa protegida / origem |
| --- | --- |
| Player comum | P..P+447; nome, skills 108, personalidade 36, médico 33, link 8, contrato 84 e empréstimo 60. RIDs 716, 747, 749 e 365; layouts anteriores. |
| Staff / PlayerStaff / Gamer | CAREER_LAYOUT; região anterior e pessoa até P+211. No híbrido distingue P−292..P−45 (esporte) e P−44..P+211 (técnico/pessoa). Bloco de atributos técnicos de 68 bytes. RIDs 715/716, 1232/1233. |
| Nome | Objeto 40, referência 12 e comprimento UTF-16 efetivo com terminador. O limite de leitura de 1024 bytes não define tamanho do objeto. |
| Relações | Descritor 12, registros de 8 bytes, quantidade do descritor. RIDs e formato já registrados em [relations.md](relations.md). |
| Club / Team / Nation | Até o último byte observado pelos leitores: 313/185/270 bytes, listas internas por contagem, referências de nome, estádio 81, filiação 48. RIDs 967, 991–994, 1052 e 504–515. |
| Finanças | 196 bytes (último campo WageUsed +192 Int32); vínculo de clube +284, proprietário lógico do clube. O tamanho é uma proteção conservadora, não autorização de novos campos. |
| Classificação | League até +211, cadeia +208 → +0 → +52, cabeçalho -4 e registros de 80 bytes, RIDs 305/306/327. |
| Vetores e globais | Cabeçalhos de carga, vetor de ponteiros, data e tela atual conforme os perfis existentes. RIDs 583–591, 607–611, 960 e 1098. |

A lista branca de painéis permanece responsável por offset, tipo e limites
de cada campo. A propriedade não é uma autorização autônoma para escrever.
Os nomes compartilhados legitimamente podem continuar compartilhados;
somente uma **escrita em seu conteúdo** ou colisão incompatível é
bloqueada. A clonagem de referências continua permitida quando o campo
destino é próprio e as verificações do lote passam.

A captura de propriedade usa `CaptureReads`, que relê os ponteiros e
descritores observados. Cada campo tem nova conferência antes de gravar.
A releitura verifica o valor físico e as capturas esperadas. Uma operação
parcial continua informando prefixo confirmado, tentativa incerta e
erro, sem restauração automática às cegas. A restauração explícita passa
pela mesma verificação; se persistir uma colisão, é recusada.

## 3. Testes

Quatro builds: 44497, 48774, 52395 e 52512.
Sete casos novos, cada um percorre as quatro builds:

- Alias exato/deslocado de habilidades entre Player e PlayerStaff, com
  controle positivo e restauração quando a referência deixa de colidir.
- Alias médico externo introduzido depois de preparar a edição técnica.
- Vetor indireto de relações colidindo com atributos.
- Dois clubes referenciando o mesmo bloco financeiro.
- Mudança de vetor global alheio ao painel e impedimento de restauração
  quando surge nova colisão externa.
- Mudança de referência durante a escrita de atributos no mesmo bloco
  de um lote: somente o prefixo confirmado é gravado, restauração
  bloqueada até eliminar a colisão.
- Intervalos desconhecidos, duplicados, excedendo 32 bits, com dono
  divergente e sobre vetor global, mais um controle válido.

Fixtures de edição tiveram referências ausentes explicitadas como nulas
e habilidades dos homônimos e do híbrido separadas; antes compartilhavam
artificialmente buffers apesar de os testes esperarem edição independente.
Não foram removidas as fixtures específicas que simulam compartilhamento.
As asserções anteriores de escrita, restauração e persistência continuam.
A matriz de 59 registros não mudou (15 consulta, 33 prévia, 11 parcial).

```sh
python tools/validar.py
python -m tools.auditoria_global --original ../FMRTE2008
FMRTE_EXE=../FMRTE2008/FMRTE.exe python -m unittest discover -s tests -v
```

Resultado local com o EXE original: 363 testes coletados, 360 aprovados,
3 ignorados por exigirem Windows, zero falhas. Validação estática:
59 funcionalidades, 316 RIDs, 1375 corpos CIL, 199 candidatos e 262
chamadas de escrita.

## 4. Limites e homologação real

A verificação é otimista, não atômica: não suspende o jogo nem consegue
impedir uma mudança entre a última releitura e a chamada de gravação.
A varredura global por campo tem custo potencial significativo em grandes
partidas; não há medição de latência em processo real. Dados ou referências
mapeadas ilegíveis podem impedir uma operação até nova captura válida.
A cobertura se limita às estruturas alcançáveis pelos vetores conhecidos,
às entidades relacionadas diretamente por eles e aos formatos documentados;
não identifica alocações desconhecidas, todas as pessoas de tipo não
mapeado nem todos os objetos alcançáveis apenas indiretamente. Não se
declara ausência de todos os aliases nem se habilitam escritas especulativas.

Continuam pendentes RID 87 nativo, endereços médicos dos híbridos,
campos nacionais não comprovados, e execução de leitura/edição/
restauração/salvamento/reabertura com partidas descartáveis nas quatro
builds em Windows. Antes da homologação real, registrar hash e build do
jogo, tempo de conferência por campo/lote, bytes antes/depois, ausência
de alterações vizinhas, prefixo confirmado em falha, recibo e estado
após reabrir; classificar resultados separadamente de CI e simulação.
Nenhuma das 236 combinações recebeu homologação em jogo real nesta fase.

## 5. Auditoria final do PR #16

A revisão encontrou uma janela evitável de inconsistência: o painel
individual capturava identidade e vínculos, fazia a varredura global de
propriedade e, antes de escrever, conferia apenas o valor do campo.
Uma alteração de ID durante essa varredura podia deixar a autorização
local desatualizada, mesmo sem alterar o valor a escrever. Agora a
captura local inteira é relida depois da auditoria global, tanto ao
preparar quanto ao confirmar/restaurar. A preparação de lotes também
relê as capturas de origem e destinos ao fim da auditoria; a primeira
iteração da gravação usa a conferência já feita imediatamente antes,
sem repetir a mesma leitura local. Não há alteração da política de
prefixo confirmado, recibos ou restauração.

Os tipos dos descritores globais são agora comparados aos tags da build
já utilizados pelo carregador, além de preservar os bytes dos cabeçalhos
e vetores. A palavra de tipo lida em pessoas de layout não reconhecido
também é protegida (4 bytes apenas); isso não infere a extensão de tais
objetos. Permanecem fora da garantia as estruturas desconhecidas e as
relações indiretas não percorridas pela auditoria.

### Desempenho e proteção de nomes compartilhados

Objetos e referências de nome idênticos são processados uma vez por
varredura (os ponteiros de cada pessoa continuam sendo lidos). A
releitura final de CaptureReads continua verificando os objetos e
referências observados; não se usa cache entre varreduras ou escritas.
O teste altera uma referência na segunda leitura e confirma o bloqueio.

Microbenchmark local, fixture de edição das quatro builds, cinco pessoas
compartilhando três objetos de nome, conferência de dois bytes de moral
do clube, 200 repetições por build: 284 chamadas a read antes e 267
depois (−17, aproximadamente −6,0%), incluindo as novas verificações de
tipo. Tempo médio observado por varredura (ms, apenas memória sintética):
44497: 0,241 → 0,216; 48774: 0,243 → 0,212; 52395: 0,242 → 0,216;
52512: 0,258 → 0,213. Valores de tempo indicativos, não extrapoláveis
para Windows com processo real, nem para partidas grandes. A releitura
local adicional aumenta a segurança; o custo de ponta a ponta em
partida real permanece desconhecido.

Cinco regressões adicionais, cada uma nas quatro builds: mudança de
identidade durante a auditoria individual (preparação e gravação),
mutação da origem durante a preparação de lote, alteração do tag de
descritor, sobreposição com palavra de tipo desconhecida e compartilhamento
de nomes com deduplicação e releitura obrigatória. Nenhuma alteração
de campos editáveis ou classificação dos 59 registros. A proteção
continua otimista, sem exclusão de concorrência entre a última releitura
e o gravador; nenhum cenário real foi homologado.

Resultado local da auditoria com o EXE original: 368 testes coletados,
365 aprovados, 3 ignorados por exigirem Windows, zero falhas.
Validação estática: 59 funcionalidades (15 consulta, 33 prévia, 11
parcial), 316 RIDs, 1375 corpos CIL, 199 candidatos e 262 chamadas de escrita.

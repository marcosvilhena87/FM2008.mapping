# Vetores globais e último índice

## Evidência estática

FMRTE original, SHA-256 e7ba25394eb1f69fc73814a4cbe198a45a5681670f7472a07d9ba9f2a0b3fb07.
Os laços abaixo fazem a comparação estrita com tamanho menos um (ldc.i4.1, sub, blt.s).
Com tamanho um, nenhuma entidade é examinada. A carga corrigida preserva a posição física
e percorre [0, count). Ponteiros nulos continuam sem identidade.

|Vetor|RID de carga|RIDs com limite reduzido|vftable do descritor na 52395|
|---|---|---|---|
|Player|757|772–775|cabeçalho direto 0x01B1ED4C|
|Person|1174|1176|0x01597E68|
|Team|995|998, 1002, 1003|0x01596E2C|
|Club|968|970, 981, 983|0x01596DF0|
|League (COMP)|292|297|0x01597344|
|Nation|506|513–515|0x015974E8|

fm.exe 52395, SHA-256 157f484be2ead4ab27006d1002c2c666a7228197b88b14c8d026e76f31b1d62d.
RTTI DEL_STEP_ARRAY de ponteiros para PERSON, TEAM_BASE, CLUB, COMP e NATION.
O construtor 0x00C39CC0 instala a tabela de Club em 0x00C39D18.
A entrada virtual +4 das cinco tabelas aponta para 0x00C24750. Com contagem
(+8) igual à capacidade (+12), acrescenta 50 posições, multiplica por quatro e
atualiza o vetor (+4). O deslocamento começa em data[count-1] e a rotina
incrementa count em 0x00C2479D antes de escrever na posição solicitada.
Logo, capacidade não é limite de leitura. O endereço usado por header é descritor+4.
Player usa diretamente dados e contagem em +0/+4. Sua capacidade permanece desconhecida.
Nas demais builds +12 é informado bruto. O RID 969 fornece o par Club equivalente
ao de Team menos 16 e menos 60, respectivamente, nos quatro perfis.

## Contratos e validação

O catálogo Club é opcional em locate e independente da identidade editável ancorada em Team+56.
Um proprietário ausente do catálogo ou um clube sem equipe indexada requer investigação.
O índice de comissão preserva a primeira posição do ponteiro repetido. O vetor bruto preserva todas.
Híbridos exigem unicidade no vetor completo. Referências médicas, disciplina, escalação,
FIFA, histórico e verificação de sobreposição de escrita incluem o último índice.
As séries históricas anteriores permanecem com seus denominadores originais.

Em 01/06/2007, o slot Person 27522 de 27523 continha o virtual 2000011318
uma vez, no slot 22 de Team 1097. A amostra anterior de Nation mostrou o candidato
62003815 no slot 229, excluído pelos filtros FIFA. Ainda é preciso confirmar os demais
terminais. Não se infere presença de uma entidade apenas pela diferença de contagens.

Com jogo pausado, executar python -m tools.vector_audit --save vetores.json.
A ferramenta relê cabeçalhos e vetores e registra divergências no índice, duplicatas,
nulos e validação terminal. Repetir após recarga em arquivo novo e comparar IDs,
classes e vínculos. A posição de um virtual pode mudar. Exigir revisão de qualquer
erro, capacidade inconsistente, classe desconhecida ou diferença de proprietário.
Testes sintéticos nos quatro perfis não substituem as capturas reais.

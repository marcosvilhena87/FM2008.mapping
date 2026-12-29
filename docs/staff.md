# Fase 04 · Comissão técnica

A captura cobre FM-044, FM-045 e FM-046. As prévias são locais. A validação
das quatro builds usa o CIL do editor original e memória simulada. Nenhum
comando grava no processo.

## Consultar e simular

No Windows, com a partida pausada, pesquise o nome e substitua os IDs
abaixo pelo membro da comissão e pelo jogador doador de nome encontrados.

```powershell
py -3 -m src.fm2008 --buscar "Ana" --tipo comissao
py -3 -m src.fm2008 --staff 13 --moeda EUR
py -3 -m src.fm2008 --staff 13 --perfil world-class
py -3 -m src.fm2008 --staff 13 --ajuste -1 --escala 100
py -3 -m src.fm2008 --staff 13 --atributo-tecnico CoachTechnical 17
py -3 -m src.fm2008 --staff 13 --nome apelido 11
```

Para um jogador-técnico, --staff aplica o perfil à carreira técnica.
--player continua aplicando o perfil esportivo. A edição individual
de um atributo técnico pode acompanhar um perfil ou ajuste e é aplicada
por último. Cada execução parte de uma nova captura.

## Seleção e identidade

O índice pesquisa a comissão na lista Persons. Um ID duplicado interrompe
a seleção por ID. Com a entidade escolhida no índice, StaffSnapshot.read
verifica o slot, o ponteiro, o marcador, o ID, a nação e os nomes. A captura
relê os intervalos observados antes de retornar. Não há garantia de
atomicidade. A API mantém candidatos de nação, clube e relações sem
escolher arbitrariamente o primeiro resultado.

| Build | Staff, tipo 0 | PlayerStaff, tipo 1 | Gamer, tipo 2 | RID |
| --- | ---: | ---: | ---: | ---: |
| 8.0.0 · 44497 | 22501220 | 22721572 | 22491308 | 1173 |
| 8.0.1 · 48774 | 22661292 | 22882132 | 22651372 | 1172 |
| 8.0.2 v1 · 52395 | 22742756 | 22977756 | 22732836 | 1171 |
| 8.0.2 v2 · 52512 | 22742772 | 22977772 | 22732852 | 1170 |

O RID 1177 classifica o marcador em P, ponteiro da pessoa. Os deslocamentos
em bytes abaixo foram conferidos nos quatro inicializadores e no despacho
do RID 1232. Os cinco campos de capacidade e reputação são Int16 assinados.

> A tabela registra o layout original do editor. Para o híbrido vinculado
> na [build 52395](player-hybrid-52395.md), a leitura técnica usa P−52,
> P−50, P−48, P−46 e P−44 para reputações local, atual, mundial, CA e PA.
> A ordem local/atual ainda requer uma amostra com valores distintos.

| Campo relativo a P | Técnico | Jogador-técnico | Humano |
| --- | ---: | ---: | ---: |
| Reputação local | −44 | −44 | −660 |
| Reputação atual | −42 | −42 | −658 |
| Reputação mundial | −40 | −40 | −656 |
| CA | −38 | −38 | −654 |
| PA | −36 | −36 | −652 |
| Ponteiro de atributos | −8 | −16 | −624 |
| Relações | +208 | +208 pelo lado Player | Indisponíveis |

O ramo 1 usa a subtração literal de 16. Os outros usam 1179 e 1180.
O híbrido compartilha a identidade e possui [capacidades esportivas
distintas](player-staff.md). No RID 1232 apenas o tipo 0 constrói Relations.
A ficha integrada do híbrido expõe as relações que o RID 747 lê como Player.
O tipo 2 deixa a coleção indisponível. Uma coleção vazia e uma coleção
indisponível têm representações diferentes.

### Campos comuns e contratos

| Deslocamento | Campo e representação |
| --- | --- |
| +20 | ID de 32 bits |
| +44, +48, +52 | Ponteiros de prenome, sobrenome e apelido |
| +72, +74 | Dia do ano a partir de zero e ano, dois Int16 |
| +80 | Ponteiro de nação |
| +91 a +94 | Jogos principais, jogos de base, gols principais e gols de base, um byte cada |
| +160 | Ponteiro do vínculo que contém o ponteiro do contrato principal |
| +204 | Ponteiro de personalidade, oito traços a partir de +28 |

O RID 263 carrega a ficha, 257–259 selecionam referências de nomes e 264
aplica nação e data ao objeto antes de 1233. A prévia de nomes revalida
o jogador doador. Nascimento inválido permanece sem data interpretada.
A idade segue o cálculo do editor descrito em [PlayerInfo](player-info.md).
Os controles 249 e 251 restringem CA/PA a 1–200 e reputações a 1–10000
na edição. A leitura mantém a PA negativa e valores fora da escala.
Os quatro contadores são validados pela largura de armazenamento na API.

Os RIDs 1181, 1232 e 356 permitem vínculo ou contrato ausente. A captura
usa somente o contrato principal, sem deduzir empréstimo do segundo campo.
O [modelo de contratos](contracts.md) fornece datas, clube, salário, bônus,
estados, satisfação e máscara de insatisfação. Os valores brutos e o ponteiro
de titular são preservados. A associação segue o vínculo da pessoa, sem
inferir a titularidade pelo nome. O RID 1233 chama o salvamento do contrato,
da personalidade e dos atributos se presentes. Não persiste relações.

### Indicadores do treinador humano

O RID 263 oculta estes controles para tipos 0 e 1. Os seis bytes pertencem
ao objeto da pessoa e são independentes da personalidade. A edição local
usa o intervalo 1–20 do RID 248.

| Offset | Campo Python | Símbolo original |
| --- | --- | --- |
| −32 | financial_control | FinancialControl |
| −31 | squad_discipline | SquadDiscipline |
| −30 | loyalty | Loaylty |
| −29 | tactical_consistency | TacticalConsitency |
| −28 | domestic_player_bias | DomesticPlayerBias |
| −27 | hands_on_approach | HandsOnAproach |

## Atributos, perfis e gravação original

Os [40 campos de +28 a +67](player-staff.md) estão em um bloco indireto.
A leitura 1315, os vínculos 205 e a gravação 1316 correspondem aos mesmos
campos. A inspeção de 184 corrige a validação da fase anterior. Dos 40
controles, 25 usam o teto fixo de 20 do RID 210. Apenas Determination e os
14 campos a partir de Outfield usam 189, com teto 20 ou 100. Na escala 20
estes 15 dividem o byte por cinco com truncamento e multiplicam a entrada
por cinco. A edição de um campo preserva os outros 39 bytes, mesmo fora
dos limites da interface.

| Perfil | RID | Valor da tela | CA | PA |
| --- | ---: | ---: | ---: | ---: |
| legend | 195 | 20 | 200 | 200 |
| world-class | 197 | 16 | 160 | 190 |
| international | 198 | 14 | 140 | 170 |
| pro | 199 | 12 | 120 | 150 |
| average | 200 | 10 | 100 | 130 |
| poor | 201 | 5 | 50 | 100 |
| very-poor | 202 | 1 | 1 | 50 |

São perfis em lote do painel de atributos. O RID 193 percorre os controles,
escreve o valor literal e chama a validação. O RID 196 atualiza CA e PA
no objeto corrente. Assim, legend envia 20 mesmo na escala 100. Os RIDs
203 e 204 usam 194 para somar ou subtrair um sem alterar capacidades.
O RID 194 chama WriteValue antes de uma validação explícita de limites.
A prévia aplica os limites finais dos controles. O valor intermediário
do binding no Windows ainda requer ensaio.

O botão 206 chama 1233. O switch envia o tipo 1 diretamente ao retorno
IL_02C4 após os campos compartilhados. Os alvos técnicos de CA e PA aparecem
na prévia desse perfil, mas a rotina original omite esses dois campos e as
três reputações no híbrido. Os tipos 0 e 2 têm caminhos próprios de escrita.
A reconstrução não tenta compensar a omissão com uma escrita esportiva.

## API e verificação

```python
from src.fm2008 import StaffSnapshot

shot = StaffSnapshot.from_id(mem, index, staff_id)
print(shot.identity.role, shot.names.full_name, shot.info.birthday, shot.age)
if shot.career.attributes:
    changed = shot.preview(profile="pro", values={"CoachTechnical": 18})
    assert changed.contract is shot.contract
if shot.manager:
    human = shot.preview_manager(financial_control=16)
if shot.contract:
    terms = shot.contract.with_amounts("GBP", salary=1200)
local = shot.preview_info(home_rep=5000, caps=20)
```

```powershell
$env:FMRTE_EXE = 'C:\FMRTE\FMRTE.exe'
py -3 -m unittest discover -s tests -p test_staff.py -v
py -3 -m tools.cil $env:FMRTE_EXE 184 189 193 194 195 196 205 206 210 238 263 264 1177 1181 1232 1233 1315 1316
```

Os testes cruzam os três papéis e as quatro builds. Para a homologação
em cópia de partida, comparar a mesma pessoa nas telas de dados pessoais,
atributos e contrato. Exercitar cada escala e os ajustes nos extremos.
Reabrir o editor após salvar e comparar os campos omitidos no híbrido,
os seis indicadores do humano e os vínculos contratuais. Essa etapa e a
persistência na reconstrução continuam pendentes.

## Fase 04.1 · Auditoria de compatibilidade com Player

Referência da main antes do PR #3, commit 353cc75. A suíte anterior contém
198 testes. Executados sem alterar os módulos de teste da referência,
196 passaram localmente e dois dependem do Windows. As verificações abaixo
integram a suíte atual de 214 testes, com 212 aprovações e as mesmas duas
omissões locais ao fornecer o executável. O CI não inclui o binário privado.

### Divergências e correções

No commit 3cee7ff a ficha de comissão usava o ponteiro esportivo para
verificar sobreposição sem conferir o intervalo endereçável. Na memória
simulada, os valores 1 e 4294967294 passavam em StaffSnapshot e falhavam
em PlayerSnapshot. A validação compartilhada em SkillsSnapshot.read_pointer
agora exige que o endereço inicial seja pelo menos 65536 e que o último
byte em +107 caiba em 32 bits. Zero indica ausência e mantém disponível
a carreira técnica. A ficha Staff não precisa ler os 80 bytes esportivos,
portanto um endereço dentro dos limites não comprova acesso a esses bytes.

StaffSnapshot.from_id agora informa LoadError em IDs inválidos, como
Player.from_id. O tratamento da linha de comando pode assim apresentar o
erro de entrada sem propagar ValueError. Os erros de releitura identificam
a ficha, pois a verificação atende aos dois tipos de consulta.

### Conferência das quatro builds

Os testes em tests/test_staff.py exercitam 44497, 48774, 52395 e 52512.
As duas consultas ao híbrido usam o mesmo índice e comparam identidade,
nomes, nacionalidade, nascimento, idade, jogos e gols, personalidade,
contrato, clubes, bytes de relações, destinos e carreira técnica. As
capacidades esportivas continuam independentes das técnicas.

Para cada build e escala (20 e 100), as duas APIs recebem a mesma alteração
individual em cada um dos 40 campos. Os 320 pares de resultados coincidiram.
As prévias preservaram os dados esportivos e a memória simulada. Os testes
incluem o maior endereço admissível, o primeiro que excede o limite e a
ausência do bloco esportivo.

A omissão de CA, PA e reputações técnicas do híbrido no RID 1233 continua
documentada. Permanecem pendentes a observação do binding intermediário do
RID 194 e a homologação de gravação e releitura em partidas reais. A aprovação
do código e das simulações não substitui esses ensaios.

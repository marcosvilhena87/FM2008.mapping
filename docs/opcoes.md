# Fase 12 · Configuração e idiomas

As opções funcionam sem o jogo. O diretório atual contém o config.xml do usuário e, opcionalmente, uma pasta Languages. Para escolher outro perfil, use o mesmo argumento --config-dir nas opções e nas consultas. A primeira leitura sem arquivo usa os valores distribuídos e não cria arquivos.

## Teste no Windows

```powershell
py -3 -m src.fm2008 opcoes
py -3 -m src.fm2008 opcoes --idioma portugues.xml --texto menuItemOptions
py -3 -m src.fm2008 opcoes --idioma portugues.xml --moeda EUR --escala 100 --debug sim --confirmar
py -3 -m src.fm2008 opcoes --moeda USD --cancelar
py -3 -m src.fm2008 opcoes --texto 0010
```

Cada comando inicia uma sessão. A prévia sem confirmação termina sem gravação. Na consulta de uma ficha, --moeda e --escala têm precedência apenas para aquela execução. A CLI mantém os comandos, explicações e erros em português. Os títulos das fichas e os nós de navegação usam os catálogos. Ainda não há janela gráfica.

## Origem das opções

Referência [FMRTE2008 cac57ca](https://github.com/marcosvilhena87/FMRTE2008/tree/cac57cad924126c40d4a7afdcc79fb1e4ffe22de). Os dois catálogos distribuídos em src/fm2008/Languages são cópias integrais verificadas pelos hashes registrados em tools/auditoria_global.py. O executável foi analisado estaticamente.

| RIDs | Evidência e implementação |
|---|---|
| 638–641, 651–652 | O construtor inicializa nome de arquivo vazio, moeda 0 (Euro), Debug falso e multiplicador 5. A primeira execução modernizada usa o config.xml distribuído, com english.xml e Pound. Preferences().xml() reproduz os 180 bytes da referência. |
| 65–69 | A janela enumera os arquivos XML e as moedas. Confirmar salva os quatro campos. Cancelar fecha sem gravar. O nome do arquivo identifica o idioma, mesmo com nomes de exibição iguais. |
| 86, 113–115, 168 | O original recarrega textos após confirmação e descarta controles. A sessão atualiza a ficha, preservando entidade, histórico e seleção. |
| 623–628, 636–637 | Leitura e gravação do dicionário, consulta, inclusão e substituição. A chave ausente retorna texto vazio em get_string. A extensão label tenta inglês e depois o texto anterior. |
| 87, 132, 1345, 1347 | O original cronometra etapas de carga. A sessão registra tempos em segundos de carga, índice, pesquisa e ficha. A CLI envia o tempo de carga para stderr. Debug não habilita gravação. |
| 1093–1096 | GameCurrencies usa Euro 0, Pound 1 e Dollar 2. Uma libra equivale a 1,45 EUR ou 1,93 USD. São taxas históricas fixas. A volta divide pelo fator e usa arredondamento para o par. |
| 187, 189, 191, 846–847, 1260–1261 | A escala 1–20 corresponde ao multiplicador 5 e a escala 1–100 ao multiplicador 1. A leitura usa divisão inteira. A escrita multiplica apenas atributos escaláveis e modificados. |

## Sessão e edição

```python
from src.fm2008.windows import editor_game

with editor_game(config_dir="local") as s:
    s.preview_options(language="portugues.xml", currency="EUR", scale=20, debug=True)
    s.confirm_options()
    print(s.label("menuItemOptions"))
    hits = s.search("João", "jogador")
    if hits:
        s.add(0)
        s.open_item(0)
        print(s.sections())
        print(s.displayed_values("jogador"))
    print(s.diagnostics)
```

Use cancel_options para descartar o rascunho e reload_options para reler o arquivo e os catálogos externos. A seleção da partida e os lotes continuam separados das opções. Um plano de edição ativo bloqueia mudanças de preferências. Enquanto as opções estiverem abertas, conclua ou cancele antes de mudar de ficha ou preparar alterações.

prepare_displayed recebe valores na moeda e na escala apresentadas. Por exemplo, em EUR o valor 14500 é convertido para 10000 libras. Um atributo bruto 53 apresentado como 10 continua 53 ao reenviar 10 junto com outro campo. prepare continua aceitando valores brutos. Perfis, contratos e prévias podem consumir s.preferences.scale e s.preferences.currency. O modo somente leitura do jogo permite salvar preferências locais.

## Idiomas e falhas

O inglês possui 546 chaves e o português 544. Há 540 comuns e 550 distintas. Preservam-se a chave vazia portuguesa, espaços finais, aceleradores e as traduções portuguesas iguais de 0032 e 0033. A consulta literal não inventa traduções. Por exemplo, btnClearList está apenas em inglês e 6019 apenas em português.

```python
from src.fm2008 import Settings

store = Settings("local")
store.set_string("0010", "Preferências")
store.export("meu-idioma.xml", "Personalizado", {"menuItemOptions": "Preferências"})
store.preview(language="meu-idioma.xml")
store.confirm()
```

set_string altera somente a cópia em memória até a recarga. export cria um novo XML e recusa sobrescrever um catálogo. Um arquivo local de mesmo nome tem prioridade sobre o catálogo incluído. XMLs inválidos ficam em errors. Um idioma selecionado indisponível impede a ativação. O leitor exige UTF-8, aceita BOM e rejeita chaves duplicadas, entidades declaradas e caminhos no nome do idioma.

A confirmação escreve um temporário na mesma pasta, sincroniza e substitui config.xml. Se o arquivo mudou desde a leitura, recarregue antes de repetir. Essa comparação não bloqueia processos concorrentes. Falhas mantêm a configuração ativa e o rascunho para correção ou cancelamento. Se o XML já estiver inválido ao iniciar, preserve uma cópia e corrija o arquivo ou escolha outro diretório.

## Validação

A suíte tests/test_settings.py cobre as 24 combinações originais, alteração externa, falha na substituição, cancelamento, tradução e conversões nas quatro builds simuladas. Com FMRTE_EXE, também confere a enumeração das moedas, nós, chamadas e operadores CIL. Para comparar os arquivos com o repositório de referência, execute python -m tools.auditoria_global --original ../FMRTE2008. A abertura do arquivo gravado no editor legado, a interface gráfica e a integração com partidas reais ainda precisam de homologação.

## Fase 12.1 — Auditoria de integração

A comparação dos 550 identificadores com o índice inclui chaves ausentes, textos vazios e a sequência de busca de traduções. A exportação preserva retornos de carro e personalizações em memória, valida o catálogo antes de criá-lo e rejeita nomes incompatíveis com o Windows. Apenas a recarga explícita descarta as personalizações temporárias.

A sessão confere a identidade da ficha e o valor bruto dos campos a alterar entre a conversão e a preparação do plano. Se detectar mudança, interrompe a operação. A verificação começa na chamada de prepare_displayed e não cobre o tempo que o usuário passou lendo uma tela anterior.

Cada combinação de build, moeda e escala percorre nove painéis. Os testes comparam 3.792 valores exibidos e executam 216 ciclos de alteração, releitura e restauração em memória simulada. Cada ciclo envia a ficha inteira, exige uma única mudança e compara a memória restaurada com a cópia inicial.

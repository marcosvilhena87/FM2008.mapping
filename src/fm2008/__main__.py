from argparse import ArgumentParser
import sys
from .player import PlayerSnapshot
from .player_capture import CaptureReads
from .medical import MedicalCounts
from .staff import StaffSnapshot
from .league import LeagueSnapshot, STATS
from .nation import NationFifaSnapshot, NationSnapshot, DEVELOPMENT, EU, IMPORTANCE
from .fifa import FifaRankingSnapshot
from .squad import SquadSnapshot, list_teams
from .relations import LABELS
from .preferred_moves import LABELS as MOVES, PRESETS, PreferredMoves
from .contracts import SQUAD, TRANSFER, LOAN
from .personality import PERSONALITY
from .player_info import RATES, convert
from .club import ClubSnapshot, TEAM_TYPES, STATUS, PRIMARY, BENEFITS
from .positions import SHORTCUTS, shortcut_code
from .player_attributes import PROFILES, GROUPS
from .loader import LoadError, load
from .windows import game
from .search import KINDS
from .entities import build_index, current_entity

names = dict(teams="Equipes", leagues="Ligas", players="Jogadores", persons="Pessoas")


def display(e):
    if e is None:
        print("Entidade atual não localizada.")
        return
    alias = e.common or e.short
    label = e.name if not alias or alias == e.name else f"{e.name} ({alias})"
    print(f"{e.kind} [{e.slot}] ID {e.id} | {label} | {e.role}".rstrip(" |"))


ACTIONS = {"curar": "heal", "remover-suspensoes": "unban", "recuperar": "recover",
           "inspirar": "inspire"}


def display_squad(mem, index, club, team, action):
    if team is None:
        choices = list_teams(mem, index, club)
        print(f"Clube {club} | {len(choices)} equipe(s)")
        for option in choices:
            print(f"[{option.slot}] Equipe {option.team.id} | tipo {option.team_type} "
                  f"| {option.count} vaga(s) no vetor")
        return
    squad = SquadSnapshot.read(mem, index, club, team)
    print(f"Clube {club} | Equipe {team} | {len(squad.players)} posição(ões)")
    if action:
        print(f"Prévia local sem gravação | {action}")
    results = squad.preview(ACTIONS[action]) if action else None
    changed = 0
    for i, player in enumerate(squad.players):
        if player is None:
            print(f"[{i}] {squad.warnings[i]}")
            continue
        print(f"[{i}] {player.identity.id} | {player.identity.name}")
        if results is None:
            continue
        row = results[i]
        changes = []
        for old, new, fields in (
            (player, row.player, ("injury", "suspension")),
            (player.info, row.player.info, ("fitness", "match_experience", "morale")),
            (player.contract, row.player.contract, ("happiness", "unhappy")),
        ):
            if old is not None:
                for key in fields:
                    a, b = getattr(old, key), getattr(new, key)
                    if a != b:
                        changes.append(f"{key} {a} → {b}")
        changed += bool(changes)
        print("  " + (", ".join(changes) or "Sem mudança"))
        if row.warning:
            print("  " + row.warning)
    if action:
        print(f"Jogadores com mudanças na prévia | {changed}")


def display_stadium(s):
    if s:
        print(f"Estádio {s.name} | Capacidade {s.capacity} | Assentos {s.seating}"
              f" | Uso {s.used} | Expansão {s.expansion} | Campo {s.length} × {s.width}")
    else:
        print("Sem estádio")


def display_league(shot):
    print(f"Liga {shot.league.id} | {shot.league.name} | {len(shot.standings)} linha(s)")
    if not shot.standings:
        print("Tabela vazia" if shot.table_ptr else "Sem classificação vinculada")
        return
    print("Linha | Pos | Equipe (ID) | J | V | E | D | GM | GS | SG | Pts")
    for row in shot.standings:
        label = f"{row.team_name} ({row.team.id})" if row.team else f"0x{row.team_ptr:08X}"
        print(f"{row.slot} | {row.position} | {label} | {row.played} | {row.wins}"
              f" | {row.draws} | {row.losses} | {row.goals_for} | {row.goals_against}"
              f" | {row.goal_difference} | {row.points}")
        for warning in row.warnings:
            print("  Aviso:", warning)
        if not row.games_consistent:
            print("  Aviso: jogos diferentes da soma de vitórias, empates e derrotas")
    checks = shot.balance_warnings
    if checks:
        print("Se a tabela inclui todos os participantes e apenas partidas entre eles, confira")
        for message in checks:
            print(" ", message)


def display_nation(shot):
    def label(value, options):
        name = options[value - 1] if 1 <= value <= len(options) else "Sem opção conhecida"
        return f"{value} ({name})"

    print(f"País {shot.nation.id} | {shot.nation.name} | Reputação {shot.reputation}")
    print(f"Desenvolvimento {label(shot.development, DEVELOPMENT)}"
          f" | UE {label(shot.eu_member, EU)} | Importância {label(shot.importance, IMPORTANCE)}")
    print(f"Fator econômico {shot.economic_factor} | Padrão das ligas {shot.league_standard}")
    if not shot.teams:
        print("Sem seleção vinculada")
    for team in shot.teams:
        marker = " | Selecionada" if team is shot.selected else ""
        print(f"Seleção {team.entity.id} | Tipo {team.team_type} | Vagas {len(team.roster)}{marker}")
        display_stadium(team.stadium)
        for i, slot in enumerate(team.roster):
            player = slot.player
            print(f"[{i}]", f"{player.id} | {player.name}" if player else slot.warning)


def display_club(shot, currency):
    print(f"{shot.club.id} | {shot.long_name} ({shot.club.short}) | {shot.nation}")
    print("Regime", STATUS.get(shot.status, shot.status), "| Moral", shot.morale,
          "| Instalações", shot.facilities, "| Base", shot.youth, "| Academia", shot.academy)
    print("Público mínimo, médio e máximo", shot.minimum, shot.average, shot.maximum)
    if shot.finances:
        f = shot.finances
        values = f.amounts(currency)
        print(f"{currency} | Caixa {values['cash']} | Transferências {values['transfer_budget']}"
              f" | Restante {values['remaining']} | Disponível {f.percentage}%"
              f" | Folha {values['wage_used']} de {values['wage_budget']}")
    else:
        print("Finanças ausentes" if not shot.finance_ptr else
              f"Finanças com marcador incompatível {shot.finance_tag:#x}")
    for team in shot.teams:
        c = team.choice
        print(f"Equipe {c.team.id} | {TEAM_TYPES.get(c.team_type, c.team_type)}"
              f" | Elenco {c.count} | Liga {team.league or '—'}"
              f" | Última posição {team.last_position} | Reputação {team.reputation}")
        display_stadium(team.stadium)
    for a in shot.affiliations:
        print(f"Principal {a.main.short} ({a.main.id}) | Afiliado {a.other.short} ({a.other.id})"
              f" | Início {a.start or (a.year, a.day)} | Anual {convert(a.payment, currency)} {currency}"
              f" | Benefício {PRIMARY.get(a.primary, a.primary)} | Máscara {a.mask:#010x}",
              ", ".join(BENEFITS[b] for b in a.benefits))


def display_staff(shot, args):
    display(shot.identity)
    info, career = shot.info, shot.career
    print("Nome", shot.names.full_name, "| Apelido", shot.names.common.text or "—")
    print("Nascimento", info.birthday or "indisponível", "| Nação",
          ", ".join(n.name for n in shot.nations) or "indisponível")
    print("Idade", shot.age if shot.age is not None else "indisponível")
    print(f"Seleção | jogos {info.caps} | gols {info.goals} | "
          f"base {info.youth_caps} jogos e {info.youth_goals} gols")
    print(f"CA {career.ca} | PA {career.pa} | Reputação local {career.home_rep} "
          f"| atual {career.current_rep} | mundial {career.world_rep}")
    if shot.manager:
        for key, value in vars(shot.manager).items():
            print(f"{key}={value}")
    if shot.contract:
        c = shot.contract
        currency = args.moeda or "GBP"
        print("Contrato", ", ".join(x.name for x in shot.clubs) or "clube não resolvido",
              c.start, c.end, "| Salário", c.amounts(currency)["salary"], currency)
        print("Satisfação", c.happiness, "| Insatisfação", c.unhappy)
    else:
        print("Contrato indisponível")
    print("Relações", len(shot.relations) if shot.relations is not None else "indisponíveis")
    traits = shot.personality
    if args.personalidade:
        if traits is None:
            raise LoadError("Personalidade indisponível")
        traits = traits.with_values(dict(args.personalidade))
        print("Prévia local de personalidade")
    if traits:
        print("Personalidade", ", ".join(f"{k}={v}" for k, v in traits.items()))
    scale = args.escala or 20
    if args.perfil or args.ajuste or args.atributo_tecnico:
        values = {}
        try:
            if args.atributo_tecnico:
                key, value = args.atributo_tecnico
                values[key] = int(value)
            career = shot.preview(profile=args.perfil, step=args.ajuste,
                                  values=values, scale=scale).career
        except (ValueError, KeyError) as exc:
            raise LoadError("Campo ou valor técnico inválido") from exc
        print(f"Prévia sem gravação | CA {career.ca} | PA {career.pa}")
        if args.perfil and shot.identity.role == "jogador-tecnico":
            print("O editor original omite a gravação de CA e PA técnicas do híbrido.")
    if career.attributes:
        for key, value in career.attributes.display(scale).items():
            print(f"  {key}={value}")
    else:
        print("Atributos técnicos indisponíveis")


def display_player(
    player,
    currency="GBP",
    scale=20,
    profile=None,
    step=None,
    shortcuts=(),
    free_role=None,
    original_save=False,
    traits=(),
    index=None,
    move_actions=(),
    counts=None,
    loan_evidence=None,
):
    display(player.identity)
    info = player.info
    print("Nação", player.nation.name if player.nation else "não identificada")
    print(f"CA {info.ca} | PA {info.pa} | Altura {info.height} | Peso {info.weight}")
    print(
        f"Condição {info.fitness} | Ritmo {info.match_experience} | Moral {info.morale}"
    )
    print(
        "Nascimento",
        info.birthday or "indisponível",
        "| Partida",
        player.game_date or "indisponível",
        "| Idade FMRTE",
        player.age if player.age is not None else "indisponível",
    )
    civil = info.age_on(player.game_date, civil=True)
    if civil != player.age:
        print("Idade civil", civil)
    print(
        f"Fadiga {info.jadedness} | Reputação local {info.home_rep} | Atual {info.current_rep} | Mundial {info.world_rep}"
    )
    print(
        f"Seleção: {info.caps} jogos, {info.goals} gols | Base: {info.youth_caps} jogos, {info.youth_goals} gols"
    )
    try:
        prices = info.prices(currency)
        print(
            f"Valor {currency} {prices.value} | Preço pedido {currency} {prices.asking_price}"
        )
    except OverflowError:
        print("Conversão fora de Int32. Valores em GBP", info.value, info.asking_price)
    if info.outside_ui_ranges:
        print("Fora da faixa da interface original", ", ".join(info.outside_ui_ranges))
    if player.detailed:
        moves = info.moves
        print("Movimentos preferidos", ", ".join(moves.keys) or "nenhum")
        if move_actions:
            moves = moves.apply(*move_actions)
            print(f"Prévia de movimentos 0x{moves.mask:016X}", ", ".join(moves.keys) or "nenhum")
        for key in moves.keys:
            print(f"  {key} | {MOVES[key]}")
        if moves.hidden_bits:
            print("Bits fora da tela preservados:", ", ".join(map(str, moves.hidden_bits)))
            print(f"Conversão do painel original 0x{moves.original_panel_mask():016X}")
    states = {True: "sim", False: "não", None: "indeterminado"}
    if counts is not None:
        print(f"Registros de lesão {counts.injuries} | Registros de suspensão {counts.bans}")
        print("Disponibilidade para a partida indeterminada")
    else:
        print(f"Lesão {states[player.is_injured]} | Suspensão {states[player.is_banned]}")
    if player.detailed:
        attrs = player.attributes
        if attrs is not None:
            if profile:
                attrs = attrs.profile(profile, scale)
                spec = PROFILES[profile]
                print(
                    f"Simulação local {profile} | CA alvo {spec.ca} | PA alvo {spec.pa}"
                )
            elif step is not None:
                attrs = attrs.adjust(step, scale)
                print(f"Simulação local {step:+d}")
            print(f"Atributos (escala {scale})")
            for group, label in zip(
                GROUPS, ("Técnicos", "Mentais", "Físicos", "Goleiro")
            ):
                print(
                    label,
                    " ".join(
                        f"{k}={v}" for k, v in attrs.display(scale, group).items()
                    ),
                )
        else:
            print("Atributos indisponíveis")
        positions = player.positions
        if positions is not None and (
            shortcuts or free_role is not None or original_save
        ):
            for code in shortcuts:
                positions = positions.shortcut(code)
            if free_role is not None:
                positions = positions.with_values({"PosFreeRole": free_role})
            if original_save:
                positions = positions.preview_original_save()
                print("Simulação do salvamento original: MAC e MAD trocados")
            changes = [
                f"{key} {player.positions[key]} para {positions[key]}"
                for key in positions
                if positions[key] != player.positions[key]
            ]
            print("Simulação local de posições", ", ".join(changes) or "sem mudanças")
        personality = player.personality
        if traits:
            if personality is None:
                raise LoadError("Personalidade indisponível")
            personality = personality.with_values(dict(traits))
            print("Simulação local de personalidade")
        for label, values in (
            ("Posições", positions),
            ("Personalidade", personality),
        ):
            print(
                label,
                (
                    " ".join(f"{k}={v}" for k, v in values.items())
                    if values
                    else "indisponível"
                ),
            )
        uncertain = loan_evidence and loan_evidence.state not in ("presente", "ponteiro_nulo", "sem_segundo_slot", "segundo_contrato_completo")
        if uncertain and loan_evidence.state != "nao_aplicavel":
            print("Diagnóstico do empréstimo |", loan_evidence.state)
        print(
            "Contrato",
            states[player.contract is not None],
            "| Empréstimo",
            "indeterminado" if uncertain or player.identity.role == "jogador-tecnico" else states[player.loan is not None],
            "| Relações",
            len(player.relations),
        )

        for slot, relation in enumerate(player.relations):
            label = LABELS[relation.choice(index)]
            targets = relation.targets(index)
            names = " / ".join(e.name for e in targets) or "sem identificação"
            print(f"  [{slot}] {label} | {names} | ref=0x{relation.reference:08X} "
                  f"| tipos={relation.type1}/{relation.type3} | valor bruto={relation.value}")

            changes = relation.original_changes(index)
            if changes is None:
                print("    Equipe ausente ou ambígua. Conversão original indeterminada.")
            elif changes:
                diff = ", ".join(f"{k} {a}->{b}" for k, (a, b) in changes.items())
                print("    Prévia da gravação original sem edição |", diff)

        for label, term in (("Contrato", player.contract), ("Empréstimo", player.loan)):
            if term is None:
                continue
            clubs = term.clubs(index) if index is not None else ()
            club = clubs[0].name if len(clubs) == 1 else f"ponteiro {term.club:#x}"
            print(
                label,
                club,
                "| Início",
                term.start or "indisponível",
                "| Fim",
                term.end or "indisponível",
            )
            try:
                amounts = term.amounts(currency)
                unit = currency
            except OverflowError:
                amounts = term.amounts()
                unit = "GBP"
            print("Salário", unit, amounts["salary"])
            if term is player.loan:
                print("Preço acordado", unit, amounts["agreed_price"])
            else:
                print(
                    "Bônus",
                    unit,
                    "| Presença",
                    amounts["appearance_bonus"],
                    "| Gol (endereço não confirmado)",
                    amounts["goal_bonus"] if amounts["goal_bonus"] is not None else "indisponível",
                    "| Sem sofrer gol",
                    amounts["clean_sheet_bonus"],
                )
                role = (
                    SQUAD[term.squad_status - 1]
                    if 1 <= term.squad_status <= 7
                    else term.squad_status
                )
                print(
                    "Número",
                    term.number,
                    "| Papel",
                    role,
                    "| Felicidade",
                    term.happiness,
                )
                print(
                    "Insatisfação",
                    ", ".join(str(2000 + i) for i in term.reasons) or "nenhuma",
                )
                if term.statuses is None:
                    print("Situação bruta", term.transfer_loan)
                else:
                    transfer, loan = term.statuses
                    print(
                        "Transferência", TRANSFER[transfer], "| Lista de empréstimo", LOAN[loan]
                    )


def main(argv=None):
    from time import perf_counter
    from .settings import Settings, ConfigError, options_cli
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "janela":
        from .desktop import window_cli
        return window_cli(argv[1:])
    if argv and argv[0] == "opcoes":
        return options_cli(argv[1:])
    parser = ArgumentParser(description="FM 2008 — consulta somente leitura")
    parser.add_argument("--historico-lesoes", metavar="PASTA_CMT")
    parser.add_argument(
        "--buscar",
        action="append",
        metavar="NOME_OU_ID",
        help="Repita para consultar o mesmo índice",
    )
    parser.add_argument("--tipo", choices=KINDS)
    parser.add_argument("--campo", choices=("nome", "sobrenome", "apelido"))
    parser.add_argument("--atual", action="store_true", help="Resolver a tela atual")
    subject = parser.add_mutually_exclusive_group()
    subject.add_argument("--liga", type=int, metavar="ID", help="Consultar a classificação por ID de liga")
    subject.add_argument("--liga-da-equipe", type=int, metavar="ID", help="Consultar a liga pelo ID da equipe")
    parser.add_argument("--previa-liga", nargs=3, action="append", metavar=("LINHA", "CAMPO", "VALOR"),
                        help="Simular alteração local em " + ", ".join(STATS))
    subject.add_argument("--ranking-fifa", action="store_true", help="Consultar ranking FIFA experimental (abra Rankings Mundiais no jogo)")
    subject.add_argument("--nacao", type=int, metavar="ID", help="Consultar país pelo ID nacional")
    subject.add_argument("--selecao", type=int, metavar="ID", help="Abrir país pelo ID da seleção")
    subject.add_argument("--clube", type=int, metavar="ID", help="Consultar clube e equipes por ID do clube")
    subject.add_argument("--staff", type=int, metavar="ID", help="Consultar membro da comissão")
    subject.add_argument(
        "--player",
        type=int,
        metavar="ID",
        help="Consultar jogador ou jogador-técnico por ID",
    )
    parser.add_argument(
        "--resumido",
        action="store_true",
        help="Omitir dependências detalhadas de --player",
    )
    parser.add_argument(
        "--moeda",
        choices=tuple(RATES),
        type=str.upper,
        help="Moeda da ficha (padrão GBP)",
    )
    parser.add_argument(
        "--escala", type=int, choices=(20, 100), help="Escala dos atributos (padrão 20)"
    )
    sim = parser.add_mutually_exclusive_group()
    sim.add_argument(
        "--perfil", choices=tuple(PROFILES), help="Simular perfil sem gravar"
    )
    sim.add_argument(
        "--ajuste", type=int, choices=(-1, 1), help="Simular ajuste coletivo sem gravar"
    )
    parser.add_argument(
        "--posicao",
        metavar="ATALHO",
        action="append",
        default=[],
        type=shortcut_code,
        help="Simular uma ou mais posições: " + ", ".join(SHORTCUTS),
    )
    parser.add_argument(
        "--funcao-livre",
        metavar="1-20",
        type=int,
        choices=range(1, 21),
        help="Simular a função livre",
    )
    parser.add_argument(
        "--simular-gravacao-original",
        action="store_true",
        help="Simular localmente a inversão de MAC e MAD",
    )
    parser.add_argument(
        "--personalidade",
        nargs=2,
        action="append",
        metavar=("CAMPO", "VALOR"),
        help="Simulação local, campos " + ", ".join(PERSONALITY),
    )
    parser.add_argument(
        "--movimento", action="append", default=[], metavar="AÇÃO",
        help="Prévia em ordem: 4000 a 4047, remover-CHAVE, todos, limpar ou "
             + ", ".join(PRESETS),
    )
    parser.add_argument(
        "--nome", nargs=2, action="append", default=[], metavar=("CAMPO", "ID_ORIGEM"),
        help="Prévia local de prenome, sobrenome ou apelido de outro jogador por ID",
    )
    parser.add_argument("--remover-lesao", action="store_true", help="Simular remoção de lesão")
    parser.add_argument("--remover-suspensao", action="store_true", help="Simular remoção de suspensão")
    parser.add_argument("--atributo-tecnico", nargs=2, metavar=("CAMPO", "VALOR"),
                        help="Simular um atributo da carreira técnica da comissão ou de um híbrido")
    parser.add_argument("--elenco", type=int, metavar="ID_CLUBE", help="Listar equipes do clube")
    parser.add_argument("--equipe", type=int, metavar="ID_EQUIPE", help="Exibir elenco da equipe")
    parser.add_argument("--operacao", choices=ACTIONS, help="Simular ação coletiva sem gravação")
    parser.add_argument("--config-dir", default=".", help="Pasta do config.xml e de Languages")
    parser.epilog = "Use python -m src.fm2008 janela para abrir a interface ou python -m src.fm2008 opcoes --help para alterar preferências."
    parser.add_argument("--historico-fifa", action="store_true",
                        help="Inclui histórico FIFA com --nacao ou --selecao (52395)")
    args = parser.parse_args(argv)
    if args.historico_lesoes and args.player is None:
        parser.error("--historico-lesoes exige --player")
    if args.historico_fifa and args.nacao is None and args.selecao is None:
        parser.error("--historico-fifa exige --nacao ou --selecao")
    league_query = args.liga is not None or args.liga_da_equipe is not None
    if args.previa_liga and not league_query:
        parser.error("--previa-liga exige --liga ou --liga-da-equipe")
    no_subject = args.player is None and args.staff is None
    if args.equipe is not None and args.elenco is None:
        parser.error("--equipe requer --elenco ID_CLUBE")
    if args.operacao and args.equipe is None:
        parser.error("--operacao requer --elenco ID_CLUBE e --equipe ID_EQUIPE")
    if args.atributo_tecnico and (no_subject or args.resumido):
        parser.error("--atributo-tecnico exige --player ou --staff sem --resumido")
    if (args.remover_lesao or args.remover_suspensao) and args.player is None:
        parser.error("Remoção individual exige --player")
    fields = {"prenome": "first", "sobrenome": "last", "apelido": "common"}
    donors = {}
    for field, raw in args.nome:
        if no_subject or field not in fields or fields[field] in donors:
            parser.error("Use --player ou --staff e cada campo de --nome apenas uma vez: " + ", ".join(fields))
        if not raw.isascii() or not raw.isdigit() or len(raw) > 10 or int(raw) > 0xffffffff:
            parser.error("ID de origem inválido")
        donors[fields[field]] = int(raw)
    if args.movimento:
        if args.player is None or args.resumido:
            parser.error("Movimentos exigem --player sem --resumido")
        try:
            PreferredMoves(0).apply(*args.movimento)
        except ValueError as exc:
            parser.error(str(exc))
    if args.personalidade:
        if no_subject or args.resumido:
            parser.error("Personalidade exige --player ou --staff sem --resumido")
        if any(k not in PERSONALITY for k, v in args.personalidade):
            parser.error("Campo de personalidade desconhecido")
    if (
        args.posicao or args.funcao_livre is not None or args.simular_gravacao_original
    ) and (args.player is None or args.resumido):
        parser.error("Posições exigem --player sem --resumido")
    if (args.escala or args.perfil or args.ajuste) and (
        no_subject or args.resumido
    ):
        parser.error("Atributos exigem --player ou --staff sem --resumido")
    if args.moeda and no_subject and args.clube is None:
        parser.error("--moeda requer --player ou --staff ou --clube")
    if args.resumido and args.player is None:
        parser.error("--resumido requer --player")
    if (args.tipo or args.campo) and not args.buscar:
        parser.error("--tipo e --campo requerem --buscar")
    if args.campo and args.tipo not in (None, "jogador", "comissao"):
        parser.error("--campo requer jogador ou comissão")
    try:
        settings = Settings(args.config_dir)
        prefs = settings.current
        args.moeda = args.moeda or prefs.currency
        args.escala = args.escala or prefs.scale
        start = perf_counter()
        with game() as (mem, version, private):
            searching = bool(args.ranking_fifa or league_query or args.buscar or args.atual or any(value is not None for value in (
                args.nacao, args.selecao, args.clube, args.staff, args.elenco, args.player)))
            result = load(
                mem,
                version,
                private,
                lambda step, key: print(f"[{step}/4] {names[key]}", flush=True),
                include_nations=searching,
            )
            if prefs.debug:
                print(f"Debug | carga {perf_counter()-start:.6f} s", file=sys.stderr)
            print("Versão", result.build.name)
            for key, label in names.items():
                print(label, len(getattr(result, key)))
            print("Índices de comissão técnica", len(result.staff_indices))
            if not searching:
                return
            index = build_index(mem, result)
            if index.hybrid_players:
                print(f"Jogadores-técnicos vinculados a Staff: {len(index.hybrid_players)}")
            if index.unmapped_players:
                print(f"Entradas de jogador com tipo não mapeado: {len(index.unmapped_players)} (sem interpretar layout)")
            if index.issues:
                print(
                    f"Índice parcial. {len(index.issues)} falhas. Primeira ocorrência {index.issues[0]}",
                    file=sys.stderr,
                )
            if league_query:
                league = (LeagueSnapshot.from_id(mem, index, args.liga) if args.liga is not None
                          else LeagueSnapshot.from_team_id(mem, index, args.liga_da_equipe))
                if args.previa_liga:
                    try:
                        for line, key, value in args.previa_liga:
                            if key not in STATS:
                                parser.error("Campo de liga inválido. Use " + ", ".join(STATS))
                            league = league.preview(int(line), **{key: int(value)})
                    except ValueError as exc:
                        parser.error(str(exc))
                    print("Prévia local sem gravação")
                print(settings.label("0101"))
                display_league(league)
            if args.ranking_fifa:
                ranking = FifaRankingSnapshot.read(mem, index)
                print(f"Ranking FIFA | {ranking.build} | {ranking.game_date.isoformat()} | {len(ranking.rows)} países")
                print("Leitura experimental, dependente da tela Rankings Mundiais; sem edição")
                for row in ranking.rows:
                    print(f"{row.rank:3} | {row.id:9} | {row.name} | {row.points} | {row.variation:+d}")
            if args.nacao is not None or args.selecao is not None:
                source = CaptureReads(mem) if args.historico_fifa else mem
                shot = (NationSnapshot.from_id(source, index, args.nacao)
                        if args.nacao is not None else
                        NationSnapshot.from_team_id(source, index, args.selecao))
                if args.historico_fifa:
                    if args.selecao is None:
                        fifa = NationFifaSnapshot.from_id(source, index, shot.nation.id, full_history=True)
                    else:
                        fifa = NationFifaSnapshot.from_team_id(source, index, args.selecao, full_history=True)
                        if fifa is not None and fifa.nation_id != shot.nation.id:
                            raise LoadError("País da seleção divergente na consulta FIFA")
                    source.verify()
                print(settings.label("0020"))
                display_nation(shot)
                if args.historico_fifa:
                    if fifa is None:
                        print("País fora do ranking FIFA")
                    else:
                        change = "indisponível" if fifa.variation is None else f"{fifa.variation:+d}"
                        print(f"FIFA | posição {fifa.rank} | pontos {fifa.points} | variação {change}")
                        print("Histórico FIFA (antigo para o recente) | " +
                              (", ".join(map(str, fifa.history)) or "sem registros"))
            if args.clube is not None:
                club = ClubSnapshot.from_id(mem, index, args.clube)
                try:
                    print(settings.label("0021"))
                    display_club(club, args.moeda or "GBP")
                except OverflowError as exc:
                    raise SystemExit(f"{exc}. Consulte em GBP.") from None
            if args.elenco is not None:
                print(settings.label("0100"))
                display_squad(mem, index, args.elenco, args.equipe, args.operacao)
            if args.staff is not None:
                shot = StaffSnapshot.from_id(mem, index, args.staff)
                print(settings.label("0103"))
                display_staff(shot, args)
            if args.player is not None:
                capture = CaptureReads(mem)
                preview_requested = (donors or args.remover_lesao or args.remover_suspensao
                                     or args.atributo_tecnico or args.perfil or args.ajuste
                                     or args.posicao or args.funcao_livre is not None
                                     or args.simular_gravacao_original or args.personalidade
                                     or args.movimento)
                if not args.resumido and not preview_requested and not args.historico_lesoes:
                    shot = PlayerSnapshot.diagnostic_from_id(capture, index, args.player)
                else:
                    shot = PlayerSnapshot.from_id(capture, index, args.player, detailed=not args.resumido)
                if args.historico_lesoes:
                    from .injury_catalog import read_catalog
                    history = shot.injury_history(capture, index, args.historico_lesoes)
                    catalog = read_catalog(capture, shot.player.build)
                    capture.verify()
                    print(f"Histórico de lesões | {shot.player.identity.name} | chave {history.history_key}")
                    for entry in history.entries:
                        kind = catalog.get(entry.catalog_index)
                        label = (kind.name if kind else None) or f"Índice {entry.catalog_index}"
                        print(f"{entry.start} | {label} | {entry.duration_days} dias | "
                              f"fim calculado {entry.projected_end} | origem {entry.origin_code}")
                counts = None
                if shot.player.build == "v8_0_2v1" and not args.resumido:
                    try:
                        counts = MedicalCounts._read(capture, index, shot)
                    except (LoadError, OSError):
                        pass
                capture.verify()
                print(settings.label("0014"))
                display_player(
                    shot.player,
                    args.moeda or "GBP",
                    args.escala or 20,
                    args.perfil,
                    args.ajuste,
                    args.posicao,
                    args.funcao_livre,
                    args.simular_gravacao_original,
                    args.personalidade,
                    index,
                    args.movimento,
                    counts=counts,
                    loan_evidence=shot.loan_evidence,
                )
                if shot.secondary_contract:
                    c = shot.secondary_contract
                    label = shot.secondary_clubs[0].name if len(shot.secondary_clubs) == 1 else "clube não resolvido"
                    print(f"Segundo contrato completo | {label} | Início {c.start} | Fim {c.end}")
                if shot.coach:
                    coach = shot.coach
                    print(f"Carreira técnica | CA {coach.ca} | PA {coach.pa}")
                    print(f"Reputação local {coach.home_rep} | atual {coach.current_rep} "
                          f"| mundial {coach.world_rep}")
                    if coach.attributes:
                        values = coach.attributes.display(args.escala or 20)
                        for key, value in values.items():
                            print(f"  {key}={value}")
                    else:
                        print("Atributos técnicos indisponíveis")
                if args.atributo_tecnico:
                    key, value = args.atributo_tecnico
                    scale = args.escala or 20
                    try:
                        preview = shot.preview_coach({key: int(value)}, scale)
                    except (KeyError, ValueError):
                        parser.error("Informe um atributo técnico da ficha e um valor inteiro")
                    after = preview.coach.attributes.display(scale)[key]
                    print(f"Prévia técnica sem gravação | {key} {values[key]} → {after}")
                if args.remover_lesao or args.remover_suspensao:
                    preview = shot.preview_status(
                        injured=False if args.remover_lesao else None,
                        banned=False if args.remover_suspensao else None)
                    plan = preview.status_plan(mem, index)
                    print(f"Prévia local sem gravação | {len(plan)} byte(s) alterado(s)")
                    if args.remover_lesao:
                        print("Lesão |", shot.status.describe(shot.status.injury))
                    if args.remover_suspensao:
                        print("Suspensão |", shot.status.describe(shot.status.suspension))
            if donors:
                selected = {}
                for key, player_id in donors.items():
                    hits = index.search(player_id, "jogador")
                    if len(hits) != 1:
                        raise LoadError(f"Jogador de origem ausente ou ambíguo: {player_id}")
                    selected[key] = hits[0]
                try:
                    preview = shot.preview_names(mem, index, **selected)
                except ValueError as exc:
                    raise LoadError(str(exc)) from exc
                print("Prévia de nomes sem gravação")
                for label, key in fields.items():
                    item = getattr(preview.after, key)
                    print(f"{label} | {item.text or '(vazio)'} | 0x{item.pointer:08X}")
            if args.atual:
                display(current_entity(mem, result, index))
        field = {"nome": "first", "sobrenome": "last", "apelido": "common"}.get(
            args.campo
        )
        for query in args.buscar or ():
            hits = index.search(query, args.tipo, field)
            print(f"{query} — {len(hits)} resultado(s)")
            for row in hits:
                display(row)
    except (LoadError, OSError, UnicodeError, ConfigError) as exc:
        raise SystemExit(f"Falha ao carregar o FM 2008: {exc}") from None


if __name__ == "__main__":
    main()

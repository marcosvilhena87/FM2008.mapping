from argparse import ArgumentParser
import sys
from .player import Player
from .player_info import RATES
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


def display_player(player, currency="GBP"):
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
        print("Movimentos preferidos", ", ".join(info.move_keys) or "nenhum")
    states = {True: "sim", False: "não", None: "indeterminado"}
    print(f"Lesão {states[player.is_injured]} | Suspensão {states[player.is_banned]}")
    if player.detailed:
        for label, values in (
            ("Posições", player.positions),
            ("Atributos", player.attributes),
            ("Personalidade", player.personality),
        ):
            print(
                label,
                (
                    " ".join(f"{k}={v}" for k, v in values.items())
                    if values
                    else "indisponível"
                ),
            )
        print(
            "Contrato",
            states[player.contract is not None],
            "| Empréstimo",
            states[player.loan is not None],
            "| Relações",
            len(player.relations),
        )


def main(argv=None):
    parser = ArgumentParser(description="FM 2008 — consulta somente leitura")
    parser.add_argument(
        "--buscar",
        action="append",
        metavar="NOME_OU_ID",
        help="Repita para consultar o mesmo índice",
    )
    parser.add_argument("--tipo", choices=KINDS)
    parser.add_argument("--campo", choices=("nome", "sobrenome", "apelido"))
    parser.add_argument("--atual", action="store_true", help="Resolver a tela atual")
    parser.add_argument(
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
    args = parser.parse_args(argv)
    if args.moeda and args.player is None:
        parser.error("--moeda requer --player")
    if args.resumido and args.player is None:
        parser.error("--resumido requer --player")
    if (args.tipo or args.campo) and not args.buscar:
        parser.error("--tipo e --campo requerem --buscar")
    if args.campo and args.tipo not in (None, "jogador", "comissao"):
        parser.error("--campo requer jogador ou comissão")
    try:
        with game() as (mem, version, private):
            searching = bool(args.buscar or args.atual or args.player is not None)
            result = load(
                mem,
                version,
                private,
                lambda step, key: print(f"[{step}/4] {names[key]}", flush=True),
                include_nations=searching,
            )
            print("Versão", result.build.name)
            for key, label in names.items():
                print(label, len(getattr(result, key)))
            print("Índices de comissão técnica", len(result.staff_indices))
            if not searching:
                return
            index = build_index(mem, result)
            if index.issues:
                print(
                    f"Índice parcial. {len(index.issues)} falhas. Primeira ocorrência {index.issues[0]}",
                    file=sys.stderr,
                )
            if args.player is not None:
                display_player(
                    Player.from_id(mem, index, args.player, detailed=not args.resumido),
                    args.moeda or "GBP",
                )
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
    except (LoadError, OSError, UnicodeError) as exc:
        raise SystemExit(f"Falha ao carregar o FM 2008: {exc}") from None


if __name__ == "__main__":
    main()

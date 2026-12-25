from .loader import LoadError
from .windows import load_game

names = dict(teams="Equipes", leagues="Ligas", players="Jogadores", persons="Pessoas")


def main():
    try:
        result = load_game(
            lambda step, key: print(f"[{step}/4] {names[key]}", flush=True)
        )
    except (LoadError, OSError) as exc:
        raise SystemExit(f"Falha ao carregar o FM 2008: {exc}") from None
    print("Versão", result.build.name)
    for key, label in names.items():
        print(label, len(getattr(result, key)))
    print("Índices de comissão técnica", len(result.staff_indices))


if __name__ == "__main__":
    main()

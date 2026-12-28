"""Registra transições da lista em leitura, sem executar código no jogo."""
import argparse
import json
from pathlib import Path
from time import monotonic, sleep

from src.fm2008 import PlayerDisciplineAvailability
from src.fm2008.entities import build_index
from src.fm2008.injury import BUILD
from src.fm2008.loader import LoadError, load
from src.fm2008.player_info import read_game_date


def sample(shot):
    return dict(date=str(shot.day), player=shot.player_id, present=shot.present,
                active=shot.active, expired=shot.expired_count,
                rows=[dict(state=d.state, scope=d.ban.scope_code, start=d.ban.start,
                           end=d.ban.calculated_end, rule=d.ban.raw_8, matches=d.ban.matches,
                           served=d.ban.served, reason=d.ban.reason_code)
                      for d in shot.decisions])


def monitor(read, output, seconds, ms, clock=monotonic, wait=sleep):
    start = clock()
    previous = last = None
    accepted = rejected = events = 0
    while clock()-start < seconds:
        begin = clock()-start
        try:
            current = sample(read())
        except (LoadError, OSError) as exc:
            rejected += 1
            event = dict(error=str(exc))
        else:
            if previous and any(previous[k] != current[k] for k in ("date", "player")):
                raise LoadError("Data ou jogador mudou")
            accepted += 1
            event = None
            if current != previous:
                events += 1
                event = dict(previous_valid_s=last, **current)
                previous = current
            last = clock()-start
        if event:
            event.update(begin_s=begin, end_s=clock()-start)
            print(json.dumps(event, default=str, ensure_ascii=False), file=output, flush=True)
            print(json.dumps(event, default=str), flush=True)
        wait(ms/1000)
    if not accepted:
        raise LoadError("Nenhuma amostra válida")
    return dict(accepted=accepted, rejected=rejected, events=events)


if __name__ == "__main__":
    from src.fm2008.windows import game
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--player", type=int, required=True)
    parser.add_argument("--seconds", type=int, default=60)
    parser.add_argument("--ms", type=int, default=250)
    parser.add_argument("--save", type=Path, required=True)
    args = parser.parse_args()
    if not 1 <= args.seconds <= 600 or not 100 <= args.ms <= 5000:
        parser.error("Use 1 a 600 segundos e intervalo de 100 a 5000 ms")
    with game() as (src, version, private):
        snap = load(src, version, private, include_nations=True)
        if snap.build.name != BUILD:
            raise LoadError("Somente 52395")
        index = build_index(src, snap)
        day = read_game_date(src, BUILD)

        def read():
            snap.validate(src)
            shot = PlayerDisciplineAvailability.from_id(src, index, args.player)
            snap.validate(src)
            if shot.day != day or read_game_date(src, BUILD) != day:
                raise LoadError("Data divergente")
            return shot

        with args.save.open("x", encoding="utf-8") as out:
            print("Aguarde a primeira leitura. Não avance nem recarregue.", flush=True)
            result = monitor(read, out, args.seconds, args.ms)
            print(json.dumps(result), file=out)
            print(json.dumps(result))

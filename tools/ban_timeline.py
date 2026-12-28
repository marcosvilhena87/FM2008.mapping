"""Registra transições da lista em leitura, sem executar código no jogo."""
import argparse
import json
from pathlib import Path
from time import monotonic, sleep

from src.fm2008 import PlayerDisciplineAvailability
from src.fm2008.entities import build_index
from src.fm2008.injury import BUILD
from src.fm2008.loader import LoadError, load, header
from src.fm2008.player import Player
from src.fm2008.player_info import read_game_date


def sample(shot):
    return dict(date=str(shot.day), player=shot.player_id, present=shot.present,
                active=shot.active, expired=shot.expired_count,
                rows=[dict(state=d.state, scope=d.ban.scope_code, start=d.ban.start,
                           end=d.ban.calculated_end, rule=d.ban.raw_8, matches=d.ban.matches,
                           served=d.ban.served, reason=d.ban.reason_code)
                      for d in shot.decisions])


class SessionChanged(Exception):
    """Não é seguro comparar estas amostras."""


def changed_headers(src, snap):
    names = {getattr(snap, k+"_vector"): k for k in
             ("teams", "leagues", "players", "persons", "nations")}
    changes = []
    for addr, ptr, count in snap.headers:
        new, size = header(src, addr)
        if (new, size) != (ptr, count):
            changes.append(dict(table=names.get(ptr, "unknown"), before=count,
                                after=size, relocated=new != ptr))
    return changes


class Reader:
    def __init__(self, src, version, private, player):
        self.src, self.version, self.private, self.player = src, version, private, player
        self.rebuilds = 0
        self.pending = []
        self.snap, self.index, self.identity = self.load_index()
        self.day = read_game_date(src, BUILD)

    def load_index(self):
        snap = load(self.src, self.version, self.private, include_nations=True)
        if snap.build.name != BUILD:
            raise SessionChanged("Somente 52395")
        index = build_index(self.src, snap)
        entity = Player._identify(index, self.player)
        snap.validate(self.src)
        return snap, index, (entity.id, entity.ptr, entity.slot, entity.kind, entity.role)

    def check_day(self):
        if read_game_date(self.src, BUILD) != self.day:
            raise SessionChanged("Data mudou. Inicie outra coleta.")

    def __call__(self):
        self.check_day()
        changes = changed_headers(self.src, self.snap)
        if changes:
            self.pending = changes
            if self.rebuilds >= 5:
                raise SessionChanged("Limite de reconstruções atingido")
            self.rebuilds += 1
            snap, index, identity = self.load_index()
            self.check_day()
            if identity != self.identity:
                raise SessionChanged("Identidade ou endereço do jogador mudou")
            self.snap, self.index = snap, index
        shot = PlayerDisciplineAvailability.from_id(self.src, self.index, self.player)
        self.snap.validate(self.src)
        self.check_day()
        if shot.day != self.day or shot.player_id != self.player:
            raise SessionChanged("Data ou jogador divergente")
        return shot


def monitor(read, output, seconds, ms, clock=monotonic, wait=sleep):
    start = clock()
    previous = last = None
    accepted = rejected = events = 0
    failures = 0
    result = {}
    try:
        while clock()-start < seconds:
            begin = clock()-start
            try:
                current = sample(read())
            except (LoadError, OSError) as exc:
                rejected += 1
                failures += 1
                event = dict(error=str(exc), consecutive=failures) if failures in (1, 8) else None
            else:
                if previous and any(previous[k] != current[k] for k in ("date", "player")):
                    raise SessionChanged("Data ou jogador mudou")
                accepted += 1
                event = None
                if current != previous or failures or getattr(read, "pending", None):
                    events += int(current != previous)
                    event = dict(previous_valid_s=last, **current)
                    if failures:
                        event["recovered_after"] = failures
                    previous = current
                failures = 0
                last = clock()-start
            if event:
                if getattr(read, "pending", None):
                    event["header_changes"] = read.pending
                    if not failures:
                        read.pending = []
                event.update(begin_s=begin, end_s=clock()-start)
                print(json.dumps(event, default=str, ensure_ascii=False), file=output, flush=True)
                print(json.dumps(event, default=str), flush=True)
            if failures >= 8:
                raise SessionChanged("Oito leituras consecutivas sem validação")
            wait(ms/1000)
    except KeyboardInterrupt:
        result["stopped"] = "interrompido"
    except SessionChanged as exc:
        result["stopped"] = str(exc)
    if not accepted and not result:
        result["stopped"] = "Nenhuma amostra válida"
    if hasattr(read, "rebuilds"):
        result.update(rebuilds=read.rebuilds, last_valid_s=last)
    return dict(accepted=accepted, rejected=rejected, events=events, **result)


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
        read = Reader(src, version, private, args.player)
        with args.save.open("x", encoding="utf-8") as out:
            print("Aguarde a primeira leitura. Não avance nem recarregue.", flush=True)
            result = monitor(read, out, args.seconds, args.ms)
            print(json.dumps(result), file=out)
            print(json.dumps(result))
            if "stopped" in result:
                raise SystemExit(1)

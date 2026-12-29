"""Experimento de leitura do elenco e dos painéis da 52395."""
import argparse
from collections import Counter
from src.fm2008.injury import PERSON_TABLES, _ptr
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack_from
from time import monotonic, sleep

from src.fm2008.loader import LoadError, word
from src.fm2008.player_capture import CaptureReads
from src.fm2008.squad import _teams, _vector
from src.fm2008.hybrid import linked_base
from src.fm2008.player import Player
from tools.ban_timeline import Reader, SessionChanged, sample

SHA = "157f484be2ead4ab27006d1002c2c666a7228197b88b14c8d026e76f31b1d62d"
PANELS = dict(TEAM_PANEL=0x15714F4, TEAM_SQUAD_PANEL=0x1572524,
              TEAM_SQUAD_INFO_PANEL=0x157233C, TEAM_SELECTION_PANEL=0x1521CFC,
              TEAM_INFORMATION_PANEL=0x1570164, TEAM_FIXTURES_PANEL=0x156FFFC,
              PERSON_LIST_PANEL=0x1564F94, PERSON_LIST_TABLE=0x156624C,
              PLAYER_STATUS_BUTTON=0x150AFDC)
STEPS = {"controle": "Não navegue", "busca": "Busque o clube sem abrir o resultado",
         "clube": "Abra somente o clube e mantenha a tela padrão",
         "elenco": "Abra somente o elenco principal"}


def tables(name):
    t = PANELS[name]
    if name in ("PLAYER_STATUS_BUTTON", "TEAM_FIXTURES_PANEL", "TEAM_INFORMATION_PANEL"):
        return t, t-16, t-56, t-68
    return t, t-20, t-60, t-72


def verify(image):
    if sha256(image).hexdigest() != SHA:
        raise ValueError("Executável diferente da 52395 auditada")
    def u(p):
        return unpack_from("<I", image, p-0x400000)[0]
    result = {}
    for name in PANELS:
        tags = tables(name)
        locator = u(tags[0]-4)
        desc = u(locator+12)
        if not image.startswith(b".?AV"+name.encode()+b"@@\0", desc-0x400000+8):
            raise ValueError(name)
        for tag, off in zip(tags, (0, 16, 20, 24)):
            col = u(tag-4)
            if u(col+4) != off or u(col+12) != desc:
                raise ValueError(name)
        hierarchy = u(locator+16)
        base = u(u(u(hierarchy+12)+4))+8-0x400000
        result[name] = dict(vtable=hex(tags[0]), base=image[base:base+100].split(b"@@")[0].decode())
    for tag in (0x15AB414, 0x15EA0D4):
        if [u(tag+i) for i in (0x130, 0xec, 0xf4)] != [0xDB4E90, 0xDEE640, 0xDEA9D0]:
            raise ValueError("Despacho Player divergente")
    return result


def panels(blocks):
    signatures = {k: (pack("<I", v), pack("<III", *tables(k)[1:])) for k, v in PANELS.items()}
    seen = {k: set() for k in PANELS}
    tail, end, size = b"", None, 0
    for pos, buf in blocks:
        size += len(buf)
        if pos != end:
            tail = b""
        data = tail+buf
        for name, (first, rest) in signatures.items():
            i = data.find(first)
            while i >= 0:
                ptr = pos-len(tail)+i
                if ptr % 4 == 0 and data[i+16:i+28] == rest:
                    seen[name].add(ptr)
                i = data.find(first, i+1)
        tail, end = data[-27:], pos+len(buf)
    return seen, size


def classify(mem, index, ptr, team, diagnostic=None):
    if not ptr:
        return "null", None
    tag = word(mem, _ptr(ptr, 4))
    link = index.hybrid_players.get(ptr)
    if link:
        return "hybrid", link.checked(mem, index).id
    hits = index.resolve(ptr, "jogador")
    if tag == 0x15AB414 and len(hits) == 1:
        e = hits[0]
        if (word(mem, index.snapshot.players_vector+4*e.slot) != ptr or
                word(mem, _ptr(ptr, 260)+256) != e.id):
            raise LoadError("Player divergente")
        return "indexed", e.id
    if tag in (0x15B0E64, 0x15B0B7C):
        base = _ptr(ptr if tag == 0x15B0E64 else ptr-44, 76)
        ref = base+44
        snap = index.snapshot
        tables = tuple(word(mem, ref+i) for i in range(0, 20, 4))
        count = snap.persons.count(ref)
        slot = snap.persons.index(ref) if count == 1 else None
        checks = dict(base_tag=word(mem, base) == 0x15B0E64,
                      vbtable=word(mem, base+4) == 0x15B10B0,
                      person_tables=PERSON_TABLES.get(tables) == "VIRTUAL_PLAYER",
                      team_match=word(mem, base+12) == team,
                      unique_person=count == 1)
        key = None
        if checks["base_tag"] and checks["vbtable"] and checks["person_tables"]:
            key = word(mem, ref+20)
            checks["valid_id"] = key not in (0, 0xffffffff)
        if slot is not None:
            checks["live_slot"] = word(mem, _ptr(snap.persons_vector, 4*len(snap.persons))+4*slot) == ref
        failed = [k for k, ok in checks.items() if not ok]
        tail = slot is not None and slot == len(snap.persons)-1
        if diagnostic is not None:
            diagnostic.update(person_slot=slot, person_count=len(snap.persons),
                              occurrences=count, is_tail=tail, raw_id=key, failed=failed)
        if not failed:
            return ("virtual_tail" if tail else "virtual"), key
    return "unresolved_"+hex(tag), None


def delta(before, after):
    def counts(r):
        return Counter((x["kind"], x["id"]) for x in r["members"] if x["id"] is not None)
    a, b = counts(before), counts(after)
    return {k: list(v.elements()) for k, v in (("added", b-a), ("gone", a-b))}


def roster(reader, club, team):
    mem = CaptureReads(reader.src)
    index = reader.index
    person = Player._identify(index, reader.player)
    target = linked_base(index, person) or person.ptr
    choices = [c for c in _teams(mem, index, club) if c.team.id == team]
    if len(choices) != 1:
        raise SessionChanged("Equipe ausente ou ambígua")
    c = choices[0]
    members = _vector(mem, word(mem, c.team.ptr+180), c.count)
    rows = []
    for slot, ptr in enumerate(members):
        diagnostic = {}
        if ptr and members.count(ptr) > 1:
            kind, key = "duplicate", None
        else:
            kind, key = classify(mem, index, ptr, c.team.ptr, diagnostic)
        row = dict(slot=slot, kind=kind, id=key)
        if diagnostic and kind != "virtual":
            row["diagnostic"] = diagnostic
        rows.append(row)
    index.snapshot.validate(mem)
    mem.verify()
    if members.count(target) != 1:
        raise SessionChanged("Jogador sem vínculo único no elenco")
    return dict(club=club, team=team, team_type=c.team_type, size=c.count, slot=members.index(target),
                classes=Counter(x["kind"] for x in rows), members=rows)


def baseline(s):
    return (s["date"] == "2007-06-01" and s["player"] == 7200117 and len(s["rows"]) == 1
            and s["expired"] == 1 and s["rows"][0]["scope"] == 26
            and str(s["rows"][0]["end"]) == "2007-05-31")


def run(reader, steps, seconds, out):
    start = monotonic()
    def emit(**obj):
        line = json.dumps(dict(t=round(monotonic()-start, 4), **obj), default=str, ensure_ascii=False)
        print(line, file=out, flush=True)
        print(line, flush=True)
    def read():
        t = monotonic()-start
        shot = sample(reader())
        if isinstance(getattr(reader, "pending", None), list) and reader.pending:
            emit(phase=phase, header_changes=reader.pending, rebuilds=reader.rebuilds)
            reader.pending = []
        return t, shot
    last_panels = None
    for phase in steps:
        t, before = read()
        emit(phase=phase, point="antes", state=before, begin=t)
        if not baseline(before):
            raise SessionChanged("Controle inicial ausente. Recarregue a cópia original antes de repetir.")
        link = roster(reader, 1097, 1097)
        if last_panels is None:
            last_panels, size = panels(reader.src.blocks())
            emit(roster=link, counts={k:len(v) for k,v in last_panels.items()}, scanned=size)
        input("Pressione Enter antes da etapa. "+STEPS[phase]+". ")
        last, state = read()
        if state != before:
            raise SessionChanged("Estado mudou antes do sinal")
        emit(phase=phase, action=STEPS[phase], seconds=seconds)
        deadline = monotonic()+seconds
        reads = errors = streak = 0
        while monotonic() < deadline:
            try:
                t, current = read()
            except (LoadError, OSError) as e:
                errors += 1
                streak += 1
                if streak == 1:
                    emit(phase=phase, error=str(e))
                if streak >= 8:
                    raise SessionChanged("Oito falhas consecutivas")
            else:
                reads += 1
                streak = 0
                if current != state:
                    emit(phase=phase, previous_begin=last, begin=t, state=current)
                last, state = t, current
            sleep(.2)
        if not reads or streak:
            raise SessionChanged("Etapa sem leitura final confiável")
        emit(phase=phase, point="fim", reads=reads, errors=errors, state=state)
        now, size = panels(reader.src.blocks())
        end, after = read()
        final_link = roster(reader, 1097, 1097)
        emit(phase=phase, point="apos_varredura", scanned=size, state=after,
             roster=final_link, roster_delta=delta(link, final_link), rebuilds=reader.rebuilds,
             changes={k:dict(added=len(v-last_panels[k]), gone=len(last_panels[k]-v))
                      for k,v in now.items() if v != last_panels[k]})
        if after != state:
            raise SessionChanged("Mudança durante a varredura. Não atribuir à etapa.")
        if after != before:
            return
        last_panels = now


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--roster-only", action="store_true")
    parser.add_argument("--exe", type=Path)
    parser.add_argument("--steps", nargs="+", choices=STEPS, default=list(STEPS))
    parser.add_argument("--seconds", type=int, default=25)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    if args.exe:
        print(json.dumps(verify(args.exe.read_bytes()), indent=2))
    else:
        if not args.save or not 10 <= args.seconds <= 120:
            parser.error("Informe --save e duração de 10 a 120 segundos")
        from src.fm2008.windows import game
        with game() as (src, version, private), args.save.open("x", encoding="utf-8") as out:
            try:
                reader = Reader(src, version, private, 7200117)
                if args.roster_only:
                    data = roster(reader, 1097, 1097)
                    reader.check_day()
                    data.update(date=str(reader.day), virtual_total=sum(
                        data["classes"][k] for k in ("virtual", "virtual_tail")))
                    print(json.dumps(data), file=out)
                    data["members"] = [m for m in data["members"] if m["slot"] == 22
                                       or "diagnostic" in m]
                    print(json.dumps(data, indent=2))
                else:
                    run(reader, args.steps, args.seconds, out)
            except (SessionChanged, LoadError, OSError, KeyboardInterrupt) as exc:
                print(json.dumps(dict(stopped=str(exc) or "interrompido")), file=out)
                raise SystemExit(str(exc) or "Interrompido")

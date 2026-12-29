"""Piloto assistido de uma posição por cópia, somente FM 2008 52395."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from shutil import copyfileobj

from src.fm2008.loader import LoadError, exact
from src.fm2008.windows import edit_game, find_game

TARGETS = {"MAC": ("NewPosAtcMidCenter", 20), "MAD": ("NewPosAtcMidRight", 21)}


def require(ok, message):
    if not ok:
        raise LoadError(message)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def duplicate(source, target):
    require(source.is_file() and source.suffix.lower() == ".fm", "Selecione um save .fm")
    initial = digest(source)
    with source.open("rb") as a, target.open("xb") as b:
        copyfileobj(a, b)
    require(initial == digest(source) == digest(target), "Cópia inconsistente")
    return initial


def capture(session, key):
    require(session._snapshot.build.name == "v8_0_2v1", "Exige build 52395")
    view, blocks = session._capture("posicoes", key, None)
    kind, number, name, role = view.identity
    require(kind == role == "jogador" and number == key and name.strip(),
            "Selecione jogador comum identificado")
    raw = blocks.get((view.base + 28, 80))
    require(raw is not None and exact(session._source, view.base + 28, 80) == raw,
            "Bloco de habilidades instável ou incompleto")
    for field, index in TARGETS.values():
        require(view.layout[field] == (28 + index, "B", (1, 20))
                and view.get(field) == raw[index], "Layout MAC/MAD divergente")
    return view.identity, raw


def transition(session, before, side, value, confirm, record):
    identity, raw = before
    key = identity[1]
    field, index = TARGETS[side]
    require(type(value) is int and 1 <= value <= 20 and 1 <= raw[index] <= 20
            and raw[index] != value, "Alteração inválida ou não reversível")
    expected = identity, raw[:index] + bytes([value]) + raw[index + 1:]
    for cancel in (True, False):
        require(capture(session, key) == before, "Identidade ou bloco mudou")
        plan = session.prepare("posicoes", key, **{field: value})
        require(plan.identity == identity and len(plan.changes) == 1
                and plan.changes[0].before == raw[index]
                and session._pending[2].get((session._pending[1] + 28, 80)) == raw,
                "Prévia divergente")
        if cancel:
            session.cancel(plan)
            require(capture(session, key) == before, "Cancelamento divergente")
            record("cancelado", antes=raw.hex(), identidade=identity)
    if not confirm():
        session.cancel(plan)
        require(capture(session, key) == before, "Divergência após desistência")
        raise LoadError("Operação cancelada")
    record("tentativa", campo=field, antes=raw[index], depois=value)
    result = session.save(plan)
    record("retorno", confirmado=result.confirmed, incerto=result.attempted, erro=result.error)
    require(result.ok, "Falha ou estado incerto. Descarte a cópia sem salvar.")
    receipt = result.receipt()
    require(capture(session, key) == expected and not session.verify(receipt),
            "Divergência na releitura. Descarte a cópia sem salvar.")
    record("releitura", bloco=expected[1].hex(), recibo=json.loads(receipt))
    return expected, receipt


def check_reload(session, state, receipt):
    require(capture(session, state[0][1]) == state and not session.verify(receipt),
            "Identidade, recibo ou bloco divergiu após recarga")


def ask(text, token):
    return input(f"{text}\nDigite {token} para continuar: ").strip() == token


def run(source, side, log, record):
    require(os.name == "nt", "Requer Windows com FM 2008")
    copy = source.with_name(log.stem + ".fm")
    original = previous = duplicate(source, copy)
    record("copia", arquivo=copy.name, sha256=original, alvo=side, build_exigida=52395)
    print("Abra somente esta cópia no FM, pause e desative o salvamento automático:", copy)
    require(ask("Confirme manualmente a partida carregada.", copy.stem), "Cancelado")
    pid = find_game()
    with edit_game() as session:
        require(session._snapshot.build.name == "v8_0_2v1", "Exige build 52395")
        query = input("Nome ou ID do jogador: ").strip()
        hits = [p for p in session._index.search(query, "jogador") if p.role == "jogador"][:20]
        for p in hits:
            print(p.id, p.name)
        key = int(input("ID da lista: "))
        require(sum(p.id == key for p in hits) == 1, "Escolha ausente ou ambígua")
        baseline = capture(session, key)
    _, index = TARGETS[side]
    old = baseline[1][index]
    value = old + 1 if old < 20 else 19
    print(baseline[0], "MAC/MAD", list(baseline[1][20:22]))
    record("inicial", pid=pid, identidade=baseline[0], bloco=baseline[1].hex(), build=52395)
    current = baseline
    for action, target in (("ALTERAR", value), ("RESTAURAR", old)):
        require(find_game() == pid, "Processo trocado")
        print(action, side, current[1][index], "->", target)
        def approve():
            ok = ask(f"Confira jogador e cópia pausada {copy.name}.", f"{action} {key}")
            require(digest(source) == original and digest(copy) == previous,
                    "Arquivo mudou fora da sequência")
            require(find_game() == pid, "Processo trocado durante a prévia")
            return ok
        with edit_game(writable=True) as session:
            current, receipt = transition(session, current, side, target, approve, record)
        print("Salve no FM sobre", copy, "e feche completamente o jogo.")
        require(ask("Após fechar o FM.", "FECHADO"), "Interrompido")
        changed = digest(copy)
        require(digest(source) == original and changed != previous, "Save não atualizado ou origem alterada")
        previous = changed
        record("salvo", sha256=changed)
        require(ask(f"Reabra o FM, carregue {copy.name} e pause.", "REABERTO"), "Interrompido")
        restarted = find_game()
        require(restarted != pid, "Reinicialização não confirmada pelo PID")
        pid = restarted
        with edit_game() as session:
            check_reload(session, current, receipt)
        require(digest(source) == original and digest(copy) == changed, "Arquivo alterado na recarga")
        record("recarga", pid=pid, acao=action, bloco=current[1].hex(), sha256=changed)
    require(current == baseline, "Restauração incompleta")
    record("ciclo_concluido", homologacao="aguarda revisão manual")


def preflight(key, side):
    """Exercita a auditoria global sem abrir permissões de escrita."""
    with edit_game(writable=False) as session:
        before = capture(session, key)
        print(before[0], "MAC/MAD", list(before[1][20:22]))
        print("Híbridos vinculados:", len(session._index.hybrid_players),
              "Não mapeados:", len(session._index.unmapped_players))
        field, offset = TARGETS[side]
        old = before[1][offset]
        require(1 <= old <= 20, "Posição fora da faixa")
        plan = session.prepare("posicoes", key, **{field: old+1 if old < 20 else 19})
        session.cancel(plan)
        require(capture(session, key) == before, "Divergência após cancelar")
        print("Prévia cancelada. 80 bytes preservados. Nenhuma escrita.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("save", type=Path, nargs="?")
    parser.add_argument("alvo", choices=TARGETS)
    parser.add_argument("--verificar", type=int, metavar="ID", help="Somente prévia e cancelamento")
    args = parser.parse_args()
    if args.verificar is not None:
        try:
            return preflight(args.verificar, args.alvo)
        except (LoadError, OSError, ValueError) as exc:
            raise SystemExit(f"Prévia recusada: {exc}")
    if args.save is None:
        from tkinter.filedialog import askopenfilename
        chosen = askopenfilename(title="Escolha a partida de origem", filetypes=[("FM 2008", "*.fm")])
        if not chosen:
            return
        args.save = Path(chosen)
    source = args.save.resolve(strict=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    log = source.with_name(f"Piloto-{args.alvo}-{stamp}.jsonl")
    print("Registro:", log)
    with log.open("x", encoding="utf-8") as out:
        def record(event, **data):
            data.update(evento=event, utc=datetime.now(timezone.utc).isoformat())
            out.write(json.dumps(data, ensure_ascii=False) + "\n")
            out.flush()
            os.fsync(out.fileno())
        try:
            run(source, args.alvo, log, record)
        except (Exception, KeyboardInterrupt) as exc:
            record("interrompido", motivo=str(exc))
            raise SystemExit(f"Interrompido: {exc}. Não salve alterações incertas.")


if __name__ == "__main__":
    main()

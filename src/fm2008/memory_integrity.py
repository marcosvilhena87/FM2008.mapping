"""Propriedade de intervalos conhecidos, sem presumir tamanho de alocação."""
from bisect import bisect_left
from dataclasses import dataclass
from struct import pack, unpack

from .coach import CAREER_LAYOUT
from .entities import PROFILES, read_text
from .loader import occupied, CONTRACT_LINK, LoadError, exact, word
from .player import LAYOUTS
from .player_capture import CaptureReads
from .player_info import GAME_DATES


@dataclass(frozen=True)
class WriteSpan:
    address: int
    size: int
    owner: int
    kind: str


def _valid_span(address, size):
    if (type(address) is not int or type(size) is not int
            or not 0x10000 <= address < 2**32 or size <= 0
            or address + size > 2**32):
        raise LoadError("Intervalo de memória inválido")


def verify_captured(source, blocks):
    """Releitura dos dados locais após a varredura global de propriedade."""
    for (address, size), raw in reversed(blocks.items()):
        if exact(source, address, size) != raw:
            raise LoadError("Dados da captura mudaram")


def verify_write(source, writer, address, old, new):
    """Verifica o byte esperado e a releitura, sem retentar uma escrita incerta."""
    _valid_span(address, len(new))
    if len(old) != len(new) or exact(source, address, len(old)) != old:
        raise LoadError("Valor anterior mudou")
    count = writer(address, new)
    if type(count) is not int or count != len(new):
        raise LoadError("Contagem de gravação incorreta")
    if exact(source, address, len(new)) != new:
        raise LoadError("Releitura divergente")


def audit_ownership(source, snapshot, spans, index=None):
    """Cada byte deve pertencer ao bloco autorizado e a nenhum outro conhecido.

    A leitura é limitada aos campos mapeados. Não é um bloqueio do processo.
    Todas as referências observadas são relidas antes de devolver a decisão.
    """
    if not spans:
        return
    writes = {}
    for span in spans:
        _valid_span(span.address, span.size)
        for addr in range(span.address, span.address + span.size):
            if addr in writes:
                raise LoadError("Campos sobrepostos")
            writes[addr] = (span.owner, span.kind)
    addresses = sorted(writes)
    covered = set()
    mem = CaptureReads(source)

    def check(ptr, size, owner=None, kind="", label=None):
        if not ptr or not size:
            return
        _valid_span(ptr, size)
        lo = bisect_left(addresses, ptr)
        hi = bisect_left(addresses, ptr + size)
        for addr in addresses[lo:hi]:
            if writes[addr] != (owner, kind):
                raise LoadError(f"Bloco compartilhado ou sobreposto: {label or kind or 'jogador'}")
            covered.add(addr)

    snapshot.validate(mem)
    tags = ((snapshot.teams_vector, snapshot.build.teams[1]),
            (snapshot.leagues_vector, snapshot.build.leagues[1]),
            (snapshot.persons_vector, snapshot.build.persons[1]),
            (snapshot.nations_vector, snapshot.build.leagues[1]+420))
    for header, vector, _ in snapshot.headers:
        check(header, 8, kind="descritor global")
        if header != snapshot.build.players:
            check(header-4, 4, kind="tipo de descritor global")
            expected = [tag for ptr, tag in tags if ptr == vector]
            if len(expected) != 1 or word(mem, header-4) != expected[0]:
                raise LoadError("Tipo de descritor global mudou ou é ambíguo")
    check(GAME_DATES[snapshot.build.name], 4, kind="data da partida")
    check(PROFILES[snapshot.build.name][2], 4, kind="entidade atual")
    for label in ("players", "persons", "teams", "leagues", "nations"):
        vector, entries = getattr(snapshot, label+"_vector"), getattr(snapshot, label)
        if not vector and not entries and label == "nations":
            continue
        if not vector or exact(mem, vector, 4*len(entries)) != pack(f"<{len(entries)}I", *entries):
            raise LoadError(f"Vetor global mudou: {label}")
        check(vector, 4*len(entries), kind="vetor global")

    layout = LAYOUTS[snapshot.build.name]
    nations = set(snapshot.nations)
    clubs = set()

    seen_refs, seen_names = set(), set()

    def text_ref(ref):
        if ref and ref not in seen_refs:
            seen_refs.add(ref)
            check(ref, 12, kind="referência de nome")
            addr = word(mem, ref + 8)
            i = bisect_left(addresses, addr)
            if addr and i < len(addresses) and addresses[i] < addr + 1024:
                check(addr, len(read_text(mem, addr).encode("utf-16-le")) + 2,
                      kind="texto de nome")

    def names(person):
        for off in (44, 48, 52):
            ptr = word(mem, person + off)
            if ptr and ptr not in seen_names:
                seen_names.add(ptr)
                check(ptr, 40, kind="nome")
                text_ref(word(mem, ptr + 36))

    def contracts(link, owner=None, loan=False):
        if loan and snapshot.build.name == "v8_0_2v1":
            from .contracts import contract_count
            loan = contract_count(mem, owner+CONTRACT_LINK, link) == 2
        if link:
            check(link, 8, kind="link")
            check(word(mem, link), 84, owner, "contract")
            if loan:
                second = word(mem, link+4)
                if snapshot.build.name == "v8_0_2v1" and second and word(mem, second) == 0x12A7F74:
                    check(second, 84, kind="segundo contrato")
                else:
                    check(second, 60, kind="loan")

    def relations(person):
        desc = word(mem, person + 208)
        if desc:
            check(desc, 12, kind="descritor de relações")
            ptr, count = unpack("<II", exact(mem, desc+4, 8))
            if count >= 200 or (count and not ptr):
                raise LoadError("Vetor de relações inválido")
            check(ptr, count * 8, kind="relações")

    from .hybrid import TAG
    for p in sorted(set(snapshot.players) - {0}):
        tag = word(mem, p)
        link = index.hybrid_players.get(p) if index is not None else None
        if snapshot.build.name == "v8_0_2v1" and (tag == TAG or link is not None):
            if (link is None or index.snapshot is not snapshot or link.base != p
                    or tag != TAG):
                raise LoadError(f"Vínculo híbrido inválido no slot {snapshot.players.index(p)}")
            staff = link.checked(mem, index)
            # A carreira Staff é percorrida abaixo. Proteger também a base
            # compartilhada e os blocos indiretos sem autorizar o híbrido.
            check(p, 556, kind="híbrido vinculado")
            check(word(mem, staff.ptr+layout.hybrid_skills), 108, kind="habilidades híbridas")
            check(word(mem, p+48), 33, kind="estado híbrido")
            continue
        if tag != layout.player_tag:
            raise LoadError(f"Tipo de jogador mudou no slot {snapshot.players.index(p)}: "
                            f"{tag:#010x}, esperado {layout.player_tag:#010x}")
        check(p, 448, p, "")
        names(p+236)
        nations.add(word(mem, p+316))
        check(word(mem, p+layout.skills), 108, p, "skills")
        check(word(mem, p+440), 36, p, "personality")
        check(word(mem, p+48), 33, p, "status")
        contracts(word(mem, p+CONTRACT_LINK), p, loan=True)
        relations(p+236)

    indices = []
    for i, p in occupied(snapshot.persons):
        if p:
            tag = word(mem, p)
            if tag in snapshot.build.staff_types:
                indices.append(i)
            else:
                # A palavra de tipo foi observada mesmo quando o restante
                # da pessoa não tem layout comprovado.
                check(p, 4, kind="tipo de pessoa não mapeada")
    if tuple(indices) != snapshot.staff_indices:
        raise LoadError("Tipo de comissão mudou")
    roles = ("tecnico", "jogador-tecnico", "treinador-humano")
    for i in indices:
        p = snapshot.persons[i]
        role = roles[snapshot.build.staff_types.index(word(mem, p))]
        _, link, lower = CAREER_LAYOUT[role]
        if role == "jogador-tecnico":
            # A área técnica começa em P-44; a base esportiva é P-292.
            check(p+lower, -44-lower, p, "", "staff (carreira esportiva)")
            check(p-44, 256, kind="staff")
            check(word(mem, p+layout.hybrid_skills), 108, p, "skills")
        else:
            check(p+lower, 212-lower, kind="staff")
        names(p)
        nations.add(word(mem, p+80))
        check(word(mem, p+link), 68, p, "atributos técnicos")
        contracts(word(mem, p+160))
        check(word(mem, p+204), 36, kind="personality")
        if role != "treinador-humano":
            relations(p)

    def vector_at(base, off, count_off, kind):
        count = exact(mem, base+count_off, 1)[0]
        if count:
            ptr = word(mem, base+off)
            if not ptr:
                raise LoadError(f"Vetor ausente: {kind}")
            check(ptr, count*4, kind=kind)
            return ptr, count
        return 0, 0

    club_tag, nation_tag, _ = PROFILES[snapshot.build.name]
    for p in sorted(set(snapshot.teams) - {0}):
        check(p, 185, p, "equipe")
        tag, owner = word(mem, p), word(mem, p+56)
        if tag == club_tag and owner:
            clubs.add(owner)
        elif tag == nation_tag and owner:
            nations.add(owner)
        else:
            raise LoadError("Tipo ou proprietário de equipe inválido")
        stadium = word(mem, p+108)
        if stadium:
            check(stadium, 81, kind="estádio")
            text_ref(word(mem, stadium+36))
        vector_at(p, 180, 184, "elenco")

    for p in sorted(clubs):
        check(p, 313, p, "clube")
        text_ref(word(mem, p+40))
        text_ref(word(mem, p+56))
        nations.add(word(mem, p+220))
        vector_at(p, 104, 108, "equipes do clube")
        check(word(mem, p+284), 196, p, "financas")
        ptr, count = vector_at(p, 308, 312, "vetor de filiações")
        for i in range(count):
            check(word(mem, ptr+4*i), 48, kind="filiação")

    for p in sorted(nations - {0}):
        check(p, 270, p, "nacao")
        text_ref(word(mem, p+40))
        vector_at(p, 104, 108, "seleções nacionais")

    for p in sorted(set(snapshot.leagues) - {0}):
        check(p, 212, kind="liga")
        text_ref(word(mem, p+60))
        link = word(mem, p+208)
        if link:
            check(link, 4, kind="vínculo de classificação")
            obj = word(mem, link)
            if obj:
                check(obj, 56, kind="objeto de classificação")
                table = word(mem, obj+52)
                if table:
                    check(table-4, 4, kind="cabeçalho de classificação")
                    count = exact(mem, table-4, 1)[0]
                    check(table, count*80, p, "classificacao")

    if len(covered) != len(writes):
        raise LoadError("Endereçamento ou proprietário não comprovado")
    mem.verify()

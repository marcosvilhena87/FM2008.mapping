"""RIDs 279–284 e 356–368. Leituras e alterações locais imutáveis."""

from dataclasses import dataclass, fields, replace
from datetime import date
from struct import unpack, calcsize
from typing import Optional
from .loader import CONTRACT, CONTRACT_LINK, LoadError, exact, word
from .entities import read_staff_component
from .player_info import convert, decode_date, encode_date

FULL_TAG = 0x012A7F74
LOAN_TAG = 22335388
TRANSFER = {
    1: "Listado",
    4: "Nenhum",
    8: "Pedido pelo jogador",
    16: "Não é para vender",
}
LOAN = {0: "Nenhum", 2: "Listado", 64: "Não é para emprestar"}
SQUAD = (
    "Indispensavel",
    "Primeira Equipa",
    "Rotação",
    "Reserva",
    "Jovem Promessa",
    "Jovem",
    "Não necessário",
)
FORMATS = {
    **dict.fromkeys(("player", "club"), "I"),
    **dict.fromkeys(("start_day", "end_day", "start_year", "end_year"), "h"),
    **dict.fromkeys(("squad_status", "number", "transfer_loan", "happiness"), "B"),
    "unhappy": "Q",
    **dict.fromkeys(
        (
            "salary",
            "appearance_bonus",
            "goal_bonus",
            "clean_sheet_bonus",
            "agreed_price",
        ),
        "i",
    ),
}


def _field(mem, ptr, key):
    fmt = FORMATS[key]
    return unpack("<" + fmt, exact(mem, ptr + CONTRACT[key], calcsize("<" + fmt)))[0]


@dataclass(frozen=True)
class _Terms:
    pointer: int
    player: int
    club: int
    salary: int
    start_day: int
    start_year: int
    end_day: int
    end_year: int

    @property
    def start(self):
        return decode_date(self.start_year, self.start_day)

    @property
    def end(self):
        return decode_date(self.end_year, self.end_day)

    def with_dates(self, *, start=None, end=None):
        changes = {}
        for name, value in (("start", start), ("end", end)):
            if value is not None:
                if not isinstance(value, date):
                    raise TypeError("Data inválida")
                changes[name + "_year"], changes[name + "_day"] = encode_date(value)
        return replace(self, **changes)

    def amounts(self, currency="GBP"):
        return {k: convert(v, currency) if v is not None else None
                for k in self.money_fields for v in (getattr(self, k),)}

    def with_amounts(self, currency="GBP", **values):
        if not values.keys() <= set(self.money_fields):
            raise ValueError("Campo monetário inválido")
        return replace(
            self, **{k: convert(v, currency, to_pounds=True) for k, v in values.items()}
        )

    def preview_original_save(self, currency):
        """Reproduz a dupla multiplicação de 279/281 sem alterar a captura."""
        return replace(
            self, **{k: convert(v, currency) if v is not None else None
                     for k, v in self.amounts(currency).items()}
        )

    def clubs(self, index):
        return index.resolve(self.club, "clube") if self.club else ()

    @classmethod
    def read(cls, mem, ptr):
        if not ptr:
            return None
        if ptr < 0x10000:
            raise LoadError("Ponteiro de contrato inválido")
        if cls is LoanContract and word(mem, ptr) != LOAN_TAG:
            return None
        values = {
            f.name: _field(mem, ptr, f.name) for f in fields(cls)
            if f.name not in ("pointer", "goal_bonus")
        }
        if issubclass(cls, Contract):
            # RID 365 inicializa +76, mas 356/357 não acessam esse campo.
            # Mantemos a leitura histórica como candidato, não como
            # requisito para que o contrato comprovado possa ser consultado.
            try:
                values["goal_bonus"] = _field(mem, ptr, "goal_bonus")
            except (LoadError, OSError):
                values["goal_bonus"] = None
        if any(_field(mem, ptr, k) != values[k] for k in ("player", "club")) or (
            cls is LoanContract and word(mem, ptr) != LOAN_TAG
        ):
            raise LoadError("Identidade do contrato mudou durante a leitura")
        return cls(pointer=ptr, **values)


@dataclass(frozen=True)
class Contract(_Terms):
    number: int
    squad_status: int
    transfer_loan: int
    unhappy: int
    happiness: int
    appearance_bonus: int
    goal_bonus: Optional[int]
    clean_sheet_bonus: int
    money_fields = ("salary", "appearance_bonus", "goal_bonus", "clean_sheet_bonus")

    @property
    def goal_bonus_evidence(self):
        """A constante +76 não tem acesso de memória em 356/357."""
        return "candidato" if self.goal_bonus is not None else "indisponivel"

    @classmethod
    def from_staff(cls, mem, index, entity):
        return read_staff_component(
            mem, index, entity, lambda m, p: read_contracts(m, p, staff=True)[0]
        )

    @property
    def statuses(self):
        for transfer in TRANSFER:
            for loan in LOAN:
                if self.transfer_loan == transfer + loan:
                    return transfer, loan
        return None

    def preview_original_statuses(self):
        """RID 282. Reproduz as seleções mesmo para códigos não canônicos."""
        code = self.transfer_loan
        transfer, loan = 4, 0
        if code in TRANSFER or code in LOAN:
            return (code if code in TRANSFER else transfer), loan
        for flag in sorted((*TRANSFER, *LOAN)):
            delta = code - flag
            if delta in LOAN:
                loan = delta
            elif delta in TRANSFER:
                transfer = delta
        return transfer, loan

    def with_statuses(self, transfer, loan):
        if (
            type(transfer) != int
            or type(loan) != int
            or transfer not in TRANSFER
            or loan not in LOAN
        ):
            raise ValueError("Situação inválida")
        return replace(self, transfer_loan=transfer + loan)

    def with_squad(self, *, number=None, squad_status=None, happiness=None):
        changes = {}
        for name, value, low, high in (
            ("number", number, 0, 255),
            ("squad_status", squad_status, 1, 7),
            ("happiness", happiness, 0, 255),
        ):
            if value is not None:
                if type(value) != int or not low <= value <= high:
                    raise ValueError(name)
                changes[name] = value
        return replace(self, **changes)

    @property
    def reasons(self):
        return tuple(i for i in range(64) if self.unhappy & (1 << i))

    def with_reasons(self, reasons):
        mask = 0
        for bit in reasons:
            if type(bit) != int or not 0 <= bit < 64:
                raise ValueError("Motivo de insatisfação inválido")
            mask |= 1 << bit
        return replace(self, unhappy=mask)


@dataclass(frozen=True)
class LoanContract(_Terms):
    agreed_price: int
    money_fields = ("salary", "agreed_price")


@dataclass(frozen=True)
class LoanEvidence:
    state: str
    marker: Optional[int] = None


def _diagnose_loan(mem, loan, staff):
    """Isola apenas a sondagem opcional do marcador (RID 368).

    Não interpreta um ponteiro ilegível como ausência de empréstimo.
    Falhas no corpo de um empréstimo reconhecido continuam fatais.
    """
    if staff:
        return None, LoanEvidence("nao_aplicavel")
    if not loan:
        return None, LoanEvidence("ponteiro_nulo")
    if not 0x10000 <= loan <= 2**32 - 4:
        return None, LoanEvidence("ponteiro_invalido")
    try:
        marker = word(mem, loan)
    except OSError:
        return None, LoanEvidence("marcador_ilegivel")
    if marker != LOAN_TAG:
        return None, LoanEvidence("marcador_divergente", marker)
    contract = LoanContract.read(mem, loan)
    if contract is None:
        raise LoadError("Marcador de empréstimo mudou durante a leitura")
    return contract, LoanEvidence("presente", marker)


def contract_count(mem, address, link):
    """52395. address aponta ao campo de dados de DEL_ARRAY<CONTRACT*, char>."""
    if word(mem, address-4) != 0x159CC44:
        raise LoadError("Descritor de contratos divergente")
    count = word(mem, address+4) & 0xff
    if count > 2 or bool(link) != bool(count):
        raise LoadError(f"Contagem de contratos não suportada ou incoerente: {count}")
    return count


def second_full(mem, ptr, primary):
    """Somente para ACTUAL_PLAYER 52395 dentro de CaptureReads."""
    address = ptr + CONTRACT_LINK
    link = word(mem, address)
    if contract_count(mem, address, link) != 2:
        return None
    other = word(mem, link+4)
    if not 65536 <= other <= 2**32-4 or word(mem, other) != FULL_TAG:
        return None
    if (not primary or primary.pointer == other or primary.pointer != word(mem, link)
            or word(mem, primary.pointer) != FULL_TAG or primary.player != ptr+236
            or word(mem, other+4) != ptr+236):
        raise LoadError("Par FULL_CONTRACT incoerente")
    return Contract.read(mem, other)


def _read_contracts(mem, ptr, *, staff, diagnostic, build):
    address = ptr + (160 if staff else CONTRACT_LINK)
    link = word(mem, address)

    bounded = build == "v8_0_2v1" and not staff
    count = contract_count(mem, address, link) if bounded else None

    def targets():
        if not link:
            return 0, 0
        return word(mem, link), 0 if staff or count == 1 else word(mem, link + 4)

    main, loan = targets()
    contract = Contract.read(mem, main)
    if diagnostic:
        borrowed, evidence = _diagnose_loan(mem, loan, staff)
    else:
        borrowed, evidence = LoanContract.read(mem, loan), None
    if diagnostic and bounded and count < 2:
        evidence = LoanEvidence("sem_segundo_slot")
    if (word(mem, address) != link or
            (bounded and contract_count(mem, address, link) != count) or
            targets() != (main, loan)):
        raise LoadError("Vínculo contratual mudou durante a leitura")
    return contract, borrowed, evidence


def read_contracts(mem, ptr, *, staff=False, build=None):
    return _read_contracts(mem, ptr, staff=staff, build=build, diagnostic=False)[:2]


def read_contracts_diagnostic(mem, ptr, *, staff=False, build=None):
    return _read_contracts(mem, ptr, staff=staff, build=build, diagnostic=True)

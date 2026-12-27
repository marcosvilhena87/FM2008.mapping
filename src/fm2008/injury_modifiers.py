"""Modelo aritmético da 52395. Nenhuma chamada ao processo."""
from .loader import LoadError


def signed(value, bits):
    mask = 1 << (bits - 1)
    return (value + mask) % (2 * mask) - mask


def trunc_div(n, d):
    return n // d if n >= 0 else -((-n) // d)


def native_factor(ax, al):
    """0xD07510, emula os retornos AX e AL, inclusive extensões de sinal."""
    half = trunc_div(signed(ax, 16), 2)
    score = signed(trunc_div(half * (5 * signed(al, 8)), 100), 8)
    return 100 - max(1, min(99, score))


def native_skill(raw):
    if type(raw) is not int or not 0 <= raw <= 100:
        raise LoadError("Atributo fora do intervalo nominal")
    return max(1, min(20, (raw + 2) // 5))


def coach_inputs(career):
    if career.attributes is None or not 0 <= career.ca <= 200:
        raise LoadError("Carreira técnica fora do modelo")
    raw = career.attributes["CoachPhysio"]
    physio = native_skill(raw)
    return dict(ca=career.ca, physio_raw=raw, physio_native=physio,
                physio_editor=raw // 5, factor=native_factor(career.ca, physio))


def player_inputs(shot):
    if shot.skills is None:
        raise LoadError("Habilidades ausentes")
    positions, attrs = shot.skills.positions, shot.skills.attributes
    return dict(gk=positions["PosGK"], central=positions["NewPosCenterDefender"],
                injury_prone=native_skill(attrs["InjuryProne"]),
                natural_fitness=native_skill(attrs["NaturalFitness"]))


def initial_days(base, adjusted_extra, age, prone, fitness, draw):
    """0x7D4878..0x7D49C1 após a redução da comissão. draw recebe um limite."""
    if not (0 <= adjusted_extra <= 32767 and 0 <= base <= 10000
            and 14 <= age <= 100 and 1 <= prone <= 20 and 1 <= fitness <= 20):
        raise ValueError("Entradas fora do modelo")
    extra = adjusted_extra
    if base > 10:
        if age > 30 and age + prone > 45:
            extra += draw(age + prone - 45)
        if fitness < 10 and prone > 15:
            extra += draw(prone - 10)
    elif age < 31:
        if prone < 6 and fitness > 15 and age < 28:
            extra = 0
        elif (prone < 6 and fitness > 15) or (age < 28 and (prone < 6 or fitness > 15)):
            extra = draw(extra) if extra else 0
    return min(10000, max(base, signed(base + extra - draw(20), 16)))


def initial_extra(extra, staff_skills, draw):
    """0x7D472E..0x7D485C. Recebe as notas nativas da lista elegível."""
    from struct import pack, unpack
    staff_skills = tuple(staff_skills)
    if not 0 <= extra <= 10000 or any(not 1 <= p <= 20 for p in staff_skills):
        raise ValueError("Faixa inválida")
    best = max([1, *staff_skills])
    step = extra // 20 + 1
    high_multiplier = unpack("<f", pack("<f", 5 / 6))[0]
    low, high = (best // 2) * step, int(best * high_multiplier) * step
    reduction = low + (draw(high - low) if high > low else 0)
    return max(0, extra - reduction)

"""Teste retrospectivo da 52395. Não executa métodos do jogo."""
import argparse
import json
from datetime import date, timedelta
from pathlib import Path
from functools import lru_cache
from tools.coownership_clock import age88, bounds, model


def trunc(n, d):
    return n // d if n >= 0 else -((-n) // d)


def cache_argument(pa_adjusted, world, ca):
    return trunc(pa_adjusted, 6) + trunc(world, 75) + trunc(ca, 3)


def contextual_argument(pa, pa_adjusted, attribute29, id_a, id_b):
    """A61129, caminho com observador, modo 1."""
    delta = abs(id_a - id_b)
    weight = {49: 20, 50: 1}.get(delta % 100)
    if weight is None:
        weight = min(20, max(0, max(1, trunc(attribute29, 2)) + delta % 4 - 2))
    result = trunc(weight * pa + (20 - weight) * pa_adjusted, 20)
    return min(200, max(1, result))


def audit(amount, clock):
    rows = amount['rows']
    people = {p['id']: p for p in clock['players']}
    sides = {(r['player_id'], r['index']): r for r in rows}
    if (len(people) != len(clock['players']) or not people or len(sides) != len(rows)
            or set(sides) != {(i, j) for i in people for j in (0, 1)}
            or any(sides[i,0]['roster_side'] == sides[i,1]['roster_side'] for i in people)):
        raise ValueError('Censos incompatíveis')
    end = date.fromisoformat(clock['clocks']['0x1b1ee10']['date'])
    birth = {i: date.fromisoformat(p['birth']) for i,p in people.items()}

    @lru_cache(None)
    def test(i, j, age):
        p, r = people[i], sides[i,j]
        def calc(e):
            return model(r, sides[i,1-j], e, age, p['v224'], p['v228'])
        return bounds(calc, r['raw64']), calc(p['value36']), calc(0)

    def trial(day):
        false_zeros = zeros = positive = exact = common = eligible = 0
        details = []
        for i,p in people.items():
            age = age88(birth[i], day) - 3 * (p['gk'] >= 15)
            pair = []
            for j in (0,1):
                target = sides[i,j]['raw64']
                interval, predicted, floor = test(i,j,age)
                pair.append(interval)
                if target == 0:
                    zeros += interval is not None
                else:
                    false_zeros += sides[i,j]["roster_side"] and age < 19 and sides[i,j]["current_rep"] < 3750
                    positive += interval is not None
                    exact += predicted == target
                details.append(dict(player=i, index=j, effective_age=age,
                                    fractional_age=(day-birth[i]).days*(1/365),
                                    raw64=target, minimum=floor, interval=interval,
                                    cache_prediction=predicted))
            if all(pair) and all(sides[i,j]['raw64'] > 0 for j in (0,1)):
                eligible += 1
                common += max(a for a,b in pair) <= min(b for a,b in pair)
        return dict(day=day.isoformat(), zeros=zeros, false_zeros=false_zeros, positive=positive,
                    exact_positive=exact, both_positive_invertible=eligible,
                    common_input=common), details

    current, details = trial(end)
    start = date(2006,1,1)
    if not start <= end <= date(2007,12,31):
        raise ValueError('Data fora da janela italiana')
    series = [trial(start+timedelta(days=n))[0] for n in range((end-start).days+1)]
    return dict(current=current, best_positive=max(x['positive'] for x in series),
                best_exact=max(x['exact_positive'] for x in series),
                best_common=max(x['common_input'] for x in series),
                scenario='Clube do elenco como referência, salários e reputações finais fixos. Inversão condicional.',
                series=series, rows=details)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('amount',type=Path)
    parser.add_argument('clock',type=Path)
    parser.add_argument('--save',required=True,type=Path)
    args=parser.parse_args()
    report=audit(*(json.loads(p.read_text(encoding='utf-8-sig')) for p in (args.amount,args.clock)))
    with args.save.open('x',encoding='utf-8') as out:
        json.dump(report,out,ensure_ascii=False,indent=2)
    print(json.dumps({k:v for k,v in report.items() if k not in ('rows','series')},indent=2))


def youth_component(estimate, years):
    """A37772–A377DF para estimativas válidas, aproximação em binary64."""
    if not 0 <= estimate <= 200:
        raise ValueError('Estimativa fora de 0..200')
    score = 50 * estimate
    if years < 27 and score > 8000:
        return int(8000 + (score - 8000) * (1 + min(5, 27 - years) * 0.2))
    return score

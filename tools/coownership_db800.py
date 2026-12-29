"""Confronto offline com as amostras 800 e 802, sem extrair arquivos."""
import argparse
from collections import Counter
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import struct
import zipfile
import zlib

from tools.coownership_source import decode_list
from tools.coownership_dates import audit, normalize
from datetime import date

FILES = {
    "people": (26436656, "af19027507a4fbcd9bbaf56c32c477a247f03d4e69d011a0f650601a26f7e02c"),
    "server": (9105916, "80d737be7371e0498c815656385faa96da62bf7f2717ba1425089f188633baa8"),
    "client": (4935780, "91dc4c92246c0163478730fcb02446596a38a2c510f5d6dd9ca88321571fa7bd"),
}


FILES802 = {
    "people": (26924863, "92dbbde01b0541a31fb7d9a6a479362c608492fe42c8014f626064aabab83625"),
    "server": (9552505, "929d24a728ccebe68d3b5b694accd31b43f8071231ea1398e97655d7e4830c19"),
    "client": (5062006, "8b833755a2143aecf905042d24636eaffab869359453af04ba1c3fa1041ece8b"),
}


def version_of(z):
    names = z.namelist()
    for version, files in ((0x475, FILES), (0x477, FILES802)):
        if all(names.count(k+"_db.dat")==1 and z.getinfo(k+"_db.dat").file_size==size
               for k,(size,_) in files.items()):
            return version
    raise ValueError("Base incompleta, mista, duplicada ou desconhecida")


def read_db(z, key):
    size, digest = (FILES802 if version_of(z)==0x477 else FILES)[key]
    entry = z.getinfo(key + "_db.dat")
    if entry.file_size != size:
        raise ValueError("Tamanho inesperado em " + key)
    raw = z.read(entry)
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Base diferente da amostra validada")
    return zlib.decompress(raw[9:])


def locate(p, pid, version=0x475):
    # Janela empírica do censo. O ID também aparece nas tabelas auxiliares.
    token = struct.pack("<I", pid)
    j = p.find(token, 4)
    candidates = []
    while j >= 0:
        key = p[j-4:j]
        low = max(0, j-600)
        k = p.find(key, low, j-4)
        while k >= 0:
            for aux in range(2):
                start = k-27-5*aux
                if start < 0 or p[start] not in (1, 2) or p[start+25] != aux:
                    continue
                n = p[start]
                stop = k+39+65*(n-1)
                if stop > j-4:
                    continue
                try:
                    records = decode_list(p[start:stop], version, order="<", count=n)
                except ValueError:
                    continue
                if all(r["owner_type"] == 0 and r["flag60"] == n-1 for r in records):
                    candidates.append((start, j, records))
            k = p.find(key, k+1, j-4)
        j = p.find(token, j+1)
    if len(candidates) > 1:
        raise ValueError(f"Segmento ambíguo para {pid}")
    return candidates[0] if candidates else (None, None, [])


def classify(end, ref, observed):
    if end is None:
        return "sem_correspondencia"
    if end == "1900-01-01":
        return "padrao"
    if normalize(date.fromisoformat(end), ref) != observed:
        return "divergente"
    return "preservacao_compativel" if end == str(observed) else "ajuste_compativel"


def compare_db(data, archive):
    result = audit(data)
    with zipfile.ZipFile(archive) as z:
        version = version_of(z)
        result["summary"]["database"] = 802 if version == 0x477 else 800
        p, server, client = (read_db(z, key) for key in FILES)

    @lru_cache(None)
    def linked(ref, club):
        token = struct.pack("<II", ref, club)
        return token in server and token in client

    sizes, cross = Counter(), Counter()
    sources = {}
    for case in data["cases"]:
        pid = case["player_id"]
        start, j, records = locate(p, pid, version)
        sizes[len(records)] += 1
        sources[pid] = dict(offset=start, id_offset=j, contracts=records)
        for r in records:
            ids = [c["club_id"] for c in case["contracts"]
                   if linked(r["owner_ref"], c["club_id"])]
            if len(ids) > 1:
                raise ValueError("Clube ambíguo")
            r["matched_club"] = ids[0] if ids else None
    for row in result["rows"]:
        source = sources[row["player_id"]]
        matches = [r for r in source["contracts"] if r["matched_club"] == row["club_id"]]
        if len(matches) > 1:
            raise ValueError("Clube duplicado")
        row["db"] = matches[0] if matches else None
        end = matches[0]["end"] if matches else None
        state = classify(end, row["reference"], row["end"])
        row["comparison"] = state
        cross[row["inverse"] + "/" + state] += 1
    result["sources"] = sources
    result["summary"].update(source_sizes=sizes, comparison=cross)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--save", required=True, type=Path)
    args = parser.parse_args()
    report = compare_db(json.loads(args.archive.read_text(encoding="utf-8-sig")), args.database)
    with args.save.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, default=str, ensure_ascii=False, indent=2)
    print(json.dumps(report["summary"], indent=2))

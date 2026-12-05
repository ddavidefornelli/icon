"""Scarica in streaming le prime N posizioni del database di valutazioni Lichess.

Il file completo (https://database.lichess.org/#evals) pesa ~22 GB: si legge solo
l'inizio, decomprimendo al volo, e si salva un CSV con posizione (FEN) e valutazione.

Uso:  python -m ml.download [N]
"""
import csv
import io
import json
import sys
import urllib.request
from pathlib import Path

import zstandard

URL = "https://database.lichess.org/lichess_db_eval.jsonl.zst"
OUT = Path(__file__).resolve().parent.parent / "data" / "evals.csv"


def best_eval(record: dict) -> tuple[int | None, int | None, int, str]:
    """Valutazione alla profondita' massima: (centipawn, matto, profondita', mossa migliore)."""
    ev = max(record["evals"], key=lambda e: e["depth"])
    pv = ev["pvs"][0]
    return pv.get("cp"), pv.get("mate"), ev["depth"], pv["line"].split()[0]


def main(n: int) -> None:
    OUT.parent.mkdir(exist_ok=True)
    with urllib.request.urlopen(URL) as resp, OUT.open("w", newline="") as f:
        lines = io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(resp), encoding="utf-8")
        writer = csv.writer(f)
        writer.writerow(["fen", "cp", "mate", "depth", "best_move"])
        for i, line in enumerate(lines):
            if i >= n:
                break
            rec = json.loads(line)
            writer.writerow([rec["fen"], *best_eval(rec)])
    print(f"salvate {n} posizioni in {OUT}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1_000_000)

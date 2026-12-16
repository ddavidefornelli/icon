"""Quanto contribuiscono KB e ML alla qualita' delle mosse del motore?

Misura: frazione di posizioni in cui il motore sceglie la mossa migliore di Stockfish.
Le posizioni sono escluse dal training del modello ML e divise in due parti:
  - validazione (500): scelta dei pesi ml_weight e kb_tactical;
  - test (10 insiemi disgiunti da 200): confronto delle configurazioni, media +- dev. std.

Uso:  python -m engine.ablation        (richiede data/, vedi README)
"""
from itertools import product
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from engine.engine import ChessEngine
from engine.evaluator import EvaluationWeights

ROOT = Path(__file__).resolve().parent.parent
DEPTH, N_VAL, N_SETS, SET_SIZE = 2, 500, 10, 200
ML_GRID, KB_GRID = (0.35, 0.7, 1.0), (0.0, 10.0, 25.0, 50.0)

_engines = {}


def is_hit(task) -> bool:
    """Una posizione: il motore (config) sceglie la mossa di Stockfish?"""
    use_kb, use_ml, ml_weight, kb_tactical, fen, best = task
    key = task[:4]
    if key not in _engines:
        _engines[key] = ChessEngine(depth=DEPTH, use_kb=use_kb, use_ml=use_ml, weights=EvaluationWeights(
            ml_weight=ml_weight, kb_tactical=kb_tactical))
    engine = _engines[key]
    engine.kb_adapter.clear_cache()
    return engine.choose_move(fen).best_move_uci == best


def hits(pool, config, df) -> np.ndarray:
    tasks = [(*config, f, m) for f, m in zip(df.fen, df.best_move)]
    return np.array(pool.map(is_hit, tasks, chunksize=10))


def main():
    seen = set(np.load(ROOT / "data" / "dataset.npz", allow_pickle=True)["fen"])
    df = pd.read_csv(ROOT / "data" / "evals.csv")
    df = df[~df.fen.isin(seen)].sample(N_VAL + N_SETS * SET_SIZE, random_state=7)
    val, test = df.iloc[:N_VAL], df.iloc[N_VAL:]

    with Pool() as pool:
        grid = pd.DataFrame([
            {"ml_weight": m, "kb_tactical": k, "accordo": hits(pool, (True, True, m, k), val).mean()}
            for m, k in product(ML_GRID, KB_GRID)])
        best = grid.loc[grid.accordo.idxmax()]
        m, k = float(best.ml_weight), float(best.kb_tactical)
        print(grid.to_string(index=False), f"\nscelti: ml_weight={m}, kb_tactical={k}", flush=True)

        configs = {"Solo euristica": (False, False, m, k), "Euristica + KB": (True, False, m, k),
                   "Euristica + ML": (False, True, m, k), "Euristica + KB + ML": (True, True, m, k)}
        res = {name: hits(pool, c, test).reshape(N_SETS, SET_SIZE).mean(axis=1)
               for name, c in configs.items()}

    full = res["Euristica + KB + ML"]
    others = [n for n in res if n != "Euristica + KB + ML"]
    p = stats.ttest_rel(full, np.array([res[n] for n in others]), axis=1).pvalue
    order, holm, running = np.argsort(p), {}, 0.0
    for rank, i in enumerate(order):                       # correzione di Holm
        running = max(running, min(1.0, p[i] * (len(p) - rank)))
        holm[others[i]] = running
    table = pd.DataFrame({
        f"Accordo con Stockfish ({N_SETS} x {SET_SIZE})": {n: f"{v.mean():.3f} ± {v.std(ddof=1):.3f}" for n, v in res.items()},
        "p vs sistema completo (t appaiato, Holm)": {n: f"{holm[n]:.2g}" if n in holm else "—" for n in res},
    })
    out = (f"Profondita' {DEPTH}. Pesi scelti su {N_VAL} posizioni di validazione: "
           f"ml_weight = {m}, kb_tactical = {k}.\n\n{table.to_markdown()}\n\n"
           f"Griglia sulla validazione:\n\n{grid.to_markdown(index=False)}\n")
    (ROOT / "results" / "engine_ablation.md").write_text(out)
    print(out)


if __name__ == "__main__":
    main()

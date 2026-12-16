"""Modello finale e integrazione con il motore (componente 2).

    from ml.evaluate import evaluate, best_move
    evaluate(fen)     -> {"win_prob": 0.73, "cp": 270}    (dal punto di vista del bianco)
    best_move(board)  -> mossa scelta guardando 1 semimossa avanti con il modello

Uso:
    python -m ml.evaluate train     addestra il modello finale su tutto il dataset
    python -m ml.evaluate test      accordo con la mossa migliore di Stockfish (media ± dev. std.)
"""
import math
import sys
from pathlib import Path

import chess
import joblib
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GridSearchCV
from threadpoolctl import ThreadpoolController

from ml.features import A_NAMES, DATA, features_a, load

MODEL = DATA.parent / "models" / "eval_model.joblib"
_model = None
# Su poche posizioni alla volta un solo thread e' molto piu' veloce
_threads = ThreadpoolController()


def train():
    A, _, y = load()
    search = GridSearchCV(HistGradientBoostingRegressor(random_state=0),
                          {"learning_rate": [0.05, 0.1], "max_leaf_nodes": [31, 63]},
                          cv=3, scoring="neg_mean_absolute_error")
    search.fit(A, y)
    joblib.dump(search.best_estimator_, MODEL)
    print("iperparametri scelti:", search.best_params_)


def _predict(boards: list[chess.Board]) -> np.ndarray:
    global _model
    if _model is None:
        _model = joblib.load(MODEL)
    X = np.array([features_a(b) for b in boards])
    with _threads.limit(limits=1):
        return np.clip(_model.predict(X), 1e-4, 1 - 1e-4)


def evaluate(position: str | chess.Board) -> dict:
    board = chess.Board(position) if isinstance(position, str) else position
    p = float(_predict([board])[0])
    return {"win_prob": round(p, 4), "cp": round(math.log(p / (1 - p)) / 0.00368208)}


def score_children(board: chess.Board, scorer) -> tuple[list[chess.Move], np.ndarray]:
    """Punteggio, per chi muove, della posizione dopo ogni mossa legale."""
    moves, children = list(board.legal_moves), []
    for m in moves:
        b = board.copy(stack=False)
        b.push(m)
        children.append(b)
    s = scorer(children)
    s = s if board.turn == chess.WHITE else 1 - s
    mates = [c.is_checkmate() for c in children]
    return moves, np.where(mates, 2.0, s)          # il matto e' sempre la mossa migliore


def best_move(board: chess.Board, scorer=_predict, rng=None) -> chess.Move:
    moves, s = score_children(board, scorer)
    ties = np.flatnonzero(s == s.max())
    return moves[(rng or np.random.default_rng(0)).choice(ties)]


def material_scorer(boards):
    """Baseline: solo il materiale, trasformato in probabilita' come una valutazione."""
    i = A_NAMES.index("material_diff")
    return np.array([1 / (1 + math.exp(-0.00368208 * 100 * features_a(b)[i])) for b in boards])


def random_scorer(boards):
    return np.zeros(len(boards))


def test(n_sets=10, size=500):
    """Accordo con la mossa di Stockfish su posizioni MAI viste in addestramento."""
    seen = set(np.load(DATA / "dataset.npz", allow_pickle=True)["fen"])
    df = pd.read_csv(DATA / "evals.csv")
    df = df[~df.fen.isin(seen)].sample(n_sets * size, random_state=1)
    scorers = {"Mossa casuale": random_scorer, "Solo materiale": material_scorer,
               "Modello appreso": _predict}
    rows = []
    for k in range(n_sets):
        part = df.iloc[k * size:(k + 1) * size]
        rng = np.random.default_rng(k)
        for name, scorer in scorers.items():
            hits = [best_move(chess.Board(f), scorer, rng).uci() == bm
                    for f, bm in zip(part.fen, part.best_move)]
            rows.append({"metodo": name, "insieme": k, "accordo": np.mean(hits)})
    rows = pd.DataFrame(rows)
    res = rows.groupby("metodo", sort=False).accordo.agg(["mean", "std"])
    table = res.apply(lambda r: f"{r['mean']:.3f} ± {r['std']:.3f}", axis=1).rename(
        f"Accordo con Stockfish ({n_sets} insiemi da {size} posizioni)").to_frame()
    model = rows[rows.metodo == "Modello appreso"].accordo.to_numpy()
    table["p (t appaiato vs modello)"] = [
        "—" if m == "Modello appreso" else
        f"{stats.ttest_rel(model, rows[rows.metodo == m].accordo.to_numpy()).pvalue:.2g}"
        for m in res.index]
    out = Path(__file__).resolve().parent.parent / "results"
    out.mkdir(exist_ok=True)
    (out / "move_agreement.md").write_text(table.to_markdown())
    print(table.to_markdown())


if __name__ == "__main__":
    {"train": train, "test": test}[sys.argv[1]]()

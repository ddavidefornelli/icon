"""Beam search contro minimax: qualita' delle mosse, tempo e partite dirette.

  1. validazione (500 posizioni): scelta di passi, ampiezza k e potatura KB della beam search;
  2. test (10 insiemi da 200, gli stessi di engine/ablation.py): accordo con Stockfish e tempo;
  3. partite: 10 gruppi da 10, da aperture equilibrate giocate con entrambi i colori.

Uso:  python -m engine.compare_search        (richiede data/, vedi README)
"""
from multiprocessing import Pool
from pathlib import Path

import chess
import numpy as np
import pandas as pd
from scipy import stats

from engine.ablation import N_SETS, N_VAL, SET_SIZE
from engine.engine import ChessEngine

ROOT = Path(__file__).resolve().parent.parent
MINIMAX = (("depth", 2),)
MAX_PLIES, OPENINGS = 120, 5
VALUES = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9}
_engines = {}


def engine(config) -> ChessEngine:
    if config not in _engines:
        _engines[config] = ChessEngine(**dict(config))
    _engines[config].kb_adapter.clear_cache()
    return _engines[config]


def beam(steps, k, prune, **extra):
    return tuple({"search": "beam", "depth": steps, "beam_width": k, "use_kb_in_search": prune, **extra}.items())


def one_move(task):
    config, fen, best = task
    d = engine(config).choose_move(fen)
    return d.best_move_uci == best, d.search_stats["elapsed_ms"]


def play(task) -> float:
    """Punti della beam search (1, 0.5, 0) in una partita contro il minimax."""
    config, fen, beam_color = task
    board = chess.Board(fen)
    while not board.is_game_over(claim_draw=True) and board.ply() - chess.Board(fen).ply() < MAX_PLIES:
        e = engine(config if board.turn == beam_color else MINIMAX)
        # si passa la scacchiera, non la FEN, per non perdere le ripetizioni
        board.push(e.searcher.search(board, e.depth).best_move)
    outcome = board.outcome(claim_draw=True)
    if outcome:
        return 0.5 if outcome.winner is None else float(outcome.winner == beam_color)
    diff = sum(v * (len(board.pieces(p, beam_color)) - len(board.pieces(p, not beam_color)))
               for p, v in VALUES.items())
    return 1.0 if diff >= 3 else 0.0 if diff <= -3 else 0.5      # partita interrotta: materiale


def main():
    seen = set(np.load(ROOT / "data" / "dataset.npz", allow_pickle=True)["fen"])
    df = pd.read_csv(ROOT / "data" / "evals.csv")
    df = df[~df.fen.isin(seen)]
    picked = df.sample(N_VAL + N_SETS * SET_SIZE, random_state=7)
    val, test = picked.iloc[:N_VAL], picked.iloc[N_VAL:]
    rest = df.drop(picked.index)
    pieces = rest.fen.str.split(" ").str[0].str.count("[a-zA-Z]")
    openings = rest[(pieces >= 28) & (rest.cp.abs() <= 30)].sample(N_SETS * OPENINGS, random_state=7).fen

    with Pool() as pool:
        def run(config, part):
            out = pool.map(one_move, [(config, f, m) for f, m in zip(part.fen, part.best_move)], chunksize=5)
            return np.array(out, dtype=float)

        rows = []
        for steps, k in [(1, 1), (2, 1), (2, 3), (2, 8), (3, 3), (3, 8)]:
            for prune in (False, True):
                r = run(beam(steps, k, prune), val)
                rows.append({"passi": steps, "k": k, "potatura KB": prune,
                             "accordo": r[:, 0].mean(), "ms": round(r[:, 1].mean())})
                print(rows[-1], flush=True)
        grid = pd.DataFrame(rows)
        b = grid.sort_values(["accordo", "ms"], ascending=[False, True]).iloc[0]
        steps, k, prune = int(b.passi), int(b.k), bool(b["potatura KB"])

        configs = {"Minimax + alpha-beta (profondita' 2)": MINIMAX,
                   "Beam search (scelta in validazione)": beam(steps, k, prune),
                   "Beam search, potatura KB invertita": beam(steps, k, not prune),
                   "Beam search senza KB": beam(steps, k, False, use_kb=False)}
        res = {n: run(c, test).reshape(N_SETS, SET_SIZE, 2).mean(axis=1) for n, c in configs.items()}
        chosen = configs["Beam search (scelta in validazione)"]
        games = [(chosen, f, color) for f in openings for color in chess.COLORS]
        points = np.array(pool.map(play, games, chunksize=1)).reshape(N_SETS, 2 * OPENINGS)

    ref = res["Minimax + alpha-beta (profondita' 2)"][:, 0]
    pm = lambda v, d=3: f"{v.mean():.{d}f} ± {v.std(ddof=1):.{d}f}"
    table = pd.DataFrame({
        "Accordo con Stockfish": {n: pm(v[:, 0]) for n, v in res.items()},
        "Tempo per mossa (ms)": {n: pm(v[:, 1], 0) for n, v in res.items()},
        "p vs minimax (t appaiato)": {n: "—" if v[:, 0] is ref or n.startswith("Minimax")
                                      else f"{stats.ttest_rel(v[:, 0], ref).pvalue:.2g}" for n, v in res.items()}})
    score = points.mean(axis=1)
    out = (f"Beam search scelta su {N_VAL} posizioni di validazione: passi = {steps}, k = {k}, potatura KB = {prune}.\n\n"
           f"{table.to_markdown()}\n\nPartite beam contro minimax ({points.size}): punteggio della beam {pm(score)} "
           f"(p vs 0,5 = {stats.ttest_1samp(score, 0.5).pvalue:.2g}); vinte {(points == 1).sum()}, "
           f"patte {(points == .5).sum()}, perse {(points == 0).sum()}.\n\n"
           f"Griglia sulla validazione:\n\n{grid.to_markdown(index=False)}\n")
    (ROOT / "results" / "beam_vs_minimax.md").write_text(out)
    print(out)


if __name__ == "__main__":
    main()

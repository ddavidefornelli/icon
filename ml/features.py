"""Dataset e feature per l'apprendimento della valutazione delle posizioni.

Target: probabilita' di vittoria del bianco in [0, 1], ottenuta dalla valutazione
di Stockfish con la stessa formula usata da Lichess per le "winning chances".
Due insiemi di feature:
  A  "conoscenza di dominio": ~30 valori calcolati a mano (materiale, mobilita', pedoni, re...)
  C  "scacchiera grezza": 768 valori 0/1 (12 tipi di pezzo x 64 case) + chi muove
"""
import math
from pathlib import Path

import chess
import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"
VALUES = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9}
CENTER = [chess.D4, chess.E4, chess.D5, chess.E5]


def win_probability(cp, mate) -> float:
    """Valutazione Stockfish -> probabilita' di vittoria del bianco (formula Lichess)."""
    if not pd.isna(mate):
        return 1.0 if mate > 0 else 0.0
    return 1 / (1 + math.exp(-0.00368208 * cp))


def pawn_structure(board: chess.Board, color: bool) -> tuple[int, int, int]:
    """(doppiati, isolati, passati) per il colore dato."""
    own = board.pieces(chess.PAWN, color)
    opp = board.pieces(chess.PAWN, not color)
    files = [chess.square_file(s) for s in own]
    doubled = len(files) - len(set(files))
    isolated = sum(1 for f in files if f - 1 not in files and f + 1 not in files)
    passed = 0
    for s in own:
        f, r = chess.square_file(s), chess.square_rank(s)
        blockers = [o for o in opp if abs(chess.square_file(o) - f) <= 1
                    and (chess.square_rank(o) > r if color else chess.square_rank(o) < r)]
        passed += not blockers
    return doubled, isolated, passed


def side_features(board: chess.Board, color: bool) -> list[float]:
    """Feature di un colore: materiale, mobilita', pedoni, sicurezza del re, tattica."""
    them = not color
    counts = [len(board.pieces(p, color)) for p in VALUES]
    king = board.king(color)
    zone = chess.SquareSet(chess.BB_KING_ATTACKS[king]) | chess.SquareSet.from_square(king)
    king_attacks = sum(len(board.attackers(them, s)) for s in zone)
    shield = len(zone & board.pieces(chess.PAWN, color))
    # Pezzi in presa: valore massimo tra quelli attaccati e non difesi, oppure
    # attaccati da un pezzo avversario di valore minore (perdita di materiale probabile).
    hanging = 0
    for s, p in board.piece_map().items():
        if p.color != color or p.piece_type == chess.KING:
            continue
        attackers = [board.piece_type_at(a) for a in board.attackers(them, s)]
        if not attackers:
            continue
        v = VALUES[p.piece_type]
        cheapest = min(VALUES.get(a, 100) for a in attackers)
        if not board.is_attacked_by(color, s):
            hanging = max(hanging, v)
        elif cheapest < v:
            hanging = max(hanging, v - cheapest)
    b = board.copy(stack=False)   # mobilita' anche per chi non muove: si passa il tratto
    b.turn = color
    b.ep_square = None
    mobility = b.legal_moves.count()
    center = sum(len(board.attackers(color, s)) for s in CENTER)
    bishop_pair = int(counts[2] >= 2)
    return [*counts, *pawn_structure(board, color), mobility, center,
            king_attacks, shield, hanging, bishop_pair]


SIDE_NAMES = ["pawns", "knights", "bishops", "rooks", "queens", "doubled", "isolated",
              "passed", "mobility", "center", "king_attacks", "king_shield", "hanging",
              "bishop_pair"]
A_NAMES = ([f"w_{n}" for n in SIDE_NAMES] + [f"b_{n}" for n in SIDE_NAMES]
           + ["material_diff", "phase", "white_to_move", "in_check"])


def features_a(board: chess.Board) -> list[float]:
    w, b = side_features(board, chess.WHITE), side_features(board, chess.BLACK)
    material = sum(v * (len(board.pieces(p, True)) - len(board.pieces(p, False)))
                   for p, v in VALUES.items())
    phase = sum(v * len(board.pieces(p, c)) for p, v in VALUES.items()
                if p != chess.PAWN for c in chess.COLORS)
    return [*w, *b, material, phase, int(board.turn), int(board.is_check())]


def features_c(board: chess.Board) -> np.ndarray:
    x = np.zeros(769, dtype=np.float32)
    for s, p in board.piece_map().items():
        x[(p.piece_type - 1 + 6 * (not p.color)) * 64 + s] = 1
    x[768] = board.turn
    return x


def build(n: int = 100_000, seed: int = 0) -> None:
    """Estrae n posizioni a caso dal CSV scaricato e salva feature e target."""
    df = pd.read_csv(DATA / "evals.csv").sample(n, random_state=seed)
    boards = [chess.Board(f) for f in df.fen]
    np.savez_compressed(
        DATA / "dataset.npz",
        A=np.array([features_a(b) for b in boards], dtype=np.float32),
        C=np.stack([features_c(b) for b in boards]),
        y=np.array([win_probability(c, m) for c, m in zip(df.cp, df.mate)], dtype=np.float32),
        fen=df.fen.to_numpy(),
    )


def load():
    d = np.load(DATA / "dataset.npz", allow_pickle=True)
    return d["A"], d["C"], d["y"]


if __name__ == "__main__":
    build()

"""Analizza una posizione con il sistema completo (KB + ricerca + ML).

Uso:  python main.py ["<FEN>"] [profondita]
"""
import sys

import chess

from engine.engine import ChessEngine

fen = sys.argv[1] if len(sys.argv) > 1 else chess.STARTING_FEN
depth = int(sys.argv[2]) if len(sys.argv) > 2 else 2
print(ChessEngine(depth=depth).choose_move(fen).explanation)

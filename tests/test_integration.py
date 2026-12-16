"""Test del sistema integrato: KB Prolog, ricerca e modello ML insieme."""
import random
import unittest

import chess

from engine.engine import ChessEngine
from engine.kb_interface import FallbackSymbolicKB
from knowledge_base.kb_interface import KnowledgeBase


def random_positions(n, seed=0):
    rng, out = random.Random(seed), []
    while len(out) < n:
        b = chess.Board()
        for _ in range(rng.randint(6, 60)):
            if b.is_game_over():
                break
            b.push(rng.choice(list(b.legal_moves)))
        if not b.is_game_over():
            out.append(b)
    return out


class TestIntegration(unittest.TestCase):

    def test_engine_uses_real_kb_and_ml(self):
        engine = ChessEngine(depth=1)
        self.assertIsInstance(engine.kb_adapter._kb, KnowledgeBase)
        breakdown = engine.choose_move(chess.STARTING_FEN).breakdown
        self.assertIsNotNone(breakdown["ml_cp"])
        self.assertIn("symbolic_score", breakdown["kb_facts"])

    def test_prolog_relations_match_python_chess(self):
        kb = KnowledgeBase()
        for b in random_positions(100):
            kb.load_board(b)
            expected = {(chess.square_name(o), chess.square_name(s))
                        for o in b.piece_map() for s in b.attacks(o) if b.piece_at(s)}
            got = {(r["F"], r["T"]) for goal in ("attacks(_,F,T)", "defends(_,F,T)")
                   for r in kb.prolog.query(goal)}
            self.assertEqual(got, expected, b.fen())

    def test_prolog_concepts_match_python_reference(self):
        kb, reference = KnowledgeBase(), FallbackSymbolicKB()
        for b in random_positions(100, seed=1):
            got, exp = kb.analyze(b), reference.analyze(b)
            for c in ("white", "black"):
                for k in ("king_under_pressure", "passed_pawns", "bishop_pair"):
                    self.assertEqual(got[f"{c}_{k}"], exp[f"{c}_{k}"], (b.fen(), c, k))

    def test_alpha_beta_gives_minimax_value(self):
        for b in random_positions(5, seed=2):
            values = [ChessEngine(depth=2, use_ml=False, use_alpha_beta=ab)
                      .choose_move(b.fen()).evaluation_cp for ab in (True, False)]
            self.assertEqual(*values)

    def test_prefers_fastest_mate(self):
        # Txb4 e' una cattura e porta a matto in 2; Tb8 e' matto subito.
        decision = ChessEngine(depth=3).choose_move("7k/R7/1R6/8/1p6/8/8/K7 w - - 0 1")
        self.assertEqual(decision.best_move_san, "Rb8#")

    def test_beam_search_finds_mate_and_fork(self):
        for fen, move in (("7k/R7/1R6/8/1p6/8/8/K7 w - - 0 1", "Rb8#"),
                          ("rnbqkbnr/pppp1ppp/8/4p3/6P1/5P2/PPPPP2P/RNBQKBNR b KQkq - 0 2", "Qh4#"),
                          ("r3k3/8/8/1N6/8/8/8/4K3 w - - 0 1", "Nc7+")):
            decision = ChessEngine(depth=2, search="beam", beam_width=3).choose_move(fen)
            self.assertEqual(decision.best_move_san, move)


if __name__ == "__main__":
    unittest.main()

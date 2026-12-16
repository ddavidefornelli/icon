"""Ricerca in spazio di stati con un solo agente e selezione beam (cap. 2 e 3.7.1).

Stato: posizione in cui tocca a noi. Azione: una nostra mossa seguita dalla risposta
dell'avversario, che fa parte dell'ambiente ed e' prevista dal modello ML (cap. 7).
A ogni passo si conservano solo i k stati con la valutazione migliore.
"""
from __future__ import annotations

from dataclasses import dataclass
import time

import chess

from engine.evaluator import HybridEvaluator
from engine.kb_interface import KBAdapter
from engine.search import SearchStats
from ml.evaluate import best_move as predict_reply

PIECE_POINTS = {"pawn": 1, "knight": 3, "bishop": 3, "rook": 5, "queen": 9}


@dataclass
class State:
    board: chess.Board
    path: list[chess.Move]
    score: float                # dal punto di vista di chi cerca
    final: bool = False


class BeamSearcher:

    def __init__(self, evaluator: HybridEvaluator, kb_adapter: KBAdapter | None = None,
                 width: int = 5, use_kb_pruning: bool = True) -> None:
        self.evaluator = evaluator
        self.kb = kb_adapter or evaluator.kb
        self.width = width
        self.use_kb_pruning = use_kb_pruning

    def search(self, board: chess.Board, depth: int = 2) -> SearchStats:
        """depth = numero di nostre mosse del piano."""
        t0 = time.perf_counter()
        stats = SearchStats(depth=depth)
        sign = 1 if board.turn == chess.WHITE else -1
        beam = [State(board.copy(stack=False), [], sign * float(self.evaluator.evaluate(board)))]

        for _ in range(depth):
            successors = [s for s in beam if s.final]
            for state in beam:
                if not state.final:
                    successors += self._expand(state, sign, stats)
            if not successors:
                break
            beam = sorted(successors, key=lambda s: s.score, reverse=True)[:self.width]
            if all(s.final for s in beam):
                break

        best = beam[0]
        stats.best_move = best.path[0] if best.path else None
        stats.best_score_cp = round(sign * best.score, 2)
        stats.principal_variation = best.path
        stats.elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return stats

    def _expand(self, state: State, sign: int, stats: SearchStats) -> list[State]:
        children = []
        for move in state.board.legal_moves:
            child = state.board.copy()
            child.push(move)
            children.append((move, child))
        stats.nodes_visited += len(children)

        successors = []
        for move, child in self._prune(state.board, children, stats):
            path = [*state.path, move]
            if not child.is_game_over(claim_draw=True):
                reply = predict_reply(child)
                stats.nodes_visited += child.legal_moves.count()
                child.push(reply)
                path.append(reply)
            stats.leaf_nodes += 1
            final = child.is_game_over(claim_draw=True)
            score = sign * float(self.evaluator.evaluate(child))
            if child.is_checkmate():            # meglio un matto vicino, peggio subirlo subito
                score -= len(path) if score > 0 else -len(path)
            successors.append(State(child, path, score, final))
        return successors

    def _prune(self, before: chess.Board, children: list, stats: SearchStats) -> list:
        """La KB scarta le mosse che lasciano indifeso un pezzo (netto della cattura) >= 3 punti."""
        if not self.use_kb_pruning:
            return children
        own = chess.COLOR_NAMES[before.turn]
        kept = []
        for move, child in children:
            undefended = self.kb.query(child).get(f"{own}_undefended", [])
            lost = max((PIECE_POINTS.get(u.split()[0], 0) for u in undefended), default=0)
            captured = before.piece_type_at(move.to_square) if before.is_capture(move) else None
            gained = PIECE_POINTS[chess.piece_name(captured or chess.PAWN)] if before.is_capture(move) else 0
            if lost - gained < 3 or child.is_check():
                kept.append((move, child))
        stats.kb_pruned += len(children) - len(kept)
        return kept or children

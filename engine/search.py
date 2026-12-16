"""Ricerca Minimax con Alpha-Beta Pruning e utilizzo della KB durante la ricerca (Punti B, C, E)."""
from __future__ import annotations

from dataclasses import dataclass, field
import time
import chess

from engine.evaluator import HybridEvaluator, PIECE_VALUES
from engine.kb_interface import KBAdapter


@dataclass
class SearchStats:
    """Metriche raccolte durante la ricerca per valutazione sperimentale e benchmark."""

    depth: int
    nodes_visited: int = 0
    leaf_nodes: int = 0
    alpha_beta_cutoffs: int = 0
    kb_guided_extensions: int = 0
    kb_pruned: int = 0
    elapsed_ms: float = 0.0
    best_move: chess.Move | None = None
    best_score_cp: float = 0.0
    principal_variation: list[chess.Move] = field(default_factory=list)


class AlphaBetaSearcher:
    """Motore di ricerca Minimax con Alpha-Beta Pruning informato dalla Knowledge Base."""

    def __init__(
        self,
        evaluator: HybridEvaluator,
        kb_adapter: KBAdapter | None = None,
        use_alpha_beta: bool = True,
        use_kb_in_search: bool = True,
        max_extensions: int = 1,
    ) -> None:
        self.evaluator = evaluator
        self.kb = kb_adapter or evaluator.kb
        self.use_alpha_beta = use_alpha_beta
        self.use_kb_in_search = use_kb_in_search
        self.max_extensions = max_extensions

    def search(self, board: chess.Board, depth: int = 3) -> SearchStats:
        """Esegue la ricerca dalla posizione corrente e restituisce mossa migliore e metriche."""
        t0 = time.perf_counter()
        stats = SearchStats(depth=depth)

        legal_moves = list(board.legal_moves)
        if not legal_moves:
            stats.best_score_cp = float(self.evaluator.evaluate(board, detailed=False))
            stats.elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return stats

        maximizing = board.turn == chess.WHITE
        alpha = float("-inf")
        beta = float("inf")
        best_score = float("-inf") if maximizing else float("inf")
        best_move = legal_moves[0]
        best_pv: list[chess.Move] = [best_move]

        ordered_moves = self._order_moves(board, legal_moves)

        for move in ordered_moves:
            board.push(move)
            score, child_pv = self._minimax(
                board=board,
                depth=depth - 1,
                alpha=alpha,
                beta=beta,
                maximizing=not maximizing,
                extensions_used=0,
                stats=stats,
            )
            board.pop()

            if maximizing:
                if score > best_score:
                    best_score = score
                    best_move = move
                    best_pv = [move, *child_pv]
                if self.use_alpha_beta:
                    alpha = max(alpha, best_score)
            else:
                if score < best_score:
                    best_score = score
                    best_move = move
                    best_pv = [move, *child_pv]
                if self.use_alpha_beta:
                    beta = min(beta, best_score)

        stats.best_move = best_move
        stats.best_score_cp = round(best_score, 2)
        stats.principal_variation = best_pv
        stats.elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return stats

    def _minimax(
        self,
        board: chess.Board,
        depth: int,
        alpha: float,
        beta: float,
        maximizing: bool,
        extensions_used: int,
        stats: SearchStats,
    ) -> tuple[float, list[chess.Move]]:
        stats.nodes_visited += 1

        if board.is_game_over(claim_draw=True):
            stats.leaf_nodes += 1
            score = float(self.evaluator.evaluate(board, detailed=False))
            if board.is_checkmate():
                # A parità di esito conviene il matto più vicino (più profondità residua)
                remaining = max(depth - extensions_used, 0)
                score += remaining if score > 0 else -remaining
            return score, []

        # Utilizzo della KB DURANTE la ricerca: estensione tattica se il re è sotto pressione
        if depth == 0 and self.use_kb_in_search and extensions_used < self.max_extensions:
            kb_facts = self.kb.query(board)
            if kb_facts.get("king_under_pressure") or board.is_check():
                depth += 1
                extensions_used += 1
                stats.kb_guided_extensions += 1

        if depth <= 0:
            stats.leaf_nodes += 1
            return float(self.evaluator.evaluate(board, detailed=False)), []

        moves = self._order_moves(board, list(board.legal_moves))
        best_pv: list[chess.Move] = []

        if maximizing:
            value = float("-inf")
            for move in moves:
                board.push(move)
                score, child_pv = self._minimax(
                    board, depth - 1, alpha, beta, False, extensions_used, stats
                )
                board.pop()

                if score > value:
                    value = score
                    best_pv = [move, *child_pv]
                if self.use_alpha_beta:
                    alpha = max(alpha, value)
                    if beta <= alpha:
                        stats.alpha_beta_cutoffs += 1
                        break
            return value, best_pv
        else:
            value = float("inf")
            for move in moves:
                board.push(move)
                score, child_pv = self._minimax(
                    board, depth - 1, alpha, beta, True, extensions_used, stats
                )
                board.pop()

                if score < value:
                    value = score
                    best_pv = [move, *child_pv]
                if self.use_alpha_beta:
                    beta = min(beta, value)
                    if beta <= alpha:
                        stats.alpha_beta_cutoffs += 1
                        break
            return value, best_pv

    def _order_moves(self, board: chess.Board, moves: list[chess.Move]) -> list[chess.Move]:
        """Ordina le mosse sfruttando euristiche tattiche e predicati della Knowledge Base."""
        kb_facts = self.kb.query(board) if self.use_kb_in_search else {}
        enemy_king = board.king(not board.turn)
        enemy_king_zone = (
            chess.SquareSet(chess.BB_KING_ATTACKS[enemy_king]) if enemy_king is not None else chess.SquareSet()
        )
        enemy_king_pressured = bool(
            kb_facts.get("black_king_under_pressure" if board.turn == chess.WHITE else "white_king_under_pressure")
        )
        has_passed_pawns = bool(
            kb_facts.get("white_passed_pawns" if board.turn == chess.WHITE else "black_passed_pawns")
        )

        def move_priority(move: chess.Move) -> int:
            priority = 0
            # 1. Catture ordinate con MVV-LVA (Most Valuable Victim - Least Valuable Attacker)
            if board.is_capture(move):
                victim = board.piece_type_at(move.to_square) or chess.PAWN
                attacker = board.piece_type_at(move.from_square) or chess.PAWN
                priority += 1000 + (PIECE_VALUES[victim] - PIECE_VALUES[attacker] // 10)

            # 2. Promozioni
            if move.promotion:
                priority += 800 + PIECE_VALUES.get(move.promotion, 0)

            # 3. Priorità guidata dalla KB durante la ricerca
            if self.use_kb_in_search:
                # Se il re avversario è sotto pressione, favorisci mosse verso la sua zona
                if enemy_king_pressured and move.to_square in enemy_king_zone:
                    priority += 350
                # Se abbiamo pedoni passati, favorisci la spinta di pedoni
                if has_passed_pawns and board.piece_type_at(move.from_square) == chess.PAWN:
                    priority += 200

            # 4. Controllo delle case centrali
            if move.to_square in (chess.D4, chess.E4, chess.D5, chess.E5):
                priority += 80

            return priority

        return sorted(moves, key=move_priority, reverse=True)

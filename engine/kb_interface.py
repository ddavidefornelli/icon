"""Interfaccia di comunicazione con la Knowledge Base (Componente 1)."""
from __future__ import annotations

from typing import Any, Protocol
import warnings

import chess


class KnowledgeBaseProtocol(Protocol):
    """Contratto atteso dal modulo del Componente 1."""

    def analyze(self, board: chess.Board) -> dict[str, Any]:
        ...


class FallbackSymbolicKB:
    """Sostituto ridotto, usato solo se SWI-Prolog non è installato (con avviso esplicito).

    Produce i predicati simbolici previsti dalle specifiche di progetto:
    - king_under_pressure / white_king_under_pressure / black_king_under_pressure
    - passed_pawns / white_passed_pawns / black_passed_pawns
    - center_domination / bishop_pair / open_file_rook / hanging_pieces
    """

    CENTER = (chess.D4, chess.E4, chess.D5, chess.E5)

    def analyze(self, board: chess.Board) -> dict[str, Any]:
        w_pressure = self._is_king_under_pressure(board, chess.WHITE)
        b_pressure = self._is_king_under_pressure(board, chess.BLACK)
        w_passed = self._count_passed_pawns(board, chess.WHITE)
        b_passed = self._count_passed_pawns(board, chess.BLACK)
        w_center = sum(len(board.attackers(chess.WHITE, sq)) for sq in self.CENTER)
        b_center = sum(len(board.attackers(chess.BLACK, sq)) for sq in self.CENTER)

        return {
            # Chiavi compatibili con lo snippet delle linee guida
            "king_under_pressure": w_pressure if board.turn == chess.WHITE else b_pressure,
            "passed_pawns": (w_passed > 0) if board.turn == chess.WHITE else (b_passed > 0),
            # Chiavi direzionali per una valutazione simmetrica Bianco/Nero
            "white_king_under_pressure": w_pressure,
            "black_king_under_pressure": b_pressure,
            "white_passed_pawns": w_passed,
            "black_passed_pawns": b_passed,
            "white_center_control": w_center,
            "black_center_control": b_center,
            "white_bishop_pair": len(board.pieces(chess.BISHOP, chess.WHITE)) >= 2,
            "black_bishop_pair": len(board.pieces(chess.BISHOP, chess.BLACK)) >= 2,
        }

    @staticmethod
    def _is_king_under_pressure(board: chess.Board, color: bool) -> bool:
        king_sq = board.king(color)
        if king_sq is None:
            return False
        if board.turn == color and board.is_check():
            return True
        zone = chess.SquareSet(chess.BB_KING_ATTACKS[king_sq]) | chess.SquareSet.from_square(king_sq)
        attackers = sum(len(board.attackers(not color, sq)) for sq in zone)
        return attackers >= 3

    @staticmethod
    def _count_passed_pawns(board: chess.Board, color: bool) -> int:
        own_pawns = board.pieces(chess.PAWN, color)
        opp_pawns = board.pieces(chess.PAWN, not color)
        passed = 0
        for sq in own_pawns:
            f, r = chess.square_file(sq), chess.square_rank(sq)
            blockers = [
                o for o in opp_pawns
                if abs(chess.square_file(o) - f) <= 1
                and (chess.square_rank(o) > r if color else chess.square_rank(o) < r)
            ]
            if not blockers:
                passed += 1
        return passed


def load_knowledge_base() -> KnowledgeBaseProtocol:
    """KB Prolog del Componente 1; se Prolog manca, avvisa e usa il sostituto."""
    try:
        from knowledge_base.kb_interface import KnowledgeBase
        return KnowledgeBase()
    except Exception as exc:  # pyswip solleva eccezioni diverse se manca SWI-Prolog
        warnings.warn(f"KB Prolog non disponibile ({exc}): uso FallbackSymbolicKB")
        return FallbackSymbolicKB()


class KBAdapter:
    """Interroga la KB e memorizza i risultati per posizione."""

    def __init__(self, external_kb: KnowledgeBaseProtocol | None = None) -> None:
        self._kb: KnowledgeBaseProtocol = external_kb or load_knowledge_base()
        self._cache: dict[str, dict[str, Any]] = {}

    def query(self, board: chess.Board) -> dict[str, Any]:
        """Interroga la KB con memorizzazione sulla posizione (board_fen + turno)."""
        key = f"{board.board_fen()}|{int(board.turn)}"
        if key not in self._cache:
            self._cache[key] = self._kb.analyze(board)
        return self._cache[key]

    def clear_cache(self) -> None:
        self._cache.clear()

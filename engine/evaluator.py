"""Funzione di valutazione euristica tradizionale + integrazione KB e ML (Punti D ed E)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
import warnings

import chess

from engine.kb_interface import KBAdapter

# Valori standard dei pezzi in centipawn (1 pedone = 100 cp)
PIECE_VALUES: dict[chess.PieceType, int] = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 20000,
}

CENTER_SQUARES = (chess.D4, chess.E4, chess.D5, chess.E5)
EXTENDED_CENTER = (
    chess.C3, chess.D3, chess.E3, chess.F3,
    chess.C4, chess.F4, chess.C5, chess.F5,
    chess.C6, chess.D6, chess.E6, chess.F6,
)

# Piece-Square Tables (prospettiva Bianco, da casa A1=0 a H8=63)
PAWN_PST = [
     0,  0,  0,  0,  0,  0,  0,  0,
     5, 10, 10,-20,-20, 10, 10,  5,
     5, -5,-10,  0,  0,-10, -5,  5,
     0,  0,  0, 20, 20,  0,  0,  0,
     5,  5, 10, 25, 25, 10,  5,  5,
    10, 10, 20, 30, 30, 20, 10, 10,
    50, 50, 50, 50, 50, 50, 50, 50,
     0,  0,  0,  0,  0,  0,  0,  0,
]

KNIGHT_PST = [
    -50,-40,-30,-30,-30,-30,-40,-50,
    -40,-20,  0,  5,  5,  0,-20,-40,
    -30,  5, 10, 15, 15, 10,  5,-30,
    -30,  0, 15, 20, 20, 15,  0,-30,
    -30,  5, 15, 20, 20, 15,  5,-30,
    -30,  0, 10, 15, 15, 10,  0,-30,
    -40,-20,  0,  0,  0,  0,-20,-40,
    -50,-40,-30,-30,-30,-30,-40,-50,
]

BISHOP_PST = [
    -20,-10,-10,-10,-10,-10,-10,-20,
    -10,  5,  0,  0,  0,  0,  5,-10,
    -10, 10, 10, 10, 10, 10, 10,-10,
    -10,  0, 10, 10, 10, 10,  0,-10,
    -10,  5,  5, 10, 10,  5,  5,-10,
    -10,  0,  5, 10, 10,  5,  0,-10,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -20,-10,-10,-10,-10,-10,-10,-20,
]

ROOK_PST = [
      0,  0,  0,  5,  5,  0,  0,  0,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
      5, 10, 10, 10, 10, 10, 10,  5,
      0,  0,  0,  0,  0,  0,  0,  0,
]

QUEEN_PST = [
    -20,-10,-10, -5, -5,-10,-10,-20,
    -10,  0,  5,  0,  0,  0,  0,-10,
    -10,  5,  5,  5,  5,  5,  0,-10,
      0,  0,  5,  5,  5,  5,  0, -5,
     -5,  0,  5,  5,  5,  5,  0, -5,
    -10,  0,  5,  5,  5,  5,  0,-10,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -20,-10,-10, -5, -5,-10,-10,-20,
]

KING_PST = [
     20, 30, 10,  0,  0, 10, 30, 20,
     20, 20,  0,  0,  0,  0, 20, 20,
    -10,-20,-20,-20,-20,-20,-20,-10,
    -20,-30,-30,-40,-40,-30,-30,-20,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
]

PST_MAP: dict[chess.PieceType, list[int]] = {
    chess.PAWN: PAWN_PST,
    chess.KNIGHT: KNIGHT_PST,
    chess.BISHOP: BISHOP_PST,
    chess.ROOK: ROOK_PST,
    chess.QUEEN: QUEEN_PST,
    chess.KING: KING_PST,
}


@dataclass
class EvaluationWeights:
    """Pesi calibrabili per la funzione di valutazione ibrida (Euristica + KB + ML)."""

    material: float = 1.0
    pst: float = 0.8
    mobility: float = 4.0
    center_control: float = 8.0
    king_safety: float = 15.0
    pawn_structure: float = 12.0
    kb_king_pressure: float = 50.0
    kb_passed_pawn: float = 30.0
    kb_bishop_pair: float = 25.0
    kb_tactical: float = 0.0  # cp per punto di symbolic_score; 0 scelto in validazione (engine/ablation.py)
    ml_weight: float = 0.35  # Peso della componente appresa (0 = disabilitato)


@dataclass
class EvaluationBreakdown:
    """Dettaglio dei contributi alla valutazione (prospettiva Bianco, in centipawn)."""

    total_cp: float
    material_cp: float = 0.0
    pst_cp: float = 0.0
    mobility_cp: float = 0.0
    center_cp: float = 0.0
    king_safety_cp: float = 0.0
    pawn_structure_cp: float = 0.0
    kb_cp: float = 0.0
    ml_cp: float | None = None
    kb_facts: dict[str, Any] = field(default_factory=dict)


class HybridEvaluator:
    """Valutatore ibrido che integra euristica classica, Knowledge Base e modello ML."""

    MATE_SCORE = 100_000.0

    def __init__(
        self,
        kb_adapter: KBAdapter | None = None,
        weights: EvaluationWeights | None = None,
        use_ml: bool = True,
        use_kb: bool = True,
    ) -> None:
        self.kb = kb_adapter or KBAdapter()
        self.use_kb = use_kb
        self.weights = weights or EvaluationWeights()
        self.use_ml = use_ml
        self._ml_eval_fn = self._load_ml_evaluator() if use_ml else None

    @staticmethod
    def _load_ml_evaluator():
        """Carica in sicurezza la funzione evaluate del Componente 3 se il modello è presente."""
        from ml.evaluate import MODEL, evaluate as ml_evaluate
        if MODEL.exists():
            return ml_evaluate
        warnings.warn(f"Modello ML assente ({MODEL}): valutazione senza componente appresa")
        return None

    def evaluate(self, board: chess.Board, detailed: bool = False) -> float | EvaluationBreakdown:
        """Restituisce la valutazione in centipawn dal punto di vista del Bianco."""
        if board.is_checkmate():
            score = -self.MATE_SCORE if board.turn == chess.WHITE else self.MATE_SCORE
            return EvaluationBreakdown(total_cp=score) if detailed else score

        if (
            board.is_stalemate()
            or board.is_insufficient_material()
            or board.can_claim_threefold_repetition()
            or board.can_claim_fifty_moves()
        ):
            return EvaluationBreakdown(total_cp=0.0) if detailed else 0.0

        w = self.weights
        mat_cp = w.material * self._evaluate_material(board)
        pst_cp = w.pst * self._evaluate_pst(board)
        mob_cp = w.mobility * self._evaluate_mobility(board)
        cen_cp = w.center_control * self._evaluate_center(board)
        king_cp = w.king_safety * self._evaluate_king_safety(board)
        pawn_cp = w.pawn_structure * self._evaluate_pawn_structure(board)

        kb_facts = self.kb.query(board) if self.use_kb else {}
        kb_cp = self._evaluate_kb(board, kb_facts)

        heuristic_total = mat_cp + pst_cp + mob_cp + cen_cp + king_cp + pawn_cp + kb_cp

        ml_cp: float | None = None
        if self._ml_eval_fn is not None and w.ml_weight > 0:
            ml_cp = float(self._ml_eval_fn(board)["cp"])
            total = (1.0 - w.ml_weight) * heuristic_total + w.ml_weight * ml_cp
        else:
            total = heuristic_total

        if not detailed:
            return total

        return EvaluationBreakdown(
            total_cp=round(total, 2),
            material_cp=round(mat_cp, 2),
            pst_cp=round(pst_cp, 2),
            mobility_cp=round(mob_cp, 2),
            center_cp=round(cen_cp, 2),
            king_safety_cp=round(king_cp, 2),
            pawn_structure_cp=round(pawn_cp, 2),
            kb_cp=round(kb_cp, 2),
            ml_cp=round(ml_cp, 2) if ml_cp is not None else None,
            kb_facts=kb_facts,
        )

    @staticmethod
    def _evaluate_material(board: chess.Board) -> float:
        score = 0.0
        for pt, val in PIECE_VALUES.items():
            if pt == chess.KING:
                continue
            score += val * (len(board.pieces(pt, chess.WHITE)) - len(board.pieces(pt, chess.BLACK)))
        return score

    @staticmethod
    def _evaluate_pst(board: chess.Board) -> float:
        score = 0.0
        for sq, piece in board.piece_map().items():
            table = PST_MAP[piece.piece_type]
            if piece.color == chess.WHITE:
                score += table[sq]
            else:
                score -= table[chess.square_mirror(sq)]
        return score

    @staticmethod
    def _evaluate_mobility(board: chess.Board) -> float:
        b = board.copy(stack=False)
        b.ep_square = None
        b.turn = chess.WHITE
        w_moves = b.legal_moves.count()
        b.turn = chess.BLACK
        b_moves = b.legal_moves.count()
        return float(w_moves - b_moves)

    @staticmethod
    def _evaluate_center(board: chess.Board) -> float:
        score = 0.0
        for sq in CENTER_SQUARES:
            score += 2.0 * (len(board.attackers(chess.WHITE, sq)) - len(board.attackers(chess.BLACK, sq)))
            p = board.piece_at(sq)
            if p:
                score += 3.0 if p.color == chess.WHITE else -3.0
        for sq in EXTENDED_CENTER:
            score += 0.5 * (len(board.attackers(chess.WHITE, sq)) - len(board.attackers(chess.BLACK, sq)))
        return score

    @staticmethod
    def _evaluate_king_safety(board: chess.Board) -> float:
        def side_safety(color: bool) -> float:
            king_sq = board.king(color)
            if king_sq is None:
                return 0.0
            zone = chess.SquareSet(chess.BB_KING_ATTACKS[king_sq])
            shield_pawns = len(zone & board.pieces(chess.PAWN, color))
            enemy_attackers = sum(len(board.attackers(not color, sq)) for sq in zone)
            return (1.5 * shield_pawns) - (2.0 * enemy_attackers)

        return side_safety(chess.WHITE) - side_safety(chess.BLACK)

    @staticmethod
    def _evaluate_pawn_structure(board: chess.Board) -> float:
        def side_pawns(color: bool) -> float:
            pawns = board.pieces(chess.PAWN, color)
            files = [chess.square_file(sq) for sq in pawns]
            doubled = len(files) - len(set(files))
            isolated = sum(1 for f in files if (f - 1) not in files and (f + 1) not in files)
            connected = len(files) - isolated
            return (0.8 * connected) - (1.5 * doubled) - (1.2 * isolated)

        return side_pawns(chess.WHITE) - side_pawns(chess.BLACK)

    def _evaluate_kb(self, board: chess.Board, kb: dict[str, Any]) -> float:
        """Integra i predicati simbolici della Knowledge Base nella funzione di valutazione."""
        w = self.weights
        score = 0.0

        # 1. Supporto alle chiavi direzionali (se esposte dalla KB)
        if kb.get("white_king_under_pressure"):
            score -= w.kb_king_pressure
        if kb.get("black_king_under_pressure"):
            score += w.kb_king_pressure

        score += w.kb_passed_pawn * float(kb.get("white_passed_pawns", 0))
        score -= w.kb_passed_pawn * float(kb.get("black_passed_pawns", 0))

        if kb.get("white_bishop_pair"):
            score += w.kb_bishop_pair
        if kb.get("black_bishop_pair"):
            score -= w.kb_bishop_pair

        # Conclusioni tattiche della KB: pezzi indifesi, forchette, sovraccarichi, scacco
        score += w.kb_tactical * kb.get("symbolic_score", 0)

        # 2. Compatibilità diretta con le chiavi relative al turno (esempio nelle slide)
        if "white_king_under_pressure" not in kb and kb.get("king_under_pressure"):
            score += -w.kb_king_pressure if board.turn == chess.WHITE else w.kb_king_pressure

        if "white_passed_pawns" not in kb and kb.get("passed_pawns"):
            val = kb["passed_pawns"]
            bonus = w.kb_passed_pawn * (float(val) if isinstance(val, (int, float)) and not isinstance(val, bool) else 1.0)
            score += bonus if board.turn == chess.WHITE else -bonus

        return score

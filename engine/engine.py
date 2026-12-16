"""Interfaccia principale del Chess Engine (Componente 2) con generazione di spiegazione."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any
import chess

from engine.beam import BeamSearcher
from engine.board_manager import BoardManager
from engine.evaluator import EvaluationBreakdown, EvaluationWeights, HybridEvaluator
from engine.kb_interface import KBAdapter, KnowledgeBaseProtocol
from engine.search import AlphaBetaSearcher, SearchStats


@dataclass
class EngineDecision:
    """Output condiviso del sistema: mossa selezionata + valutazione + spiegazione."""

    fen: str
    best_move_uci: str | None
    best_move_san: str | None
    evaluation_cp: float
    principal_variation_san: list[str]
    explanation: str
    breakdown: dict[str, Any]
    search_stats: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class ChessEngine:
    """Motore scacchistico ibrido (Minimax + Alpha-Beta + Euristica + KB + ML)."""

    def __init__(
        self,
        depth: int = 3,
        external_kb: KnowledgeBaseProtocol | None = None,
        weights: EvaluationWeights | None = None,
        use_ml: bool = True,
        use_alpha_beta: bool = True,
        use_kb_in_search: bool = True,
        use_kb: bool = True,
        search: str = "minimax",
        beam_width: int = 5,
    ) -> None:
        self.depth = depth
        self.kb_adapter = KBAdapter(external_kb=external_kb)
        self.evaluator = HybridEvaluator(
            kb_adapter=self.kb_adapter,
            weights=weights,
            use_ml=use_ml,
            use_kb=use_kb,
        )
        if search == "beam":
            self.searcher = BeamSearcher(self.evaluator, self.kb_adapter, width=beam_width,
                                         use_kb_pruning=use_kb and use_kb_in_search)
            return
        self.searcher = AlphaBetaSearcher(
            evaluator=self.evaluator,
            kb_adapter=self.kb_adapter,
            use_alpha_beta=use_alpha_beta,
            use_kb_in_search=use_kb and use_kb_in_search,
        )

    def choose_move(self, fen: str, depth: int | None = None) -> EngineDecision:
        """Analizza una posizione FEN e restituisce mossa, valutazione e spiegazione."""
        manager = BoardManager(fen)
        board = manager.board
        search_depth = depth if depth is not None else self.depth

        stats: SearchStats = self.searcher.search(board, depth=search_depth)

        if stats.best_move is None:
            breakdown = self.evaluator.evaluate(board, detailed=True)
            assert isinstance(breakdown, EvaluationBreakdown)
            return EngineDecision(
                fen=fen,
                best_move_uci=None,
                best_move_san=None,
                evaluation_cp=breakdown.total_cp,
                principal_variation_san=[],
                explanation="Partita terminata: nessuna mossa legale disponibile.",
                breakdown=asdict(breakdown),
                search_stats=asdict(stats),
            )

        best_move_san = board.san(stats.best_move)
        pv_san = self._pv_to_san(board, stats.principal_variation)

        # Valuta la posizione risultante lungo la variante principale per motivare la scelta
        leaf_board = board.copy(stack=False)
        for mv in stats.principal_variation:
            leaf_board.push(mv)
        breakdown = self.evaluator.evaluate(leaf_board, detailed=True)
        assert isinstance(breakdown, EvaluationBreakdown)

        explanation = self._build_explanation(
            board=board,
            move=stats.best_move,
            move_san=best_move_san,
            score_cp=stats.best_score_cp,
            pv_san=pv_san,
            breakdown=breakdown,
            stats=stats,
            searcher=self.searcher,
        )

        return EngineDecision(
            fen=fen,
            best_move_uci=stats.best_move.uci(),
            best_move_san=best_move_san,
            evaluation_cp=stats.best_score_cp,
            principal_variation_san=pv_san,
            explanation=explanation,
            breakdown=asdict(breakdown),
            search_stats=asdict(stats),
        )

    @staticmethod
    def _pv_to_san(board: chess.Board, pv: list[chess.Move]) -> list[str]:
        temp = board.copy(stack=False)
        out: list[str] = []
        for mv in pv:
            if mv not in temp.legal_moves:
                break
            out.append(temp.san(mv))
            temp.push(mv)
        return out

    @staticmethod
    def _build_explanation(
        board: chess.Board,
        move: chess.Move,
        move_san: str,
        score_cp: float,
        pv_san: list[str],
        breakdown: EvaluationBreakdown,
        stats: SearchStats,
        searcher: Any,
    ) -> str:
        side = "Bianco" if board.turn == chess.WHITE else "Nero"
        reasons: list[str] = []

        if board.is_capture(move):
            reasons.append("cattura materiale avversario")
        if board.gives_check(move):
            reasons.append("mette sotto scacco il re avversario")
        if move.promotion:
            reasons.append("promuove un pedone")

        # Fattori a favore di chi muove, nella posizione finale della variante principale
        sign = 1 if board.turn == chess.WHITE else -1
        for label, value, threshold in (
            ("vantaggio materiale", breakdown.material_cp, 100),
            ("controllo del centro", breakdown.center_cp, 15),
            ("maggiore mobilità", breakdown.mobility_cp, 15),
            ("sicurezza del re", breakdown.king_safety_cp, 15),
        ):
            if sign * value >= threshold:
                reasons.append(f"{label} ({sign * value:+.0f} cp)")

        kb = breakdown.kb_facts
        own, enemy = ("white", "black") if sign == 1 else ("black", "white")
        if kb.get(f"{enemy}_king_under_pressure"):
            reasons.append("KB: re avversario sotto pressione")
        if kb.get(f"{own}_passed_pawns"):
            reasons.append(f"KB: {kb[f'{own}_passed_pawns']} pedoni passati")
        if kb.get(f"{own}_forks"):
            forks = ", ".join(f"{a} su {t1} e {t2}" for a, t1, t2 in kb[f"{own}_forks"])
            reasons.append(f"KB: attacco doppio ({forks})")
        if kb.get(f"{enemy}_undefended"):
            reasons.append(f"KB: pezzi avversari attaccati e indifesi ({', '.join(kb[f'{enemy}_undefended'])})")

        if breakdown.ml_cp is not None:
            reasons.append(f"valutazione appresa ML: {breakdown.ml_cp:+.0f} cp")

        reasons_str = "; ".join(reasons) if reasons else "miglioramento posizionale complessivo"
        pv_str = " ".join(pv_san) if pv_san else move_san
        beam = isinstance(searcher, BeamSearcher)
        if abs(score_cp) < HybridEvaluator.MATE_SCORE - 1000:
            score_str = f"valutazione {score_cp:+.0f} cp"
        else:  # nella beam search la risposta avversaria è prevista, non certa
            score_str = "matto previsto" if beam and len(pv_san) > 1 else "matto forzato"
        effort = (f"{stats.kb_pruned} mosse scartate dalla KB" if beam
                  else f"{stats.alpha_beta_cutoffs} tagli Alpha-Beta")

        return (
            f"Mossa consigliata per il {side}: {move_san} ({score_str}, "
            f"profondità {stats.depth}, {stats.nodes_visited} nodi esplorati, "
            f"{effort}). "
            f"Motivazione: {reasons_str}. Variante principale: {pv_str}."
        )


if __name__ == "__main__":
    engine = ChessEngine(depth=3)
    decision = engine.choose_move(chess.STARTING_FEN)
    print(decision.explanation)

"""Gestione delle posizioni scacchistiche tramite python-chess (Punto A)."""
from __future__ import annotations

import chess


class BoardManager:
    """Wrapper per la gestione dello stato della scacchiera e delle sequenze di mosse."""

    def __init__(self, fen: str | None = None) -> None:
        self.board: chess.Board = chess.Board(fen) if fen else chess.Board()

    def load_fen(self, fen: str) -> None:
        """Carica una posizione a partire da una stringa FEN valida."""
        self.board = chess.Board(fen)

    def get_fen(self) -> str:
        """Restituisce la stringa FEN della posizione corrente."""
        return self.board.fen()

    def get_legal_moves(self) -> list[chess.Move]:
        """Genera la lista delle mosse legali nella posizione corrente."""
        return list(self.board.legal_moves)

    def push_move(self, move: chess.Move | str) -> chess.Move:
        """Applica una mossa (oggetto Move o stringa UCI/SAN) alla scacchiera."""
        if isinstance(move, str):
            try:
                chess_move = chess.Move.from_uci(move)
                if chess_move not in self.board.legal_moves:
                    chess_move = self.board.parse_san(move)
            except ValueError:
                chess_move = self.board.parse_san(move)
        else:
            chess_move = move

        if chess_move not in self.board.legal_moves:
            raise ValueError(f"Mossa illegale nella posizione corrente: {move}")

        self.board.push(chess_move)
        return chess_move

    def pop_move(self) -> chess.Move:
        """Annulla l'ultima mossa eseguita."""
        return self.board.pop()

    def apply_move_sequence(self, moves: list[chess.Move | str]) -> list[chess.Move]:
        """Applica in ordine una sequenza di mosse (UCI, SAN o chess.Move)."""
        applied: list[chess.Move] = []
        for m in moves:
            applied.append(self.push_move(m))
        return applied

    def get_move_history_san(self) -> list[str]:
        """Restituisce la sequenza delle mosse giocate in notazione SAN."""
        temp = self.board.root()
        san_moves: list[str] = []
        for move in self.board.move_stack:
            san_moves.append(temp.san(move))
            temp.push(move)
        return san_moves

    def get_game_status(self) -> dict[str, bool | str | None]:
        """Riconosce scacco, scaccomatto, patta e l'eventuale vincitore."""
        is_check = self.board.is_check()
        is_checkmate = self.board.is_checkmate()
        is_draw = (
            self.board.is_stalemate()
            or self.board.is_insufficient_material()
            or self.board.can_claim_threefold_repetition()
            or self.board.can_claim_fifty_moves()
        )

        winner: str | None = None
        if is_checkmate:
            winner = "black" if self.board.turn == chess.WHITE else "white"

        return {
            "turn": "white" if self.board.turn == chess.WHITE else "black",
            "is_check": is_check,
            "is_checkmate": is_checkmate,
            "is_draw": is_draw,
            "is_game_over": is_checkmate or is_draw,
            "winner": winner,
        }
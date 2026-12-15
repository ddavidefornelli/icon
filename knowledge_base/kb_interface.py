
from pathlib import Path

import chess
from pyswip import Prolog


class KnowledgeBase:

    def __init__(self):
        self.prolog = Prolog()
        base_dir = Path(__file__).resolve().parent

        self.prolog.consult(str(base_dir / "facts.pl"))
        self.prolog.consult(str(base_dir / "rules.pl"))

    def reset(self):
        list(self.prolog.query("clear_position"))

    def add_piece(self, color, piece_type, square):
        query = f"add_piece({color}, {piece_type}, {square})"
        list(self.prolog.query(query))

    def add_defense(self, color, defender, target):
        query = f"assertz(defends({color}, {defender}, {target}))"
        list(self.prolog.query(query))

    def add_attack(self, color, origin, target):
        query = f"assertz(attacks({color}, {origin}, {target}))"
        list(self.prolog.query(query))

    def set_turn(self, color):
        list(self.prolog.query(f"set_turn({color})"))

    def load_fen(self, fen):
        """Converte una posizione FEN in fatti Prolog."""

        board = chess.Board(fen)
        self.reset()

        # 1. Inserimento dei pezzi
        for square, piece in board.piece_map().items():

            color = "white" if piece.color == chess.WHITE else "black"
            piece_type = chess.piece_name(piece.piece_type)
            square_name = chess.square_name(square)

            self.add_piece(color, piece_type, square_name)

        # 2. Inserimento del giocatore di turno
        turn = "white" if board.turn == chess.WHITE else "black"
        self.set_turn(turn)

        # 3. Estrazione di attacchi e difese
        for origin, piece in board.piece_map().items():

            color = "white" if piece.color == chess.WHITE else "black"
            origin_name = chess.square_name(origin)

            for target in board.attacks(origin):

                target_piece = board.piece_at(target)

                # Consideriamo solo caselle occupate
                if target_piece is None:
                    continue

                target_name = chess.square_name(target)

                if target_piece.color == piece.color:
                    self.add_defense(color, origin_name, target_name)
                else:
                    self.add_attack(color, origin_name, target_name)

        return {
            "pieces": len(board.piece_map()),
            "turn": turn,
            "fen": board.fen()
        }

    def analyze_overloaded_pieces(self, color):

        query = (
            f"candidate_overloaded_defender({color}, Square)"
        )

        results = list(self.prolog.query(query))

        return sorted(set(
            str(result["Square"]) for result in results
        ))


    def analyze_undefended_pieces(self, color):
        query = (
            f"undefended_attacked_piece({color}, Type, Square)"
        )

        results = list(self.prolog.query(query))

        return sorted(set(
            (str(r["Type"]), str(r["Square"]))
            for r in results
        ))

    def analyze_king_check(self, color):
        query = f"king_in_check({color})"
        return bool(list(self.prolog.query(query)))

    def analyze_forks(self, color):
        query = (
            f"fork_attack({color}, Attacker, Target1, Target2)"
        )

        results = list(self.prolog.query(query))

        return sorted(set(
            (
                str(r["Attacker"]),
                str(r["Target1"]),
                str(r["Target2"])
            )
            for r in results
        ))



    def evaluate_symbolic_position(self, perspective="white", weights=None):
        """
        Valuta simbolicamente una posizione già caricata.

        Il punteggio è euristico e non espresso in centipawn.
        """

        if perspective not in ("white", "black"):
            raise ValueError("Perspective deve essere white oppure black")

        opponent = "black" if perspective == "white" else "white"

        default_weights = {
            "fork": 2,
            "overloaded": 2,
            "king_check": 4,
            "piece_values": {
                "pawn": 1,
                "knight": 3,
                "bishop": 3,
                "rook": 5,
                "queen": 9,
                "king": 0
            }
        }

        if weights is not None:
            default_weights.update(weights)

        piece_values = default_weights["piece_values"]

        breakdown = {
            "undefended_pieces": 0,
            "forks": 0,
            "overloaded_pieces": 0,
            "king_safety": 0
        }

        # Pezzi avversari indifesi: vantaggio
        for piece_type, square in self.analyze_undefended_pieces(opponent):
            breakdown["undefended_pieces"] += piece_values.get(piece_type, 0)

        # Pezzi nostri indifesi: svantaggio
        for piece_type, square in self.analyze_undefended_pieces(perspective):
            breakdown["undefended_pieces"] -= piece_values.get(piece_type, 0)

        # Forchette
        breakdown["forks"] += (
            default_weights["fork"] *
            len(self.analyze_forks(perspective))
        )
        breakdown["forks"] -= (
            default_weights["fork"] *
            len(self.analyze_forks(opponent))
        )

        # Pezzi sovraccarichi
        breakdown["overloaded_pieces"] += (
            default_weights["overloaded"] *
            len(self.analyze_overloaded_pieces(opponent))
        )
        breakdown["overloaded_pieces"] -= (
            default_weights["overloaded"] *
            len(self.analyze_overloaded_pieces(perspective))
        )

        # Sicurezza dei re
        if self.analyze_king_check(opponent):
            breakdown["king_safety"] += default_weights["king_check"]

        if self.analyze_king_check(perspective):
            breakdown["king_safety"] -= default_weights["king_check"]

        total_score = sum(breakdown.values())

        return {
            "perspective": perspective,
            "score": total_score,
            "breakdown": breakdown
        }

    def analyze_fen(self, fen, perspective="white", weights=None):
        """
        Interfaccia pubblica: riceve una FEN e restituisce
        una valutazione simbolica completa.
        """

        position_info = self.load_fen(fen)

        evaluation = self.evaluate_symbolic_position(
            perspective=perspective,
            weights=weights
        )

        return {
            "fen": position_info["fen"],
            "pieces": position_info["pieces"],
            "turn": position_info["turn"],
            "perspective": evaluation["perspective"],
            "symbolic_score": evaluation["score"],
            "breakdown": evaluation["breakdown"]
        }


if __name__ == "__main__":

    kb = KnowledgeBase()

    # TEST 1: pezzo indifeso e attaccato
    undefended_fen = "r6k/8/8/8/Q7/8/8/4K3 w - - 0 1"
    kb.load_fen(undefended_fen)

    undefended = kb.analyze_undefended_pieces("white")

    print("\n--- TEST 1: PEZZI INDIFESI ---")
    print("Pezzi indifesi:", undefended)

    assert ("queen", "a4") in undefended

    # TEST 2: re sotto scacco
    check_fen = "k3r3/8/8/8/8/8/8/4K3 w - - 0 1"
    kb.load_fen(check_fen)

    in_check = kb.analyze_king_check("white")

    print("\n--- TEST 2: SICUREZZA DEL RE ---")
    print("Re bianco sotto scacco:", in_check)

    assert in_check is True

    # TEST 3: forchetta del cavallo
    fork_fen = "7k/8/8/3r4/4q3/2N5/8/K7 w - - 0 1"
    kb.load_fen(fork_fen)

    forks = kb.analyze_forks("white")

    print("\n--- TEST 3: FORCHETTE ---")
    print("Forchette individuate:", forks)

    assert any(
        attacker == "c3"
        and target1 == "d5"
        and target2 == "e4"
        for attacker, target1, target2 in forks
    )


    # TEST 4: valutazione simbolica complessiva

    evaluation = kb.evaluate_symbolic_position("white")

    print("\n--- TEST 4: VALUTAZIONE SIMBOLICA ---")
    print("Colore analizzato:", evaluation["perspective"])
    print("Punteggio complessivo:", evaluation["score"])
    print("Dettaglio:", evaluation["breakdown"])

    assert isinstance(evaluation["score"], int)

    print("TEST VALUTAZIONE SUPERATO!")


    # TEST 5: interfaccia pubblica FEN -> valutazione

    result = kb.analyze_fen(
        fen=chess.STARTING_FEN,
        perspective="white"
    )

    print("\n--- TEST 5: INTERFACCIA PUBBLICA ---")
    print("Punteggio simbolico:", result["symbolic_score"])
    print("Dettaglio:", result["breakdown"])

    assert result["pieces"] == 32
    assert result["perspective"] == "white"
    assert isinstance(result["symbolic_score"], int)

    print("INTERFACCIA PUBBLICA SUPERATA!")

    # TEST 6: modifica dei pesi
    custom_result = kb.analyze_fen(
        fen=chess.STARTING_FEN,
        perspective="white",
        weights={"fork": 5, "overloaded": 4}
    )

    print("\n--- TEST 6: PESI CONFIGURABILI ---")
    print("Valutazione standard:", result["symbolic_score"])
    print("Valutazione personalizzata:", custom_result["symbolic_score"])

    assert isinstance(custom_result["symbolic_score"], int)

    print("PESI CONFIGURABILI SUPERATI!")

    print("\nTUTTI I NUOVI TEST SUPERATI!")

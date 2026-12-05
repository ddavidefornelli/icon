
import unittest
import chess

from knowledge_base.kb_interface import KnowledgeBase


class TestKnowledgeBase(unittest.TestCase):

    def setUp(self):
        self.kb = KnowledgeBase()

    def test_undefended_piece(self):
        fen = "r6k/8/8/8/Q7/8/8/4K3 w - - 0 1"
        self.kb.load_fen(fen)

        result = self.kb.analyze_undefended_pieces("white")

        self.assertIn(("queen", "a4"), result)

    def test_king_in_check(self):
        fen = "k3r3/8/8/8/8/8/8/4K3 w - - 0 1"
        self.kb.load_fen(fen)

        self.assertTrue(self.kb.analyze_king_check("white"))

    def test_fork_detection(self):
        fen = "7k/8/8/3r4/4q3/2N5/8/K7 w - - 0 1"
        self.kb.load_fen(fen)

        result = self.kb.analyze_forks("white")

        self.assertIn(("c3", "d5", "e4"), result)

    def test_overloaded_defender(self):
        fen = "3rr2k/8/8/4N3/3RR3/8/8/K7 w - - 0 1"
        self.kb.load_fen(fen)

        result = self.kb.analyze_overloaded_pieces("white")

        self.assertIn("e4", result)

    def test_second_defender(self):
        fen = "3rr2k/8/8/4N3/3RR3/2B5/8/K7 w - - 0 1"
        self.kb.load_fen(fen)

        result = self.kb.analyze_overloaded_pieces("white")

        self.assertNotIn("e4", result)

    def test_starting_position(self):
        result = self.kb.analyze_fen(
            chess.STARTING_FEN,
            perspective="white"
        )

        self.assertEqual(result["pieces"], 32)
        self.assertEqual(result["turn"], "white")
        self.assertEqual(result["symbolic_score"], 0)

    def test_custom_weights(self):
        result = self.kb.analyze_fen(
            chess.STARTING_FEN,
            perspective="white",
            weights={"fork": 5, "overloaded": 4}
        )

        self.assertIsInstance(result["symbolic_score"], int)

    def test_invalid_perspective(self):
        with self.assertRaises(ValueError):
            self.kb.analyze_fen(
                chess.STARTING_FEN,
                perspective="red"
            )


    def test_position_isolation(self):
        # Prima posizione: contiene una regina bianca in a4
        first_fen = "r6k/8/8/8/Q7/8/8/4K3 w - - 0 1"
        self.kb.load_fen(first_fen)

        first_position = list(
            self.kb.prolog.query("piece(white, queen, a4)")
        )
        self.assertEqual(len(first_position), 1)

        # Seconda posizione: scacchiera iniziale
        self.kb.load_fen(chess.STARTING_FEN)

        second_position = list(
            self.kb.prolog.query("piece(white, queen, a4)")
        )

        # La regina della prima posizione non deve rimanere
        self.assertEqual(len(second_position), 0)

        # La seconda posizione deve contenere esattamente 32 pezzi
        current_pieces = list(
            self.kb.prolog.query("piece(_, _, _)")
        )
        self.assertEqual(len(current_pieces), 32)



if __name__ == "__main__":
    unittest.main(verbosity=2)

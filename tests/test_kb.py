"""Test delle regole della KB su posizioni costruite a mano (una per concetto)."""
import chess

from kb.knowledge_base import analyze

START = analyze(chess.STARTING_FEN)


def test_start_position_is_quiet():
    assert START["in_check"] == {"white": False, "black": False}
    assert START["hanging"] == {"white": [], "black": []}
    assert START["double_attacks"] == [] and START["pins"] == []
    assert START["open_files"] == []
    assert START["center_control"] == {"white": 0, "black": 0}
    assert START["king_exposed"] == {"white": False, "black": False}
    assert START["weak_squares"] == {"white": [], "black": []}


def test_existing_knight_fork_and_check():
    d = analyze("r3k3/2N5/8/8/8/8/8/4K3 b - - 0 1")
    assert {"color": "white", "piece": "knight", "square": "c7",
            "targets": ["a8", "e8"]} in d["double_attacks"]
    assert d["in_check"]["black"] and d["king_under_pressure"]["black"]
    assert d["hanging"]["black"] == ["a8"]          # torre attaccata e non difesa
    assert d["hanging"]["white"] == []              # il cavallo non e' attaccato


def test_fork_opportunity_requires_a_safe_legal_move():
    d = analyze("r3k3/8/8/1N6/8/8/8/4K3 w - - 0 1")
    assert d["fork_opportunities"] == [
        {"piece": "knight", "from": "b5", "to": "c7", "targets": ["a8", "e8"]}]
    # Se la donna nera in d8 controlla c7, la forchetta non e' sicura e non va proposta.
    d = analyze("r2qk3/8/8/1N6/8/8/8/4K3 w - - 0 1")
    assert all(f["to"] != "c7" for f in d["fork_opportunities"])


def test_absolute_pin():
    d = analyze("4k3/8/2n5/1B6/8/8/8/4K3 w - - 0 1")
    assert d["pins"] == [{"color": "white", "pinner": "b5", "pinned": "c6",
                          "behind": "e8", "absolute": True}]
    assert {"kind": "exploit_pin", "squares": ["c6"]} in d["tactical_opportunities"]


def test_skewer_on_king():
    d = analyze("8/5q2/8/3k4/8/1B6/8/7K b - - 0 1")
    assert d["skewers"] == [{"color": "white", "attacker": "b3", "front": "d5", "behind": "f7"}]
    assert d["pins"] == []                          # davanti vale di piu': non e' inchiodatura


def test_hanging_vs_defended():
    d = analyze("4k3/8/8/3q4/8/8/8/3RK3 w - - 0 1")
    assert d["hanging"] == {"white": [], "black": ["d5"]}   # Td1 difesa dal re
    assert d["attacked_by_cheaper"]["black"] == ["d5"]
    assert {"kind": "capture_hanging", "squares": ["d5"]} in d["tactical_opportunities"]


def test_outnumbered_f7_in_scholars_mate_setup():
    d = analyze("r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4")
    assert "f7" in d["outnumbered"]["black"]        # Dh5 + Ac4 contro il solo re
    assert d["hanging"]["black"] == []
    assert {"kind": "win_material", "squares": ["f7"]} in d["tactical_opportunities"]
    assert d["hanging"]["white"] == ["e4", "h5"]    # attaccati dal Cf6, non difesi


def test_discovered_attack():
    d = analyze("3qk3/8/8/8/3N4/8/8/3RK3 w - - 0 1")
    assert {"color": "white", "slider": "d1", "blocker": "d4", "target": "d8"} in d["discovered_attacks"]


def test_pawn_structure_and_files():
    d = analyze("4k3/5p1p/8/4P3/8/2P5/P1P5/4K3 w - - 0 1")
    w, b = d["pawns"]["white"], d["pawns"]["black"]
    assert w["doubled"] == ["c2", "c3"]
    assert w["isolated"] == ["a2", "c2", "c3", "e5"]
    assert w["passed"] == ["a2", "c2", "c3"]        # e5 e' fermato dal pedone f7
    assert b["passed"] == ["h7"] and b["isolated"] == ["f7", "h7"]
    assert d["open_files"] == ["b", "d", "g"]
    assert d["half_open_files"] == {"white": ["f", "h"], "black": ["a", "c", "e"]}


def test_king_exposed_without_pawn_shield():
    d = analyze("4k3/8/8/8/8/8/3PPP2/4K3 w - - 0 1")
    assert d["king_exposed"] == {"white": False, "black": True}

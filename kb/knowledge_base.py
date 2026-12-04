"""Interfaccia Python verso la KB Prolog (componente 1).

python-chess serve solo a leggere la posizione (FEN) e a generare le mosse legali:
tutto il ragionamento e' nelle regole di chess_kb.pl.

Uso:  python -m kb.knowledge_base "<FEN>"
"""
import json
import sys
from pathlib import Path

import chess
from pyswip import Prolog

FILES = "abcdefgh"
COLORS = ("white", "black")

prolog = Prolog()
prolog.consult(str(Path(__file__).with_name("chess_kb.pl")))


def to_prolog(square: int) -> str:
    return f"sq({chess.square_file(square) + 1},{chess.square_rank(square) + 1})"


def name(term: str) -> str:
    """'sq(F, R)' (pyswip restituisce i termini composti come stringhe) -> 'e4'."""
    f, r = term[3:-1].split(",")
    return f"{FILES[int(f) - 1]}{int(r)}"


def load_position(fen: str) -> chess.Board:
    """Sostituisce i fatti di base della KB con quelli della posizione data."""
    board = chess.Board(fen)
    for fact in ("piece(_,_,_)", "turn(_)", "legal_move(_,_)"):
        prolog.retractall(fact)
    for square, p in board.piece_map().items():
        color = COLORS[0] if p.color else COLORS[1]
        prolog.assertz(f"piece({color},{chess.piece_name(p.piece_type)},{to_prolog(square)})")
    prolog.assertz(f"turn({COLORS[0] if board.turn else COLORS[1]})")
    for move in board.legal_moves:
        prolog.assertz(f"legal_move({to_prolog(move.from_square)},{to_prolog(move.to_square)})")
    return board


def query(goal: str) -> list[dict]:
    """Interroga la KB sulla posizione caricata (risultati senza duplicati)."""
    seen, out = set(), []
    for sol in prolog.query(goal):
        key = repr(sorted(sol.items()))
        if key not in seen:
            seen.add(key)
            out.append(sol)
    return out


def holds(goal: str) -> bool:
    return bool(list(prolog.query(goal, maxresult=1)))


def squares(goal: str, var: str = "S") -> list[str]:
    return sorted({name(s[var]) for s in query(goal)})


def analyze(fen: str) -> dict:
    """Caratteristiche dedotte dalla KB per la posizione, in formato JSON."""
    load_position(fen)
    per_color = lambda f: {c: f(c) for c in COLORS}
    one = lambda goal: query(goal)[0]["N"]
    return {
        "turn": query("turn(C)")[0]["C"],
        "in_check": per_color(lambda c: holds(f"in_check({c})")),
        "king_under_pressure": per_color(lambda c: holds(f"king_under_pressure({c})")),
        "king_exposed": per_color(lambda c: holds(f"king_exposed({c})")),
        "king_pressure": per_color(lambda c: one(f"king_pressure({c},N)")),
        "hanging": per_color(lambda c: squares(f"hanging({c},_,S)")),
        "attacked_by_cheaper": per_color(lambda c: squares(f"attacked_by_cheaper({c},_,S)")),
        "outnumbered": per_color(lambda c: squares(f"outnumbered({c},_,S)")),
        "double_attacks": [
            {"color": s["C"], "piece": s["T"], "square": name(s["F"]),
             "targets": [name(t) for t in s["Ts"]]}
            for s in query("double_attack(C,T,F,Ts)")
        ],
        "pins": [
            {"color": s["C"], "pinner": name(s["A"]), "pinned": name(s["P"]),
             "behind": name(s["B"]), "absolute": holds(f"piece(_,king,{s['B']})")}
            for s in query("pin(C,A,P,B)")
        ],
        "skewers": [
            {"color": s["C"], "attacker": name(s["A"]), "front": name(s["F"]), "behind": name(s["B"])}
            for s in query("skewer(C,A,F,B)")
        ],
        "discovered_attacks": [
            {"color": s["C"], "slider": name(s["S"]), "blocker": name(s["B"]), "target": name(s["T"])}
            for s in query("discovered_attack(C,S,B,T)")
        ],
        "fork_opportunities": [
            {"piece": s["T"], "from": name(s["F"]), "to": name(s["To"]),
             "targets": [name(t) for t in s["Ts"]]}
            for s in query("fork_opportunity(_,T,F,To,Ts)")
        ],
        "tactical_opportunities": [
            {"kind": s["K"], "squares": [name(t) for t in s["L"]]}
            for s in query("tactical_opportunity(_,K,L)")
        ],
        "pawns": per_color(lambda c: {
            "isolated": squares(f"isolated_pawn({c},S)"),
            "doubled": squares(f"doubled_pawn({c},S)"),
            "passed": squares(f"passed_pawn({c},S)"),
        }),
        "open_files": sorted(FILES[s["F"] - 1] for s in query("open_file(F)")),
        "half_open_files": per_color(
            lambda c: sorted(FILES[s["F"] - 1] for s in query(f"half_open_file({c},F)"))),
        "rooks_on_open_files": per_color(lambda c: squares(f"rook_on_open_file({c},S)")),
        "center_control": per_color(lambda c: one(f"center_control({c},N)")),
        "weak_squares": per_color(lambda c: squares(f"weak_square({c},S)")),
    }


if __name__ == "__main__":
    fen = sys.argv[1] if len(sys.argv) > 1 else chess.STARTING_FEN
    print(json.dumps(analyze(fen), indent=2))

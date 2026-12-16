"""Test di correttezza e benchmark statistico (media ± dev. std.) per il Componente 2."""
from __future__ import annotations

from pathlib import Path
import random
import chess
import numpy as np
import pandas as pd

from engine.board_manager import BoardManager
from engine.engine import ChessEngine

RESULTS = Path(__file__).resolve().parent.parent / "results"


def run_unit_tests() -> None:
    """Verifica i requisiti funzionali del Punto A (FEN, mosse legali, push/pop, scacco/matto/patta)."""
    bm = BoardManager()
    assert len(bm.get_legal_moves()) == 20, "La posizione iniziale deve avere 20 mosse legali"

    bm.apply_move_sequence(["e4", "e5", "Nf3", "Nc6"])
    assert bm.get_move_history_san() == ["e4", "e5", "Nf3", "Nc6"]
    bm.pop_move()
    assert len(bm.get_move_history_san()) == 3

    # Matto del barbiere
    bm.load_fen("r1bqkb1r/pppp1Qpp/2n2n2/4p3/2B1P3/8/PPPP1PPP/RNB1K1NR b KQkq - 0 4")
    status = bm.get_game_status()
    assert status["is_checkmate"] is True and status["winner"] == "white"

    # Stallo (patta)
    bm.load_fen("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1")
    status_draw = bm.get_game_status()
    assert status_draw["is_draw"] is True and status_draw["is_game_over"] is True
    print("[OK] Tutti i test unitari su BoardManager superati.")


def generate_test_positions(n_sets: int = 5, per_set: int = 10, seed: int = 42) -> list[list[str]]:
    """Genera posizioni realistiche di mediogioco tramite partite semi-casuali riproducibili."""
    rng = random.Random(seed)
    sets: list[list[str]] = []
    for _ in range(n_sets):
        fens: list[str] = []
        while len(fens) < per_set:
            b = chess.Board()
            plies = rng.randint(8, 22)
            for _ in range(plies):
                if b.is_game_over():
                    break
                b.push(rng.choice(list(b.legal_moves)))
            if not b.is_game_over():
                fens.append(b.fen())
        sets.append(fens)
    return sets


def run_benchmark(n_sets: int = 5, per_set: int = 10, depth: int = 2) -> None:
    """Confronta configurazioni di ricerca su più insiemi (media ± dev. std.)."""
    RESULTS.mkdir(exist_ok=True)
    position_sets = generate_test_positions(n_sets=n_sets, per_set=per_set)

    # Ogni riga aggiunge un solo fattore alla precedente
    ab_kb_eval = ChessEngine(depth=depth, use_ml=False, use_kb_in_search=False)
    ab_kb_order = ChessEngine(depth=depth, use_ml=False)
    ab_kb_order.searcher.max_extensions = 0
    configs = [
        ("Minimax puro (no pruning)", ChessEngine(depth=depth, use_alpha_beta=False, use_kb=False, use_ml=False)),
        ("+ Alpha-Beta", ChessEngine(depth=depth, use_kb=False, use_ml=False)),
        ("+ KB nella valutazione", ab_kb_eval),
        ("+ KB nell'ordinamento mosse", ab_kb_order),
        ("+ KB nelle estensioni", ChessEngine(depth=depth, use_ml=False)),
        ("+ ML (sistema completo)", ChessEngine(depth=depth)),
    ]

    records: list[dict[str, float | str | int]] = []
    for name, eng in configs:
        for set_idx, fens in enumerate(position_sets):
            nodes, cutoffs, times = [], [], []
            for fen in fens:
                dec = eng.choose_move(fen)
                nodes.append(dec.search_stats["nodes_visited"])
                cutoffs.append(dec.search_stats["alpha_beta_cutoffs"])
                times.append(dec.search_stats["elapsed_ms"])
            records.append({
                "Configurazione": name,
                "Set": set_idx,
                "Nodi medi": float(np.mean(nodes)),
                "Tagli AB medi": float(np.mean(cutoffs)),
                "Tempo medio (ms)": float(np.mean(times)),
            })

    df = pd.DataFrame(records)
    metrics = ["Nodi medi", "Tagli AB medi", "Tempo medio (ms)"]
    summary = df.groupby("Configurazione", sort=False)[metrics].agg(["mean", "std"])

    table = pd.DataFrame(
        {
            m: [f"{summary.loc[idx, (m, 'mean')]:.2f} ± {summary.loc[idx, (m, 'std')]:.2f}" for idx in summary.index]
            for m in metrics
        },
        index=summary.index,
    )
    out_file = RESULTS / "engine_search_benchmark.md"
    out_file.write_text(table.to_markdown())
    print("\n=== Risultati Benchmark Ricerca (media ± dev. std.) ===")
    print(table.to_markdown())


if __name__ == "__main__":
    run_unit_tests()
    run_benchmark(n_sets=5, per_set=10, depth=2)
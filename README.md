# Sistema scacchistico basato su conoscenza (ICon)

Data una posizione, il sistema propone una mossa e spiega perché. Unisce tre componenti:

| Componente | Cartella | Temi del corso | Documentazione |
|---|---|---|---|
| 1. Knowledge Base in Prolog | `knowledge_base/` | logica relazionale, ricorsione, negazione per fallimento (cap. 4–5) | [knowledge_base/README.md](knowledge_base/README.md) |
| 2. Motore di ricerca | `engine/` | ricerca in spazi di stati, euristiche, potatura (cap. 2) | [docs/engine.md](docs/engine.md) |
| 3. Valutazione appresa | `ml/` | apprendimento supervisionato, reti neurali (cap. 7–8) | [docs/ml.md](docs/ml.md) |

```
FEN ──> engine (ricerca) ──foglia──> euristica + KB (fatti dedotti) + ML (stima appresa) ──> mossa + spiegazione
```

## Installazione

Serve [SWI-Prolog](https://www.swi-prolog.org/) (su macOS: `brew install swi-prolog`). Poi:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Uso

```bash
.venv/bin/python main.py "r3k3/8/8/1N6/8/8/8/4K3 w - - 0 1"
```

Il secondo argomento, facoltativo, è la profondità di ricerca (default 2). Il modello ML è già incluso in `models/`.

## Test ed esperimenti

```bash
.venv/bin/python -m unittest tests/test_integration.py knowledge_base/tests/tests_kb.py
```

| Esperimento | Comando | Risultati |
|---|---|---|
| Costo della ricerca | `python -m engine.benchmark` | `results/engine_search_benchmark.md` |
| Contributo di KB e ML alle mosse | `python -m engine.ablation` (*) | `results/engine_ablation.md` |
| Confronto dei modelli, CV annidata | `python -m ml.experiment` (*) | `results/cv_summary.md` |
| Scelta della mossa con il solo modello | `python -m ml.evaluate test` (*) | `results/move_agreement.md` |

(*) Richiedono i dati, da generare con `python -m ml.download` e poi `python -m ml.features`.

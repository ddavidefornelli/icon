# Progetto ICon (Ingegneria della Conoscenza)

Progetto d'esame per l'insegnamento di Ingegneria della Conoscenza (libro di testo: Poole & Mackworth, *Artificial Intelligence*, 3e).

**Prima di proporre idee, scrivere codice o documentazione, leggi le linee guida: [docs/linee_guida.md](docs/linee_guida.md)** e la sintesi del programma (cosa è e non è in programma, capitolo per capitolo): [docs/programma_corso.md](docs/programma_corso.md). Le dispense originali sono `docs/icon1.pdf` (cap. 1) e `docs/2.pdf` … `docs/10.pdf`.

Idea di progetto: un motore scacchistico. Attenzione: la ricerca con avversario (minimax/alfa-beta) NON è nel programma, quindi il motore deve essere il contesto applicativo di un KBS (KB di conoscenza scacchistica + ragionamento + apprendimento), non il fulcro del progetto.

Punti chiave da rispettare sempre:
- Il cuore deve essere un KBS con una KB non banale (regole con vera complessità, ragionamento oltre il pattern matching su fatti espliciti); documentarne rappresentazione, uso e complessità.
- Valutazione: tabelle con media ± dev. standard su più run / CV annidata, mai un singolo run, una matrice di confusione o un classification report.
- Documentazione centrata sulle scelte progettuali (es. come sono stati scelti gli iperparametri); niente definizioni di algoritmi/metriche noti, niente screenshot di codice.
- Evitare progetti centrati su NLP/immagini/recommender o clustering non necessario.
- Budget: circa 25 ore per studente.

## Ambiente

- Virtualenv in `.venv` (Python 3.15): `source .venv/bin/activate`
- Installati: `chess` (python-chess), `torch` (MPS disponibile), `numpy`, `pyswip`, `pytest`; SWI-Prolog via Homebrew (`swipl`).
- Test: `.venv/bin/python -m pytest -q`

## Componente 1 (KB) — responsabilità di questo utente

- Regole in `kb/chess_kb.pl`, interfaccia in `kb/knowledge_base.py` (`analyze(fen) -> dict` per il componente 2), documentazione in `docs/kb.md`.
- Principio: Python fa solo da tramite (python-chess legge la FEN), tutta la conoscenza sta nelle regole Prolog. Codice minimo.
- PySwip restituisce i termini composti come stringhe (`"sq(3, 7)"`): conversione in `name()`.

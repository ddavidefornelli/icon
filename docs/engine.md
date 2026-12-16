# Componente 2 — Chess Engine

## 1. Architettura del modulo

Il package `engine/` implementa il motore di ricerca e valutazione del sistema scacchistico, collegando l'analisi simbolica della Knowledge Base (Componente 1) con la valutazione appresa dal modello di Machine Learning (Componente 3). Il codice è organizzato in moduli distinti:

- `engine/board_manager.py` (`BoardManager`): gestisce lo stato della partita tramite `python-chess`, occupandosi del caricamento delle stringhe FEN, della generazione delle mosse legali, dell'applicazione/annullamento incrementale delle mosse (`push`/`pop`), della cronologia in notazione SAN e del riconoscimento di scacco, scaccomatto e patta (stallo, materiale insufficiente, triplice ripetizione, regola delle 50 mosse).
- `engine/kb_interface.py` (`KBAdapter`): definisce il protocollo di comunicazione verso la Knowledge Base (`analyze(board) -> dict`) e mantiene una cache in memoria indicizzata sulla coppia `(board_fen, turn)` per evitare di ricalcolare gli stessi predicati più volte durante l'esplorazione dell'albero. Di default carica la KB Prolog del Componente 1. Se SWI-Prolog non è installato avvisa e usa un sostituto ridotto in Python (`FallbackSymbolicKB`), che serve anche come riferimento indipendente nei test.
- `engine/evaluator.py` (`HybridEvaluator`): calcola la valutazione statica combinando sei criteri posizionali classici, i predicati inferiti dalla KB e il punteggio restituito dal modulo `ml.evaluate`.
- `engine/search.py` (`AlphaBetaSearcher`): implementa la ricerca Minimax con potatura Alpha-Beta, utilizzando le informazioni della KB sia nell'ordinamento delle mosse sia nelle estensioni tattiche sulla frontiera.
- `engine/engine.py` (`ChessEngine`): coordina la ricerca a partire da una posizione FEN e restituisce l'output condiviso (`EngineDecision`), composto dalla mossa selezionata (UCI e SAN), dalla valutazione in centipawn, dalla variante principale e da una spiegazione testuale dei fattori che hanno guidato la scelta.
- `engine/benchmark.py`: contiene i test unitari su `BoardManager` e gli esperimenti comparativi sulle configurazioni di ricerca.

---

## 2. Integrazione con gli altri componenti

Per mantenere coerenza con il modulo `ml/evaluate.py`, tutte le valutazioni interne usano la stessa convenzione: **valori positivi indicano vantaggio per il Bianco, valori negativi per il Nero**, espressi in **centipawn (cp)**, dove `100 cp` corrispondono al valore di un pedone.

Il flusso di esecuzione per ogni richiesta di analisi segue quattro passaggi:

1. `ChessEngine.choose_move(fen, depth)` inizializza la scacchiera dalla stringa FEN ricevuta.
2. `AlphaBetaSearcher` esplora le mosse legali interrogando `KBAdapter` ai nodi interni per dare priorità alle linee tatticamente critiche.
3. Sui nodi foglia, `HybridEvaluator` somma i termini posizionali e i bonus/malus della KB, combinandoli con la stima in centipawn del Componente 3. Il modello ML (`models/eval_model.joblib`) è incluso nel repository; se manca, il motore avvisa e prosegue con la sola componente euristico-simbolica.
4. Al termine della ricerca viene ricostruita la variante principale e generata la spiegazione testuale scomponendo i contributi principali della posizione raggiunta.

---

## 3. Funzione di valutazione ibrida e calibrazione dei pesi

La valutazione complessiva `V(s)` di una posizione non terminale combina la componente euristico-simbolica `H(s)` e la valutazione appresa `M(s)` tramite media pesata:

    V(s) = (1 - ml_weight) * H(s) + ml_weight * M(s)

A sua volta, `H(s)` aggrega i sei criteri posizionali e i predicati della Knowledge Base:

    H(s) = material * E_mat(s)
         + pst * E_pst(s)
         + mobility * E_mob(s)
         + center_control * E_cen(s)
         + king_safety * E_king(s)
         + pawn_structure * E_pawn(s)
         + E_KB(s)

`ml_weight` e `kb_tactical` sono stati scelti su un insieme di validazione (sezione 5.2). Gli altri pesi in `EvaluationWeights` sono fissati a mano, ragionando sulla scala del pedone (`100 cp`):

| Parametro | Valore | Criterio di scelta |
| :--- | :---: | :--- |
| `PIECE_VALUES` | `P=100, N=320, B=330, R=500, Q=900` | Valori standard in centipawn; l'Alfiere (`330`) è leggermente superiore al Cavallo (`320`) per il maggiore raggio d'azione sulle diagonali aperte. |
| `material` | `1.0` | Mantiene il bilancio materiale come riferimento primario della valutazione, evitando sacrifici posizionali non giustificati. |
| `pst` | `0.8` | Riduce leggermente il peso delle Piece-Square Tables statiche affinché guidino lo sviluppo senza prevalere sulle minacce tattiche. |
| `mobility` | `4.0` | Assegna `4 cp` per ogni mossa legale di differenza tra Bianco e Nero (un vantaggio di `8–12` mosse vale circa `32–48 cp`). |
| `center_control` | `8.0` | Premia il controllo delle case centrali (`d4, e4, d5, e5`, peso `2.0` sugli attacchi e `3.0` sull'occupazione) e del centro esteso (`0.5`). |
| `king_safety` | `15.0` | Bilancia i pedoni di copertura intorno al re (`+1.5` per pedone) contro gli attaccanti avversari nella zona del re (`-2.0` per attacco). |
| `pawn_structure` | `12.0` | Penalizza pedoni doppiati (`-1.5`) e isolati (`-1.2`) rispetto ai pedoni connessi (`+0.8`), traducendo debolezze strutturali in `15–35 cp`. |
| `kb_king_pressure` | `50.0` | Penalità simbolica (mezzo pedone) applicata quando la KB inferisce `king_under_pressure`, spingendo il motore a cercare difese o contrattacchi. |
| `kb_passed_pawn` | `30.0` | Bonus per ciascun pedone passato rilevato dalla KB, incentivandone l'avanzata verso la promozione. |
| `kb_bishop_pair` | `25.0` | Bonus assegnato al possesso della coppia degli alfieri (`0.25` pedoni). |
| `kb_tactical` | `0.0` | Centipawn per punto di `symbolic_score` (pezzi indifesi, forchette, sovraccarichi). Scelto in validazione tra `0, 10, 25, 50`. |
| `ml_weight` | `0.35` | Peso della stima ML rispetto a euristica e KB. Scelto in validazione tra `0.35, 0.7, 1`. |

---

## 4. Uso della Knowledge Base durante la ricerca

La Knowledge Base interviene attivamente durante l'esplorazione dell'albero in `AlphaBetaSearcher` attraverso due meccanismi:

1. **Ordinamento delle mosse guidato dalla KB (`_order_moves`):** oltre alle catture ordinate secondo il criterio MVV-LVA (priorità base `1000`) e alle promozioni (`800`), il motore consulta i fatti della KB sullo stato corrente. Se il re avversario risulta sotto pressione (`king_under_pressure`), le mosse dirette verso le case adiacenti al re nemico ricevono un incremento di priorità (`+350`); analogamente, in presenza di pedoni passati (`passed_pawns`), le spinte di pedone ricevono `+200`. L'effetto misurato sui nodi è nullo (sezione 5.1).
2. **Estensioni tattiche sulla frontiera (`_minimax`):** quando la ricerca raggiunge `depth == 0`, se la KB segnala `king_under_pressure` (oppure il re è sotto scacco), la profondità viene estesa di 1 semimossa (con limite `max_extensions = 1` per garantire la terminazione). Questo accorgimento riduce l'effetto orizzonte nelle posizioni in cui il re è esposto ad attacchi diretti.

---

**Matto più vicino.** Tra due matti forzati si preferisce il più rapido, sommando al punteggio del matto la profondità residua. Senza questo termine tutti i matti valgono uguale e il motore può rimandarli.

---

## 5. Valutazione sperimentale

### 5.1 Costo della ricerca

`engine/benchmark.py`: 5 insiemi da 10 posizioni generate con sequenze casuali riproducibili (8–22 semimosse, `seed = 42`), profondità 2. Ogni riga aggiunge **un solo fattore** alla precedente. Media ± dev. std. tra insiemi.

| Configurazione | Nodi medi | Tagli AB medi | Tempo medio (ms) |
| :--- | :---: | :---: | :---: |
| Minimax puro (no pruning)   | 855.32 ± 165.65 | 0.00 ± 0.00     | 216.11 ± 48.56     |
| + Alpha-Beta                | 107.32 ± 9.67   | 26.06 ± 4.34    | 22.89 ± 1.82       |
| + KB nella valutazione      | 111.32 ± 12.92  | 26.04 ± 4.28    | 63.53 ± 7.92       |
| + KB nell'ordinamento mosse | 111.28 ± 12.90  | 26.04 ± 4.28    | 75.22 ± 10.31      |
| + KB nelle estensioni       | 178.14 ± 50.06  | 30.02 ± 6.08    | 122.87 ± 34.03     |
| + ML (sistema completo)     | 180.68 ± 56.59  | 28.84 ± 5.46    | 184.22 ± 59.02     |

- **La potatura riduce i nodi dell'87%** (da 855 a 107) senza cambiare il valore restituito, come verificato nei test.
- **L'ordinamento guidato dalla KB non riduce i nodi** (111,32 contro 111,28): a profondità 2 l'ordinamento per catture e case centrali basta già.
- **Le estensioni guidate dalla KB costano il 60% di nodi in più**: il loro valore va cercato nella qualità delle mosse, non nel tempo.

### 5.2 Contributo di KB e ML alla qualità delle mosse

`engine/ablation.py`: frazione di posizioni in cui il motore sceglie la mossa migliore di Stockfish. Le posizioni vengono dal database Lichess e sono escluse dall'addestramento del modello ML. 500 servono a scegliere i pesi, altre 2.000 (10 insiemi disgiunti da 200) al confronto.

| Configurazione (profondità 2) | Accordo con Stockfish | p vs sistema completo |
| :--- | :---: | :---: |
| Solo euristica | 0,259 ± 0,037 | 0,0003 |
| Euristica + KB | 0,269 ± 0,025 | 0,004 |
| Euristica + ML | 0,274 ± 0,033 | 0,052 |
| **Euristica + KB + ML** | **0,287 ± 0,029** | — |

Test t appaiato sui 10 insiemi, p corretti con Holm.

- **Il sistema completo è significativamente migliore della sola euristica**, e aggiungere il ML a euristica e KB dà un miglioramento significativo.
- **Il contributo della KB quando il ML è già presente è al limite** (+1,3 punti, p = 0,052): i dati non bastano per affermarlo. Inoltre la KB agisce anche tramite le estensioni, che esplorano più nodi: parte del guadagno può venire dalla maggiore profondità.
- **Il punteggio tattico della KB non aiuta la valutazione.** In validazione l'accordo è 0,322 con peso 0 e con peso 10, poi cala (0,298 con 25; 0,278 con 50); a parità si è tenuto il valore più semplice. Una forchetta o un pezzo indifeso contano in modo diverso a seconda di chi muove e delle ricatture, che il punteggio non considera. Questi concetti restano usati nella spiegazione della mossa.
- **Limiti**: `ml_weight = 0,35` è al bordo della griglia e pareggia con 0,7; valori più bassi non sono stati provati. L'accordo con la mossa di Stockfish conta come errore anche una mossa quasi equivalente.

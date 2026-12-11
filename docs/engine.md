# Componente 2 — Chess Engine

## 1. Architettura del modulo

Il package `engine/` implementa il motore di ricerca e valutazione del sistema scacchistico, collegando l'analisi simbolica della Knowledge Base (Componente 1) con la valutazione appresa dal modello di Machine Learning (Componente 3). Il codice è organizzato in moduli distinti:

- `engine/board_manager.py` (`BoardManager`): gestisce lo stato della partita tramite `python-chess`, occupandosi del caricamento delle stringhe FEN, della generazione delle mosse legali, dell'applicazione/annullamento incrementale delle mosse (`push`/`pop`), della cronologia in notazione SAN e del riconoscimento di scacco, scaccomatto e patta (stallo, materiale insufficiente, triplice ripetizione, regola delle 50 mosse).
- `engine/kb_interface.py` (`KBAdapter`): definisce il protocollo di comunicazione verso la Knowledge Base (`analyze(board) -> dict`) e mantiene una cache in memoria indicizzata sulla coppia `(board_fen, turn)` per evitare di ricalcolare gli stessi predicati più volte durante l'esplorazione dell'albero. Include inoltre un analizzatore simbolico di fallback (`FallbackSymbolicKB`) per eseguire test indipendenti dal modulo esterno.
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
3. Sui nodi foglia, `HybridEvaluator` somma i termini posizionali e i bonus/malus della KB, combinandoli con la stima in centipawn del Componente 3. Il modello ML (`data/eval_model.joblib`) viene caricato dinamicamente se presente su disco; in caso contrario il motore prosegue utilizzando la sola componente euristico-simbolica.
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

I valori dei pesi in `EvaluationWeights` sono stati calibrati rispetto alla scala del pedone (`100 cp`):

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
| `ml_weight` | `0.35` | Bilancia la stima statistica del modello ML (`35%`) con il calcolo tattico deterministico e le regole simboliche della KB (`65%`). |

---

## 4. Uso della Knowledge Base durante la ricerca

La Knowledge Base interviene attivamente durante l'esplorazione dell'albero in `AlphaBetaSearcher` attraverso due meccanismi:

1. **Ordinamento delle mosse guidato dalla KB (`_order_moves`):** oltre alle catture ordinate secondo il criterio MVV-LVA (priorità base `1000`) e alle promozioni (`800`), il motore consulta i fatti della KB sullo stato corrente. Se il re avversario risulta sotto pressione (`king_under_pressure`), le mosse dirette verso le case adiacenti al re nemico ricevono un incremento di priorità (`+350`); analogamente, in presenza di pedoni passati (`passed_pawns`), le spinte di pedone ricevono `+200`. Esaminare per prime le mosse più incisive anticipa i tagli Alpha-Beta.
2. **Estensioni tattiche sulla frontiera (`_minimax`):** quando la ricerca raggiunge `depth == 0`, se la KB segnala `king_under_pressure` (oppure il re è sotto scacco), la profondità viene estesa di 1 semimossa (con limite `max_extensions = 1` per garantire la terminazione). Questo accorgimento riduce l'effetto orizzonte nelle posizioni in cui il re è esposto ad attacchi diretti.

---

## 5. Valutazione sperimentale

Lo script `engine/benchmark.py` valuta l'impatto della potatura Alpha-Beta e dell'integrazione KB su **5 insiemi indipendenti da 10 posizioni di mediogioco** ciascuno (50 posizioni totali generate con sequenze riproducibili tra 8 e 22 semimosse, `seed = 42`, profondità nominale `depth = 2`).

Sono state confrontate tre configurazioni:

- **Minimax puro (no pruning):** esplorazione completa senza tagli Alpha-Beta né guida KB.
- **Minimax + Alpha-Beta (base):** attivazione della potatura Alpha-Beta con solo ordinamento posizionale e catture.
- **Minimax + Alpha-Beta + KB Search:** configurazione completa con ordinamento guidato dalla KB, estensioni tattiche e valutazione ibrida.

### Risultati su 5 set di posizioni (media ± deviazione standard)

| Configurazione | Nodi medi | Tagli AB medi | Tempo medio (ms) |
| :--- | :---: | :---: | :---: |
| Minimax puro (no pruning) | 855.32 ± 165.65 | 0.00 ± 0.00 | 656.61 ± 227.29 |
| Minimax + Alpha-Beta (base) | 111.32 ± 12.92 | 26.04 ± 4.28 | 65.38 ± 6.84 |
| Minimax + Alpha-Beta + KB Search | 178.14 ± 50.06 | 30.02 ± 6.08 | 116.64 ± 35.58 |

### Osservazioni

- **Riduzione dei nodi esplorati:** la potatura Alpha-Beta riduce i nodi medi visitati dell'87.0% (da `855.32` a `111.32`) e il tempo medio per mossa del 90.0% (da `656.61 ms` a `65.38 ms`) rispetto al Minimax puro, mantenendo invariato il valore di valutazione restituito.
- **Impatto della KB nella ricerca:** l'ordinamento guidato dai predicati della KB incrementa il numero medio di tagli Alpha-Beta del 15.3% (da `26.04 ± 4.28` a `30.02 ± 6.08`), dimostrando che le mosse critiche vengono individuate prima. L'aumento controllato dei nodi medi (`178.14 ± 50.06`) e della deviazione standard rispetto alla versione base riflette l'attivazione selettiva delle estensioni tattiche nelle sole posizioni in cui il re è sotto pressione.git add docs/engine.md engine/ results/engine_search_benchmark.md
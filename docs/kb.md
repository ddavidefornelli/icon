# Componente 1 — Knowledge Base scacchistica

File: [`kb/chess_kb.pl`](../kb/chess_kb.pl) (regole), [`kb/knowledge_base.py`](../kb/knowledge_base.py) (interfaccia Python), [`tests/test_kb.py`](../tests/test_kb.py) (test).
Temi del corso: rappresentazione relazionale e Datalog/Prolog (cap. 5), clausole definite e procedura top-down, negazione per fallimento e assunzione di conoscenza completa (cap. 4.7).

## Scelte di rappresentazione

- **Linguaggio**: Prolog (SWI-Prolog) richiamato da Python tramite PySwip. Le regole restano dichiarative e leggibili, mentre l'inferenza è la risoluzione SLD di Prolog. Python non contiene logica scacchistica: python-chess serve solo a leggere la FEN e a generare le mosse legali.
- **Fatti di base minimi**: per ogni posizione si asseriscono solo `piece(Colore, Tipo, sq(Colonna, Traversa))`, `turn(Colore)` e `legal_move(Da, A)`. Attacchi, difese e motivi tattici **non** vengono passati come fatti: sono tutti dedotti. È la differenza rispetto a una "KB usata come DB", segnalata come da evitare nelle linee guida.
- **Case come coppie di interi** `sq(F,R)` con F, R in 1..8, così le regole geometriche usano l'aritmetica e non tabelle di adiacenza. Le direzioni sono termini `d(DF,DR)`.
- **Assunzione di conoscenza completa**: ciò che non è asserito è falso. Una casa è vuota se non è provabile che sia occupata (`empty(S) :- \+ occupied(S)`). Lo stesso schema si usa per "non difeso", "pedone isolato", "pedone passato", "colonna aperta".

## Struttura a livelli

Ogni livello usa solo i predicati dei livelli inferiori:

| Livello | Predicati principali | Meccanismi |
|---|---|---|
| 0 Geometria | `step/3`, `ray/3`, `empty/1` | aritmetica; **ricorsione** (`ray` scorre la linea fino al primo pezzo); NAF |
| 1 Controllo | `controls/4`, `attacks/3`, `attacked/2` | una clausola per tipo di movimento (pezzi a lunga gittata, cavallo, re, pedone) |
| 2 Attacco/difesa | `defended/1`, `hanging/3`, `attacked_by_cheaper/3`, `outnumbered/3`, `worth_attacking/3` | NAF; conteggi (`aggregate_all`) per confrontare attaccanti e difensori |
| 3 Tattica | `double_attack/4`, `pin/4`, `absolute_pin/4`, `skewer/4`, `discovered_attack/4` | concatenazione di due `ray` sulla stessa direzione; confronto di valori |
| 3 Re | `in_check/1`, `king_pressure/2`, `pawn_shield/2`, `king_exposed/1`, `king_under_pressure/1` | conteggi con soglia |
| 3 Pedoni | `isolated_pawn/2`, `doubled_pawn/2`, `passed_pawn/2` | NAF con condizioni relative al colore (`ahead/3`) |
| 3 Strategia | `open_file/1`, `half_open_file/2`, `rook_on_open_file/2`, `center_control/2`, `hole/2`, `weak_square/2` | NAF; conteggi |
| 4 Opportunità | `fork_opportunity/5`, `tactical_opportunity/3` | **ragionamento ipotetico**: le conseguenze di una mossa legale si valutano senza eseguirla |

**Dimensioni**: 47 predicati e 86 clausole (fatti di dominio inclusi, fatti di posizione esclusi). La catena di deduzione più lunga è `tactical_opportunity → fork_opportunity → worth_attacking → defended → attacked → attacks → controls → ray → empty → occupied`: 10 livelli di predicati, più la ricorsione di `ray`, profonda fino a 7 passi.

**Costo**: `ray` costa O(7) per direzione, quindi `attacks` di un pezzo costa al massimo 8 direzioni × 7 passi. I predicati con conteggio (`outnumbered`, `king_pressure`) ricalcolano gli attacchi di tutti i pezzi: O(pezzi × 56) per casa interrogata. L'analisi completa di una posizione di mediogioco richiede circa **3 ms** (media di 10 esecuzioni su 3 posizioni), un costo trascurabile se il componente 2 la usa sui nodi di ricerca.

## Decisioni di progetto (valori e soglie)

- **Valori dei pezzi** 1/3/3/5/9, i valori convenzionali. Al re si assegna 100, così è sempre il bersaglio di valore maggiore (inchiodature assolute, infilate al re).
- **Bersaglio valido** (`worth_attacking`): il re, un pezzo che vale più dell'attaccante, oppure un pezzo non difeso. Senza questa condizione, ogni pezzo che tocca due pezzi difesi di valore minore verrebbe segnalato come "forchetta".
- **`king_under_pressure`**: scacco, oppure almeno 3 delle 9 case della zona del re controllate dall'avversario. **`king_exposed`**: meno di 2 pedoni propri nelle due traverse davanti al re. Sono soglie fissate a priori: sono parametri da tarare in fase di valutazione, insieme al componente che usa queste informazioni.
- **Casa debole**: casa nella propria metà campo (traverse 3–4 per il bianco, 5–6 per il nero) che nessun proprio pedone potrà più attaccare e che l'avversario già controlla.

## Limiti noti (scelti per semplicità)

- I conteggi di attacchi e difese non considerano i **raggi X** (pezzi allineati dietro un altro) né le inchiodature dei difensori.
- `fork_opportunity` calcola gli attacchi dalla casa d'arrivo sulla scacchiera **attuale**: la casa lasciata libera dal pezzo che si muove non viene considerata. L'errore va in una sola direzione: si può perdere qualche forchetta, ma non se ne inventano.
- Le forchette di pedone e di re non sono considerate come opportunità.

## Esempi di interrogazioni

Da Python, dopo `load_position(fen)` con `query(...)`, oppure direttamente in `swipl` dopo aver asserito i fatti:

```prolog
?- hanging(black, T, S).                 % pezzi neri attaccati e non difesi
?- pin(white, Pinner, Pinned, Behind).   % inchiodature create dal bianco
?- fork_opportunity(white, T, From, To, Targets).
?- tactical_opportunity(C, Kind, Squares).
?- king_pressure(black, N).
```

Per avere tutte le caratteristiche in formato JSON (interfaccia verso il componente 2):

```bash
.venv/bin/python -m kb.knowledge_base "r3k3/8/8/1N6/8/8/8/4K3 w - - 0 1"
```

## Verifica

`tests/test_kb.py` contiene 10 test, ciascuno su una posizione costruita a mano per esercitare un concetto preciso: forchetta presente e futura, inchiodatura assoluta, infilata, pezzo indifeso o difeso, superiorità di attaccanti su f7, attacco di scoperta, struttura pedonale, colonne, scudo del re. Comprendono anche casi negativi (posizione iniziale "tranquilla", forchetta non proposta se la casa d'arrivo è controllata).

```bash
.venv/bin/python -m pytest -q
```

Una valutazione quantitativa (precisione e richiamo dei motivi riconosciuti sui temi etichettati del database di puzzle Lichess, media ± dev. std. su più campioni) è il passo successivo naturale.

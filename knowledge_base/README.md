
# Knowledge Base - Knowledge-Based Chess Engine

## 1. Descrizione

Questo modulo implementa il componente simbolico del Knowledge-Based Chess Engine.

La Knowledge Base utilizza SWI-Prolog per rappresentare informazioni relative alle posizioni scacchistiche e applicare regole di inferenza.

L'interfaccia Python consente di integrare il ragionamento simbolico con il motore scacchistico.

## 2. Architettura

Il componente è organizzato in quattro file:

- `facts.pl`: rappresentazione dei fatti relativi alla posizione.
- `geometry.pl`: movimento dei pezzi e deduzione di attacchi e difese.
- `rules.pl`: regole logiche per dedurre informazioni strategiche.
- `kb_interface.py`: interfaccia Python-Prolog e valutazione simbolica.

La libreria `python-chess` viene utilizzata solo per interpretare le posizioni FEN: attacchi e difese sono dedotti da Prolog.

## 3. Rappresentazione della conoscenza

La Knowledge Base utilizza i seguenti predicati principali:

| Predicato | Significato |
|---|---|
| `piece/3` | Colore, tipo e casella di un pezzo |
| `side_to_move/1` | Colore del giocatore di turno |
| `attacks/3` | Relazione di attacco tra due caselle |
| `defends/3` | Relazione di difesa tra due caselle |
| `controlled/2` | Casella, anche vuota, controllata da un colore |

Esempio:

```prolog
piece(white, rook, e2).
attacks(black, a4, e4).
defends(white, e2, e4).
```

Per ogni posizione Python asserisce solo `piece/3` e il turno. `attacks/3`, `defends/3` e `controlled/2` sono **dedotti**: `controls/3` combina le mosse dei pezzi con `ray/4`, definita ricorsivamente, che percorre una linea finché la casa successiva è vuota (negazione per fallimento).

**Scelta: deduzione in avanti una volta per posizione.** Queste relazioni compaiono in quasi tutte le regole. Ricavarle all'indietro a ogni interrogazione ripeterebbe lo stesso calcolo; `derive_relations/0` le calcola quindi una sola volta al caricamento (bottom-up), mentre i concetti di alto livello restano dedotti su richiesta (top-down, risoluzione SLD).

## 4. Regole di inferenza

La Knowledge Base implementa le seguenti capacità:

### 4.1 Pezzi attaccati

Individua i pezzi che risultano attaccati da un avversario.

### 4.2 Pezzi indifesi

Identifica i pezzi attaccati che non presentano difensori registrati.

### 4.3 Sicurezza del re

Verifica se il re di un determinato colore si trova su una casella attaccata dall'avversario.

### 4.4 Pezzi sovraccarichi

Individua un pezzo che rappresenta l'unico difensore registrato di almeno due pezzi amici distinti, entrambi attaccati dall'avversario.

La regola utilizza la negazione per fallimento di Prolog per verificare l'assenza di altri difensori.

### 4.5 Forchette

Riconosce un pezzo che attacca contemporaneamente almeno due pezzi avversari.

### 4.6 Pressione sul re

Il re è sotto pressione se è sotto scacco, oppure se l'avversario esercita almeno 3 controlli sulle case della zona del re (la sua casa e quelle adiacenti, anche vuote). La soglia 3 è fissata a priori.

### 4.7 Pedoni passati e coppia degli alfieri

Un pedone è passato se non è dimostrabile che un pedone avversario, sulla stessa colonna o su una adiacente, gli stia davanti.

### 4.8 Complessità

29 predicati, 35 regole e 12 fatti di dominio (direzioni, colori), più la tabella delle 64 case.

La catena più lunga è `king_under_pressure → king_pressure → controlled → controls → ray → step → square`, con `ray` ricorsiva fino a 7 passi. Un pezzo a lunga gittata percorre al massimo 8 direzioni, quindi il caricamento è lineare nel numero di pezzi. Le regole più costose confrontano coppie di relazioni: `fork_attack` è quadratica negli attacchi di un pezzo, `candidate_overloaded_defender` nelle difese. Un'analisi completa richiede in media 0,54 ms (2.380 posizioni), compatibile con l'uso a ogni nodo della ricerca.

## 5. Conversione delle posizioni FEN

Il metodo `load_fen()` utilizza `python-chess` per:

1. Interpretare la posizione FEN.
2. Estrarre i pezzi presenti sulla scacchiera.
3. Registrare il colore di turno.
4. Trasferire pezzi e turno nella Knowledge Base Prolog, che ne deduce attacchi e difese.

## 6. Valutazione simbolica

Il metodo `evaluate_symbolic_position()` aggrega le inferenze in un punteggio euristico.

I pesi iniziali sono configurabili:

| Situazione | Peso iniziale |
|---|---:|
| Pedone indifeso avversario | +1 |
| Cavallo o alfiere indifeso avversario | +3 |
| Torre indifesa avversaria | +5 |
| Regina indifesa avversaria | +9 |
| Forchetta | +2 |
| Difensore sovraccarico | +2 |
| Re avversario sotto scacco | +4 |

I contributi vengono invertiti quando le situazioni riguardano il colore analizzato.

Il punteggio è euristico e non rappresenta una valutazione in centipawn.

## 7. Interfaccia Python

La classe principale è `KnowledgeBase`.

Metodo principale per il gruppo:

```python
from knowledge_base.kb_interface import KnowledgeBase

kb = KnowledgeBase()

result = kb.analyze_fen(
    fen="FEN_DELLA_POSIZIONE",
    perspective="white"
)

print(result["symbolic_score"])
print(result["breakdown"])
```

Il metodo restituisce:

- FEN normalizzata.
- Numero di pezzi.
- Colore di turno.
- Prospettiva di valutazione.
- Punteggio simbolico.
- Dettaglio dei contributi.

Per il motore (Componente 2) il metodo è `analyze(board)`, che restituisce i concetti dedotti per entrambi i colori (`white_passed_pawns`, `black_king_under_pressure`, `white_forks`, ...) e `symbolic_score` dal punto di vista del Bianco.

## 8. Dipendenze

- Python
- SWI-Prolog
- PySwip
- python-chess

## 9. Test

I test automatici si trovano in:

```text
knowledge_base/tests/tests_kb.py
```

Per eseguirli dalla cartella principale del progetto:

```powershell
python -m unittest discover -s knowledge_base/tests -v
```

La suite comprende nove test relativi a:

- Pezzi indifesi.
- Sicurezza del re.
- Forchette.
- Pezzi sovraccarichi.
- Presenza di un secondo difensore.
- Posizione iniziale.
- Pesi configurabili.
- Gestione di prospettive non valide.
- Isolamento tra posizioni caricate in sequenza.

In `tests/test_integration.py` attacchi, difese, pressione sul re e pedoni passati dedotti da Prolog sono confrontati con un calcolo indipendente in Python su posizioni casuali.

## 10. Limiti attuali

Il riconoscimento delle situazioni strategiche si basa su relazioni geometriche e regole simboliche semplificate.

In particolare:

- Una forchetta riconosciuta non implica necessariamente un vantaggio tattico.
- Un pezzo indifeso non è automaticamente catturabile.
- Il riconoscimento del sovraccarico non valuta tutte le possibili risposte tattiche.
- Il punteggio simbolico non è in centipawn: il motore lo converte con il peso `kb_tactical`, scelto su un insieme di validazione (vedi `docs/engine.md`).

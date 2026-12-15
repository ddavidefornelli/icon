
# Knowledge Base - Knowledge-Based Chess Engine

## 1. Descrizione

Questo modulo implementa il componente simbolico del Knowledge-Based Chess Engine.

La Knowledge Base utilizza SWI-Prolog per rappresentare informazioni relative alle posizioni scacchistiche e applicare regole di inferenza.

L'interfaccia Python consente di integrare il ragionamento simbolico con il motore scacchistico.

## 2. Architettura

Il componente è organizzato in tre livelli:

- `facts.pl`: rappresentazione dei fatti relativi alla posizione.
- `rules.pl`: regole logiche per dedurre informazioni strategiche.
- `kb_interface.py`: interfaccia Python-Prolog e valutazione simbolica.

La libreria `python-chess` viene utilizzata per interpretare le posizioni FEN e ricavare le relazioni geometriche di attacco e difesa.

## 3. Rappresentazione della conoscenza

La Knowledge Base utilizza i seguenti predicati principali:

| Predicato | Significato |
|---|---|
| `piece/3` | Colore, tipo e casella di un pezzo |
| `side_to_move/1` | Colore del giocatore di turno |
| `attacks/3` | Relazione di attacco tra due caselle |
| `defends/3` | Relazione di difesa tra due caselle |

Esempio:

```prolog
piece(white, rook, e2).
attacks(black, a4, e4).
defends(white, e2, e4).
```

Le informazioni vengono aggiornate quando viene caricata una nuova posizione.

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

## 5. Conversione delle posizioni FEN

Il metodo `load_fen()` utilizza `python-chess` per:

1. Interpretare la posizione FEN.
2. Estrarre i pezzi presenti sulla scacchiera.
3. Registrare il colore di turno.
4. Ricavare le relazioni geometriche di attacco e difesa.
5. Trasferire le informazioni nella Knowledge Base Prolog.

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

## 8. Dipendenze

- Python
- SWI-Prolog
- PySwip
- python-chess

## 9. Test

I test automatici si trovano in:

```text
tests/test_kb.py
```

Per eseguirli dalla cartella principale del progetto:

```powershell
python -m unittest discover -s knowledge_base/tests -v
```

La suite attualmente comprende otto test relativi a:

- Pezzi indifesi.
- Sicurezza del re.
- Forchette.
- Pezzi sovraccarichi.
- Presenza di un secondo difensore.
- Posizione iniziale.
- Pesi configurabili.
- Gestione di prospettive non valide.

## 10. Limiti attuali

Il riconoscimento delle situazioni strategiche si basa su relazioni geometriche e regole simboliche semplificate.

In particolare:

- Una forchetta riconosciuta non implica necessariamente un vantaggio tattico.
- Un pezzo indifeso non è automaticamente catturabile.
- Il riconoscimento del sovraccarico non valuta tutte le possibili risposte tattiche.
- Il punteggio simbolico deve essere calibrato rispetto alla funzione euristica del motore.

Questi aspetti saranno approfonditi durante l'integrazione e la valutazione sperimentale del sistema.

# Componente 3 — Apprendimento della valutazione delle posizioni

File: [`ml/download.py`](../ml/download.py) (dati), [`ml/features.py`](../ml/features.py) (dataset e feature), [`ml/models.py`](../ml/models.py) (rete neurale), [`ml/experiment.py`](../ml/experiment.py) (CV annidata), [`ml/evaluate.py`](../ml/evaluate.py) (modello finale e integrazione).
Temi del corso: apprendimento supervisionato e regressione (cap. 7.2–7.3), sovradattamento, regolarizzazione e validazione incrociata (cap. 7.4), ensemble/boosting (cap. 7.5), reti neurali feed-forward e feature learning contro feature engineering (cap. 8).

## Problema

Imparare una funzione di valutazione `posizione → probabilità di vittoria del bianco`, da usare nel motore (componente 2) al posto o accanto a una valutazione scritta a mano.

## Dati

- **Fonte**: database pubblico di valutazioni di Lichess (https://database.lichess.org/#evals): posizioni analizzate da Stockfish ad alta profondità (mediana 28 semimosse).
- **Campionamento**: il file completo pesa 22,5 GB. Se ne leggono in streaming le prime 1.000.000 di posizioni (`python -m ml.download`). Il campione è stato controllato prima dell'uso: nessuna posizione duplicata, tratto al bianco nel 52% dei casi, numero di pezzi da 4 a 32 (mediana 24), statistiche stabili tra i quattro blocchi da 250.000 righe. L'inizio del file non è quindi sbilanciato.
- **Dataset di addestramento**: 100.000 posizioni estratte a caso (seme fisso) dal milione. La dimensione è un compromesso tra stabilità delle stime e tempo della CV annidata, che richiede circa 70 addestramenti per configurazione.

### Target: probabilità invece di centipawn

Stockfish restituisce centipawn (cp) oppure "matto in N" (18% del campione). I cp non sono limitati: nelle posizioni già vinte valgono +1500 o più e dominerebbero l'errore quadratico. Si usa quindi la trasformazione di Lichess

  p = 1 / (1 + e^(−0,00368208 · cp)),  con matto del bianco → 1 e matto del nero → 0,

che porta tutto in [0, 1] e rende confrontabili posizioni equilibrate e posizioni decise. Per questo la rete neurale ha uscita sigmoide e viene addestrata con l'entropia incrociata.

## Feature: conoscenza di dominio contro scacchiera grezza

- **A, conoscenza di dominio** (32 valori, `features_a`). Per ciascun colore: numero di pedoni, cavalli, alfieri, torri, donne; pedoni doppiati, isolati e passati; mobilità (mosse legali); attacchi alle 4 case centrali; attacchi alla zona del re; pedoni a protezione del re; pezzo in presa; coppia degli alfieri. Più: differenza di materiale, fase di gioco (materiale non pedonale), tratto, scacco.
- **C, scacchiera grezza** (769 valori 0/1, `features_c`): 12 tipi di pezzo × 64 case, più il tratto. Il modello deve imparare da solo le feature (cap. 8.1).
- **A+C**: concatenazione delle due.

**Iterazione di feature engineering.** Nella prima versione la feature "pezzi in presa" contava i pezzi indifesi senza guardarne il valore. L'importanza per permutazione la poneva al 9° posto e nella scelta delle mosse il modello superava appena la baseline sul materiale (19,4% contro 19,0%). Nella versione attuale vale il materiale che si rischia di perdere: il valore del pezzo se non è difeso, oppure la differenza di valore se è attaccato da un pezzo che vale meno. Con questa modifica l'accordo con Stockfish è salito al 22,5% (sezione "Contributo al motore").

## Modelli e scelta degli iperparametri

| Modello | Feature | Iperparametri provati (ciclo interno) |
|---|---|---|
| Baseline: media del training | — | — |
| Ridge sulla sola differenza di materiale | 1 feature | α = 1 |
| Ridge | A (standardizzate) | α ∈ {0,1; 10; 1000} |
| Gradient boosting (HistGradientBoosting) | A | learning rate ∈ {0,05; 0,1}, foglie max ∈ {31; 63} |
| Ridge | C | α ∈ {1; 100; 1000} |
| MLP PyTorch (2 strati nascosti, h e h/4) | C | h ∈ {128; 512} |
| MLP PyTorch | A+C (standardizzate) | h ∈ {128; 512} |

Valori fissati e non cercati, per contenere i tempi: MLP con 10 epoche, Adam con lr = 10⁻³, batch 512; gradient boosting con i restanti parametri ai valori di default di scikit-learn. Gli iperparametri scelti fold per fold sono salvati in `results/cv_params.csv`.

## Protocollo di valutazione

- **CV annidata**. Ciclo esterno: 5 fold ripetuti 2 volte con semi diversi, quindi 10 stime per configurazione. Ciclo interno: GridSearchCV a 3 fold sul solo training esterno, ottimizzando il MAE. Il test esterno non viene mai usato per scegliere gli iperparametri.
- **Metriche**:
  - **MAE** sulla probabilità: errore medio in "punti percentuali di vittoria";
  - **RMSE**: penalizza di più gli errori grandi;
  - **Accordo sul vantaggio**: frazione di posizioni in cui modello e Stockfish concordano su chi sta meglio (p > 0,5).
- **Significatività**: test t con varianza corretta di Nadeau & Bengio (2003), adatto a stime da CV ripetuta in cui i training set si sovrappongono. Confronta il modello migliore con ciascuno degli altri sul MAE.

Comando: `python -m ml.experiment`. Le uscite vanno in `results/`.

## Risultati della CV annidata

100.000 posizioni, 10 stime per riga (5 fold × 2 ripetizioni), media ± dev. std. L'ultima colonna riporta il p-value del test t corretto sul MAE contro il modello migliore.

| Modello | Feature | MAE ↓ | RMSE ↓ | Accordo sul vantaggio ↑ | p (MAE vs MLP A+C) |
|---|---|---|---|---|---|
| Baseline (media) | — | 0,1963 ± 0,0010 | 0,2582 ± 0,0012 | 0,603 ± 0,003 | 7·10⁻¹⁵ |
| Ridge | solo materiale | 0,1510 ± 0,0010 | 0,2145 ± 0,0009 | 0,634 ± 0,004 | 2·10⁻¹² |
| Ridge | A dominio | 0,1314 ± 0,0007 | 0,1858 ± 0,0009 | 0,687 ± 0,003 | 6·10⁻¹¹ |
| Gradient boosting | A dominio | 0,1040 ± 0,0006 | **0,1609 ± 0,0009** | 0,722 ± 0,003 | 2·10⁻⁴ |
| Ridge | C grezza | 0,1303 ± 0,0009 | 0,1874 ± 0,0014 | 0,690 ± 0,003 | 6·10⁻¹¹ |
| MLP | C grezza | 0,1068 ± 0,0013 | 0,1746 ± 0,0020 | 0,729 ± 0,003 | 7·10⁻⁶ |
| **MLP** | **A+C** | **0,0985 ± 0,0013** | 0,1643 ± 0,0023 | **0,741 ± 0,005** | — |

**Conclusioni**

1. **Tutti i modelli battono nettamente le baseline.** Il solo materiale spiega già una parte importante (MAE da 0,196 a 0,151); le altre feature di dominio la riducono ancora di un terzo.
2. **La conoscenza di dominio aiuta anche la rete neurale.** Con la sola scacchiera grezza (C) l'MLP arriva a 0,107; aggiungendo le 32 feature di A (A+C) scende a 0,0985, la differenza più netta tra configurazioni vicine. La rete da sola non ricava in 10 epoche concetti come mobilità o pezzi in presa.
3. **Modelli lineari contro non lineari.** Con le stesse feature A, il gradient boosting riduce il MAE del 21% rispetto a Ridge: la valutazione dipende da interazioni (per esempio, il peso di un pedone passato cambia con la fase di gioco) che un modello lineare non rappresenta.
4. **MAE e RMSE non premiano lo stesso modello.** L'MLP A+C ha l'errore medio più basso, il gradient boosting il RMSE più basso: l'MLP sbaglia di poco più spesso, ma con qualche errore grande in più. Per l'integrazione si è scelto il gradient boosting, che è anche più semplice da usare nel motore e non richiede il vettore da 769 valori.

**Iperparametri scelti** (`results/cv_params.csv`). Gradient boosting: lr = 0,1 e 63 foglie in 10 fold su 10. MLP: h = 512 in 10 fold su 10, sia su C sia su A+C. Ridge su C: α = 1 in 10 fold su 10. Ridge su A: α = 1000 in 7 fold su 10 e α = 10 in 3. In quattro casi su cinque il valore scelto è **al bordo della griglia**: modelli più capaci o meno regolarizzati potrebbero migliorare ancora, e le griglie andrebbero estese. È il limite principale dell'esperimento attuale, legato al tempo di calcolo (circa 40 minuti per l'intera CV annidata).

## Contributo al motore: scelta della mossa

Un errore medio basso non garantisce una buona valutazione *per giocare*, perché conta l'ordine relativo tra le posizioni raggiungibili. Test: per ogni posizione si sceglie la mossa che porta alla posizione valutata meglio, guardando una sola semimossa avanti (il matto ha sempre la precedenza), e si misura quante volte coincide con la mossa migliore di Stockfish. Le posizioni sono **escluse dal dataset di addestramento**: 10 insiemi disgiunti da 500. Il "solo materiale" sceglie a caso tra le mosse a pari punteggio.

| Metodo | Accordo con Stockfish (media ± dev. std., 10 × 500 posizioni) | p (t appaiato vs modello) |
|---|---|---|
| Mossa casuale | 0,080 ± 0,012 | 1,7·10⁻⁹ |
| Solo materiale | 0,190 ± 0,021 | 0,0023 |
| **Modello appreso** (gradient boosting su A) | **0,225 ± 0,019** | — |

Comandi: `python -m ml.evaluate train`, poi `python -m ml.evaluate test`.

**Lettura**: il modello migliora in modo significativo la scelta della mossa rispetto al conteggio del materiale. Il valore assoluto resta basso, perché una valutazione statica guardata a una sola semimossa non vede le ricatture: il risultato motiva l'uso del modello *dentro* la ricerca del componente 2, non al suo posto.

## Integrazione con il componente 2

```python
from ml.evaluate import evaluate, best_move
evaluate(fen)       # {"win_prob": 0.54, "cp": 45}, dal punto di vista del bianco
best_move(board)    # mossa scelta guardando una semimossa avanti con il modello
```

`cp` è la probabilità riconvertita in centipawn con l'inversa della formula di Lichess, così il motore può usarla come una valutazione classica. Il modello finale è un gradient boosting sulle feature A, addestrato su tutte le 100.000 posizioni con gli iperparametri scelti da una GridSearchCV a 3 fold (`models/eval_model.joblib`, incluso nel repository). Costo: circa 0,15 ms per le feature e 0,23 ms per la predizione. La predizione usa un solo thread: con il parallelismo di default, su una posizione alla volta, richiedeva 1,5 ms.

## Sviluppi

- Aggiungere al gruppo A le feature dedotte dalla KB del componente 1 e misurare con lo stesso protocollo se migliorano MAE e scelta della mossa (confronto A contro A+KB).
- Migliorare l'integrazione nella ricerca: a profondità 2, con euristica e KB, il modello porta l'accordo con Stockfish da 0,269 a 0,287 (p = 0,004; dettagli in `docs/engine.md`, sezione 5.2).

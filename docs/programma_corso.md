# Base di memoria: programma del corso ICon (dispense 2026)

Sintesi ragionata delle dispense in `docs/` (`icon1.pdf` = cap. 1, `N.pdf` = cap. N).
Testi di riferimento: Poole & Mackworth, *Artificial Intelligence* 3e [PM23] e Russell & Norvig [RN20].
Codice di supporto: AIPython (https://artint.info/AIPython/) e AIspace.

Serve a due cose: (1) sapere quali temi sono "in programma" e quindi spendibili nel progetto; (2) ritrovare in fretta il capitolo giusto per citarlo nella documentazione.

## Mappa dei capitoli

| Cap. | File | Tema | Contenuti chiave (spendibili nel progetto) | Strumenti indicati |
|---|---|---|---|---|
| 1 | icon1.pdf | Ingegneria della Conoscenza | KBS/agente: conoscenza pregressa, osservazioni, obiettivi, abilità; belief state; decomposizione **offline** (KB costruita/appresa) vs **online** (inferenza e azione); dimensioni dello spazio di progettazione; livelli di astrazione | — |
| 2 | 2.pdf | Ricerca in spazi di stati | grafo degli stati, algoritmo generico, BFS/DFS, **iterative deepening**, costo minimo, **euristiche** e loro progettazione, greedy best-first, **A\***, **branch and bound** (DFS con limite), potatura di cicli e percorsi multipli, ricerca bidirezionale, gerarchie di astrazione, **programmazione dinamica** | AIspace Graph search, IDA* |
| 3 | 3.pdf | Ragionamento con vincoli | CSP (variabili, domini, vincoli hard/soft), backtracking, **arc consistency**, separazione dei domini, eliminazione di variabili, **ricerca locale** (hill climbing, random restart/walk, tabu, simulated annealing), beam search, **algoritmi genetici**, ottimizzazione e discesa di gradiente | AIPython "Reasoning with Constraints" |
| 4 | 4.pdf | Logica proposizionale | clausole definite, dimostrazioni **bottom-up** (forward chaining) e **top-down** (SLD), interrogare l'utente (ask-the-user), **debugging a livello di conoscenza** (risposte errate/mancanti), clausole di Horn, assumibili e conflitti, **diagnosi basata su consistenza**, **assunzione di conoscenza completa / negazione per fallimento (NAF)**, ragionamento non monotono, **abduzione** | — |
| 5 | 5.pdf | Logica relazionale | calcolo dei predicati, **Datalog**, sostituzioni, unificazione, bottom-up/top-down con variabili, simboli di funzione e strutture dati (liste), programmazione logica/**Prolog**, uguaglianza e UNA, CWA relazionale | SWI-Prolog, GNU-Prolog, **PySwip** |
| 6 | 6.pdf | Knowledge Graph e Ontologie | triple RDF, URI/individui, classi e proprietà, gerarchie, progettazione delle classi, ontologie e Web Semantico (RDF, RDFS, OWL, **SPARQL**), **logiche descrittive**, ontologie top-level | **Owlready2**, OWLAPY, RDFLib, Protégé, JSON-LD, Wikidata/DBpedia |
| 7 | 7.pdf | Apprendimento supervisionato | problema supervisionato, valutazione delle predizioni (perdite), baseline senza feature, tipi di errore, **alberi di decisione**, regressione/classificazione lineare e logistica, sovradattamento, pseudoconteggi, **regolarizzazione**, **validazione incrociata**, estensioni dei modelli lineari, **ensemble** (bagging, random forest, boosting) | AIPython, scikit-learn |
| 8 | 8.pdf | Reti neurali | feature learning vs feature engineering, reti feed-forward, backprop e apprendimento dei parametri; cenni a ottimizzatori, dropout/regolarizzazione, **CNN**, modelli per sequenze, modelli generativi | **PyTorch**, Keras (App. B.2 di PM23) |
| 9 | 9.pdf | Ragionamento con incertezza | probabilità, condizionamento, indipendenza, **belief network** (costruzione, query, CPT/fattori), inferenza esatta (eliminazione di variabili) e approssimata, **catene di Markov**, **HMM**, simulazione stocastica, forward sampling, **MCMC** | pgmpy (tipico) |
| 10 | 10.pdf | Apprendimento e incertezza | apprendimento bayesiano, stima di probabilità, **naive Bayes**, MAP di alberi, MDL, clustering hard (k-means) e soft (EM), **apprendimento di reti bayesiane** (parametri, variabili latenti, dati mancanti, struttura) | — |

## Cosa NON è nel programma (dispense cap. 1–10)

- **Ricerca con avversario** (minimax, alfa-beta, MCTS), teoria dei giochi, sistemi multi-agente: nessun capitolo li tratta. Le dispense citano i giochi solo come esempio di ambiente pienamente osservabile e di spazio di stati.
- Pianificazione, processi decisionali di Markov (MDP), reinforcement learning.
- Modelli relazionali probabilistici (cap. 17 di PM23): non presenti nelle dispense, ma esplicitamente proposti nelle linee guida come tema di progetto.

Conseguenza: un progetto può usare tecniche fuori programma come infrastruttura, ma i temi **valutati** devono essere quelli della tabella sopra, e vanno dichiarati esplicitamente nella documentazione.

## Come i temi si collegano a un KBS (fig. 1.3 delle dispense)

- **Offline**: la KB viene costruita (regole scritte dall'esperto, cap. 4–6) e/o appresa dai dati (cap. 7–8, 10).
- **Online**: il motore inferenziale usa KB, osservazioni e obiettivi per decidere (ragionamento logico cap. 4–5, probabilistico cap. 9, ricerca cap. 2–3).
- Le linee guida chiedono di documentare per la KB: **rappresentazione**, **uso** (quale procedura di inferenza) e **complessità** di regole/assiomi (es. numero di regole, ricorsione, profondità delle derivazioni, uso di NAF, tempi di inferenza).

## Promemoria per la valutazione sperimentale

- Mai un singolo run: tabelle con **media ± dev. standard**, preferibilmente da **CV annidata** (selezione degli iperparametri nel ciclo interno, stima nel ciclo esterno), cap. 7.4.3.
- Confrontare sempre con una **baseline** (cap. 7.2.3) e motivare come sono stati scelti i parametri.

## Progetti indicati dal professore come "buoni"

| Repo | Tema | Temi del corso usati | Note |
|---|---|---|---|
| https://github.com/bralani/icon22-23 | Semafori intelligenti (traffico) | KB Prolog (classi strada/incrocio), ontologia da OpenStreetMap, apprendimento supervisionato (kNN, alberi di regressione), HMM, CSP con ricerca locale, A* | gruppo di 4; documentazione di 33 pagine |
| https://github.com/Fonty02/ICON | Riorganizzazione di playlist Spotify | clustering, supervisionato (DT, RF, LogReg, 5-fold CV con varianza e dev. std.), rete bayesiana (pgmpy), Prolog (KB minima: 2 fatti e 1 regola) | singolo studente; documentazione di 30 pagine |
| https://github.com/THESCREAMINGMONKEY/MBM-EM | Modelli di mistura di Bernoulli + EM su ontologie OWL | ontologie (anche **KRK, il finale di scacchi Re+Torre contro Re**), apprendimento probabilistico, EM, confronto con LogReg | taglio "di ricerca": precision, recall, F1 e Gm come media ± dev. std. su 10 problemi per KG, test di Nemenyi |

Schema ricorrente: un dominio unico che fa da filo conduttore, **più capitoli del corso** applicati a sotto-problemi diversi, e per ciascuno le sezioni *Sommario / Strumenti utilizzati / Decisioni di progetto / Valutazione*.

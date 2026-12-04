# Linee guida del progetto ICon (Ingegneria della Conoscenza)

## Obiettivo e Limitazioni

Il progetto serve a dimostrare le capacità maturate a livello pratico;
sarà valutato secondo i criteri indicati nel programma dell'insegnamento (si vedano anche le FAQ).
Nella documentazione, considerati i suddetti criteri, occorre soffermarsi soprattutto sulle scelte tecniche fatte e sulla valutazione del sistema:

* indicando esplicitamente i temi affrontati evitando l'inserimento di materiale non originale o non necessario, utile solo ad allungare il documento
* documentando le decisioni di progetto attinenti l'uso di modelli e tecniche in programma (e.g. come sono stati scelti i valori per i loro parametri)
* soffermandosi sulla KB del proprio KBS: rappresentazione, uso, valutazione della complessità (degli assiomi/regole)

### NON saranno considerati ammissibili

* progetti scarsamente documentati o allungati con inutili definizioni / descrizioni di metriche / algoritmi ben noti e consolidati
* progetti limitati a esercizi su task di apprendimento, poco originali, largamente ispirati a quanto già reperibile in rete, a corredo di dataset standard, specie se mancanti di adeguata valutazione e conclusioni significative
  * tipicamente sulla base di un unico run su un test set → presentazione di una matrice di confusione / classification report (o learning graph) anziché le tabelle riassuntive con medie e dev. standard da CV annidate su diversi test set.
* progetti incentrati su problemi trattati in altri insegnamenti (ad es. recommender sys) e che solo marginalmente riguardino i temi nel programma di ICon
  * casi tipici: testo/NLP, riconoscimento di immagini
* evitare:
  * piccole ontologie / KB usate come DB con limitata complessità delle regole, ragionamento ridotto a semplice pattern matching su fatti esplicitamente contenuti
  * clustering non strettamente utile al problema (dati disponibili già classificati)
  * inserimento di screenshot di codice o altro (che possa essere inserito come testo semplice), matrici di confusione o report per singoli run invece delle tabelle con risultati mediati su più run (indicando anche la dev. standard) per le metriche impiegate

## Impegno

Tot. ore per studente: 25

* dopo aver studiato la teoria e possibilmente avendo svolto gli esercizi assegnati:
  per ogni cap. del testo si chiedeva di sperimentare l'utilizzo di strumenti attinenti (cfr. sito ADA)

Si può prevedere di sviluppare il progetto come nucleo di un lavoro di [tesi](http://www.di.uniba.it/~fanizzi/tesi/) da estendere concordando l'idea prima dell'esame.

## Progetti-tipo

* Progetti che riusino il [materiale SW](http://artint.info/3e/online.html) a disposizione con il libro di testo usato per esercitarsi
  * Integrazione di modelli di ragionamento con ricerca e apprendimento
* Articoli scientifici: trarre spunto da articoli scientifici riguardanti temi in programma per eventuali repliche, estensioni, integrazioni
* Progetti originali di KBS attinenti al programma sviluppati per la partecipazione a competizioni

## Elenco non esaustivo di proposte

* Applicazioni basate su modelli probabilistici relazionali per ML/AI presentati nel [Cap 17](https://artint.info/3e/html/ArtInt3e.Ch17.html) del testo
* ML+OntoBK: scelto un contesto di interesse sviluppare e testare comparativamente un sistema basato su diversi modelli di apprendimento supervisionato (e/o non supervisionato) capace di integrare i dataset con conoscenza di fondo (BK) proveniente dal Web Semantico (via query/ragionamento automatico)
* Costruttore di dataset per problemi di apprendimento a partire da ontologie (OWL) sfruttando il ragionamento automatico, al fine di testare modelli predittivi (caso precedente). Ad es. usando le librerie Owlready2 o RDFLib
* Uso di macchine basate su kernel (ad es. SVM) per risolvere problemi di apprendimento descritti attraverso rappresentazioni logiche (es. Datalog)
  * serve un kernel definibile su costanti/str. dati (problema di rappresentazione)
* Uso di modelli neurali per imparare rappresentazioni vettoriali di oggetti originariamente descritti attraverso linguaggi logici (anche sfruttando il ragionamento) e applicazione della nuova rappresentazione a problemi specifici
  * e.g. [RDF2Vec](http://www.rdf2vec.org/), Onto2Vec, ...

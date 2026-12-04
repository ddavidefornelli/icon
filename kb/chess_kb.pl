% Knowledge Base scacchistica (componente 1).
%
% Fatti di base, asseriti da Python per ogni posizione:
%   piece(Colore, Tipo, sq(Colonna, Traversa))   Colonna e Traversa in 1..8
%   turn(Colore)
%   legal_move(sq(F1,R1), sq(F2,R2))             mosse legali (solo per le opportunita')
% Tutto il resto e' dedotto. Le regole sono organizzate a livelli:
%   0 geometria -> 1 controllo -> 2 attacco/difesa -> 3 tattica, re, pedoni, strategia
%   -> 4 opportunita' tattiche

:- dynamic piece/3, turn/1, legal_move/2.

% --- Livello 0: dominio e geometria -------------------------------------

opponent(white, black).
opponent(black, white).

value(pawn, 1).  value(knight, 3).  value(bishop, 3).
value(rook, 5).  value(queen, 9).   value(king, 100).

straight(d(1,0)).  straight(d(-1,0)).  straight(d(0,1)).  straight(d(0,-1)).
diagonal(d(1,1)).  diagonal(d(1,-1)).  diagonal(d(-1,1)). diagonal(d(-1,-1)).

slider_dir(rook, D)   :- straight(D).
slider_dir(bishop, D) :- diagonal(D).
slider_dir(queen, D)  :- straight(D) ; diagonal(D).

knight_jump(d(1,2)).  knight_jump(d(2,1)).  knight_jump(d(2,-1)).  knight_jump(d(1,-2)).
knight_jump(d(-1,-2)). knight_jump(d(-2,-1)). knight_jump(d(-2,1)). knight_jump(d(-1,2)).

king_step(D) :- straight(D) ; diagonal(D).

pawn_capture_dir(white, d(-1,1)).   pawn_capture_dir(white, d(1,1)).
pawn_capture_dir(black, d(-1,-1)).  pawn_capture_dir(black, d(1,-1)).

forward(white, 1).
forward(black, -1).

% ahead(C, R, R2): la traversa R2 e' davanti a R dal punto di vista di C.
ahead(white, R, R2) :- R2 > R.
ahead(black, R, R2) :- R2 < R.

step(sq(F,R), d(DF,DR), sq(F1,R1)) :-
    F1 is F + DF, R1 is R + DR,
    between(1, 8, F1), between(1, 8, R1).

occupied(S) :- piece(_, _, S).
empty(S)    :- \+ occupied(S).                      % negazione per fallimento

% ray(From, D, To): To e' raggiungibile da From lungo D; il raggio si ferma
% al primo pezzo incontrato, incluso (definizione ricorsiva).
ray(From, D, To) :-
    step(From, D, Next),
    (   To = Next
    ;   empty(Next), ray(Next, D, To)
    ).

% --- Livello 1: controllo delle case -------------------------------------

% controls(Tipo, Colore, From, To): un pezzo Tipo di Colore in From controlla To.
controls(T, _, From, To) :- slider_dir(T, D), ray(From, D, To).
controls(knight, _, From, To) :- knight_jump(D), step(From, D, To).
controls(king, _, From, To)   :- king_step(D), step(From, D, To).
controls(pawn, C, From, To)   :- pawn_capture_dir(C, D), step(From, D, To).

attacks(C, From, To) :- piece(C, T, From), controls(T, C, From, To).

% attacked(C, S): S (gia' istanziata) e' attaccata da almeno un pezzo di C.
attacked(C, S) :- once(attacks(C, _, S)).

% --- Livello 2: attacco e difesa dei pezzi --------------------------------

defended(S) :- piece(C, _, S), attacked(C, S).

% Pezzo attaccato dall'avversario e non difeso.
hanging(C, T, S) :-
    piece(C, T, S), T \== king,
    opponent(C, O), attacked(O, S),
    \+ defended(S).

% Pezzo attaccato da un pezzo avversario di valore minore.
attacked_by_cheaper(C, T, S) :-
    piece(C, T, S), T \== king,
    opponent(C, O), value(T, V),
    once(( attacks(O, From, S), piece(O, TA, From), value(TA, VA), VA < V )).

% Pezzo attaccato da piu' pezzi avversari di quanti lo difendano
% (conteggio semplice, senza raggi X).
outnumbered(C, T, S) :-
    piece(C, T, S), T \== king, opponent(C, O),
    aggregate_all(count, attacks(O, _, S), A), A > 0,
    aggregate_all(count, attacks(C, _, S), D), A > D.

% Un bersaglio vale la pena di essere attaccato da un pezzo di tipo TA se e'
% il re, se vale piu' dell'attaccante, oppure se non e' difeso.
worth_attacking(_, king, _).
worth_attacking(TA, TT, S) :-
    TT \== king,
    (   value(TT, VT), value(TA, VA), VT > VA
    ;   \+ defended(S)
    ).

% --- Livello 3a: tattica ---------------------------------------------------

% Attacco doppio gia' presente: il pezzo in From attacca >= 2 bersagli validi.
double_attack(C, T, From, Targets) :-
    piece(C, T, From), opponent(C, O),
    findall(S, ( attacks(C, From, S), piece(O, TT, S), worth_attacking(T, TT, S) ), L),
    sort(L, Targets), length(Targets, N), N >= 2.

% Inchiodatura: lungo una linea, il primo pezzo avversario ne copre uno di
% valore maggiore. E' assoluta se dietro c'e' il re.
pin(C, Pinner, Pinned, Behind) :-
    piece(C, T, Pinner), slider_dir(T, D), opponent(C, O),
    ray(Pinner, D, Pinned), piece(O, TP, Pinned),
    ray(Pinned, D, Behind), piece(O, TB, Behind),
    value(TP, VP), value(TB, VB), VB > VP.

absolute_pin(C, Pinner, Pinned, King) :-
    pin(C, Pinner, Pinned, King), piece(_, king, King).

% Infilata: il pezzo davanti vale piu' di quello dietro (che non e' un pedone).
skewer(C, Attacker, Front, Behind) :-
    piece(C, T, Attacker), slider_dir(T, D), opponent(C, O),
    ray(Attacker, D, Front), piece(O, TF, Front),
    ray(Front, D, Behind), piece(O, TB, Behind), TB \== pawn,
    value(TF, VF), value(TB, VB), VF > VB.

% Attacco di scoperta potenziale: un proprio pezzo (Blocker) copre la linea
% tra un proprio pezzo a lunga gittata e un bersaglio avversario valido.
discovered_attack(C, Slider, Blocker, Target) :-
    piece(C, T, Slider), slider_dir(T, D), opponent(C, O),
    ray(Slider, D, Blocker), piece(C, _, Blocker),
    ray(Blocker, D, Target), piece(O, TT, Target),
    worth_attacking(T, TT, Target).

% --- Livello 3b: sicurezza del re ------------------------------------------

in_check(C) :- piece(C, king, K), opponent(C, O), attacked(O, K).

king_zone(C, S) :- piece(C, king, K), ( S = K ; king_step(D), step(K, D, S) ).

% Numero di case della zona del re controllate dall'avversario.
king_pressure(C, N) :-
    opponent(C, O),
    aggregate_all(count, ( king_zone(C, S), attacked(O, S) ), N).

% Pedoni propri sulle due traverse davanti al re, colonne adiacenti incluse.
pawn_shield(C, N) :-
    piece(C, king, sq(KF, KR)), forward(C, Dir),
    aggregate_all(count,
        ( piece(C, pawn, sq(F, R)), abs(F - KF) =< 1,
          Dist is (R - KR) * Dir, between(1, 2, Dist) ),
        N).

% Soglie scelte a priori (da tarare in fase di valutazione).
king_exposed(C) :- pawn_shield(C, N), N < 2.

king_under_pressure(C) :- in_check(C).
king_under_pressure(C) :- \+ in_check(C), king_pressure(C, N), N >= 3.

% --- Livello 3c: struttura pedonale -----------------------------------------

isolated_pawn(C, sq(F, R)) :-
    piece(C, pawn, sq(F, R)),
    \+ ( piece(C, pawn, sq(F2, _)), abs(F2 - F) =:= 1 ).

doubled_pawn(C, sq(F, R)) :-
    piece(C, pawn, sq(F, R)),
    once(( piece(C, pawn, sq(F, R2)), R2 =\= R )).

passed_pawn(C, sq(F, R)) :-
    piece(C, pawn, sq(F, R)), opponent(C, O),
    \+ ( piece(O, pawn, sq(F2, R2)), abs(F2 - F) =< 1, ahead(C, R, R2) ).

% --- Livello 3d: strategia ---------------------------------------------------

file(F) :- between(1, 8, F).

open_file(F) :- file(F), \+ piece(_, pawn, sq(F, _)).

half_open_file(C, F) :-
    file(F), opponent(C, O),
    \+ piece(C, pawn, sq(F, _)),
    once(piece(O, pawn, sq(F, _))).

rook_on_open_file(C, sq(F, R)) :-
    piece(C, rook, sq(F, R)),
    once(( open_file(F) ; half_open_file(C, F) )).

center(sq(4,4)).  center(sq(5,4)).  center(sq(4,5)).  center(sq(5,5)).

% Numero di attacchi di C sulle quattro case centrali.
center_control(C, N) :-
    aggregate_all(count, ( center(S), attacks(C, _, S) ), N).

% Casa debole ("buco"): casa nella propria meta' campo (traverse 3-4 per il
% bianco, 6-5 per il nero) che nessun proprio pedone potra' piu' attaccare,
% gia' controllata dall'avversario.
own_half(white, R) :- between(3, 4, R).
own_half(black, R) :- between(5, 6, R).

hole(C, sq(F, R)) :-
    file(F), own_half(C, R),
    \+ ( piece(C, pawn, sq(F2, R2)), abs(F2 - F) =:= 1, ahead(C, R2, R) ).

weak_square(C, S) :- hole(C, S), \+ piece(C, _, S), opponent(C, O), attacked(O, S).

% --- Livello 4: opportunita' tattiche (ragionamento ipotetico) -------------

% Forchetta disponibile: una mossa legale porta il pezzo in To, casa non
% attaccata dall'avversario, da cui attaccherebbe >= 2 bersagli validi.
% Approssimazione: gli attacchi da To sono calcolati sulla scacchiera attuale.
fork_opportunity(C, T, From, To, Targets) :-
    turn(C), opponent(C, O),
    legal_move(From, To), piece(C, T, From), T \== pawn, T \== king,
    \+ attacked(O, To),
    findall(S, ( controls(T, C, To, S), S \== From, piece(O, TT, S),
                 worth_attacking(T, TT, S) ), L),
    sort(L, Targets), length(Targets, N), N >= 2.

% Opportunita' per chi muove, deducibili dai concetti dei livelli inferiori.
tactical_opportunity(C, capture_hanging, [S]) :-
    turn(C), opponent(C, O), hanging(O, _, S).
tactical_opportunity(C, win_material, [S]) :-
    turn(C), opponent(C, O),
    ( outnumbered(O, _, S) ; attacked_by_cheaper(O, _, S) ),
    \+ hanging(O, _, S).
tactical_opportunity(C, fork, [To | Targets]) :-
    fork_opportunity(C, _, _, To, Targets).
tactical_opportunity(C, discovered_attack, [Blocker, Target]) :-
    turn(C), discovered_attack(C, _, Blocker, Target).
tactical_opportunity(C, exploit_pin, [Pinned]) :-
    turn(C), absolute_pin(C, _, Pinned, _).

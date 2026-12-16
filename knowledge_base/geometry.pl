% ==========================================
% KNOWLEDGE-BASED CHESS ENGINE
% Knowledge Base - Geometria e relazioni dedotte
% ==========================================
%
% Dai soli fatti piece/3 si deducono le case controllate da ogni pezzo e, da
% queste, attacks/3 e defends/3 usati da rules.pl.

% square(Casa, Colonna, Traversa): es. square(e4, 5, 4). Tabella fissa.

:- dynamic square/3.
:- retractall(square(_, _, _)),
   forall(( nth1(F, [a,b,c,d,e,f,g,h], L), between(1, 8, R) ),
          ( atom_concat(L, R, S), assertz(square(S, F, R)) )).

% ==========================================
% MOVIMENTO DEI PEZZI
% ==========================================

straight(1, 0).   straight(-1, 0).  straight(0, 1).   straight(0, -1).
diagonal(1, 1).   diagonal(1, -1).  diagonal(-1, 1).  diagonal(-1, -1).

any_direction(DF, DR) :- straight(DF, DR).
any_direction(DF, DR) :- diagonal(DF, DR).

slides(rook, DF, DR)   :- straight(DF, DR).
slides(bishop, DF, DR) :- diagonal(DF, DR).
slides(queen, DF, DR)  :- any_direction(DF, DR).

jumps(king, _, DF, DR) :- any_direction(DF, DR).
jumps(knight, _, DF, DR) :-
    member(DF, [-2, -1, 1, 2]), member(DR, [-2, -1, 1, 2]),
    abs(DF) =\= abs(DR).
jumps(pawn, Color, DF, DR) :- forward(Color, DR), member(DF, [-1, 1]).

forward(white, 1).
forward(black, -1).

step(From, DF, DR, To) :-
    square(From, F, R),
    F1 is F + DF, R1 is R + DR,
    square(To, F1, R1).

% ray/4: case raggiungibili lungo una direzione, fino al primo pezzo incluso.
% Definizione ricorsiva; la casa e' vuota per negazione per fallimento.

ray(From, DF, DR, To) :-
    step(From, DF, DR, Next),
    (   To = Next
    ;   \+ piece(_, _, Next),
        ray(Next, DF, DR, To)
    ).

% controls(Color, From, To): il pezzo in From controlla la casa To.

controls(Color, From, To) :-
    piece(Color, Type, From),
    (   slides(Type, DF, DR), ray(From, DF, DR, To)
    ;   jumps(Type, Color, DF, DR), step(From, DF, DR, To)
    ).

% ==========================================
% DEDUZIONE DELLE RELAZIONI (forward chaining)
% ==========================================
%
% Le conseguenze usate da molte regole si calcolano una volta per posizione:
%   attacks(C, From, To)  se From controlla To e in To c'e' un pezzo avversario
%   defends(C, From, To)  se From controlla To e in To c'e' un pezzo amico
%   controlled(C, To)     per ogni controllo di una casa, anche vuota

derive_relations :-
    forall(controls(Color, From, To),
           ( assertz(controlled(Color, To)),
             derive_relation(Color, From, To) )).

derive_relation(Color, From, To) :- piece(Color, _, To), !, assertz(defends(Color, From, To)).
derive_relation(Color, From, To) :- piece(_, _, To), !, assertz(attacks(Color, From, To)).
derive_relation(_, _, _).

% load_position(Pezzi, Turno): Pezzi e' una lista di piece(Colore, Tipo, Casa).

load_position(Pieces, Turn) :-
    clear_position,
    forall(member(P, Pieces), assertz(P)),
    set_turn(Turn),
    derive_relations.


% ==========================================
% KNOWLEDGE-BASED CHESS ENGINE
% Knowledge Base - Rules
% ==========================================

% Colori opposti.

opponent(white, black).
opponent(black, white).

% ==========================================
% IDENTIFICAZIONE DEI PEZZI
% ==========================================

piece_at(Square, Color, Type) :-
    piece(Color, Type, Square).

% ==========================================
% ATTACCHI
% ==========================================

attacked_square(Color, Square) :-
    attacks(Color, _, Square).

attacked_piece(Color, Type, Square) :-
    piece(Color, Type, Square),
    opponent(Color, Enemy),
    attacked_square(Enemy, Square).


% ==========================================
% PEZZI DIFESI E INDIFESI
% ==========================================

defended_piece(Color, Type, Square) :-
    piece(Color, Type, Square),
    defends(Color, _, Square).

undefended_attacked_piece(Color, Type, Square) :-
    attacked_piece(Color, Type, Square),
    \+ defended_piece(Color, Type, Square).

% ==========================================
% SICUREZZA DEL RE
% ==========================================

king_in_check(Color) :-
    piece(Color, king, KingSquare),
    opponent(Color, Enemy),
    attacked_square(Enemy, KingSquare).

% ==========================================
% RICONOSCIMENTO DELLE FORCHETTE
% ==========================================

fork_attack(Color, AttackerSquare, Target1, Target2) :-
    opponent(Color, Enemy),

    attacks(Color, AttackerSquare, Target1),
    attacks(Color, AttackerSquare, Target2),

    Target1 @< Target2,

    piece(Enemy, _, Target1),
    piece(Enemy, _, Target2).


% ==========================================
% DIFENSORE UNICO
% ==========================================

sole_defender(Color, DefenderSquare, TargetSquare) :-
    defends(Color, DefenderSquare, TargetSquare),

    \+ (
        defends(Color, OtherSquare, TargetSquare),
        OtherSquare \= DefenderSquare
    ).

% ==========================================
% PEZZI SOVRACCARICHI
% ==========================================

candidate_overloaded_defender(Color, DefenderSquare) :-

    piece(Color, _, DefenderSquare),

    sole_defender(Color, DefenderSquare, Target1),
    sole_defender(Color, DefenderSquare, Target2),

    Target1 \= Target2,

    piece(Color, _, Target1),
    piece(Color, _, Target2),

    attacked_piece(Color, _, Target1),
    attacked_piece(Color, _, Target2).
% ==========================================
% PRESSIONE SUL RE
% ==========================================

king_zone(Color, Square) :-
    piece(Color, king, Square).
king_zone(Color, Square) :-
    piece(Color, king, KingSquare),
    any_direction(DF, DR),
    step(KingSquare, DF, DR, Square).

% Numero di controlli avversari sulle case della zona del re.

king_pressure(Color, N) :-
    opponent(Color, Enemy),
    aggregate_all(count, (king_zone(Color, S), controlled(Enemy, S)), N).

king_under_pressure(Color) :-
    king_in_check(Color), !.
king_under_pressure(Color) :-
    king_pressure(Color, N), N >= 3.

% ==========================================
% PEDONI PASSATI E COPPIA DEGLI ALFIERI
% ==========================================

ahead(white, R, R2) :- R2 > R.
ahead(black, R, R2) :- R2 < R.

stopped_pawn(Color, F, R) :-
    opponent(Color, Enemy),
    piece(Enemy, pawn, Square),
    square(Square, F2, R2),
    abs(F2 - F) =< 1,
    ahead(Color, R, R2).

passed_pawn(Color, Square) :-
    piece(Color, pawn, Square),
    square(Square, F, R),
    \+ stopped_pawn(Color, F, R).

bishop_pair(Color) :-
    aggregate_all(count, piece(Color, bishop, _), N), N >= 2.

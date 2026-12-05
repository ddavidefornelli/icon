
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
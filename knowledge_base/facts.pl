
% ==========================================
% KNOWLEDGE-BASED CHESS ENGINE
% Knowledge Base - Facts
% ==========================================

% Predicati dinamici della posizione corrente.

:- dynamic piece/3.
:- dynamic side_to_move/1.
:- dynamic attacks/3.
:- dynamic defends/3.

% piece(Color, Type, Square)
%
% Esempio:
% piece(white, king, e1).

% side_to_move(Color)
%
% Indica il giocatore che deve muovere.

% attacks(Color, From, To)
%
% Indica che un pezzo di Color, situato in From,
% attacca la casella To.

% ==========================================
% GESTIONE DELLA POSIZIONE
% ==========================================

clear_position :-
    retractall(piece(_, _, _)),
    retractall(side_to_move(_)),
    retractall(attacks(_, _, _)),
    retractall(defends(_, _, _)).

% Caricamento di un nuovo fatto relativo a un pezzo.

add_piece(Color, Type, Square) :-
    assertz(piece(Color, Type, Square)).

% Impostazione del turno.

set_turn(Color) :-
    retractall(side_to_move(_)),
    assertz(side_to_move(Color)).

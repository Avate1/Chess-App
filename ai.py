"""Computer opponent.

Uses minimax search with alpha-beta pruning (written in the 'negamax' style):
it tries every legal move, then every reply, and so on to a fixed depth, scores
the resulting positions with an evaluation function and picks the move that
leads to the best score assuming the opponent also plays their best.

The evaluation counts material and uses piece-square tables, which give a bonus
for putting pieces on good squares (e.g. knights in the centre, pawns advanced).
"""
import random

from const import ROWS, COLS
from piece import Pawn

MATE_SCORE = 100000

PIECE_VALUES = {'pawn': 100, 'knight': 320, 'bishop': 330, 'rook': 500, 'queen': 900, 'king': 0}

# Piece-square tables from white's point of view (row 0 = black's back rank).
# Black uses the same tables flipped vertically.
PST = {
    'pawn': [
        [0, 0, 0, 0, 0, 0, 0, 0],
        [50, 50, 50, 50, 50, 50, 50, 50],
        [10, 10, 20, 30, 30, 20, 10, 10],
        [5, 5, 10, 25, 25, 10, 5, 5],
        [0, 0, 0, 20, 20, 0, 0, 0],
        [5, -5, -10, 0, 0, -10, -5, 5],
        [5, 10, 10, -20, -20, 10, 10, 5],
        [0, 0, 0, 0, 0, 0, 0, 0],
    ],
    'knight': [
        [-50, -40, -30, -30, -30, -30, -40, -50],
        [-40, -20, 0, 0, 0, 0, -20, -40],
        [-30, 0, 10, 15, 15, 10, 0, -30],
        [-30, 5, 15, 20, 20, 15, 5, -30],
        [-30, 0, 15, 20, 20, 15, 0, -30],
        [-30, 5, 10, 15, 15, 10, 5, -30],
        [-40, -20, 0, 5, 5, 0, -20, -40],
        [-50, -40, -30, -30, -30, -30, -40, -50],
    ],
    'bishop': [
        [-20, -10, -10, -10, -10, -10, -10, -20],
        [-10, 0, 0, 0, 0, 0, 0, -10],
        [-10, 0, 5, 10, 10, 5, 0, -10],
        [-10, 5, 5, 10, 10, 5, 5, -10],
        [-10, 0, 10, 10, 10, 10, 0, -10],
        [-10, 10, 10, 10, 10, 10, 10, -10],
        [-10, 5, 0, 0, 0, 0, 5, -10],
        [-20, -10, -10, -10, -10, -10, -10, -20],
    ],
    'rook': [
        [0, 0, 0, 0, 0, 0, 0, 0],
        [5, 10, 10, 10, 10, 10, 10, 5],
        [-5, 0, 0, 0, 0, 0, 0, -5],
        [-5, 0, 0, 0, 0, 0, 0, -5],
        [-5, 0, 0, 0, 0, 0, 0, -5],
        [-5, 0, 0, 0, 0, 0, 0, -5],
        [-5, 0, 0, 0, 0, 0, 0, -5],
        [0, 0, 0, 5, 5, 0, 0, 0],
    ],
    'queen': [
        [-20, -10, -10, -5, -5, -10, -10, -20],
        [-10, 0, 0, 0, 0, 0, 0, -10],
        [-10, 0, 5, 5, 5, 5, 0, -10],
        [-5, 0, 5, 5, 5, 5, 0, -5],
        [0, 0, 5, 5, 5, 5, 0, -5],
        [-10, 5, 5, 5, 5, 5, 0, -10],
        [-10, 0, 5, 0, 0, 0, 0, -10],
        [-20, -10, -10, -5, -5, -10, -10, -20],
    ],
    'king': [
        [-30, -40, -40, -50, -50, -40, -40, -30],
        [-30, -40, -40, -50, -50, -40, -40, -30],
        [-30, -40, -40, -50, -50, -40, -40, -30],
        [-30, -40, -40, -50, -50, -40, -40, -30],
        [-20, -30, -30, -40, -40, -30, -30, -20],
        [-10, -20, -20, -20, -20, -20, -20, -10],
        [20, 20, 0, 0, 0, 0, 20, 20],
        [20, 30, 10, 0, 0, 10, 30, 20],
    ],
}


def other(color):
    return 'black' if color == 'white' else 'white'


def evaluate(b):
    """Score of the position from white's point of view (positive = good for white)."""
    score = 0
    for row in range(ROWS):
        for col in range(COLS):
            p = b.squares[row][col].piece
            if p is None:
                continue
            table_row = row if p.color == 'white' else 7 - row
            value = PIECE_VALUES[p.name] + PST[p.name][table_row][col]
            score += value if p.color == 'white' else -value
    return score


def legal_moves(b, color):
    moves = []
    for row in range(ROWS):
        for col in range(COLS):
            if b.squares[row][col].has_team_piece(color):
                p = b.squares[row][col].piece
                b.calc_move(p, row, col, bool=True)
                for m in p.moves:
                    if isinstance(p, Pawn) and m.final.row in (0, 7):
                        m.promotion = 'queen'
                    moves.append(m)
                p.clear_moves()
    return moves


def capture_moves(b, color):
    """Only the legal captures (used by the quiescence search)."""
    moves = []
    for row in range(ROWS):
        for col in range(COLS):
            if b.squares[row][col].has_team_piece(color):
                p = b.squares[row][col].piece
                b.calc_move(p, row, col, bool=False)
                for m in p.moves:
                    if b.squares[m.final.row][m.final.col].has_piece() and not b.in_check(p, m):
                        moves.append(m)
                p.clear_moves()
    return moves


def move_order_score(b, m):
    """Try good-looking moves first (captures of valuable pieces, promotions) so pruning works better."""
    score = 0
    target = b.squares[m.final.row][m.final.col].piece
    attacker = b.squares[m.initial.row][m.initial.col].piece
    if target is not None:
        score += 10 * PIECE_VALUES[target.name] - PIECE_VALUES[attacker.name]
    if m.promotion:
        score += 8000
    return score


class AI:
    def __init__(self, color, depth=2):
        self.color = color
        self.depth = depth
        self.nodes = 0

    def quiesce(self, b, color, alpha, beta, depth_left):
        """Keep searching captures at the end so the AI doesn't stop mid-exchange."""
        self.nodes += 1
        sign = 1 if color == 'white' else -1
        stand_pat = sign * evaluate(b)
        if depth_left == 0 or stand_pat >= beta:
            return stand_pat
        alpha = max(alpha, stand_pat)
        moves = capture_moves(b, color)
        moves.sort(key=lambda m: move_order_score(b, m), reverse=True)
        for m in moves:
            record = b._make(m)
            score = -self.quiesce(b, other(color), -beta, -alpha, depth_left - 1)
            b._unmake(record)
            if score >= beta:
                return score
            alpha = max(alpha, score)
        return alpha

    def negamax(self, b, color, depth, alpha, beta, ply):
        if depth == 0:
            return self.quiesce(b, color, alpha, beta, 3)
        self.nodes += 1

        moves = legal_moves(b, color)
        if not moves:
            # checkmate (prefer faster mates) or stalemate
            return -MATE_SCORE + ply if b.king_in_check(color) else 0

        moves.sort(key=lambda m: move_order_score(b, m), reverse=True)
        best = -MATE_SCORE * 2
        for m in moves:
            record = b._make(m)
            score = -self.negamax(b, other(color), depth - 1, -beta, -alpha, ply + 1)
            b._unmake(record)
            if score > best:
                best = score
            alpha = max(alpha, score)
            if alpha >= beta:
                break  # opponent would never allow this line - prune
        return best

    def best_move(self, b):
        """Returns the move the computer wants to play (or None if it has no moves)."""
        self.nodes = 0
        moves = legal_moves(b, self.color)
        if not moves:
            return None
        random.shuffle(moves)  # so it doesn't play the same game every time
        moves.sort(key=lambda m: move_order_score(b, m), reverse=True)

        noise = 40 if self.depth <= 1 else 0  # easy mode makes small mistakes
        best_move, best_score = None, -MATE_SCORE * 2
        alpha, beta = -MATE_SCORE * 2, MATE_SCORE * 2
        for m in moves:
            record = b._make(m)
            score = -self.negamax(b, other(self.color), self.depth - 1, -beta, -alpha, 1)
            b._unmake(record)
            if noise:
                score += random.randint(-noise, noise)
            if score > best_score:
                best_move, best_score = m, score
            alpha = max(alpha, score)
        return best_move

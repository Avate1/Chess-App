from const import *
from square import Square
from piece import *
from move import Move
import copy


class board:
    def __init__(self):
        self.squares = [[0, 0, 0, 0, 0, 0, 0, 0] for col in range(COLS)]
        self.last_move = None
        self._create()
        self._add_pieces('white')
        self._add_pieces('black')

    # ------------------------------------------------------------------
    # making moves
    # ------------------------------------------------------------------

    def move(self, piece, move, testing=False):
        """Applies a move to the board. Returns True if a piece was captured."""
        initial = move.initial
        final = move.final

        captured = self.squares[final.row][final.col].has_piece()

        # en passant: pawn moves diagonally onto an empty square
        if isinstance(piece, Pawn) and initial.col != final.col and not captured:
            self.squares[initial.row][final.col].piece = None
            captured = True

        # console board move update
        self.squares[initial.row][initial.col].piece = None
        self.squares[final.row][final.col].piece = piece

        # pawn promotion (always promotes to a queen)
        if isinstance(piece, Pawn) and final.row in (0, 7):
            self.squares[final.row][final.col].piece = Queen(piece.color)
            self.squares[final.row][final.col].piece.moved = True

        # castling: king moves two squares, so move the rook next to it
        if isinstance(piece, King) and abs(final.col - initial.col) == 2:
            if final.col > initial.col:  # king side
                rook_from, rook_to = 7, 5
            else:  # queen side
                rook_from, rook_to = 0, 3
            rook = self.squares[initial.row][rook_from].piece
            self.squares[initial.row][rook_from].piece = None
            self.squares[initial.row][rook_to].piece = rook
            if rook:
                rook.moved = True

        # move
        piece.moved = True

        # clear valid moves
        piece.clear_moves()

        # set last move
        self.last_move = move

        return captured

    def valid_move(self, piece, move):
        return move in piece.moves

    # ------------------------------------------------------------------
    # check / checkmate detection
    # ------------------------------------------------------------------

    def in_check(self, piece, move):
        """Would making this move leave the moving side's king in check?"""
        temp_board = copy.deepcopy(self)
        temp_piece = temp_board.squares[move.initial.row][move.initial.col].piece
        temp_board.move(temp_piece, move, testing=True)
        return temp_board.king_in_check(piece.color)

    def square_attacked(self, row, col, color):
        """Is the square (row, col) attacked by any piece that is not `color`?"""
        for r in range(ROWS):
            for c in range(COLS):
                if self.squares[r][c].has_oponent_piece(color):
                    p = self.squares[r][c].piece
                    saved_moves = p.moves
                    p.moves = []
                    self.calc_move(p, r, c, bool=False)
                    attacks = p.moves
                    p.moves = saved_moves
                    for m in attacks:
                        if m.final.row == row and m.final.col == col:
                            return True
        return False

    def find_king(self, color):
        for row in range(ROWS):
            for col in range(COLS):
                p = self.squares[row][col].piece
                if isinstance(p, King) and p.color == color:
                    return row, col
        return None

    def king_in_check(self, color):
        pos = self.find_king(color)
        if pos is None:
            return False
        return self.square_attacked(pos[0], pos[1], color)

    def has_valid_moves(self, color):
        """Does `color` have at least one legal move?"""
        for row in range(ROWS):
            for col in range(COLS):
                if self.squares[row][col].has_team_piece(color):
                    p = self.squares[row][col].piece
                    self.calc_move(p, row, col, bool=True)
                    has_moves = len(p.moves) > 0
                    p.clear_moves()
                    if has_moves:
                        return True
        return False

    def insufficient_material(self):
        """King v King, or King + one bishop/knight v King."""
        others = []
        for row in range(ROWS):
            for col in range(COLS):
                p = self.squares[row][col].piece
                if p is not None and not isinstance(p, King):
                    others.append(p)
        if len(others) == 0:
            return True
        if len(others) == 1 and others[0].name in ('bishop', 'knight'):
            return True
        return False

    # ------------------------------------------------------------------
    # move generation
    # ------------------------------------------------------------------

    def calc_move(self, piece, row, col, bool=True):  # calculates valid moves
        # bool=True  -> only legal moves (doesn't leave own king in check)
        # bool=False -> all pseudo-legal moves (used for attack detection)

        piece.clear_moves()

        def add(move):
            if bool:
                if not self.in_check(piece, move):
                    piece.add_move(move)
            else:
                piece.add_move(move)

        def pawn_moves():
            if piece.moved:
                steps = 1
            else:
                steps = 2

            # vertical moves
            start = row + piece.dir
            end = row + (piece.dir * (1 + steps))
            for possible_move_row in range(start, end, piece.dir):
                if Square.in_range(possible_move_row):
                    if self.squares[possible_move_row][col].isempty():
                        # create initial and final move squares
                        initial = Square(row, col)
                        final = Square(possible_move_row, col)
                        # create a new move
                        add(Move(initial, final))
                    else:
                        break  # blocked piece
                # not in range
                else:
                    break

            # diagonal moves
            possible_move_row = row + piece.dir
            possible_move_cols = [col - 1, col + 1]
            for possible_move_col in possible_move_cols:
                if Square.in_range(possible_move_row, possible_move_col):
                    if self.squares[possible_move_row][possible_move_col].has_oponent_piece(piece.color):
                        # create initial and final move squares
                        initial = Square(row, col)
                        final_piece = self.squares[possible_move_row][possible_move_col].piece
                        final = Square(possible_move_row, possible_move_col, final_piece)
                        add(Move(initial, final))

            # en passant
            last = self.last_move
            if last is not None:
                last_piece = self.squares[last.final.row][last.final.col].piece
                if (isinstance(last_piece, Pawn)
                        and last_piece.color != piece.color
                        and abs(last.final.row - last.initial.row) == 2
                        and last.final.row == row
                        and abs(last.final.col - col) == 1):
                    initial = Square(row, col)
                    final = Square(row + piece.dir, last.final.col, last_piece)
                    add(Move(initial, final))

        def knight_moves():
            # 8 possible moves
            possible_moves = [
                (row - 2, col + 1),
                (row - 1, col + 2),
                (row + 1, col + 2),
                (row + 2, col + 1),
                (row + 2, col - 1),
                (row + 1, col - 2),
                (row - 1, col - 2),
                (row - 2, col - 1),
            ]

            for possible_move_row, possible_move_col in possible_moves:
                if Square.in_range(possible_move_row, possible_move_col):
                    if self.squares[possible_move_row][possible_move_col].isempty_or_oponent(piece.color):
                        # create squares of the new move
                        initial = Square(row, col)
                        final_piece = self.squares[possible_move_row][possible_move_col].piece
                        final = Square(possible_move_row, possible_move_col, final_piece)
                        add(Move(initial, final))

        def straightline_moves(incrs):
            for row_incr, col_incr in incrs:
                possible_move_row = row + row_incr
                possible_move_col = col + col_incr

                while Square.in_range(possible_move_row, possible_move_col):
                    target = self.squares[possible_move_row][possible_move_col]
                    # create squares of the possible new move
                    initial = Square(row, col)
                    final = Square(possible_move_row, possible_move_col, target.piece)
                    move = Move(initial, final)

                    # empty = continue looping
                    if target.isempty():
                        add(move)
                    # has enemy piece = add move + break
                    elif target.has_oponent_piece(piece.color):
                        add(move)
                        break
                    # has team piece = break
                    else:
                        break

                    possible_move_row += row_incr
                    possible_move_col += col_incr

        def king_moves():
            adjs = [
                (row - 1, col + 0),  # up
                (row - 1, col + 1),  # up-right
                (row + 0, col + 1),  # right
                (row + 1, col + 1),  # down-right
                (row + 1, col + 0),  # down
                (row + 1, col - 1),  # down-left
                (row + 0, col - 1),  # left
                (row - 1, col - 1),  # up-left
            ]

            # normal moves
            for possible_move_row, possible_move_col in adjs:
                if Square.in_range(possible_move_row, possible_move_col):
                    if self.squares[possible_move_row][possible_move_col].isempty_or_oponent(piece.color):
                        # create squares of the new move
                        initial = Square(row, col)
                        final_piece = self.squares[possible_move_row][possible_move_col].piece
                        final = Square(possible_move_row, possible_move_col, final_piece)
                        add(Move(initial, final))

            # castling (only when checking legal moves, to avoid recursion)
            if bool and not piece.moved and not self.king_in_check(piece.color):
                # (rook column, squares that must be empty, squares the king passes over)
                options = [
                    (7, [5, 6], [5, 6]),      # king side
                    (0, [1, 2, 3], [3, 2]),   # queen side
                ]
                for rook_col, empty_cols, path_cols in options:
                    rook = self.squares[row][rook_col].piece
                    if not isinstance(rook, Rook) or rook.color != piece.color or rook.moved:
                        continue
                    if not all(self.squares[row][c].isempty() for c in empty_cols):
                        continue
                    # king may not pass through or land on an attacked square
                    safe = True
                    for c in path_cols:
                        if self.in_check(piece, Move(Square(row, col), Square(row, c))):
                            safe = False
                            break
                    if safe:
                        final_col = path_cols[-1]
                        piece.add_move(Move(Square(row, col), Square(row, final_col)))

        if piece.name == 'pawn':
            pawn_moves()

        elif piece.name == 'knight':
            knight_moves()

        elif piece.name == 'rook':
            straightline_moves([
                (-1, 0),  # up
                (0, 1),  # right
                (1, 0),  # down
                (0, -1),  # left
            ])

        elif piece.name == 'bishop':
            straightline_moves([
                (-1, 1),  # up-right
                (-1, -1),  # up-left
                (1, 1),  # down-right
                (1, -1),  # down-left
            ])

        elif piece.name == 'queen':
            straightline_moves([
                (-1, 1),  # up-right
                (-1, -1),  # up-left
                (1, 1),  # down-right
                (1, -1),  # down-left
                (-1, 0),  # up
                (0, 1),  # right
                (1, 0),  # down
                (0, -1)  # left
            ])

        elif piece.name == 'king':
            king_moves()

    # ------------------------------------------------------------------
    # setup
    # ------------------------------------------------------------------

    def _create(self):
        for row in range(ROWS):
            for col in range(COLS):
                self.squares[row][col] = Square(row, col)

    def _add_pieces(self, color):
        row_pawn, row_other = (6, 7) if color == 'white' else (1, 0)

        # Pawns
        for col in range(COLS):
            self.squares[row_pawn][col] = Square(row_pawn, col, Pawn(color))

        # knights
        self.squares[row_other][1] = Square(row_other, 1, Knight(color))
        self.squares[row_other][6] = Square(row_other, 6, Knight(color))

        # Bishops
        self.squares[row_other][2] = Square(row_other, 2, Bishop(color))
        self.squares[row_other][5] = Square(row_other, 5, Bishop(color))

        # Rooks
        self.squares[row_other][0] = Square(row_other, 0, Rook(color))
        self.squares[row_other][7] = Square(row_other, 7, Rook(color))

        # Queen
        self.squares[row_other][3] = Square(row_other, 3, Queen(color))

        # King
        self.squares[row_other][4] = Square(row_other, 4, King(color))

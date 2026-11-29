from const import *
from square import Square
from piece import *
from move import Move

PROMOTION_PIECES = {'queen': Queen, 'rook': Rook, 'bishop': Bishop, 'knight': Knight}
PIECE_LETTERS = {'king': 'K', 'queen': 'Q', 'rook': 'R', 'bishop': 'B', 'knight': 'N', 'pawn': ''}
FILES = 'abcdefgh'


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

    def _make(self, move):
        """Plays a move on the board and returns a record that _unmake can use to undo it.
        Used both for real moves and for 'what if' moves when checking legality / by the AI."""
        initial = move.initial
        final = move.final
        piece = self.squares[initial.row][initial.col].piece
        record = {'piece': piece, 'moved': piece.moved, 'last_move': self.last_move,
                  'changes': [], 'rook': None}

        def set_square(row, col, p):
            record['changes'].append((row, col, self.squares[row][col].piece))
            self.squares[row][col].piece = p

        captured = self.squares[final.row][final.col].piece

        # en passant: pawn moves diagonally onto an empty square
        if isinstance(piece, Pawn) and initial.col != final.col and captured is None:
            captured = self.squares[initial.row][final.col].piece
            set_square(initial.row, final.col, None)

        set_square(initial.row, initial.col, None)

        # pawn promotion
        new_piece = piece
        if isinstance(piece, Pawn) and final.row in (0, 7):
            new_piece = PROMOTION_PIECES[move.promotion or 'queen'](piece.color)
            new_piece.moved = True
        set_square(final.row, final.col, new_piece)

        # castling: king moves two squares, so move the rook next to it
        if isinstance(piece, King) and abs(final.col - initial.col) == 2:
            rook_from, rook_to = (7, 5) if final.col > initial.col else (0, 3)
            rook = self.squares[initial.row][rook_from].piece
            if rook is not None:
                record['rook'] = (rook, rook.moved)
                rook.moved = True
            set_square(initial.row, rook_from, None)
            set_square(initial.row, rook_to, rook)

        piece.moved = True
        self.last_move = move
        record['captured'] = captured
        return record

    def _unmake(self, record):
        for row, col, p in reversed(record['changes']):
            self.squares[row][col].piece = p
        record['piece'].moved = record['moved']
        if record['rook'] is not None:
            rook, moved = record['rook']
            rook.moved = moved
        self.last_move = record['last_move']

    def move(self, piece, move):
        """Applies a move for real. Returns True if a piece was captured."""
        record = self._make(move)
        piece.clear_moves()
        return record['captured'] is not None

    def valid_move(self, piece, move):
        return move in piece.moves

    # ------------------------------------------------------------------
    # check / checkmate detection
    # ------------------------------------------------------------------

    def in_check(self, piece, move):
        """Would making this move leave the moving side's king in check?"""
        record = self._make(move)
        result = self.king_in_check(piece.color)
        self._unmake(record)
        return result

    def square_attacked(self, row, col, color):
        """Is the square (row, col) attacked by any piece that is not `color`?
        Looks outwards from the square instead of generating every enemy move."""
        sq = self.squares

        def enemy(r, c, names):
            p = sq[r][c].piece
            return p is not None and p.color != color and p.name in names

        # knights
        for dr, dc in ((-2, 1), (-1, 2), (1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1)):
            r, c = row + dr, col + dc
            if 0 <= r < 8 and 0 <= c < 8 and enemy(r, c, ('knight',)):
                return True

        # pawns (an enemy pawn attacks diagonally towards us)
        enemy_dir = 1 if color == 'white' else -1  # direction enemy pawns move in
        r = row - enemy_dir
        for c in (col - 1, col + 1):
            if 0 <= r < 8 and 0 <= c < 8 and enemy(r, c, ('pawn',)):
                return True

        # enemy king next to the square
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                r, c = row + dr, col + dc
                if 0 <= r < 8 and 0 <= c < 8 and enemy(r, c, ('king',)):
                    return True

        # sliding pieces: rooks/queens in straight lines, bishops/queens diagonally
        for directions, names in ((((-1, 0), (1, 0), (0, -1), (0, 1)), ('rook', 'queen')),
                                  (((-1, -1), (-1, 1), (1, -1), (1, 1)), ('bishop', 'queen'))):
            for dr, dc in directions:
                r, c = row + dr, col + dc
                while 0 <= r < 8 and 0 <= c < 8:
                    p = sq[r][c].piece
                    if p is not None:
                        if p.color != color and p.name in names:
                            return True
                        break
                    r += dr
                    c += dc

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

    def position_key(self, next_player):
        """A string describing the position, used to spot threefold repetition."""
        parts = []
        for row in range(ROWS):
            for col in range(COLS):
                p = self.squares[row][col].piece
                if p is None:
                    parts.append('.')
                else:
                    letter = PIECE_LETTERS[p.name] or 'P'
                    letter = letter if p.color == 'white' else letter.lower()
                    # kings/rooks that haven't moved matter for castling rights
                    if p.name in ('king', 'rook') and not p.moved:
                        letter += '*'
                    parts.append(letter)
        parts.append(next_player)
        lm = self.last_move
        if lm is not None:
            p = self.squares[lm.final.row][lm.final.col].piece
            if isinstance(p, Pawn) and abs(lm.final.row - lm.initial.row) == 2:
                parts.append(f'ep{lm.final.col}')
        return ''.join(parts)

    # ------------------------------------------------------------------
    # notation
    # ------------------------------------------------------------------

    @staticmethod
    def square_name(row, col):
        return f'{FILES[col]}{8 - row}'

    def san(self, move):
        """Standard algebraic notation for a legal move (e.g. Nf3, exd5, O-O, e8=Q+).
        Call this BEFORE the move is played."""
        initial, final = move.initial, move.final
        piece = self.squares[initial.row][initial.col].piece
        target = self.squares[final.row][final.col].piece
        dest = self.square_name(final.row, final.col)

        if isinstance(piece, King) and abs(final.col - initial.col) == 2:
            text = 'O-O' if final.col > initial.col else 'O-O-O'
        elif isinstance(piece, Pawn):
            capture = initial.col != final.col
            text = (FILES[initial.col] + 'x' if capture else '') + dest
            if final.row in (0, 7):
                text += '=' + PIECE_LETTERS[move.promotion or 'queen']
        else:
            # if another piece of the same type can also reach the square, say which one moved
            others = []
            for row in range(ROWS):
                for col in range(COLS):
                    p = self.squares[row][col].piece
                    if (p is not None and p is not piece and p.name == piece.name
                            and p.color == piece.color):
                        saved = p.moves
                        self.calc_move(p, row, col, bool=True)
                        if any(m.final == final for m in p.moves):
                            others.append((row, col))
                        p.moves = saved
            extra = ''
            if others:
                if all(c != initial.col for r, c in others):
                    extra = FILES[initial.col]
                elif all(r != initial.row for r, c in others):
                    extra = str(8 - initial.row)
                else:
                    extra = self.square_name(initial.row, initial.col)
            text = PIECE_LETTERS[piece.name] + extra + ('x' if target else '') + dest

        # check / checkmate suffix
        record = self._make(move)
        opponent = 'black' if piece.color == 'white' else 'white'
        if self.king_in_check(opponent):
            text += '+' if self.has_valid_moves(opponent) else '#'
        self._unmake(record)
        return text

    # ------------------------------------------------------------------
    # move generation
    # ------------------------------------------------------------------

    def calc_move(self, piece, row, col, bool=True):  # calculates valid moves
        # bool=True  -> only legal moves (doesn't leave own king in check)
        # bool=False -> all pseudo-legal moves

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

            # castling (only when checking legal moves)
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
                    if all(not self.square_attacked(row, c, piece.color) for c in path_cols):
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

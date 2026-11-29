class Square:

    def __init__(self, row, col, piece=None):
        self.row = row
        self.col = col
        self.piece = piece

    def has_piece(self):
        return self.piece != None

    def __eq__(self, other):
        return self.row == other.row and self.col == other.col

    def isempty(self):
        return not self.has_piece()

    def has_team_piece(self, color):
        return self.has_piece() and self.piece.color == color

    def has_oponent_piece(self, color):
        return self.has_piece() and self.piece.color != color

    def isempty_or_oponent(self, color):
        return self.isempty() or self.has_oponent_piece(color)

    @staticmethod  # decorator
    def in_range(*args):  # recieves arguments
        for arg in args:
            if arg < 0 or arg > 7:
                return False

        return True



import pygame

from const import *
from board import board
from Clicker import clicker
from config import Config
from images import get_image


class Game:
    def __init__(self, muted=False):
        self.muted = muted
        self.config = Config(muted)
        self.reset()

    def reset(self):
        self.next_player = 'white'
        self.board = board()
        self.clicker = clicker()
        self.game_over = False
        self.result_text = ''
        self.in_check = False

    # blit methods

    def show_bg(self, surface):
        for row in range(ROWS):
            for col in range(COLS):
                if (row + col) % 2 == 0:
                    color = (228, 232, 240)  # light gray
                else:
                    color = (99, 106, 117)  # dark gray/blueish

                rect = (col * SQSIZE, row * SQSIZE, SQSIZE, SQSIZE)
                pygame.draw.rect(surface, color, rect)

    def show_pieces(self, surface):
        for row in range(ROWS):
            for col in range(COLS):
                # checks for piece
                if self.board.squares[row][col].has_piece():
                    piece = self.board.squares[row][col].piece

                    # all pieces except dragger piece
                    if piece is not self.clicker.piece:
                        piece.set_texture(size=80)
                        img = get_image(piece.texture)
                        img_center = col * SQSIZE + SQSIZE // 2, row * SQSIZE + SQSIZE // 2  # centers image
                        piece.texture_rect = img.get_rect(center=img_center)
                        surface.blit(img, piece.texture_rect)

    def show_moves(self, surface):
        if self.clicker.dragging:
            piece = self.clicker.piece

            # loop all valid moves
            for move in piece.moves:
                center = (move.final.col * SQSIZE + SQSIZE // 2, move.final.row * SQSIZE + SQSIZE // 2)
                if self.board.squares[move.final.row][move.final.col].has_piece():
                    # capture = ring around the target
                    pygame.draw.circle(surface, (81, 87, 83), center, SQSIZE // 2 - 4, 6)
                else:
                    # quiet move = dot
                    pygame.draw.circle(surface, (81, 87, 83), center, SQSIZE // 7)

    def show_last_move(self, surface):
        if self.board.last_move:
            initial = self.board.last_move.initial
            final = self.board.last_move.final

            for pos in [initial, final]:
                color = (166, 224, 211) if (pos.row + pos.col) % 2 == 0 else (76, 125, 114)
                rect = (pos.col * SQSIZE, pos.row * SQSIZE, SQSIZE, SQSIZE)
                pygame.draw.rect(surface, color, rect)

    def show_check(self, surface):
        # red square under the king of the side to move if it is in check
        if self.in_check:
            row, col = self.board.find_king(self.next_player)
            rect = (col * SQSIZE, row * SQSIZE, SQSIZE, SQSIZE)
            pygame.draw.rect(surface, (214, 80, 80), rect)

    def show_game_over(self, surface):
        if not self.game_over:
            return
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        surface.blit(overlay, (0, 0))

        big = pygame.font.SysFont('arial', 64, bold=True)
        small = pygame.font.SysFont('arial', 28)
        title = big.render(self.result_text, True, (255, 255, 255))
        hint = small.render('Press R to play again or Esc to quit', True, (220, 220, 220))
        surface.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 30)))
        surface.blit(hint, hint.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 40)))

    def show_all(self, surface):
        self.show_bg(surface)
        self.show_last_move(surface)
        self.show_check(surface)
        self.show_moves(surface)
        self.show_pieces(surface)
        if self.clicker.dragging:
            self.clicker.update_blit(surface)
        self.show_game_over(surface)

    # other methods

    def next_turn(self):
        self.next_player = 'white' if self.next_player == 'black' else 'black'
        self.check_game_over()

    def check_game_over(self):
        b = self.board
        self.in_check = b.king_in_check(self.next_player)
        if not b.has_valid_moves(self.next_player):
            self.game_over = True
            if self.in_check:
                winner = 'White' if self.next_player == 'black' else 'Black'
                self.result_text = f'Checkmate - {winner} wins'
            else:
                self.result_text = 'Stalemate - Draw'
        elif b.insufficient_material():
            self.game_over = True
            self.result_text = 'Draw - Insufficient material'

        if self.game_over:
            self.update_stats()

    def update_stats(self):
        """Keeps a simple win/loss/draw tally in stats.txt for the Stats screen."""
        import os
        path = os.path.join(BASE_DIR, 'stats.txt')
        stats = {'white': 0, 'black': 0, 'draw': 0}
        try:
            with open(path) as f:
                for line in f:
                    key, value = line.strip().split('=')
                    stats[key] = int(value)
        except (OSError, ValueError):
            pass
        if self.result_text.startswith('Checkmate'):
            stats['white' if 'White' in self.result_text else 'black'] += 1
        else:
            stats['draw'] += 1
        try:
            with open(path, 'w') as f:
                for key, value in stats.items():
                    f.write(f'{key}={value}\n')
        except OSError:
            pass

    def play_sound(self, captured=False):
        if self.muted:
            return
        if captured:
            self.config.capture_sound.play()
        else:
            self.config.move_sound.play()

import copy
import os
import threading
import time

import pygame

from const import *
from board import board, PROMOTION_PIECES
from Clicker import clicker
from config import Config
from images import get_image
from move import Move
from piece import Pawn
from square import Square
from ai import AI, PIECE_VALUES

# panel colours
PANEL_BG = (30, 32, 38)
PANEL_CARD = (42, 45, 53)
TEXT = (236, 236, 240)
MUTED_TEXT = (154, 158, 170)
ACCENT = (255, 152, 0)
BUTTON = (53, 57, 68)
BUTTON_HOVER = (68, 73, 87)


def set_palette(accent=None, light=False):
    """Matches the game panel to the colours chosen in the menu settings."""
    global PANEL_BG, PANEL_CARD, TEXT, MUTED_TEXT, ACCENT, BUTTON, BUTTON_HOVER
    if accent:
        accent = accent.lstrip("#")
        ACCENT = tuple(int(accent[i:i + 2], 16) for i in (0, 2, 4))
    if light:
        PANEL_BG, PANEL_CARD = (243, 244, 247), (255, 255, 255)
        TEXT, MUTED_TEXT = (30, 32, 38), (107, 112, 128)
        BUTTON, BUTTON_HOVER = (226, 229, 236), (211, 215, 224)

PROMOTION_ORDER = ['queen', 'rook', 'bishop', 'knight']
ANIMATION_TIME = 0.15  # seconds a piece takes to slide to its new square


class Game:
    def __init__(self, muted=False, ai_color=None, ai_level='medium', player_name='Player'):
        self.player_name = player_name
        self.muted = muted
        self.config = Config(muted)
        self.ai_color = ai_color          # None = two player, otherwise the colour the computer plays
        self.ai_level = ai_level
        self.theme_index = 0
        self.flipped = ai_color == 'white'  # human always plays from the bottom
        self.fonts = {
            'title': pygame.font.SysFont('segoeui', 30, bold=True),
            'big': pygame.font.SysFont('segoeui', 56, bold=True),
            'normal': pygame.font.SysFont('segoeui', 20),
            'bold': pygame.font.SysFont('segoeui', 20, bold=True),
            'small': pygame.font.SysFont('segoeui', 16),
            'coord': pygame.font.SysFont('segoeui', 15, bold=True),
        }
        self.buttons = []
        self.mouse_pos = (0, 0)
        self.reset()

    def reset(self):
        self.next_player = 'white'
        self.board = board()
        self.clicker = clicker()
        self.game_over = False
        self.result_text = ''
        self.result_detail = ''
        self.in_check = False
        self.selected = None              # (row, col) of the selected piece
        self.pending_promotion = None     # (piece, move) waiting for the player to pick a piece
        self.history = []                 # snapshots for undo
        self.san_list = []                # move list in chess notation
        self.lost = {'white': [], 'black': []}  # pieces each side has lost
        self.halfmove_clock = 0           # for the 50-move rule
        self.positions = {self.board.position_key('white'): 1}
        self.anim = None
        self.ai_generation = getattr(self, 'ai_generation', 0) + 1
        self.ai_thinking = False
        self.ai_result = None

    # ------------------------------------------------------------------
    # coordinates (the board can be flipped)
    # ------------------------------------------------------------------

    def to_screen(self, row, col):
        if self.flipped:
            row, col = 7 - row, 7 - col
        return col * SQSIZE, row * SQSIZE

    def to_board(self, pos):
        x, y = pos
        row, col = y // SQSIZE, x // SQSIZE
        if self.flipped:
            row, col = 7 - row, 7 - col
        return row, col

    def is_human_turn(self):
        return self.ai_color != self.next_player and not self.game_over

    # ------------------------------------------------------------------
    # playing moves
    # ------------------------------------------------------------------

    def select(self, row, col):
        piece = self.board.squares[row][col].piece
        self.board.calc_move(piece, row, col, bool=True)
        self.selected = (row, col)

    def deselect(self):
        if self.selected:
            piece = self.board.squares[self.selected[0]][self.selected[1]].piece
            if piece:
                piece.clear_moves()
        self.selected = None

    def try_move(self, row, col, animate=True):
        """Tries to move the selected piece to (row, col). Returns True if it moved."""
        if not self.selected:
            return False
        r, c = self.selected
        piece = self.board.squares[r][c].piece
        move = Move(Square(r, c), Square(row, col))
        if piece is None or not self.board.valid_move(piece, move):
            return False
        if isinstance(piece, Pawn) and row in (0, 7):
            self.pending_promotion = (piece, move)  # ask which piece first
            return True
        self.make_move(piece, move, animate)
        return True

    def choose_promotion(self, name):
        piece, move = self.pending_promotion
        self.pending_promotion = None
        move.promotion = name
        self.make_move(piece, move, animate=False)

    def make_move(self, piece, move, animate=True):
        b = self.board
        self.history.append(self.snapshot())

        initial, final = move.initial, move.final
        target = b.squares[final.row][final.col].piece
        if target is None and isinstance(piece, Pawn) and initial.col != final.col:
            target = b.squares[initial.row][final.col].piece  # en passant
        was_pawn = isinstance(piece, Pawn)

        self.san_list.append(b.san(move))
        captured = b.move(piece, move)
        if target is not None:
            self.lost[target.color].append(target.name)

        self.halfmove_clock = 0 if (captured or was_pawn) else self.halfmove_clock + 1
        self.selected = None

        if animate:
            moved_piece = b.squares[final.row][final.col].piece
            self.anim = {'piece': moved_piece, 'from': self.to_screen(initial.row, initial.col),
                         'to': self.to_screen(final.row, final.col), 'start': time.time()}

        self.play_sound(captured)
        self.next_turn()

    def snapshot(self):
        return (copy.deepcopy(self.board), self.next_player, list(self.san_list),
                copy.deepcopy(self.lost), self.halfmove_clock, dict(self.positions))

    def undo(self):
        if not self.history:
            return
        # against the computer, take back the computer's reply too
        # (if it's the computer's turn, only the player's last move needs undoing)
        steps = 1
        if self.ai_color is not None and self.next_player != self.ai_color:
            steps = 2
        steps = min(steps, len(self.history))
        for _ in range(steps):
            state = self.history.pop()
        (self.board, self.next_player, self.san_list, self.lost,
         self.halfmove_clock, self.positions) = state
        self.game_over = False
        self.result_text = self.result_detail = ''
        self.selected = None
        self.pending_promotion = None
        self.anim = None
        self.clicker.undrag_piece()
        self.in_check = self.board.king_in_check(self.next_player)
        # forget any move the computer was working on
        self.ai_generation += 1
        self.ai_thinking = False
        self.ai_result = None

    def next_turn(self):
        self.next_player = 'white' if self.next_player == 'black' else 'black'
        key = self.board.position_key(self.next_player)
        self.positions[key] = self.positions.get(key, 0) + 1
        self.check_game_over(key)

    def check_game_over(self, key):
        b = self.board
        self.in_check = b.king_in_check(self.next_player)
        if not b.has_valid_moves(self.next_player):
            self.game_over = True
            if self.in_check:
                winner = 'White' if self.next_player == 'black' else 'Black'
                self.result_text = 'Checkmate'
                self.result_detail = f'{winner} wins'
            else:
                self.result_text = 'Stalemate'
                self.result_detail = 'Draw'
        elif b.insufficient_material():
            self.game_over, self.result_text, self.result_detail = True, 'Draw', 'Insufficient material'
        elif self.positions[key] >= 3:
            self.game_over, self.result_text, self.result_detail = True, 'Draw', 'Threefold repetition'
        elif self.halfmove_clock >= 100:
            self.game_over, self.result_text, self.result_detail = True, 'Draw', '50-move rule'

        if self.game_over:
            self.update_stats()

    # ------------------------------------------------------------------
    # computer opponent (runs in a background thread so the window stays responsive)
    # ------------------------------------------------------------------

    def update(self):
        if self.anim and time.time() - self.anim['start'] > ANIMATION_TIME:
            self.anim = None

        if self.ai_color != self.next_player or self.game_over:
            return

        if not self.ai_thinking and self.anim is None:
            self.ai_thinking = True
            self.ai_result = None
            generation = self.ai_generation
            board_copy = copy.deepcopy(self.board)
            ai = AI(self.ai_color, AI_LEVELS.get(self.ai_level, 2))
            started = time.time()

            def think():
                move = ai.best_move(board_copy)
                # always "think" for a moment so the reply doesn't feel instant
                time.sleep(max(0.0, 0.4 - (time.time() - started)))
                self.ai_result = (generation, move)

            threading.Thread(target=think, daemon=True).start()

        elif self.ai_thinking and self.ai_result is not None:
            generation, move = self.ai_result
            self.ai_thinking = False
            self.ai_result = None
            if generation != self.ai_generation or move is None:
                return
            ir, ic, fr, fc = move.initial.row, move.initial.col, move.final.row, move.final.col
            piece = self.board.squares[ir][ic].piece
            self.select(ir, ic)
            real_move = Move(Square(ir, ic), Square(fr, fc), promotion=move.promotion)
            if self.board.valid_move(piece, real_move):
                self.make_move(piece, real_move)
            else:
                self.deselect()

    # ------------------------------------------------------------------
    # drawing the board
    # ------------------------------------------------------------------

    def show_bg(self, surface):
        _, light, dark = THEMES[self.theme_index]
        for row in range(ROWS):
            for col in range(COLS):
                color = light if (row + col) % 2 == 0 else dark
                pygame.draw.rect(surface, color, (col * SQSIZE, row * SQSIZE, SQSIZE, SQSIZE))

    def highlight(self, surface, row, col, rgba):
        x, y = self.to_screen(row, col)
        overlay = pygame.Surface((SQSIZE, SQSIZE), pygame.SRCALPHA)
        overlay.fill(rgba)
        surface.blit(overlay, (x, y))

    def show_last_move(self, surface):
        if self.board.last_move:
            for pos in (self.board.last_move.initial, self.board.last_move.final):
                self.highlight(surface, pos.row, pos.col, (255, 214, 0, 90))

    def show_selected(self, surface):
        if self.selected:
            self.highlight(surface, self.selected[0], self.selected[1], (*ACCENT, 120))

    def show_check(self, surface):
        if self.in_check:
            pos = self.board.find_king(self.next_player)
            if pos:
                x, y = self.to_screen(*pos)
                glow = pygame.Surface((SQSIZE, SQSIZE), pygame.SRCALPHA)
                for radius, alpha in ((SQSIZE // 2, 90), (SQSIZE // 3, 140)):
                    pygame.draw.circle(glow, (230, 40, 40, alpha), (SQSIZE // 2, SQSIZE // 2), radius)
                surface.blit(glow, (x, y))

    def show_coordinates(self, surface):
        _, light, dark = THEMES[self.theme_index]
        font = self.fonts['coord']
        for i in range(8):
            # rank numbers down the left edge, file letters along the bottom
            row = 7 - i if self.flipped else i
            col = 7 - i if self.flipped else i
            rank_color = dark if i % 2 == 0 else light
            file_color = light if i % 2 == 0 else dark
            surface.blit(font.render(str(8 - row), True, rank_color), (4, i * SQSIZE + 2))
            letter = font.render('abcdefgh'[col], True, file_color)
            surface.blit(letter, ((i + 1) * SQSIZE - letter.get_width() - 4, BOARD_SIZE - letter.get_height() - 2))

    def show_moves(self, surface):
        if not self.selected:
            return
        piece = self.board.squares[self.selected[0]][self.selected[1]].piece
        if piece is None:
            return
        overlay = pygame.Surface((BOARD_SIZE, BOARD_SIZE), pygame.SRCALPHA)
        for move in piece.moves:
            x, y = self.to_screen(move.final.row, move.final.col)
            center = (x + SQSIZE // 2, y + SQSIZE // 2)
            capture = self.board.squares[move.final.row][move.final.col].has_piece() or \
                (isinstance(piece, Pawn) and move.final.col != move.initial.col)
            if capture:
                pygame.draw.circle(overlay, (20, 20, 20, 90), center, SQSIZE // 2 - 3, 7)
            else:
                pygame.draw.circle(overlay, (20, 20, 20, 90), center, SQSIZE // 7)
        surface.blit(overlay, (0, 0))

    def show_hover(self, surface):
        x, y = self.mouse_pos
        if self.clicker.dragging and 0 <= x < BOARD_SIZE and 0 <= y < BOARD_SIZE:
            col, row = x // SQSIZE, y // SQSIZE
            pygame.draw.rect(surface, (255, 255, 255), (col * SQSIZE, row * SQSIZE, SQSIZE, SQSIZE), 4)

    def show_pieces(self, surface):
        anim_piece = self.anim['piece'] if self.anim else None
        for row in range(ROWS):
            for col in range(COLS):
                piece = self.board.squares[row][col].piece
                if piece is None or piece is self.clicker.piece or piece is anim_piece:
                    continue
                piece.set_texture(size=80)
                img = get_image(piece.texture)
                x, y = self.to_screen(row, col)
                piece.texture_rect = img.get_rect(center=(x + SQSIZE // 2, y + SQSIZE // 2))
                surface.blit(img, piece.texture_rect)

        if self.anim:
            t = min(1.0, (time.time() - self.anim['start']) / ANIMATION_TIME)
            t = 1 - (1 - t) ** 3  # ease out
            (x1, y1), (x2, y2) = self.anim['from'], self.anim['to']
            x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
            piece = self.anim['piece']
            piece.set_texture(size=80)
            img = get_image(piece.texture)
            surface.blit(img, img.get_rect(center=(x + SQSIZE // 2, y + SQSIZE // 2)))

    # ------------------------------------------------------------------
    # promotion picker and game over screen
    # ------------------------------------------------------------------

    def promotion_rects(self):
        piece, move = self.pending_promotion
        x, _ = self.to_screen(move.final.row, move.final.col)
        top = self.to_screen(move.final.row, move.final.col)[1]
        step = SQSIZE if top == 0 else -SQSIZE  # grow away from the board edge
        return [(name, pygame.Rect(x, top + i * step, SQSIZE, SQSIZE)) for i, name in enumerate(PROMOTION_ORDER)]

    def show_promotion(self, surface):
        if not self.pending_promotion:
            return
        dim = pygame.Surface((BOARD_SIZE, BOARD_SIZE), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 120))
        surface.blit(dim, (0, 0))
        color = self.pending_promotion[0].color
        for name, rect in self.promotion_rects():
            hover = rect.collidepoint(self.mouse_pos)
            pygame.draw.rect(surface, (255, 230, 180) if hover else (245, 245, 245), rect, border_radius=8)
            pygame.draw.rect(surface, ACCENT, rect, 3, border_radius=8)
            img = get_image(os.path.join(ASSETS_DIR, 'images', 'imgs-80px', f'{color}_{name}.png'))
            surface.blit(img, img.get_rect(center=rect.center))

    def promotion_click(self, pos):
        for name, rect in self.promotion_rects():
            if rect.collidepoint(pos):
                self.choose_promotion(name)
                return
        self.pending_promotion = None  # clicked elsewhere: cancel

    def show_game_over(self, surface):
        if not self.game_over or self.anim:
            return
        overlay = pygame.Surface((BOARD_SIZE, BOARD_SIZE), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        surface.blit(overlay, (0, 0))
        card = pygame.Rect(0, 0, 460, 220)
        card.center = (BOARD_SIZE // 2, BOARD_SIZE // 2)
        pygame.draw.rect(surface, PANEL_BG, card, border_radius=16)
        pygame.draw.rect(surface, ACCENT, card, 3, border_radius=16)
        title = self.fonts['big'].render(self.result_text, True, TEXT)
        detail = self.fonts['bold'].render(self.result_detail, True, ACCENT)
        hint = self.fonts['small'].render('R = new game     U = undo     Esc = quit', True, MUTED_TEXT)
        surface.blit(title, title.get_rect(center=(card.centerx, card.y + 70)))
        surface.blit(detail, detail.get_rect(center=(card.centerx, card.y + 130)))
        surface.blit(hint, hint.get_rect(center=(card.centerx, card.y + 180)))

    # ------------------------------------------------------------------
    # side panel
    # ------------------------------------------------------------------

    def material(self, color):
        """Material advantage for color, in pawns."""
        lost_value = lambda c: sum(PIECE_VALUES[n] for n in self.lost[c]) // 100
        return lost_value('black' if color == 'white' else 'white') - lost_value(color)

    def show_panel(self, surface):
        x0 = BOARD_SIZE
        pygame.draw.rect(surface, PANEL_BG, (x0, 0, PANEL_WIDTH, HEIGHT))
        f = self.fonts
        pad = 20
        x = x0 + pad
        width = PANEL_WIDTH - 2 * pad

        # title + mode
        surface.blit(f['title'].render('Castle Creeper', True, ACCENT), (x, 14))
        if self.ai_color:
            mode = f'{self.player_name} vs Computer ({self.ai_level.capitalize()})'
        else:
            mode = 'Two Player'
        surface.blit(f['small'].render(mode, True, MUTED_TEXT), (x, 56))

        # whose turn
        card = pygame.Rect(x, 86, width, 56)
        pygame.draw.rect(surface, PANEL_CARD, card, border_radius=14)
        dot = (245, 245, 245) if self.next_player == 'white' else (20, 20, 20)
        pygame.draw.circle(surface, dot, (card.x + 26, card.centery), 12)
        pygame.draw.circle(surface, MUTED_TEXT, (card.x + 26, card.centery), 12, 2)
        if self.game_over:
            status = f'{self.result_text} - {self.result_detail}'
        elif self.ai_color == self.next_player:
            status = 'Computer is thinking' + '.' * (int(time.time() * 3) % 4)
        else:
            status = f'{self.next_player.capitalize()} to move'
            if self.in_check:
                status += ' - Check!'
        status_font = f['bold'] if len(status) < 26 else f['small']
        surface.blit(status_font.render(status, True, TEXT), (card.x + 50, card.centery - status_font.get_height() // 2))

        # captured pieces
        y = 158
        for color in ('black', 'white'):
            # pieces this side has captured = pieces the other side lost
            enemy = 'white' if color == 'black' else 'black'
            names = sorted(self.lost[enemy], key=lambda n: -PIECE_VALUES[n])
            label = f['small'].render(f'{color.capitalize()} captured', True, MUTED_TEXT)
            surface.blit(label, (x, y))
            adv = self.material(color)
            if adv > 0:
                surface.blit(f['small'].render(f'+{adv}', True, ACCENT), (x + width - 30, y))
            if names:
                # light strip behind the icons so dark pieces show up on the dark panel
                strip = pygame.Rect(x, y + 20, min(width, 12 + 18 * len(names)), 30)
                pygame.draw.rect(surface, (200, 203, 212), strip, border_radius=8)
            px = x + 2
            for name in names:
                img = get_image(os.path.join(ASSETS_DIR, 'images', 'imgs-80px', f'{enemy}_{name}.png'), 28)
                surface.blit(img, (px, y + 21))
                px += 18
            y += 56

        # move list
        list_top = y + 6
        list_rect = pygame.Rect(x, list_top, width, 560 - list_top)
        pygame.draw.rect(surface, PANEL_CARD, list_rect, border_radius=14)
        surface.blit(f['bold'].render('Moves', True, TEXT), (x + 12, list_top + 8))
        line_h = 24
        max_lines = (list_rect.height - 44) // line_h
        pairs = [self.san_list[i:i + 2] for i in range(0, len(self.san_list), 2)]
        first = max(0, len(pairs) - max_lines)
        for i, pair in enumerate(pairs[first:]):
            n = first + i + 1
            ly = list_top + 40 + i * line_h
            surface.blit(f['small'].render(f'{n}.', True, MUTED_TEXT), (x + 12, ly))
            for j, text in enumerate(pair):
                is_last = (first + i) * 2 + j == len(self.san_list) - 1
                surface.blit(f['normal'].render(text, True, ACCENT if is_last else TEXT), (x + 60 + j * 100, ly - 2))
        if not self.san_list:
            surface.blit(f['small'].render('No moves yet', True, MUTED_TEXT), (x + 12, list_top + 40))

        # buttons
        sound = 'Sound: Off' if self.muted else 'Sound: On'
        theme = f'Theme: {THEMES[self.theme_index][0]}'
        labels = [('New Game', 'new'), ('Undo', 'undo'), ('Flip Board', 'flip'), (theme, 'theme'),
                  (sound, 'sound'), ('Quit', 'quit')]
        self.buttons = []
        bw, bh, gap = (width - 10) // 2, 42, 10
        for i, (label, action) in enumerate(labels):
            rect = pygame.Rect(x + (i % 2) * (bw + gap), 578 + (i // 2) * (bh + gap), bw, bh)
            hover = rect.collidepoint(self.mouse_pos)
            if action == 'new':  # main button uses the accent colour, like the menu's Play button
                color = tuple(min(255, c + 25) for c in ACCENT) if hover else ACCENT
                text_color = (255, 255, 255)
            else:
                color = BUTTON_HOVER if hover else BUTTON
                text_color = TEXT
            pygame.draw.rect(surface, color, rect, border_radius=12)
            text = f['bold' if action == 'new' else 'small'].render(label, True, text_color)
            surface.blit(text, text.get_rect(center=rect.center))
            self.buttons.append((rect, action))

        hint = f['small'].render('R new · U undo · F flip · T theme · M mute', True, MUTED_TEXT)
        surface.blit(hint, (x, HEIGHT - 30))

    def panel_click(self, pos):
        for rect, action in self.buttons:
            if rect.collidepoint(pos):
                self.do_action(action)
                return

    def do_action(self, action):
        if action == 'new':
            self.reset()
        elif action == 'undo':
            self.undo()
        elif action == 'flip':
            self.flipped = not self.flipped
            self.anim = None
        elif action == 'theme':
            self.theme_index = (self.theme_index + 1) % len(THEMES)
        elif action == 'sound':
            self.muted = not self.muted
        elif action == 'quit':
            pygame.event.post(pygame.event.Event(pygame.QUIT))

    # ------------------------------------------------------------------

    def show_all(self, surface):
        self.show_bg(surface)
        self.show_last_move(surface)
        self.show_selected(surface)
        self.show_check(surface)
        self.show_coordinates(surface)
        self.show_moves(surface)
        self.show_hover(surface)
        self.show_pieces(surface)
        if self.clicker.dragging:
            self.clicker.update_blit(surface)
        self.show_promotion(surface)
        self.show_game_over(surface)
        self.show_panel(surface)

    # other methods

    def update_stats(self):
        """Keeps a simple tally in stats.txt for the Stats screen."""
        path = os.path.join(BASE_DIR, 'stats.txt')
        stats = {'white': 0, 'black': 0, 'draw': 0, 'player_wins': 0, 'computer_wins': 0}
        try:
            with open(path) as f:
                for line in f:
                    key, value = line.strip().split('=')
                    stats[key] = int(value)
        except (OSError, ValueError):
            pass
        if self.result_text == 'Checkmate':
            winner = 'white' if self.result_detail.startswith('White') else 'black'
            stats[winner] += 1
            if self.ai_color:
                stats['computer_wins' if winner == self.ai_color else 'player_wins'] += 1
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

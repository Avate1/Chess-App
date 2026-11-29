import argparse
import sys

import pygame

from const import *
from game import Game, set_palette


class Main:

    def __init__(self, muted=False, ai_color=None, ai_level='medium', player_name='Player'):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption('Castle Creeper - Chess')
        self.clock = pygame.time.Clock()
        self.game = Game(muted, ai_color, ai_level, player_name)

    def mainloop(self):
        screen = self.screen
        game = self.game

        while True:
            board = game.board  # the board object changes on undo / new game
            clicker = game.clicker

            for event in pygame.event.get():

                # Quit app
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                elif event.type == pygame.KEYDOWN:
                    keys = {pygame.K_r: 'new', pygame.K_u: 'undo', pygame.K_f: 'flip',
                            pygame.K_t: 'theme', pygame.K_m: 'sound'}
                    if event.key == pygame.K_ESCAPE:
                        pygame.quit()
                        sys.exit()
                    elif event.key == pygame.K_z and event.mod & pygame.KMOD_CTRL:
                        game.do_action('undo')
                    elif event.key in keys:
                        game.do_action(keys[event.key])
                    break  # board may have been replaced

                elif event.type == pygame.MOUSEMOTION:
                    game.mouse_pos = event.pos
                    if clicker.dragging:
                        clicker.update_mouse(event.pos)  # updates the mouse so the piece follows it

                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:  # left click
                    x, y = event.pos
                    if x >= BOARD_SIZE:  # side panel
                        game.panel_click(event.pos)
                        break
                    if game.pending_promotion:
                        game.promotion_click(event.pos)
                        continue
                    if not game.is_human_turn():
                        continue

                    row, col = game.to_board(event.pos)
                    clicker.update_mouse(event.pos)

                    # clicking a highlighted square moves the selected piece there (click-to-move)
                    if game.selected and game.selected != (row, col) and game.try_move(row, col):
                        continue

                    piece = board.squares[row][col].piece
                    if piece is not None and piece.color == game.next_player:
                        game.select(row, col)
                        clicker.save_inital(row, col)  # saves the initial square in case of an invalid move
                        clicker.drag_piece(piece)  # saves the piece clicked on to be dragged
                    else:
                        game.deselect()

                # click release
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    if clicker.dragging:
                        clicker.update_mouse(event.pos)
                        x, y = event.pos
                        dropped = False
                        if x < BOARD_SIZE:
                            row, col = game.to_board(event.pos)
                            if (row, col) != (clicker.initial_row, clicker.initial_col):
                                dropped = game.try_move(row, col, animate=False)
                                if not dropped:
                                    game.deselect()
                        clicker.undrag_piece()
                        # dropping back on the same square keeps it selected for click-to-move

            game.update()

            # draw everything
            game.show_all(screen)
            pygame.display.update()
            self.clock.tick(60)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Castle Creeper chess')
    parser.add_argument('--mute', action='store_true', help='start with sound off')
    parser.add_argument('--ai', choices=['white', 'black'], help='colour the computer plays')
    parser.add_argument('--level', choices=list(AI_LEVELS), default='medium', help='computer difficulty')
    parser.add_argument('--accent', help='accent colour as hex, e.g. FF9800')
    parser.add_argument('--light', action='store_true', help='light panel instead of dark')
    parser.add_argument('--name', default='Player', help='player name shown in the panel')
    args = parser.parse_args()

    set_palette(args.accent, args.light)
    main = Main(muted=args.mute, ai_color=args.ai, ai_level=args.level, player_name=args.name)
    main.mainloop()

import sys

import pygame

from const import *
from game import Game
from square import Square
from move import Move


class Main:

    def __init__(self, muted=False):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption('Castle Creeper - Chess')
        self.clock = pygame.time.Clock()
        self.game = Game(muted)

    def mainloop(self):
        screen = self.screen

        while True:
            # the game object can be replaced on restart, so look it up every frame
            game = self.game
            board = game.board
            clicker = game.clicker

            for event in pygame.event.get():

                # Quit app
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_r:  # restart
                        game.reset()
                        break
                    elif event.key == pygame.K_ESCAPE:
                        pygame.quit()
                        sys.exit()

                elif game.game_over:
                    continue  # ignore the mouse once the game has finished

                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:  # left click
                    clicker.update_mouse(event.pos)  # gets the position of the mouse click

                    clicked_row = clicker.mouseY // SQSIZE
                    clicked_col = clicker.mouseX // SQSIZE

                    # Checks for if the square has a piece
                    if Square.in_range(clicked_row, clicked_col) and board.squares[clicked_row][clicked_col].has_piece():
                        piece = board.squares[clicked_row][clicked_col].piece
                        # valid piece (color) ?
                        if piece.color == game.next_player:
                            board.calc_move(piece, clicked_row, clicked_col, bool=True)
                            clicker.save_inital(event.pos)  # saves the initial square in case of an invalid move
                            clicker.drag_piece(piece)  # saves the piece clicked on to be dragged

                # mouse motion
                elif event.type == pygame.MOUSEMOTION:
                    if clicker.dragging:
                        clicker.update_mouse(event.pos)  # updates the mouse so the piece follows it

                # click release
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    if clicker.dragging:
                        clicker.update_mouse(event.pos)

                        released_row = clicker.mouseY // SQSIZE
                        released_col = clicker.mouseX // SQSIZE

                        # create possible move
                        initial = Square(clicker.initial_row, clicker.initial_col)
                        final = Square(released_row, released_col)
                        move = Move(initial, final)

                        # valid move ?
                        if board.valid_move(clicker.piece, move):
                            captured = board.move(clicker.piece, move)

                            # sounds
                            game.play_sound(captured)

                            # NEXT TURN
                            game.next_turn()
                        else:
                            clicker.piece.clear_moves()

                        clicker.undrag_piece()

            # draw everything
            self.game.show_all(screen)
            pygame.display.update()
            self.clock.tick(60)


if __name__ == '__main__':
    main = Main(muted='--mute' in sys.argv)
    main.mainloop()

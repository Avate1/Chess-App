from const import *
from images import get_image


class clicker:
    def __init__(self):
        self.mouseX = 0
        self.mouseY = 0
        self.initial_row = 0
        self.initial_col = 0
        self.piece = None
        self.dragging = False

    def update_blit(self, surface):  # when dragging piece, draws a bigger version of it under the mouse
        # texture change
        self.piece.set_texture(size=128)
        img = get_image(self.piece.texture)
        # center
        img_center = (self.mouseX, self.mouseY)
        self.piece.texture_rect = img.get_rect(center=img_center)
        # blitting
        surface.blit(img, self.piece.texture_rect)

    # other methods

    def update_mouse(self, pos):
        self.mouseX, self.mouseY = pos  # (xcord, ycord) links to the pseudocode with getting position of desired movement

    def save_inital(self, row, col):  # board square the drag started from
        self.initial_row = row
        self.initial_col = col

    def drag_piece(self, piece):  # Upon click drags piece
        self.piece = piece
        self.dragging = True

    def undrag_piece(self):  # Upon release undrags piece
        if self.piece is not None:
            self.piece.set_texture(size=80)
        self.piece = None
        self.dragging = False

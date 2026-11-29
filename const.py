import os

# folder this file lives in, so assets load no matter where the game is started from
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, 'Assests', 'assets')

# board dimensions
ROWS = 8
COLS = 8
BOARD_SIZE = 800
SQSIZE = BOARD_SIZE // COLS

# screen dimensions (board on the left, info panel on the right)
PANEL_WIDTH = 320
WIDTH = BOARD_SIZE + PANEL_WIDTH
HEIGHT = BOARD_SIZE

# board colour themes: (name, light square, dark square)
THEMES = [
    ('Slate', (228, 232, 240), (99, 106, 117)),
    ('Classic', (240, 217, 181), (181, 136, 99)),
    ('Forest', (238, 238, 210), (118, 150, 86)),
    ('Ocean', (222, 227, 230), (120, 148, 168)),
    ('Rose', (245, 225, 225), (176, 110, 120)),
]

# computer difficulty -> search depth (how many moves ahead it looks)
AI_LEVELS = {'easy': 1, 'medium': 2, 'hard': 3}

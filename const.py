import os

# folder this file lives in, so assets load no matter where the game is started from
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, 'Assests', 'assets')

#screen dimensions
WIDTH = 800
HEIGHT = 800

#board dimensions
ROWS = 8
COLS = 8
SQSIZE = WIDTH//COLS

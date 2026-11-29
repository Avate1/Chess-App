# Castle Creeper - NEA Chess App

A two-player chess game written in Python. A KivyMD menu (`main.py`) launches the
pygame chess board (`ChessEngine.py`).

## Features
- Full chess rules: legal-move checking, check, checkmate, stalemate
- Castling (both sides), en passant, pawn promotion (to a queen)
- Draw by insufficient material
- Drag-and-drop pieces with legal move hints, last-move and check highlighting
- Move / capture sounds, with a Mute option in Settings
- Win / draw stats shown on the Profile > Stats screen

## Running
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py          # menu
python ChessEngine.py   # or go straight to the board
```

In game: **R** restarts, **Esc** quits.

# Castle Creeper - NEA Chess App

YR 12 NEA chess game written in Python. A KivyMD menu (`main.py`) launches the
pygame chess board (`ChessEngine.py`).

## Features
- **Play a friend or the computer** - Easy, Medium or Hard, as White or Black
- **Full chess rules** - legal-move checking, check, checkmate, stalemate, castling,
  en passant, promotion (choose queen, rook, bishop or knight)
- **Draws** - stalemate, insufficient material, threefold repetition, 50-move rule
- **Side panel** - whose turn it is, captured pieces and material lead, move list in
  chess notation (e.g. `Nf3`, `exd5`, `O-O`, `Qh4#`)
- **Controls** - drag-and-drop *or* click-to-move, undo, flip board, 5 board themes,
  sound on/off, smooth move animation
- **Stats** - wins/draws and your score against the computer on the Profile > Stats screen

## How the computer plays (`ai.py`)
Minimax search with alpha-beta pruning: it looks 1 (Easy), 2 (Medium) or 3 (Hard)
moves ahead, then keeps following captures (quiescence search) so it doesn't stop
in the middle of an exchange. Positions are scored by material plus piece-square
tables. It runs in a background thread so the window stays responsive.

## Running
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py                               # menu
python ChessEngine.py                        # two player board
python ChessEngine.py --ai black --level hard   # straight into a game vs the computer
```

In game: **R** new game, **U** / **Ctrl+Z** undo, **F** flip, **T** theme, **M** mute, **Esc** quit.

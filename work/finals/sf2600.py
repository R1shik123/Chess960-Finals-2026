import sys,chess.engine
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'YSL-TWIZZY-IITB-CHESSBOT-EDITION/practice'))
from _stockfish import StockfishBot
sf=StockfishBot(elo=2600)
def get_move(board,time_limit):
 return sf.engine.play(board,chess.engine.Limit(time=time_limit)).move

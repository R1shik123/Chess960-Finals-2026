"""Test opponent only. Use the same clock and worker as the entrants."""
import os,sys
sys.path.insert(0,os.environ.get("KIT","kit"))
from practice._fairy import FairyBot
import chess.engine
player = FairyBot(2600)
player.engine.configure({"Move Overhead":60})
def get_move(board,time_limit):
    return player.engine.play(board,chess.engine.Limit(time=time_limit)).move

"""床架、梯子、桌子、书架、柜子的摆放。造型在 assets/bunk.py 和 assets/wood.py。"""
from assets import bunk, wood


def build(L):
    for s in (-1, 1):
        bunk.frame(L, s)
        wood.desk(L, s)
    wood.cabinets(L)

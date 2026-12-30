"""由 dimensions.json 推出各处坐标，所有建模文件共用。"""
import json
from types import SimpleNamespace as NS


def load(path):
    D = json.load(open(path, encoding="utf-8"))
    b, r, p, c = D["bed"], D["room"], D["passage"], D["bathroom"]
    L = NS(D=D)
    L.H, L.W = r["height"], r["wall"]
    # 床前立柱外侧
    L.fw = r["aisle_center_x"] - r["aisle_width"] / 2   # 左排
    L.fe = r["aisle_center_x"] + r["aisle_width"] / 2   # 右排
    L.x0 = L.fw - b["width"] - r["wall_gap"]            # 左墙
    L.x1 = L.fe + b["width"] + r["wall_gap"]            # 右墙
    L.y0 = -r["length"]                                  # 南墙（通道侧）
    L.b0 = -r["bunk_to_window_wall"]                     # 靠窗床的窗侧端
    L.b1 = L.b0 - b["length"]                            # 两张床交界
    L.b2 = L.b1 - b["length"]                            # 上床下桌的末端
    L.pw, L.pc, L.pe = p["west_x"], p["cabinet_front_x"], p["wall_end_x"]
    L.py1 = L.y0 - L.W                                   # 通道起点（墙背面）
    L.py0 = L.py1 - p["length"]                          # 大门所在墙
    L.ph = p["height"]
    L.bx1 = L.pw - L.W                                   # 厕所东墙内侧
    L.bx0 = L.x0
    L.bdoor0 = L.py0 + c["door_y0"]
    L.bdoor1 = L.bdoor0 + c["door_width"]
    L.cub = L.py0 + c["cubicle"]                         # 厕位与洗手区分界
    L.bal = L.W + D["balcony"]["depth"]                  # 阳台外墙内侧 y
    L.bz = -D["balcony"]["floor_drop"]
    return L

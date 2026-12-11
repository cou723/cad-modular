"""openGrid（28 mm ピッチの壁・机用ボード）の部品を返す関数群。

形状は fangpenlin/opengrid（MIT, https://makerrepo.com/r/fangpenlin/opengrid）の
build123d 実装を、build123d 0.13 向けに書き直したもの。公式の openGrid 3D モデルとの
寸法照合はしていない。標準の厚み 6.8 mm（Full）だけを扱い、4 mm の Lite ボードは
含まない。ボードに押し込む Snap は ``opengrid_snap``。印刷した実物との嵌合は未確認。

座標は XY 中心、Z=0 が底面、単位は mm。
"""

import math

import build123d as bd

UNIT = 28.0  # タイルの一辺
THICKNESS = 6.8  # Full ボードの厚み
CORNER_CHAMFER = 4.2  # ボード外周の角の面取り

# 壁の断面（タイル縁から内側へ）。上下対称で、中央ほど薄く、スナップの爪が掛かる段がある。
_WALL_BOTTOM = 1.1  # 面（Z=0）での壁の幅
_WALL_CHAMFER = 0.4
_WALL_BUMP_HEIGHT = 1.0
_WALL_DENT_WIDTH = 0.8  # 中央の壁の幅
_WALL_DENT_HEIGHT = 1.0

# 角の柱（対角方向）の断面
_POST_CHAMFER = 4.2
_POST_OFFSET = 2.6
_POST_BUMP = 1.4


def _check_counts(nx: int, ny: int) -> None:
    if nx < 1 or ny < 1:
        raise ValueError(f"タイル数は1以上にしてください: nx={nx}, ny={ny}")


def _edge_wall() -> bd.Part:
    """タイルの -Y 縁に沿う壁（Z=0..THICKNESS の上下対称）。"""
    half = UNIT / 2
    mid = THICKNESS / 2
    points = [
        (-half, 0.0),
        (-half + _WALL_BOTTOM, 0.0),
        (-half + _WALL_BOTTOM + _WALL_CHAMFER, _WALL_CHAMFER),
        (-half + _WALL_BOTTOM + _WALL_CHAMFER, _WALL_CHAMFER + _WALL_BUMP_HEIGHT),
        (-half + _WALL_DENT_WIDTH, mid - _WALL_DENT_HEIGHT),
        (-half + _WALL_DENT_WIDTH, mid),
        (-half, mid),
    ]
    lower = bd.extrude(
        bd.Plane.YZ * bd.Polygon(*points, align=None), amount=half, both=True
    )
    return lower + bd.mirror(lower, bd.Plane.XY.offset(mid))


def _corner_post() -> bd.Part:
    """タイルの (-X, -Y) 角に立つ、対角方向の柱。"""
    half_diagonal = UNIT * math.sqrt(2) / 2
    offset = _POST_CHAMFER * math.sqrt(2) / 2 + _POST_OFFSET
    mid = THICKNESS / 2
    points = [
        (-half_diagonal, 0.0),
        (-half_diagonal + offset - _POST_BUMP, 0.0),
        (-half_diagonal + offset, _POST_BUMP),
        (-half_diagonal + offset, mid),
        (-half_diagonal, mid),
    ]
    plane = bd.Plane.XZ.rotated((0, 0, 45))
    lower = bd.extrude(plane * bd.Polygon(*points, align=None), amount=UNIT, both=True)
    return lower + bd.mirror(lower, bd.Plane.XY.offset(mid))


def _tile_frame() -> bd.Part:
    """1タイル分の骨組み（四辺の壁と四隅の柱）を、タイルの箱で切り出して返す。"""
    wall = _edge_wall()
    post = _corner_post()
    frame = None
    for quarter in range(4):
        piece = bd.Rot(0, 0, 90 * quarter) * (wall + post)
        frame = piece if frame is None else frame + piece
    box = bd.Box(
        UNIT, UNIT, THICKNESS, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )
    return frame & box


def board(nx: int, ny: int) -> bd.Part:
    """nx×ny タイルの openGrid ボード（Full、厚み 6.8 mm）。Z=0 が底面。"""
    _check_counts(nx, ny)
    frame = _tile_frame()
    width, depth = nx * UNIT, ny * UNIT
    result = None
    for i in range(nx):
        for j in range(ny):
            x = (i - (nx - 1) / 2) * UNIT
            y = (j - (ny - 1) / 2) * UNIT
            tile = bd.Pos(x, y, 0) * frame
            result = tile if result is None else result + tile
    assert result is not None
    result = result.clean()
    # 外周の角を落とす。ボードが外へ向けて作る角だけが対象で、内側の柱には触れない。
    outline = bd.Box(
        width, depth, THICKNESS, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )
    outline = bd.chamfer(outline.edges().filter_by(bd.Axis.Z), length=CORNER_CHAMFER)
    result = (result & outline).clean()
    result.label = f"opengrid_board_{nx}x{ny}"
    return result

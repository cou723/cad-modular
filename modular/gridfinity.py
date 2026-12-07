"""Gridfinity（42 mmピッチ・7 mm高さ単位）の部品を返す関数群。

どの関数も build123d の ``Part`` を返す。原点はXY中心、Z=0 が底面、単位はmm。
寸法はGridfinityの公開仕様（Zack Freedman）と、MITライセンスの実装
（Ruudjhuu/gridfinity_build123d、moritzmhmk/gridfinity-build123d）の値に合わせている。
印刷した実物との嵌合は未確認。
"""

import math

import build123d as bd

PITCH = 42.0  # セルの一辺
HEIGHT_UNIT = 7.0  # 高さ1単位
CLEARANCE = 0.5  # 隣のビンとの隙間。ビンの外形は PITCH - CLEARANCE になる
CORNER_RADIUS = 3.75  # ビン外形の角のR

# 以下の段は、上から下へ（深さ, 下へ向かう内向きのテーパー角）の順に並べる。
FOOT_STEPS = ((2.15, 45.0), (1.8, 0.0), (0.8, 45.0))  # ビンの足
PLATE_STEPS = ((2.15, 45.0), (1.8, 0.0), (0.7, 45.0))  # ベースプレートのポケット
LIP_STEPS = ((1.9, 45.0), (1.8, 0.0), (0.7, 45.0))  # スタッキングリップの内側
FOOT_HEIGHT = sum(depth for depth, _ in FOOT_STEPS)
PLATE_HEIGHT = sum(depth for depth, _ in PLATE_STEPS)

# ポケットの上端の開口と、リップの上端は、本来は幅0の刃先になる。
# 幅0の稜線はソリッドとして壊れやすく印刷もできないので、片側この幅だけ平らに残す。
RIDGE_FLAT = 0.2

# 小部屋の底板の厚さ（足の上端から）。複数セルのビンでは、隣り合う足の間に
# 足の上端まで続く隙間（上端で0.5 mm）が通る。小部屋の底がちょうど足の上端だと、
# その真上の底が抜けて、ビンの底面まで貫通するスリットになる。
FLOOR_THICKNESS = 0.8

# 細い仕切りも作れるようにする。これ未満は小部屋の底の丸めが小さくなりすぎる。
MIN_ROOM = 3.5

MAGNET_DIAMETER = 6.5
MAGNET_DEPTH = 2.4
MAGNET_OFFSET = PITCH / 2 - 8.0  # セル中心から穴の中心まで（縁から8 mm）


def _check_counts(nx: int, ny: int) -> None:
    if nx < 1 or ny < 1:
        raise ValueError(f"セル数は1以上にしてください: nx={nx}, ny={ny}")


def _rounded(width: float, depth: float, radius: float, z: float) -> bd.Face:
    """Z=z に置いた角丸長方形の面。"""
    return bd.Pos(0, 0, z) * bd.RectangleRounded(width, depth, radius)


def _up(face: bd.Face, amount: float) -> bd.Part:
    """面の位置から真上へ押し出す。"""
    return bd.extrude(face, amount=amount, dir=(0, 0, 1))


def _down(face: bd.Face, amount: float, taper: float = 0.0) -> bd.Part:
    """面の位置から真下へ押し出す。taper が正なら下ほど内側へ、負なら外側へ広がる。"""
    return bd.extrude(face, amount=amount, dir=(0, 0, -1), taper=taper)


def _bottom_face(solid: bd.Part) -> bd.Face:
    return solid.faces().sort_by(bd.Axis.Z)[0]


def _stack(top_face: bd.Face, steps: tuple[tuple[float, float], ...]) -> bd.Part:
    """上面から下へ、(深さ, テーパー角)の順に押し出して一つにつなぐ。"""
    face = top_face
    result = None
    for depth, taper in steps:
        solid = _down(face, depth, taper)
        result = solid if result is None else result + solid
        face = _bottom_face(solid)
    assert result is not None
    return result.clean()


def _cell_centers(nx: int, ny: int) -> list[tuple[float, float]]:
    return [
        ((i - (nx - 1) / 2) * PITCH, (j - (ny - 1) / 2) * PITCH)
        for i in range(nx)
        for j in range(ny)
    ]


def _magnet_holes(nx: int, ny: int, z: float) -> list[bd.Part]:
    """各セルの四隅に、Z=z から上へ向かう磁石穴を返す。"""
    hole = _up(
        _rounded(MAGNET_DIAMETER, MAGNET_DIAMETER, MAGNET_DIAMETER / 2 - 1e-3, z),
        MAGNET_DEPTH,
    )
    return [
        bd.Pos(cx + sx * MAGNET_OFFSET, cy + sy * MAGNET_OFFSET, 0) * hole
        for cx, cy in _cell_centers(nx, ny)
        for sx in (-1, 1)
        for sy in (-1, 1)
    ]


def baseplate(
    nx: int,
    ny: int,
    *,
    floor: float | None = None,
    magnet_holes: bool = False,
) -> bd.Part:
    """nx×ny セルのベースプレート。Z=0 が底面。

    ``floor`` はポケットの下に足す底板の厚さ。0（既定）なら底が抜けた骨組みになる。
    ``magnet_holes`` を指定すると各セルの四隅に磁石穴（6.5 Ø×2.4）を開ける。
    磁石穴には底板が要るので、このとき ``floor`` を省くと 3.0 mm にする。
    """
    _check_counts(nx, ny)
    if floor is None:
        floor = 3.0 if magnet_holes else 0.0
    if magnet_holes and floor < MAGNET_DEPTH + 0.4:
        raise ValueError(
            f"磁石穴には底板が{MAGNET_DEPTH + 0.4} mm以上要ります: floor={floor}"
        )

    height = floor + PLATE_HEIGHT
    top_width = PITCH - 2 * RIDGE_FLAT
    top_face = _rounded(top_width, top_width, 4.0 - RIDGE_FLAT, height)
    pocket = _stack(top_face, PLATE_STEPS)
    # 板の上面と同一平面で切ると切り口が不安定なので、ポケットを上へ突き出す。
    pocket = pocket + _up(top_face, 1.0)
    if floor == 0:
        # 骨組みは底が抜けるよう、ポケットを下へも突き出す。
        pocket = pocket + _down(_bottom_face(pocket), 1.0)

    plate = bd.Box(
        nx * PITCH,
        ny * PITCH,
        height,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    )
    for cx, cy in _cell_centers(nx, ny):
        plate = plate - bd.Pos(cx, cy, 0) * pocket
    if magnet_holes:
        for hole in _magnet_holes(nx, ny, floor - MAGNET_DEPTH):
            plate = plate - hole
    plate.label = f"gridfinity_baseplate_{nx}x{ny}"
    return plate


def _rooms(
    width: float,
    depth: float,
    divisions: tuple[int, int],
    wall: float,
    z_bottom: float,
    z_top: float,
) -> list[bd.Part]:
    """壁と仕切りを残して掘る小部屋の抜き型。"""
    div_x, div_y = divisions
    if div_x < 1 or div_y < 1:
        raise ValueError(f"小部屋の数は1以上にしてください: divisions={divisions}")
    inner_w = width - 2 * wall
    inner_d = depth - 2 * wall
    room_w = (inner_w - (div_x - 1) * wall) / div_x
    room_d = (inner_d - (div_y - 1) * wall) / div_y
    if room_w < MIN_ROOM or room_d < MIN_ROOM:
        raise ValueError(
            f"仕切りが多すぎます（小部屋は{MIN_ROOM} mm以上）: divisions={divisions}"
        )
    corner = max(0.5, min(CORNER_RADIUS - wall, room_w / 2 - 0.1, room_d / 2 - 0.1))
    rooms = []
    for i in range(div_x):
        for j in range(div_y):
            x = -inner_w / 2 + room_w / 2 + i * (room_w + wall)
            y = -inner_d / 2 + room_d / 2 + j * (room_d + wall)
            room = _up(
                bd.Pos(x, y, z_bottom) * bd.RectangleRounded(room_w, room_d, corner),
                z_top - z_bottom + 1.0,
            )
            # 底の縁を丸めると、物が角に引っかからず洗いやすい。
            rooms.append(
                bd.fillet(_bottom_face(room).edges(), radius=min(1.0, corner - 0.05))
            )
    return rooms


def _stacking_lip(width: float, depth: float, wall: float, z_base: float) -> bd.Part:
    """壁の上端 z_base から上へ重なるスタッキングリップ。

    内側は、下のビンの足が収まる形（ベースプレートのポケットとほぼ同じ形）に抜く。
    内側へ張り出す部分には、支えなしに印刷できるよう45度の下がり壁をつける。
    """
    steps = ((LIP_STEPS[0][0] - RIDGE_FLAT, 45.0), LIP_STEPS[1], LIP_STEPS[2])
    lip_height = sum(depth_ for depth_, _ in steps)
    cavity_top = _rounded(
        width - 2 * RIDGE_FLAT,
        depth - 2 * RIDGE_FLAT,
        CORNER_RADIUS - RIDGE_FLAT,
        z_base + lip_height,
    )
    cavity = _stack(cavity_top, steps) + _up(cavity_top, 1.0)

    # 張り出しの下を、空洞の底から壁の内面へ45度で広げて支える。
    narrowest = cavity_top.bounding_box().size.X - 2 * sum(
        d * math.tan(math.radians(t)) for d, t in steps
    )
    inner = width - 2 * wall
    support_depth = (inner - narrowest) / 2 + 0.3
    straight = 1.2
    support = _stack(_bottom_face(cavity), ((straight, 0.0), (support_depth, -45.0)))

    outline = _rounded(width, depth, CORNER_RADIUS, z_base + lip_height)
    ring = _down(outline, lip_height + straight + support_depth)
    return ring - cavity - support


def storage_bin(
    nx: int,
    ny: int,
    units: int,
    *,
    divisions: tuple[int, int] = (1, 1),
    wall: float = 1.2,
    lip: bool = True,
    solid: bool = False,
    magnet_holes: bool = False,
) -> bd.Part:
    """nx×ny セル、高さ units×7 mm のビン。Z=0 が底面。

    高さにはスタッキングリップを含めない（リップ分だけ上に出る）。
    ``divisions`` は (X方向, Y方向) の小部屋の数。
    ``solid=True`` は中を掘らない塊で、自分で形状を引いて専用ホルダーにするときに使う。
    """
    _check_counts(nx, ny)
    if units < 1:
        raise ValueError(f"高さは1単位以上にしてください: units={units}")
    width = nx * PITCH - CLEARANCE
    depth = ny * PITCH - CLEARANCE
    height = units * HEIGHT_UNIT
    if height <= FOOT_HEIGHT + FLOOR_THICKNESS + 2:
        raise ValueError(f"高さが低すぎて中を掘れません: units={units}")

    foot = _stack(
        _rounded(PITCH - CLEARANCE, PITCH - CLEARANCE, CORNER_RADIUS, FOOT_HEIGHT),
        FOOT_STEPS,
    )
    body = _up(_rounded(width, depth, CORNER_RADIUS, FOOT_HEIGHT), height - FOOT_HEIGHT)
    for cx, cy in _cell_centers(nx, ny):
        body = body + bd.Pos(cx, cy, 0) * foot

    if not solid:
        floor_top = FOOT_HEIGHT + FLOOR_THICKNESS
        for room in _rooms(width, depth, divisions, wall, floor_top, height):
            body = body - room
    if lip:
        body = body + _stacking_lip(width, depth, wall, height)
    if magnet_holes:
        for hole in _magnet_holes(nx, ny, 0.0):
            body = body - hole
    body = body.clean()
    body.label = f"gridfinity_bin_{nx}x{ny}x{units}"
    return body

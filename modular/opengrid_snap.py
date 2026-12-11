"""openGrid Snap（ボードのタイルへ押し込んで留める部品）を返す関数。

形状は mitufy 氏の OpenSCAD 実装（https://github.com/mitufy/opengrid-projects の
``lib/opengrid_snap_lib.scad``、CC BY 4.0）の、向きのない基本形（Symmetric）を
build123d に移したもの。openGrid 自体は David D 氏の設計。次は省いている。
 - Directional 型（向きのある Snap）
 - Lite（4 mm・3.4 mm）の厚み。ボードに合わせた Full（6.8 mm）だけ
 - ネジで広げる Expanding Snap と、ネジ・openConnect の頭を付ける機能
 - 取り外し用の切り欠き（uninstall notch）と、底面の刻印
移植元にない変更として、底面の外周に象足補正の面取り（``BOTTOM_CHAMFER``）を足している。
公式モデルとは未照合。移植の際は、面取りを加える前の形状を OpenSCAD の出力と
突き合わせ、サンプリングで体積の重なりを確認した。

座標は XY 中心、Z=0 が底面、+Z が上面（ボードに入れたとき、ボードの表と同じ向き）。
単位は mm。Snap は ``opengrid.board`` のタイルへ、``Z`` をボードと揃えてはめる。
"""

import math

import build123d as bd

from .opengrid import THICKNESS

WIDTH = 24.8  # Snap の一辺（タイル 28 mm の穴より小さい）

# 角の面取り。脚の長さが 2.7√2 + 1。
_CORNER_OUTER_DIAGONAL = 2.7 + 1 / math.sqrt(2)
_CORNER_CHAMFER = _CORNER_OUTER_DIAGONAL * math.sqrt(2)

# 底面の外周の面取り（象足の補正）。底の縁は、印刷で最初の層がつぶれて外へはみ出す。
# 面取りがないと、はみ出した縁がボードの壁に当たり、押し込めなくなる。
BOTTOM_CHAMFER = 0.4

# 上面側の帯に付く、角の突起（ボードの柱の段に掛かる）
_CORNER_BAND = 1.5  # 突起の高さ
_CORNER_EXTRUDE = 1.1  # 面取り面からの張り出し

# 辺の爪（ボードの壁のくぼみに掛かる）
_NUB_WIDTH_INSET = 7.0  # 辺の端から爪の根元の端まで
_NUB_HEIGHT = 2.0  # 根元の高さ
_NUB_DEPTH = 0.4  # 張り出し
_NUB_ANGLE = 35.0  # 根元の面に対する上下の斜面の角度
_NUB_OFFSET_TO_TOP = 1.4  # 上面から爪の上端まで
_NUB_ROUND_RADIUS = 15.0  # 平面で見た先端の丸み

# 壁を撓ませる切り込み
_CUT_WIDTH_INSET = 6.2  # 辺の端から切り込みの端まで
_SLOT_THICKNESS = 0.6
_SLOT_OFFSET_TO_TOP = 0.6  # 縦スリットの上端は、上面からこれだけ下
_SLOT_OFFSET_TO_EDGE = 0.7  # 外面から縦スリットまで
_SIDE_CUT_THICKNESS = 0.4
_SIDE_CUT_DEPTH = 0.8
_SIDE_CUT_OFFSET_TO_TOP = 0.8


def _body() -> bd.Part:
    box = bd.Box(
        WIDTH, WIDTH, THICKNESS, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )
    body = bd.chamfer(box.edges().filter_by(bd.Axis.Z), length=_CORNER_CHAMFER)
    # 外周のうち Z=0 にある縁（底面の輪郭）だけを面取りする。
    bottom_edges = body.edges().filter_by(bd.GeomType.LINE).group_by(bd.Axis.Z)[0]
    return bd.chamfer(bottom_edges, length=BOTTOM_CHAMFER)


def _corner_ridge() -> bd.Part:
    """+Y 方向へ張り出す角の突起（根元は Y=0 の面、幅は面取り面の幅）。

    側面は 45° で細り、下側は 45°、上側は垂直に落ちる。縦断面と平面を別々に押し出して
    交差させると、傾きが独立な角錐台になる。
    """
    width = _CORNER_CHAMFER * math.sqrt(2)
    top = THICKNESS
    bottom = top - _CORNER_BAND
    out = _CORNER_EXTRUDE
    side = bd.Polygon(
        (0, bottom),
        (out, bottom + out),
        (out, top),
        (0, top),
        align=None,
    )
    # Plane.YZ は面の x を Y、y を Z に写し、法線が +X。X 方向へ幅ぶん押し出す。
    elevation = bd.extrude(bd.Plane.YZ * side, amount=width / 2, both=True)
    plan = bd.Polygon(
        (-width / 2, 0),
        (width / 2, 0),
        (width / 2 - out, out),
        (-width / 2 + out, out),
        align=None,
    )
    footprint = bd.Pos(0, 0, top / 2) * bd.extrude(plan, amount=top / 2, both=True)
    return elevation & footprint


def _nub() -> bd.Part:
    """+Y 側の壁（Y=WIDTH/2）から張り出す爪。根元は Y=0 の面。

    断面は、根元より上下を 35° の斜面で細らせた台形。平面で見ると、先端は平らで、
    両端へ向けて半径 15 mm の弧で根元へ下がる。
    """
    half = WIDTH / 2 - _NUB_WIDTH_INSET
    depth, radius = _NUB_DEPTH, _NUB_ROUND_RADIUS
    # 弧は、先端の面に接し、根元の端（±half, 0）を通る。接点の X はそこから決まる。
    reach = math.sqrt(radius**2 - (radius - depth) ** 2)
    tangent = half - reach
    top = THICKNESS - _NUB_OFFSET_TO_TOP
    bottom = top - _NUB_HEIGHT
    slope = depth / math.tan(math.radians(_NUB_ANGLE))
    side = bd.Polygon(
        (0, bottom),
        (depth, bottom + slope),
        (depth, top - slope),
        (0, top),
        align=None,
    )
    elevation = bd.extrude(bd.Plane.YZ * side, amount=half, both=True)

    def arc_middle(sign: int) -> tuple[float, float]:
        centre = (sign * tangent, depth - radius)
        start = math.atan2(0 - centre[1], sign * half - centre[0])
        end = math.pi / 2
        mid = (start + end) / 2
        return (centre[0] + radius * math.cos(mid), centre[1] + radius * math.sin(mid))

    plan_wire = bd.Wire(
        [
            bd.ThreePointArc((-half, 0), arc_middle(-1), (-tangent, depth)),
            bd.Line((-tangent, depth), (tangent, depth)),
            bd.ThreePointArc((tangent, depth), arc_middle(1), (half, 0)),
            bd.Line((half, 0), (-half, 0)),
        ]
    )
    # Face の法線の向きによらず Z=0..THICKNESS に収まるよう、両側へ押し出して持ち上げる。
    footprint = bd.Pos(0, 0, THICKNESS / 2) * bd.extrude(
        bd.Face(plan_wire), amount=THICKNESS / 2, both=True
    )
    return elevation & footprint


def _wall_cuts() -> bd.Part:
    """+Y 側の壁に入る切り込み（縦スリットと、上端近くの横スリット）。"""
    length = WIDTH - 2 * _CUT_WIDTH_INSET
    slot_top = THICKNESS - _SLOT_OFFSET_TO_TOP
    slot_y = WIDTH / 2 - _SLOT_OFFSET_TO_EDGE - _SLOT_THICKNESS / 2
    # 縦スリットは底面から抜ける。端は半円（厚みの半分の半径）に丸める。
    slot = bd.extrude(
        bd.Pos(0, slot_y, -_SLOT_OFFSET_TO_TOP)
        * bd.SlotOverall(length, _SLOT_THICKNESS),
        amount=slot_top + _SLOT_OFFSET_TO_TOP,
    )
    side_top = THICKNESS - _SIDE_CUT_OFFSET_TO_TOP
    # 外面を確実に抜くため、壁の外へ少しはみ出させる。
    overshoot = 0.2
    side_cut = bd.Pos(
        0,
        WIDTH / 2 - _SIDE_CUT_DEPTH / 2 + overshoot / 2,
        side_top - _SIDE_CUT_THICKNESS / 2,
    ) * bd.Box(length, _SIDE_CUT_DEPTH + overshoot, _SIDE_CUT_THICKNESS)
    return slot + side_cut


def snap() -> bd.Part:
    """openGrid の Full ボード（厚み 6.8 mm）にはまる Snap（基本形・向きなし）。

    Z=0 が底面、Z=6.8 が上面。上面側に角の突起、四辺に爪、壁に切り込みがある。
    ボードのタイルの中心に置き、Z をボードと揃えてはめる。
    """
    wall_cuts = _wall_cuts()
    nub = _nub()
    ridge = _corner_ridge()
    result = _body()
    corner_distance = (WIDTH - _CORNER_CHAMFER) / math.sqrt(2)
    for quarter in range(4):
        # 壁の部品は +Y を基準に作ってあり、90° ずつ回して四辺に付ける。
        turn = bd.Rot(0, 0, 90 * quarter)
        result = result + turn * bd.Pos(0, WIDTH / 2, 0) * nub
        result = result - turn * wall_cuts
        # 角の突起は +Y 向きに作ってあり、斜め 45° の面取り面へ向ける。
        corner = bd.Rot(0, 0, 90 * quarter - 45) * bd.Pos(0, corner_distance, 0)
        result = result + corner * ridge
    result = result.clean()
    result.label = "opengrid_snap"
    return result

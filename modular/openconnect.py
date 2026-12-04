"""openConnect（openGrid 専用のコネクター）の頭とスロットを返す関数群。

形状は mitufy 氏の OpenSCAD 実装（https://github.com/mitufy/opengrid-projects の
``lib/openconnect_lib.scad``、CC BY 4.0）を build123d に移したもの。openConnect 自体は
openGrid の David D 氏の設計。次は省いている。
 - Vase モードのスロット
 - 薄い壁を太らせる補強（edge_feature）
 - 頭の爪まわりの丸み（nub_fillet）
 - ネジ付きの頭（openconnect_screw）
公式モデルとの照合と、印刷した実物との嵌合は未確認。

スロットは相手の頭がはまる「穴」の抜き型で、``slot_plate`` は穴を開けた板を返す。
座標は X が幅、+Y が取り付けたとき壁の上方向、Z が深さ方向。単位は mm。
"""

import math
from dataclasses import dataclass

import build123d as bd

from .opengrid import UNIT

TAN_HALF_45 = math.tan(math.radians(45 / 2))


@dataclass(frozen=True)
class _Dims:
    """頭またはスロットの寸法。頭は clearance=0、スロットは隙間ぶん大きい。"""

    bottom_height: float
    top_height: float
    middle_height: float
    large_width: float
    large_height: float
    large_chamfer: float
    small_width: float
    small_height: float
    small_chamfer: float
    back_offset: float
    nub_to_top: float

    @property
    def total_height(self) -> float:
        """底から開口面までの高さ。"""
        return self.bottom_height + self.middle_height + self.top_height

    @property
    def large_back(self) -> float:
        """大きい輪郭の奥（+Y）の端のY。"""
        return self.large_width / 2 + self.back_offset

    @property
    def small_back(self) -> float:
        """小さい輪郭の奥（+Y）の端のY。"""
        return self.small_width / 2 + self.back_offset

    @property
    def nub_y(self) -> float:
        """爪の中心のY。"""
        return self.large_width / 2 - self.nub_to_top + self.back_offset

    @property
    def middle_to_bottom(self) -> float:
        """原点（Y=0）から、大きい輪郭の手前の辺までの距離。"""
        return self.large_height - self.large_width / 2 - self.back_offset


# 頭の標準寸法
HEAD_BOTTOM = 0.6
HEAD_TOP = 0.6
HEAD_MIDDLE = 1.4
HEAD_LARGE_WIDTH = 17.0
HEAD_LARGE_HEIGHT = 10.6
HEAD_LARGE_CHAMFER = 4.0
HEAD_NUB_TO_TOP = 7.2
HEAD_BACK_OFFSET = 0.4
NUB_DEPTH = 0.6
NUB_TIP = 1.2

# スロットで頭が滑る距離と、入口の余裕
SLOT_MOVE = 10.6
SLOT_RAMP_CLEARANCE = 0.8
# 外周に残す壁の最小幅（入口が板の縁に近づきすぎないように）
SLOT_EDGE_WALL = 0.6


def _head_dims() -> _Dims:
    small_chamfer = HEAD_LARGE_CHAMFER - HEAD_MIDDLE + HEAD_MIDDLE * TAN_HALF_45
    return _Dims(
        bottom_height=HEAD_BOTTOM,
        top_height=HEAD_TOP,
        middle_height=HEAD_MIDDLE,
        large_width=HEAD_LARGE_WIDTH,
        large_height=HEAD_LARGE_HEIGHT,
        large_chamfer=HEAD_LARGE_CHAMFER,
        small_width=HEAD_LARGE_WIDTH - 2 * HEAD_MIDDLE,
        small_height=HEAD_LARGE_HEIGHT - HEAD_MIDDLE,
        small_chamfer=small_chamfer,
        back_offset=HEAD_BACK_OFFSET,
        nub_to_top=HEAD_NUB_TO_TOP,
    )


def _slot_dims(side_clearance: float, depth_clearance: float) -> _Dims:
    base = _head_dims()
    edge = side_clearance * TAN_HALF_45
    chamfer = side_clearance - edge
    return _Dims(
        bottom_height=base.bottom_height + edge + depth_clearance,
        top_height=base.top_height - edge,
        middle_height=base.middle_height,
        large_width=base.large_width + 2 * side_clearance,
        large_height=base.large_height + 2 * side_clearance,
        large_chamfer=base.large_chamfer + chamfer,
        small_width=base.small_width + 2 * side_clearance,
        small_height=base.small_height + 2 * side_clearance,
        small_chamfer=base.small_chamfer + chamfer,
        back_offset=base.back_offset,
        nub_to_top=base.nub_to_top + side_clearance,
    )


def _outline(width: float, height: float, chamfer: float, back: float, z: float):
    """奥（+Y）側の二つの角だけ面取りした長方形。奥の辺が Y=back、手前の辺が Y=back-height。"""
    front = back - height
    half = width / 2
    points = [
        (-half, front),
        (half, front),
        (half, back - chamfer),
        (half - chamfer, back),
        (-half + chamfer, back),
        (-half, back - chamfer),
    ]
    return bd.Pos(0, 0, z) * bd.Polygon(*points, align=None)


def _prism(face: bd.Face, height: float) -> bd.Part:
    return bd.extrude(face, amount=height, dir=(0, 0, 1))


def _body(dims: _Dims, z0: float = 0.0, extra_top: float = 0.0) -> bd.Part:
    """頭の本体。下から 大きい輪郭の板・45度に絞る部分・小さい輪郭の板。"""
    bottom = _outline(
        dims.large_width, dims.large_height, dims.large_chamfer, dims.large_back, z0
    )
    flange = _prism(bottom, dims.bottom_height)
    taper = bd.loft(
        [
            _outline(
                dims.large_width,
                dims.large_height,
                dims.large_chamfer,
                dims.large_back,
                z0 + dims.bottom_height,
            ),
            _outline(
                dims.small_width,
                dims.small_height,
                dims.small_chamfer,
                dims.small_back,
                z0 + dims.bottom_height + dims.middle_height,
            ),
        ],
        ruled=True,
    )
    neck = _prism(
        _outline(
            dims.small_width,
            dims.small_height,
            dims.small_chamfer,
            dims.small_back,
            z0 + dims.bottom_height + dims.middle_height,
        ),
        dims.top_height + extra_top,
    )
    return flange + taper + neck


def _lock(dims: _Dims, *, left: bool) -> bd.Part:
    """頭の側面に彫る爪の溝。スロットでは、この形が穴に残って爪（突起）になる。"""
    sign = -1 if left else 1
    x_edge = sign * dims.large_width / 2

    def trapezoid(z: float, shift: float = 0.0) -> bd.Face:
        # 内側へ NUB_DEPTH だけ入り、奥ほど幅が狭くなる台形（45度）。外へ少し突き出して切り残しを防ぐ。
        inward = -sign
        pts = [
            (x_edge - inward * 0.5, dims.nub_y - NUB_TIP),
            (x_edge, dims.nub_y - NUB_TIP),
            (x_edge + inward * NUB_DEPTH, dims.nub_y - NUB_TIP / 2),
            (x_edge + inward * NUB_DEPTH, dims.nub_y + NUB_TIP / 2),
            (x_edge, dims.nub_y + NUB_TIP),
            (x_edge - inward * 0.5, dims.nub_y + NUB_TIP),
        ]
        pts = [(x + inward * shift, y) for x, y in pts]
        return bd.Pos(0, 0, z) * bd.Polygon(*pts, align=None)

    flange = _prism(trapezoid(0.0), dims.bottom_height)
    # 左の爪だけ、側面が内へ傾く間に溝も内へ寄せる（元実装の nub_angle）。右は寄せない。
    shift = dims.middle_height - NUB_DEPTH if left else 0.0
    taper = bd.loft(
        [
            trapezoid(dims.bottom_height),
            trapezoid(dims.bottom_height + dims.middle_height, shift),
        ],
        ruled=True,
    )
    return flange + taper


def head(*, locks: str = "both") -> bd.Part:
    """スロットにはまる頭（実物の部品側）。Z=0 が先端で、上へ 2.6 mm。

    ``locks`` は爪の溝を彫る側で "left" / "right" / "both" / "none"。
    """
    dims = _head_dims()
    part = _body(dims)
    if locks in ("left", "both"):
        part = part - _lock(dims, left=True)
    if locks in ("right", "both"):
        part = part - _lock(dims, left=False)
    part.label = "openconnect_head"
    return part


def _onramp(dims: _Dims) -> bd.Face:
    """入口の穴の輪郭。大きい輪郭に漏斗を足し、SLOT_RAMP_CLEARANCE だけ広げる。"""
    base = _outline(
        dims.large_width,
        dims.large_height,
        dims.large_chamfer,
        dims.large_back,
        0.0,
    )
    funnel_base = dims.large_width - 2 * dims.large_chamfer
    funnel_height = 4.0
    funnel = bd.Pos(0, 0, 0) * bd.Polygon(
        (-funnel_base / 2, dims.large_back),
        (funnel_base / 2, dims.large_back),
        (funnel_base / 2 - funnel_height, dims.large_back + funnel_height),
        (-funnel_base / 2 + funnel_height, dims.large_back + funnel_height),
        align=None,
    )
    return bd.offset(
        base + funnel, amount=SLOT_RAMP_CLEARANCE, kind=bd.Kind.INTERSECTION
    )


def slot_cutter(
    *,
    lock: bool = True,
    side_clearance: float = 0.1,
    depth_clearance: float = 0.1,
    top_extra: float = 0.0,
) -> bd.Part:
    """1つのスロットの抜き型。Z=0 が穴の底（大きい輪郭の側）、Z=SLOT_HEIGHT が開口面。

    頭は入口（-Y 側）から落とし込み、+Y へ SLOT_MOVE だけ滑らせて固定する。
    ``lock`` なら左の壁に爪（突起）が残る。``top_extra`` は開口面より上へ抜き型を伸ばす量で、
    板を貫通させる切り口を安定させるのに使う。
    """
    dims = _slot_dims(side_clearance, depth_clearance)
    total = dims.total_height

    cavity = _body(dims, extra_top=top_extra)
    if lock:
        cavity = cavity - _lock(dims, left=True)

    # 頭が入口から固定位置まで滑る通り道。頭と同じ断面を -Y へ伸ばす。
    half_large = dims.large_width / 2
    half_small = dims.small_width / 2
    channel_length = SLOT_MOVE + SLOT_RAMP_CLEARANCE + dims.back_offset
    section = bd.Polygon(
        (0, 0),
        (half_large, 0),
        (half_large, dims.bottom_height),
        (half_small, dims.bottom_height + dims.middle_height),
        (half_small, total + top_extra),
        (0, total + top_extra),
        align=None,
    )
    section = bd.Plane.XZ * (section + bd.mirror(section, bd.Plane.YZ))
    # XZ 平面の法線は -Y なので、そのまま押し出すと -Y へ伸びる。
    start = dims.back_offset - dims.middle_to_bottom
    channel = bd.Pos(0, start, 0) * bd.extrude(section, amount=channel_length)
    cavity = cavity + channel

    # 入口。左へ傾けながら押し上げ、頭を斜めに入れられるようにする（元実装と同じ寸法）。
    ramp = _onramp(dims)
    lean = SLOT_RAMP_CLEARANCE + dims.middle_height
    entry_bottom = bd.Pos(-lean, -SLOT_MOVE, 0) * ramp
    entry = _prism(entry_bottom, dims.bottom_height)
    entry = entry + bd.loft(
        [
            bd.Pos(-lean, -SLOT_MOVE, dims.bottom_height) * ramp,
            bd.Pos(
                -lean - dims.middle_height,
                -SLOT_MOVE,
                dims.bottom_height + dims.middle_height,
            )
            * ramp,
        ],
        ruled=True,
    )
    entry = entry + _prism(
        bd.Pos(
            -lean - dims.middle_height,
            -SLOT_MOVE,
            dims.bottom_height + dims.middle_height,
        )
        * ramp,
        dims.top_height + top_extra,
    )
    cavity = cavity + entry

    # 板の縁に近い入口が壁を食い破らないよう、手前の縁に一定の壁を残す。
    keep = bd.Pos(0, -UNIT / 2 + SLOT_EDGE_WALL / 2, (total + top_extra) / 2) * bd.Box(
        UNIT, SLOT_EDGE_WALL, total + top_extra + 1.0
    )
    cavity = cavity - keep
    cavity.label = "openconnect_slot"
    return cavity


SLOT_HEIGHT = _slot_dims(0.1, 0.1).total_height


def slot_plate(
    nx: int,
    ny: int,
    *,
    extra_thickness: float = 0.5,
    lock: str = "corners",
    side_clearance: float = 0.1,
    depth_clearance: float = 0.1,
) -> bd.Part:
    """openGrid の nx×ny タイルぶんのスロットを開けた板。Z=0 が裏、開口面（openGrid 側）が上。

    自作のホルダーの背に重ねて使う。``extra_thickness`` はスロットの底に残す厚みで、
    0 にすると底が抜ける（背面にすでに壁がある自作モデルへ足すとき）。
    ``lock`` は爪を付けるタイルで "all" / "corners" / "none"。
    """
    if nx < 1 or ny < 1:
        raise ValueError(f"タイル数は1以上にしてください: nx={nx}, ny={ny}")
    if lock not in ("all", "corners", "none"):
        raise ValueError(f"lock は all / corners / none のどれかです: {lock!r}")

    thickness = SLOT_HEIGHT + extra_thickness
    plate = bd.Box(
        nx * UNIT,
        ny * UNIT,
        thickness,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    )
    with_lock = slot_cutter(
        lock=True,
        side_clearance=side_clearance,
        depth_clearance=depth_clearance,
        top_extra=0.2,
    )
    without_lock = slot_cutter(
        lock=False,
        side_clearance=side_clearance,
        depth_clearance=depth_clearance,
        top_extra=0.2,
    )
    for i in range(nx):
        for j in range(ny):
            is_corner = i in (0, nx - 1) and j in (0, ny - 1)
            use_lock = lock == "all" or (lock == "corners" and is_corner)
            cutter = with_lock if use_lock else without_lock
            x = (i - (nx - 1) / 2) * UNIT
            y = (j - (ny - 1) / 2) * UNIT
            plate = plate - bd.Pos(x, y, thickness - SLOT_HEIGHT) * cutter
    plate.label = f"openconnect_slot_plate_{nx}x{ny}"
    return plate

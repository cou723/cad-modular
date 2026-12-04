"""``python -m living`` の入口。標準的な部品を指定して、STEP・STL・3MF を書き出す。"""

import argparse
import sys

from . import export, gridfinity, openconnect, opengrid
from .export import FORMATS


def _grid(text: str, parts: int) -> tuple[int, ...]:
    """'2x3' や '2x3x4' を整数の組にする。"""
    try:
        values = tuple(int(v) for v in text.lower().split("x"))
    except ValueError:
        values = ()
    if len(values) != parts or any(v < 1 for v in values):
        example = "x".join(["2", "3", "4"][:parts])
        raise argparse.ArgumentTypeError(f"{example} のように書いてください: {text!r}")
    return values


def _grid2(text: str) -> tuple[int, ...]:
    return _grid(text, 2)


def _grid3(text: str) -> tuple[int, ...]:
    return _grid(text, 3)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m living",
        description="Gridfinity・openGrid・openConnect の部品を書き出す。",
    )
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("-o", "--out", default="output/living", help="書き出し先")
    common.add_argument(
        "--formats",
        default=",".join(FORMATS),
        help="書き出す形式（カンマ区切り。既定は step,stl,3mf）",
    )
    sub = parser.add_subparsers(dest="part", required=True)

    plate = sub.add_parser(
        "gridfinity-baseplate", help="Gridfinity のベースプレート", parents=[common]
    )
    plate.add_argument("size", type=_grid2, help="セル数 例: 3x2")
    plate.add_argument("--floor", type=float, help="底板の厚み mm（既定は骨組み）")
    plate.add_argument("--magnet-holes", action="store_true", help="磁石穴を開ける")

    storage = sub.add_parser(
        "gridfinity-bin", help="Gridfinity のビン", parents=[common]
    )
    storage.add_argument("size", type=_grid3, help="セル数と高さ単位 例: 2x1x3")
    storage.add_argument(
        "--divisions", type=_grid2, default=(1, 1), help="小部屋の数 例: 2x1"
    )
    storage.add_argument(
        "--no-lip", action="store_true", help="スタッキングリップを付けない"
    )
    storage.add_argument("--solid", action="store_true", help="中を掘らない塊にする")
    storage.add_argument("--magnet-holes", action="store_true", help="磁石穴を開ける")

    board = sub.add_parser(
        "opengrid-board", help="openGrid のボード（Full 6.8 mm）", parents=[common]
    )
    board.add_argument("size", type=_grid2, help="タイル数 例: 4x3")

    slots = sub.add_parser(
        "openconnect-plate", help="openConnect のスロットを開けた板", parents=[common]
    )
    slots.add_argument("size", type=_grid2, help="タイル数 例: 3x2")
    slots.add_argument("--lock", choices=("all", "corners", "none"), default="corners")
    slots.add_argument(
        "--extra-thickness", type=float, default=0.5, help="スロット底の厚み mm"
    )

    sub.add_parser("openconnect-head", help="openConnect の頭", parents=[common])
    return parser


def _make(args: argparse.Namespace):
    """引数に応じた (ファイル名, 形状) を返す。"""
    if args.part == "gridfinity-baseplate":
        nx, ny = args.size
        part = gridfinity.baseplate(
            nx, ny, floor=args.floor, magnet_holes=args.magnet_holes
        )
        return f"gridfinity_baseplate_{nx}x{ny}", part
    if args.part == "gridfinity-bin":
        nx, ny, units = args.size
        part = gridfinity.storage_bin(
            nx,
            ny,
            units,
            divisions=args.divisions,
            lip=not args.no_lip,
            solid=args.solid,
            magnet_holes=args.magnet_holes,
        )
        return f"gridfinity_bin_{nx}x{ny}x{units}", part
    if args.part == "opengrid-board":
        nx, ny = args.size
        return f"opengrid_board_{nx}x{ny}", opengrid.board(nx, ny)
    if args.part == "openconnect-plate":
        nx, ny = args.size
        part = openconnect.slot_plate(
            nx, ny, lock=args.lock, extra_thickness=args.extra_thickness
        )
        return f"openconnect_plate_{nx}x{ny}", part
    return "openconnect_head", openconnect.head()


def main(argv: list[str] | None = None) -> int:
    """コマンドラインを解釈して書き出す。終了コードを返す。"""
    args = _build_parser().parse_args(argv)
    try:
        name, part = _make(args)
        formats = tuple(f.strip() for f in args.formats.split(",") if f.strip())
        paths = export(part, name, args.out, formats)
    except ValueError as error:
        print(f"エラー: {error}", file=sys.stderr)
        return 2
    for path in paths:
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())

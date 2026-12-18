"""build123d の形状を STEP・STL・3MF のファイルに書き出す。"""

from pathlib import Path

import build123d as bd

FORMATS = ("step", "stl", "3mf")


def export(
    part: bd.Shape,
    name: str,
    out_dir: str | Path = "output/modular",
    formats: tuple[str, ...] = FORMATS,
) -> list[Path]:
    """``out_dir/name.<拡張子>`` に書き出し、書いたパスを返す。"""
    unknown = set(formats) - set(FORMATS)
    if unknown:
        raise ValueError(f"未対応の形式です: {sorted(unknown)}（対応: {FORMATS}）")
    directory = Path(out_dir)
    directory.mkdir(parents=True, exist_ok=True)
    written = []
    for fmt in formats:
        path = directory / f"{name}.{fmt}"
        if fmt == "step":
            bd.export_step(part, str(path))
        elif fmt == "stl":
            bd.export_stl(part, str(path))
        else:
            mesher = bd.Mesher()
            mesher.add_shape(part)
            mesher.write(str(path))
        written.append(path)
    return written

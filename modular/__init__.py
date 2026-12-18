"""Gridfinity・openGrid（ボード・Snap）・openConnect の部品を、関数一つで返すライブラリ。

使い方は各モジュールの関数の docstring を参照。書き出しは ``modular.export``。
"""

from . import gridfinity, openconnect, opengrid, opengrid_snap
from .export import export

__all__ = ["export", "gridfinity", "openconnect", "opengrid", "opengrid_snap"]

"""Gridfinity・openGrid・openConnect の部品を、関数一つで返すライブラリ。

使い方は ``python -m living --help`` と、各モジュールの関数の docstring を参照。
"""

from . import gridfinity, openconnect, opengrid
from .export import export

__all__ = ["export", "gridfinity", "openconnect", "opengrid"]

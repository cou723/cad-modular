# 第三者の成果物

`modular/` は次の成果物の寸法・形状を参考にし、または移植しています。

## openConnect（`modular/openconnect.py`）

- mitufy 氏の OpenSCAD 実装 `lib/openconnect_lib.scad`（https://github.com/mitufy/opengrid-projects）を build123d に移したもの。
- ライセンス: Creative Commons Attribution 4.0 International (CC BY 4.0)。変更しています（build123d への移植、一部機能の省略）。
- openConnect は openGrid の David D 氏の設計で、同氏の MultiConnect に着想を得ています。

## openGrid Snap（`modular/opengrid_snap.py`）

- mitufy 氏の OpenSCAD 実装 `lib/opengrid_snap_lib.scad`（https://github.com/mitufy/opengrid-projects）の、向きのない基本形（Symmetric・Full）を build123d に移したもの。
- ライセンス: Creative Commons Attribution 4.0 International (CC BY 4.0)。変更しています（build123d への移植、Directional 型・Lite の厚み・ネジで広げる Snap・取り外し用の切り欠き・刻印の省略、底面外周の面取りの追加）。
- 同氏の実装は、BlackjackDuck 氏の QuackWorks（https://github.com/AndyLevesque/QuackWorks）と Jan 氏の jp-embedded/opengrid に着想を得たと記されています。openGrid は David D 氏の設計です。

## openGrid ボード（`modular/opengrid.py`）

- fangpenlin 氏の build123d 実装 `opengrid`（https://makerrepo.com/r/fangpenlin/opengrid）の形状を、build123d 0.13 向けに書き直したもの。
- ライセンス: MIT。

  Copyright (c) 2026 Launch Platform

  Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

  The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

  THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

- openGrid は David D 氏の設計（https://www.opengrid.world/）。

## Gridfinity（`modular/gridfinity.py`）

- Gridfinity は Zack Freedman 氏の設計。
- 寸法と、足・リップ・ベースプレートの断面の組み立て方は、次の MIT ライセンスの実装を参考にしています（コードは書き直しています）。
  - Ruudjhuu/gridfinity_build123d（https://github.com/Ruudjhuu/gridfinity_build123d）
  - moritzmhmk/gridfinity-build123d（https://github.com/moritzmhmk/gridfinity-build123d）。Copyright (c) 2023 Zachary Freedman and Voidstar Lab LLC, (c) 2025 moritzmhmk

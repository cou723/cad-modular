# modular

[build123d](https://github.com/gumyr/build123d) で、Gridfinity・openGrid・openConnect の部品を関数一つで作るライブラリです。
形状は第三者の実装を参考・移植しています。出典とライセンスは [NOTICE.md](NOTICE.md) を参照してください。

| 規格 | 関数 | 返すもの |
|---|---|---|
| Gridfinity | `gridfinity.baseplate(nx, ny)` | ベースプレート（骨組み。底板・磁石穴は引数で） |
| Gridfinity | `gridfinity.storage_bin(nx, ny, units)` | ビン（仕切り・リップ・磁石穴・塊は引数で） |
| openGrid | `opengrid.board(nx, ny)` | Full ボード（厚み 6.8 mm） |
| openGrid | `opengrid_snap.snap()` | ボードのタイルへ押し込む Snap（基本形・Full） |
| openConnect | `openconnect.slot_plate(nx, ny)` | スロットを開けた板（自作ホルダーの背に重ねる） |
| openConnect | `openconnect.slot_cutter()` / `openconnect.head()` | スロット1つの抜き型 / 嵌まる頭 |

引数と寸法の根拠は各関数の docstring と、各モジュールの冒頭が正本です。単位は mm、+Z が上、原点は XY の中心で Z=0 が底面です。

## 使う側のリポジトリへ入れる

タグを固定した git 依存にします。

```sh
uv add "modular @ git+https://github.com/cou723/cad-modular@v0.1.0"
```

`pyproject.toml` には次の形で入ります。バージョンを上げるときは `@` 以降のタグを変えて `uv lock` します。

```toml
[project]
dependencies = ["modular"]

[tool.uv.sources]
modular = { git = "https://github.com/cou723/cad-modular", tag = "v0.1.0" }
```

```python
from modular import export, gridfinity

export(gridfinity.storage_bin(2, 1, 3, divisions=(2, 1)), "bin_2x1x3")  # output/modular/ へ STEP・STL・3MF
```

### 手元で直しながら使う（editable）

ライブラリを直しながら使う側で試すときは、`tool.uv.sources` を手元の clone への path に一時的に切り替えます。コミットするときはタグ指定に戻してください。

```toml
[tool.uv.sources]
modular = { path = "../cad-modular", editable = true }
```

直したら、このリポジトリでタグを打って push し、使う側のタグを上げます。

## 開発

```sh
uv sync
uv run pytest
```

## 確認したこと・していないこと

- 検査は `uv run pytest` で実行します。寸法と、実形状の嵌合（ビンの積み重ね・ベースプレートへの載せ方・openConnect の頭とスロット・openGrid Snap とボード）を、わざと外した配置が失敗する対照つきで確かめています。
- これらの幾何テストは、印刷した実物との嵌合を保証しません。試作では、1×1 など小さい部品を1つ印刷して嵌合を確かめてください。
- 公式モデルと照合していない点は各モジュールの docstring と NOTICE.md にあります。Lite ボード、Directional 型・Lite・ネジで広げる Snap、ネジ付きの頭は含みません。

## ライセンス

このリポジトリ独自のコードは MIT ライセンスです（[LICENSE](LICENSE)）。第三者の成果物に由来する部分の条件は [NOTICE.md](NOTICE.md) のとおりです（CC BY 4.0、MIT）。

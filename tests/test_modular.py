"""modular ライブラリの寸法と、部品どうしの嵌合を実形状で確かめる。"""

import build123d as bd
import pytest

from modular import export, gridfinity, openconnect, opengrid, opengrid_snap


def size(part: bd.Shape) -> tuple[float, float, float]:
    box = part.bounding_box().size
    return (round(box.X, 3), round(box.Y, 3), round(box.Z, 3))


def assert_sound(part: bd.Shape) -> None:
    assert part.is_valid
    assert len(part.solids()) == 1
    assert part.volume > 0


class TestGridfinity:
    def test_baseplate_footprint_and_height(self):
        plate = gridfinity.baseplate(2, 3)
        assert_sound(plate)
        assert size(plate) == (84.0, 126.0, 4.65)

    def test_baseplate_with_magnets_has_floor_and_holes(self):
        flat = gridfinity.baseplate(2, 1, floor=3.0)
        magnets = gridfinity.baseplate(2, 1, magnet_holes=True)
        assert_sound(magnets)
        assert size(magnets) == (84.0, 42.0, 7.65)
        # 2セル×4隅の磁石穴（6.5 Ø × 2.4）ぶんだけ軽い。
        hole = 3.14159265 * 3.25**2 * 2.4
        assert flat.volume - magnets.volume == pytest.approx(8 * hole, rel=0.01)

    def test_bin_dimensions_follow_the_spec(self):
        with_lip = gridfinity.storage_bin(2, 1, 3)
        without_lip = gridfinity.storage_bin(2, 1, 3, lip=False)
        assert_sound(with_lip)
        assert_sound(without_lip)
        # 外形は 42 mm ピッチから 0.5 mm 引いた幅。高さは 3×7 mm にリップが乗る。
        assert size(without_lip) == (83.5, 41.5, 21.0)
        assert size(with_lip) == (83.5, 41.5, 21.0 + 4.2)

    def test_multi_cell_bin_floor_has_no_slit_between_feet(self):
        # 隣り合う足の隙間（x=0）の真上にも、底板が残っていること。
        # 底が足の上端ちょうどだと、この隙間が小部屋まで貫通する。
        for divisions in ((1, 1), (3, 1)):
            storage = gridfinity.storage_bin(2, 1, 6, divisions=divisions, lip=False)
            for z in (4.8, 5.2, 5.5):
                assert storage.is_inside((0.0, 0.0, z)), (divisions, z)
            # 底板の上は空き（物が置ける）。
            assert not storage.is_inside((0.0, 0.0, 6.0)), divisions

    def test_bin_with_eight_narrow_compartments(self):
        storage = gridfinity.storage_bin(1, 1, 4, divisions=(8, 1), lip=False)
        assert_sound(storage)
        assert size(storage) == (41.5, 41.5, 28.0)
        width = (41.5 - 2 * 1.2 - 7 * 1.2) / 8
        for i in range(8):
            x = -(41.5 - 2 * 1.2) / 2 + width / 2 + i * (width + 1.2)
            assert not storage.is_inside((x, 0, 20))
            assert storage.is_inside((x, 0, 5))
            if i < 7:
                assert storage.is_inside((x + width / 2 + 0.6, 0, 20))

    def test_bin_volume_orders(self):
        hollow = gridfinity.storage_bin(1, 1, 3).volume
        divided = gridfinity.storage_bin(1, 1, 3, divisions=(2, 2)).volume
        solid = gridfinity.storage_bin(1, 1, 3, solid=True).volume
        assert hollow < divided < solid

    def test_stacked_bin_nests_into_the_lip(self):
        lower = gridfinity.storage_bin(1, 1, 3)
        upper = gridfinity.storage_bin(1, 1, 3, lip=False)
        # 上のビンの足が、下のビンのリップの内側へ 4.2 mm 落ち込んでも干渉しない。
        nested = bd.Pos(0, 0, 21.0 + 4.2 - 4.2) * upper
        assert (lower & nested).volume < 1e-3

    def test_stack_check_can_fail(self):
        # 検査自体が働くことの確認。足をリップの壁へ 3 mm ずらすと干渉が出る。
        lower = gridfinity.storage_bin(1, 1, 3)
        upper = gridfinity.storage_bin(1, 1, 3, lip=False)
        shifted = bd.Pos(3, 0, 21.0) * upper
        assert (lower & shifted).volume > 1.0

    def test_bin_sits_on_baseplate(self):
        plate = gridfinity.baseplate(1, 1)
        storage = gridfinity.storage_bin(1, 1, 3, lip=False)
        # ベースプレート(4.65)より足(4.75)が 0.1 mm 高いので、0.1 mm 沈めても干渉しない。
        assert (plate & (bd.Pos(0, 0, -0.1) * storage)).volume < 1e-3
        # 0.5 mm 沈めると足が尾根にぶつかる。
        assert (plate & (bd.Pos(0, 0, -0.5) * storage)).volume > 1.0

    @pytest.mark.parametrize(
        "call",
        [
            lambda: gridfinity.baseplate(0, 1),
            lambda: gridfinity.baseplate(1, 1, floor=1.0, magnet_holes=True),
            lambda: gridfinity.storage_bin(1, 0, 3),
            lambda: gridfinity.storage_bin(1, 1, 0),
            lambda: gridfinity.storage_bin(1, 1, 3, divisions=(9, 9)),
        ],
    )
    def test_invalid_arguments_are_refused(self, call):
        with pytest.raises(ValueError):
            call()


class TestOpenGrid:
    def test_board_dimensions(self):
        board = opengrid.board(3, 2)
        assert_sound(board)
        assert size(board) == (84.0, 56.0, 6.8)

    def test_board_is_mostly_open(self):
        board = opengrid.board(2, 2)
        assert board.volume < 0.3 * 56 * 56 * 6.8

    def test_invalid_counts_are_refused(self):
        with pytest.raises(ValueError):
            opengrid.board(0, 2)


class TestOpenGridSnap:
    def test_snap_dimensions(self):
        snap = opengrid_snap.snap()
        assert_sound(snap)
        # 本体 24.8 mm に、四辺の爪が 0.4 mm ずつ出る。高さはボードと同じ 6.8 mm。
        assert size(snap) == (25.6, 25.6, 6.8)

    def test_snap_volume_matches_the_source_model(self):
        # 移植元（OpenSCAD の Symmetric・Full）を出力した体積。形の取り違えを検出する。
        # 底の面取りぶん（約 6 mm3）だけ移植元より小さい。
        assert opengrid_snap.snap().volume == pytest.approx(3714.13, rel=0.005)

    def test_bottom_edge_is_chamfered_for_elephant_foot(self):
        snap = opengrid_snap.snap()
        c = opengrid_snap.BOTTOM_CHAMFER

        def width_at(z):
            slab = bd.Pos(0, 0, z) * bd.Box(60, 60, 0.01)
            return (snap & slab).bounding_box().size.X

        # 底面は面取りぶん細く、面取りの上端から本来の幅になる。
        assert width_at(0.005) == pytest.approx(opengrid_snap.WIDTH - 2 * c, abs=0.05)
        assert width_at(c + 0.1) == pytest.approx(opengrid_snap.WIDTH, abs=0.02)

    @pytest.mark.parametrize("tile", [(0, 0), (1, 0), (-1, 1)])
    def test_snap_fits_in_any_tile_of_a_board(self, tile):
        board = opengrid.board(3, 3)
        placed = bd.Pos(tile[0] * opengrid.UNIT, tile[1] * opengrid.UNIT, 0) * (
            opengrid_snap.snap()
        )
        assert (board & placed).volume < 1e-3

    @pytest.mark.parametrize("shift", [(0.2, 0, 0), (0, 0.2, 0), (0, 0, -0.2)])
    def test_fit_check_can_fail(self, shift):
        # 検査自体が働くことの確認。Snap をずらすと、爪や突起が壁へ食い込む。
        board = opengrid.board(1, 1)
        displaced = bd.Pos(*shift) * opengrid_snap.snap()
        assert (board & displaced).volume > 1.0


class TestOpenConnect:
    def test_head_dimensions(self):
        part = openconnect.head()
        assert_sound(part)
        assert size(part) == (17.0, 10.6, 2.6)

    @pytest.mark.parametrize("lock", [False, True])
    @pytest.mark.parametrize("y", [-openconnect.SLOT_MOVE, 0.0])
    def test_head_fits_in_slot_at_both_ends(self, lock, y):
        slot = openconnect.slot_cutter(lock=lock)
        placed = bd.Pos(0, y, 0) * openconnect.head()
        assert (placed - slot).volume < 1e-3

    def test_slot_check_can_fail(self):
        slot = openconnect.slot_cutter()
        displaced = bd.Pos(4, 0, 0) * openconnect.head()
        assert (displaced - slot).volume > 1.0

    def test_unlocked_slot_lets_the_head_slide(self):
        slot = openconnect.slot_cutter(lock=False)
        for k in range(11):
            y = -openconnect.SLOT_MOVE + k * openconnect.SLOT_MOVE / 10
            assert (bd.Pos(0, y, 0) * openconnect.head() - slot).volume < 1e-3

    def test_locked_slot_catches_the_head_before_the_end(self):
        slot = openconnect.slot_cutter(lock=True)
        middle = bd.Pos(0, -2.0, 0) * openconnect.head()
        assert (middle - slot).volume > 0.1

    def test_slot_plate(self):
        plate = openconnect.slot_plate(3, 2)
        assert_sound(plate)
        assert size(plate) == pytest.approx((84.0, 56.0, openconnect.SLOT_HEIGHT + 0.5))
        assert plate.volume < 84 * 56 * plate.bounding_box().size.Z

    def test_lock_modes_differ(self):
        corners = openconnect.slot_plate(3, 1, lock="corners").volume
        every = openconnect.slot_plate(3, 1, lock="all").volume
        none = openconnect.slot_plate(3, 1, lock="none").volume
        # 爪は穴に残る材料なので、付けるほど板は重い。
        assert none < corners < every

    def test_invalid_lock_is_refused(self):
        with pytest.raises(ValueError):
            openconnect.slot_plate(1, 1, lock="sometimes")


class TestExport:
    def test_writes_requested_formats(self, tmp_path):
        paths = export(opengrid.board(1, 1), "tile", tmp_path, ("step", "stl"))
        assert [p.name for p in paths] == ["tile.step", "tile.stl"]
        assert all(p.stat().st_size > 0 for p in paths)

    def test_unknown_format_is_refused(self, tmp_path):
        with pytest.raises(ValueError):
            export(opengrid.board(1, 1), "tile", tmp_path, ("obj",))

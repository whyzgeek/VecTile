"""Tile-grid geometry: the math behind every printed poster page."""
import pytest

from app.printing.paper_sizes import PAPER_SIZES, get_paper_size
from app.printing.tiler import (
    TileRect,
    col_label,
    compute_grid,
    page_label,
    poster_intersection_mm,
)

A4 = (210.0, 297.0)


def grid(**kw):
    args = dict(
        svg_view_w=100, svg_view_h=100,
        paper_w_mm=A4[0], paper_h_mm=A4[1],
        poster_w_mm=400, poster_h_mm=500,
        overlap_mm=10, margin_mm=10,
    )
    args.update(kw)
    return compute_grid(**args)


def test_dimensions_mode_covers_the_poster():
    g = grid()
    assert (g.printable_w_mm, g.printable_h_mm) == (190, 277)
    assert (g.step_x_mm, g.step_y_mm) == (180, 267)
    # Tiles must reach the poster's far edges.
    assert g.cols * g.step_x_mm + g.overlap_mm >= 400
    assert g.rows * g.step_y_mm + g.overlap_mm >= 500
    assert (g.cols, g.rows) == (3, 2)
    assert len(g.tiles) == g.total_pages == 6


def test_tiles_are_row_major_and_stepped():
    g = grid()
    assert [(t.col, t.row) for t in g.tiles[:4]] == [(0, 0), (1, 0), (2, 0), (0, 1)]
    assert [t.page_index for t in g.tiles] == list(range(6))
    t = g.tiles[4]  # col 1, row 1
    assert (t.poster_x_mm, t.poster_y_mm) == (180, 267)


def test_grid_mode_derives_poster_size_from_cols_rows():
    g = grid(poster_mode="grid", grid_cols=2, grid_rows=3)
    assert (g.cols, g.rows) == (2, 3)
    assert g.poster_w_mm == pytest.approx(2 * 180 + 10)
    assert g.poster_h_mm == pytest.approx(3 * 267 + 10)


def test_landscape_swaps_paper():
    g = grid(orientation="landscape")
    assert (g.paper_w_mm, g.paper_h_mm) == (297, 210)


def test_single_page_uses_poster_as_page():
    g = grid(single_page=True)
    assert (g.cols, g.rows, g.overlap_mm) == (1, 1, 0)
    assert (g.paper_w_mm, g.paper_h_mm) == (420, 520)


def test_scale_preserves_aspect_and_fits():
    g = grid(svg_view_w=200, svg_view_h=100, poster_w_mm=400, poster_h_mm=400)
    assert g.scale == pytest.approx(2.0)  # width-limited


def test_overlap_is_clamped_below_printable_size():
    g = grid(overlap_mm=1000)
    assert g.overlap_mm == pytest.approx(min(g.printable_w_mm, g.printable_h_mm) - 1)
    assert g.step_x_mm > 0 and g.step_y_mm > 0


def test_grid_offset_shifts_every_tile():
    g = grid(grid_offset_x_mm=5, grid_offset_y_mm=-7)
    assert (g.tiles[0].poster_x_mm, g.tiles[0].poster_y_mm) == (5, -7)


def test_margin_larger_than_paper_is_rejected():
    with pytest.raises(ValueError):
        grid(margin_mm=200)


@pytest.mark.parametrize(
    ("col", "label"), [(0, "A"), (1, "B"), (25, "Z"), (26, "AA"), (27, "AB"), (701, "ZZ"), (702, "AAA")]
)
def test_col_label_is_spreadsheet_style(col, label):
    assert col_label(col) == label


def test_page_label():
    assert page_label(TileRect(col=2, row=4, page_index=0, poster_x_mm=0, poster_y_mm=0,
                               printable_w_mm=1, printable_h_mm=1)) == "C5"


def test_poster_intersection():
    t = TileRect(col=0, row=0, page_index=0, poster_x_mm=-10, poster_y_mm=-10,
                 printable_w_mm=50, printable_h_mm=50)
    assert poster_intersection_mm(t, 100, 100) == (0, 0, 40, 40)
    outside = TileRect(col=0, row=0, page_index=0, poster_x_mm=200, poster_y_mm=0,
                       printable_w_mm=50, printable_h_mm=50)
    assert poster_intersection_mm(outside, 100, 100) is None


def test_paper_sizes_are_portrait_and_lookup_works():
    assert all(w <= h for w, h in PAPER_SIZES.values())
    assert get_paper_size("A4") == A4
    with pytest.raises(KeyError):
        get_paper_size("A99")

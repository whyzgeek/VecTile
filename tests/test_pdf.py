"""Poster PDF generation: page count, page size and SVG preparation."""
import io

import pypdfium2 as pdfium
import pytest

from app.printing import PrintSettings, build_pdf
from app.printing.decorations import MM_TO_PT
from app.printing.pdf_generator import _prepare_svg_for_pdf, compute_settings_grid


def open_pdf(data: bytes) -> pdfium.PdfDocument:
    assert data.startswith(b"%PDF")
    return pdfium.PdfDocument(io.BytesIO(data))


def test_tiled_pdf_has_one_page_per_tile(simple_svg):
    settings = PrintSettings(paper_name="A4", poster_w_mm=400, poster_h_mm=500,
                             overlap_mm=10, margin_mm=10)
    grid = compute_settings_grid(100, 50, settings)
    pdf = open_pdf(build_pdf(simple_svg, settings))
    assert len(pdf) == grid.cols * grid.rows == 6
    w, h = pdf[0].get_size()
    assert (w, h) == pytest.approx((210 * MM_TO_PT, 297 * MM_TO_PT), abs=0.5)


def test_grid_mode_page_count(simple_svg):
    settings = PrintSettings(paper_name="Letter", poster_mode="grid", grid_cols=3, grid_rows=2)
    assert len(open_pdf(build_pdf(simple_svg, settings))) == 6


def test_single_page_pdf_fits_paper_printable_area(simple_svg):
    settings = PrintSettings(paper_name="A3", single_page=True, margin_mm=10)
    pdf = open_pdf(build_pdf(simple_svg, settings))
    assert len(pdf) == 1
    w, h = pdf[0].get_size()
    assert (w, h) == pytest.approx((297 * MM_TO_PT, 420 * MM_TO_PT), abs=0.5)


def test_custom_paper_requires_dimensions(simple_svg):
    with pytest.raises(ValueError):
        build_pdf(simple_svg, PrintSettings(paper_name="Custom"))


def test_decorations_can_all_be_disabled(simple_svg):
    off = {k: False for k in PrintSettings().decorations}
    settings = PrintSettings(paper_name="A4", poster_w_mm=400, poster_h_mm=500, decorations=off)
    assert len(open_pdf(build_pdf(simple_svg, settings))) == 6


def test_rotation_and_explicit_placement(simple_svg):
    settings = PrintSettings(paper_name="A4", poster_w_mm=180, poster_h_mm=260,
                             image_x_mm=10, image_y_mm=20, image_scale=1.5,
                             image_rotation_deg=30)
    assert len(open_pdf(build_pdf(simple_svg, settings))) == 1


def test_prepare_svg_strips_preview_style_and_sets_user_size():
    svg = '<svg viewBox="0 0 300 150" style="width:900px;height:450px" width="900px"><g/></svg>'
    out = _prepare_svg_for_pdf(svg)
    assert "style=" not in out.split(">")[0]
    assert 'width="300"' in out and 'height="150"' in out

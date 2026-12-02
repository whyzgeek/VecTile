"""Pre-trace image work: resizing, color analysis, color layers and SVG parsing."""
import numpy as np
import pytest
from PIL import Image

from app import preprocess as pp


def test_resize_for_preview_only_shrinks_large_images():
    small = Image.new("RGB", (100, 50))
    assert pp.resize_for_preview(small) is small
    big = Image.new("RGB", (pp.MAX_PREVIEW_SIDE * 2, pp.MAX_PREVIEW_SIDE))
    assert pp.resize_for_preview(big).size == (pp.MAX_PREVIEW_SIDE, pp.MAX_PREVIEW_SIDE // 2)


def test_quantize_limits_color_count(logo_image):
    noisy = Image.fromarray(np.random.default_rng(0).integers(0, 255, (64, 64, 3), dtype=np.uint8))
    out = pp.quantize(noisy, 4)
    assert len(out.getcolors(maxcolors=1 << 16)) <= 4
    assert pp.quantize(logo_image, 1) is logo_image  # < 2 means "off"


def test_analyze_colors_finds_inks_and_background(logo_image):
    colors, background = pp.analyze_colors(logo_image, 8)
    assert background == colors[0]["color"]  # white dominates and fills the border
    rgb = [pp._hex_to_rgb(c["color"]) for c in colors]
    assert any(r > 180 and g < 80 and b < 80 for r, g, b in rgb), "red ink missing"
    assert any(b > 180 and r < 80 for r, g, b in rgb), "blue ink missing"
    assert sum(c["pct"] for c in colors) == pytest.approx(100, abs=0.5)


def test_analyze_colors_merges_near_duplicate_shades():
    img = Image.new("RGB", (40, 40), (200, 0, 0))
    img.paste((205, 3, 3), (0, 0, 20, 40))  # visually the same red
    colors, _ = pp.analyze_colors(img, 8)
    assert len(colors) == 1


def test_apply_color_layers_recolors_and_drops(logo_image):
    layers = [
        {"color": "#ffffff", "enabled": False},             # drop the background
        {"color": "#dc1414", "output": "#00ff00"},          # recolor red -> green
        {"color": "#1428dc"},                               # keep blue
    ]
    out, key = pp.apply_color_layers(logo_image, layers)
    assert key is not None
    found = {pp._hex(c) for _, c in out.getcolors()}
    assert found == {key, "#00ff00", "#1428dc"}
    # The key must stay far from every kept color so it can be stripped safely.
    for kept in ("#00ff00", "#1428dc"):
        dist = np.linalg.norm(np.subtract(pp._hex_to_rgb(key), pp._hex_to_rgb(kept)))
        assert dist > pp.KEY_MATCH_DIST


def test_apply_color_layers_without_drops_has_no_key(logo_image):
    out, key = pp.apply_color_layers(logo_image, [{"color": "#ffffff"}, {"color": "#dc1414"}])
    assert key is None
    assert out.size == logo_image.size


def test_apply_color_layers_rejects_bad_hex(logo_image):
    with pytest.raises(ValueError):
        pp.apply_color_layers(logo_image, [{"color": "red"}])


def test_remove_key_paths_strips_only_near_key_fills():
    svg = (
        '<svg><path d="M0 0" fill="#ff00ff"/>\n'
        '<path d="M1 1" fill="#fa05fa"/>\n'   # drifted key color
        '<path d="M2 2" fill="#00ff00"/></svg>'
    )
    out = pp.remove_key_paths(svg, "#ff00ff")
    assert "#ff00ff" not in out and "#fa05fa" not in out
    assert 'fill="#00ff00"' in out
    assert pp.remove_key_paths(svg, None) == svg


def test_extract_palette(logo_image):
    pal = pp.extract_palette(logo_image, n=4)
    assert 1 <= len(pal) <= 4
    assert all(c.startswith("#") and len(c) == 7 for c in pal)


def test_extract_palette_from_svg_orders_by_count_and_puts_bw_last():
    svg = ('<path fill="#000000"/><path fill="#FF0000"/><path fill="#ff0000"/>'
           '<path fill="rgb(0, 0, 255)"/><path fill="#ffffff"/>')
    pal = pp.extract_palette_from_svg(svg)
    assert [p["color"] for p in pal] == ["#ff0000", "#0000ff", "#ffffff", "#000000"]
    assert pal[0]["count"] == 2


@pytest.mark.parametrize(
    ("svg", "dims"),
    [
        ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 150"/>', (300, 150)),
        ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0,0,30,15" width="9mm"/>', (30, 15)),
        ('<svg xmlns="http://www.w3.org/2000/svg" width="120px" height="60px"/>', (120, 60)),
    ],
)
def test_parse_svg_user_units(svg, dims):
    assert pp.parse_svg_user_units(svg) == dims


@pytest.mark.parametrize(
    "svg",
    ["<svg", "<html/>", '<svg xmlns="http://www.w3.org/2000/svg"/>'],
)
def test_parse_svg_user_units_rejects_bad_input(svg):
    with pytest.raises(ValueError):
        pp.parse_svg_user_units(svg)


def test_is_svg_bytes(logo_png):
    assert pp.is_svg_bytes(b'\xef\xbb\xbf  <svg xmlns="http://www.w3.org/2000/svg"/>')
    assert pp.is_svg_bytes(b'<?xml version="1.0"?>\n<svg/>')
    assert not pp.is_svg_bytes(logo_png)
    # A raster whose metadata mentions <svg must not be sniffed as SVG.
    assert not pp.is_svg_bytes(b"\x89PNG\r\n\x1a\n<svg>")

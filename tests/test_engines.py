"""Engines called directly (in-process) on a tiny synthetic image."""
import numpy as np
import pytest
from PIL import Image

from app.engines import ENGINES
from app.engines.potrace_engine import flatten_lighting


@pytest.fixture
def png_path(tmp_path, logo_image):
    path = tmp_path / "in.png"
    logo_image.save(path)
    return str(path)


@pytest.mark.parametrize("engine_id", sorted(ENGINES))
def test_engine_produces_svg_with_defaults(engine_id, png_path):
    svg = ENGINES[engine_id].vectorize(png_path, {})
    assert "<svg" in svg and "<path" in svg


def test_vtracer_ignores_unknown_params(png_path):
    svg = ENGINES["vtracer"].vectorize(png_path, {"not_a_param": 1, "filter_speckle": 2})
    assert "<path" in svg


def test_potrace_invert_and_lighting_options(png_path):
    params = {"invert": True, "flatten_lighting": True, "smooth": 1, "mode": "polygon"}
    assert "<path" in ENGINES["potrace"].vectorize(png_path, params)


def test_flatten_lighting_removes_a_gradient_but_keeps_marks():
    # Background fades from bright to dim; a dark mark sits on the dim side.
    w, h = 200, 100
    grad = np.tile(np.linspace(250, 120, w, dtype=np.float32), (h, 1))
    grad[40:60, 150:170] *= 0.4
    out = np.asarray(flatten_lighting(Image.fromarray(grad.astype(np.uint8), "L")), dtype=np.float32)
    background = np.delete(out, np.s_[30:70], axis=0)
    assert background.std() < 12, "lighting falloff should be divided out"
    assert out[50, 160] < 170 < background.mean(), "the mark must stay darker than its surroundings"

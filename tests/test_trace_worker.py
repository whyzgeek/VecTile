"""The sandboxed trace runner: results, limits and error reporting."""
import pytest

from app.trace_worker import TraceError, trace

pytestmark = pytest.mark.slow


@pytest.fixture
def png_path(tmp_path, logo_image):
    path = tmp_path / "in.png"
    logo_image.save(path)
    return str(path)


def test_trace_returns_svg(png_path):
    svg = trace("vtracer", png_path, {"filter_speckle": 4})
    assert "<svg" in svg and "<path" in svg


def test_trace_reports_engine_errors(tmp_path):
    with pytest.raises(TraceError) as info:
        trace("vtracer", str(tmp_path / "missing.png"), {})
    assert not info.value.superseded
    assert "Tracing failed" in str(info.value)


def test_trace_timeout_kills_the_job(png_path):
    with pytest.raises(TraceError, match="longer than"):
        trace("vtracer", png_path, {}, timeout=0.001)

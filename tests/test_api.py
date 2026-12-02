"""HTTP API: the contract the browser UI depends on."""
import re

import pytest

from app import __version__
from app.engines import ENGINES
from app.main import PRESETS


def test_health(client):
    assert client.get("/api/health").json() == {"ok": True}


def test_openapi_reports_package_version(client):
    assert client.get("/openapi.json").json()["info"]["version"] == __version__


def test_index_is_served_and_revalidated(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "<title>" in resp.text
    assert resp.headers["cache-control"] == "no-cache"
    assert client.get("/favicon.svg").status_code == 200


def test_engines_expose_param_schemas(client):
    engines = {e["id"]: e for e in client.get("/api/engines").json()}
    assert set(engines) == set(ENGINES)
    for engine in engines.values():
        names = [p["name"] for p in engine["param_schema"]]
        assert len(names) == len(set(names)), "duplicate parameter names"
        for p in engine["param_schema"]:
            if p["type"] in ("int", "float"):
                assert p["min"] <= p["default"] <= p["max"], p["name"]
            if p["type"] == "select":
                assert p["default"] in [o["value"] for o in p["options"]], p["name"]
            for other in (p["visible_when"] or {}):
                assert other in names, f"{p['name']} depends on unknown param {other}"


@pytest.mark.parametrize("preset", PRESETS, ids=lambda p: p["id"])
def test_presets_only_use_known_params(client, preset):
    schema = {p["name"]: p for p in ENGINES[preset["engine"]].param_schema}
    for name, value in preset["params"].items():
        assert name in schema, f"{preset['id']}: unknown param {name}"
        p = schema[name]
        if p["type"] in ("int", "float"):
            assert p["min"] <= value <= p["max"], f"{preset['id']}: {name} out of range"
        if p["type"] == "select":
            assert value in [o["value"] for o in p["options"]], f"{preset['id']}: bad {name}"


def test_paper_sizes(client):
    sizes = {p["name"]: p for p in client.get("/api/print/paper-sizes").json()}
    assert sizes["A4"]["width_mm"] == 210


# ---------- Upload ------------------------------------------------------------

def test_upload_png(client, logo_png):
    resp = client.post("/api/upload", files={"file": ("a.png", logo_png, "image/png")})
    body = resp.json()
    assert resp.status_code == 200
    assert body["kind"] == "image"
    assert (body["width"], body["height"]) == (96, 96)
    assert body["palette"]


def test_upload_sniffs_svg_regardless_of_mime(client, simple_svg):
    resp = client.post("/api/upload", files={"file": ("a.bin", simple_svg.encode(), "application/octet-stream")})
    body = resp.json()
    assert resp.status_code == 200, resp.text
    assert body["kind"] == "svg"
    assert (body["width"], body["height"]) == (100, 50)
    assert body["svg"] == simple_svg


def test_upload_rejects_unsupported_type(client):
    resp = client.post("/api/upload", files={"file": ("a.txt", b"hello", "text/plain")})
    assert resp.status_code == 415


def test_upload_rejects_corrupt_image(client):
    resp = client.post("/api/upload", files={"file": ("a.png", b"\x89PNG not really", "image/png")})
    assert resp.status_code == 400


def test_upload_rejects_svg_without_size(client):
    svg = b'<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0"/></svg>'
    resp = client.post("/api/upload", files={"file": ("a.svg", svg, "image/svg+xml")})
    assert resp.status_code == 400


def test_unknown_session_is_404(client):
    assert client.post("/api/colors", json={"image_id": "nope"}).status_code == 404
    assert client.post("/api/vectorize", json={"image_id": "nope"}).status_code == 404


# ---------- Colors and vectorize ----------------------------------------------

def test_colors(client, uploaded_image_id):
    body = client.post("/api/colors", json={"image_id": uploaded_image_id, "n_colors": 6}).json()
    assert body["background"] == body["colors"][0]["color"]
    assert 2 <= len(body["colors"]) <= 6


def test_colors_validates_count(client, uploaded_image_id):
    resp = client.post("/api/colors", json={"image_id": uploaded_image_id, "n_colors": 1})
    assert resp.status_code == 422


@pytest.mark.slow
@pytest.mark.parametrize("engine", sorted(ENGINES))
def test_vectorize_each_engine(client, uploaded_image_id, engine):
    resp = client.post("/api/vectorize", json={"image_id": uploaded_image_id, "engine": engine})
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["svg"].lstrip().startswith(("<svg", "<?xml"))
    assert "<path" in body["svg"]
    assert body["elapsed_ms"] >= 0


@pytest.mark.slow
def test_vectorize_drops_disabled_color_layer(client, uploaded_image_id):
    layers = [
        {"color": "#ffffff", "enabled": False},
        {"color": "#dc1414"},
        {"color": "#1428dc"},
    ]
    resp = client.post("/api/vectorize", json={
        "image_id": uploaded_image_id, "engine": "vtracer", "color_layers": layers,
        "params": {"hierarchical": "cutout"},
    })
    assert resp.status_code == 200, resp.text
    fills = {f.lower() for f in re.findall(r'fill="(#[0-9a-fA-F]{6})"', resp.json()["svg"])}
    assert fills, "expected traced shapes"
    assert "#ffffff" not in fills


def test_vectorize_unknown_engine(client, uploaded_image_id):
    resp = client.post("/api/vectorize", json={"image_id": uploaded_image_id, "engine": "nope"})
    assert resp.status_code == 400


# ---------- Print ---------------------------------------------------------------

def test_print_calculate(client):
    resp = client.post("/api/print/calculate", json={
        "settings": {"paper_name": "A4", "poster_w_mm": 400, "poster_h_mm": 500,
                     "overlap_mm": 10, "margin_mm": 10},
        "svg_view_w": 100, "svg_view_h": 100,
    })
    body = resp.json()
    assert resp.status_code == 200
    assert (body["cols"], body["rows"], body["total_pages"]) == (3, 2, 6)
    assert [t["label"] for t in body["tiles"]] == ["A1", "B1", "C1", "A2", "B2", "C2"]


def test_print_calculate_from_session_size(client, uploaded_image_id):
    resp = client.post("/api/print/calculate", json={
        "settings": {"paper_name": "A4"}, "image_id": uploaded_image_id,
    })
    assert resp.status_code == 200


def test_print_calculate_needs_dimensions(client):
    resp = client.post("/api/print/calculate", json={"settings": {}})
    assert resp.status_code == 400


def test_print_calculate_rejects_unknown_paper(client):
    resp = client.post("/api/print/calculate", json={
        "settings": {"paper_name": "A99"}, "svg_view_w": 10, "svg_view_h": 10,
    })
    assert resp.status_code == 400


def test_print_tile_returns_pdf(client, simple_svg):
    resp = client.post("/api/print/tile", json={
        "settings": {"paper_name": "A4", "poster_mode": "grid", "grid_cols": 2, "grid_rows": 2},
        "svg": simple_svg,
    })
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF")


def test_print_tile_rejects_empty_svg(client):
    resp = client.post("/api/print/tile", json={"settings": {}, "svg": "  "})
    assert resp.status_code == 400

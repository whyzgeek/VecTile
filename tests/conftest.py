"""Shared fixtures: tiny synthetic images and SVGs, plus an API client."""
import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.main import app

SIMPLE_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50" width="100" height="50">'
    '<path d="M0 0H100V50H0Z" fill="#ffffff"/>'
    '<path d="M10 10H40V40H10Z" fill="#ff0000"/>'
    '<path d="M60 10H90V40H60Z" fill="#0000ff"/>'
    "</svg>"
)


def make_logo_image(size: int = 96) -> Image.Image:
    """White background with a red square and a blue disc: three clear colors."""
    img = Image.new("RGB", (size, size), "white")
    draw = ImageDraw.Draw(img)
    s = size
    draw.rectangle([s * 0.1, s * 0.1, s * 0.45, s * 0.45], fill=(220, 20, 20))
    draw.ellipse([s * 0.55, s * 0.55, s * 0.9, s * 0.9], fill=(20, 40, 220))
    return img


def to_png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def logo_image() -> Image.Image:
    return make_logo_image()


@pytest.fixture
def logo_png(logo_image) -> bytes:
    return to_png_bytes(logo_image)


@pytest.fixture
def simple_svg() -> str:
    return SIMPLE_SVG


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def uploaded_image_id(client, logo_png) -> str:
    resp = client.post("/api/upload", files={"file": ("logo.png", logo_png, "image/png")})
    assert resp.status_code == 200, resp.text
    return resp.json()["image_id"]

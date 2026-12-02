"""PDF uploads: page counting, rasterizing and re-rendering a chosen page."""
import io

import pytest
from reportlab.lib.colors import red
from reportlab.pdfgen.canvas import Canvas

from app.pdf_input import get_page_count, is_pdf, render_page


@pytest.fixture
def two_page_pdf() -> bytes:
    buf = io.BytesIO()
    c = Canvas(buf, pagesize=(144, 72))  # 2 x 1 inch
    c.setFillColor(red)
    c.rect(10, 10, 50, 50, fill=1, stroke=0)
    c.showPage()
    c.rect(80, 10, 50, 50, fill=1, stroke=0)
    c.showPage()
    c.save()
    return buf.getvalue()


def test_is_pdf(two_page_pdf):
    assert is_pdf(two_page_pdf)
    assert not is_pdf(b"<svg/>")


def test_page_count(two_page_pdf):
    assert get_page_count(two_page_pdf) == 2
    assert get_page_count(b"%PDF-garbage") == 1  # unreadable falls back to one page


@pytest.mark.parametrize(("dpi", "size"), [(72, (144, 72)), (144, (288, 144)), (10, (144, 72))])
def test_render_page_size_follows_clamped_dpi(two_page_pdf, dpi, size):
    img = render_page(two_page_pdf, page_index=0, dpi=dpi)
    assert img.mode == "RGB"
    assert img.size == size


def test_render_page_clamps_page_index(two_page_pdf):
    last = render_page(two_page_pdf, page_index=99, dpi=72)
    # The red square sits on the right half of page 2.
    assert last.getpixel((100, 36))[1] < 50
    assert last.getpixel((30, 36)) == (255, 255, 255)


def test_pdf_upload_and_rerender(client, two_page_pdf):
    resp = client.post("/api/upload", files={"file": ("doc.pdf", two_page_pdf, "application/pdf")})
    body = resp.json()
    assert resp.status_code == 200, resp.text
    assert (body["kind"], body["page_count"]) == ("pdf", 2)
    assert body["width"] == 400  # 2 in at the default 200 dpi

    resp = client.post("/api/pdf-render", json={"image_id": body["image_id"], "page": 1, "dpi": 72})
    assert resp.status_code == 200
    assert (resp.json()["width"], resp.json()["height"]) == (144, 72)


def test_pdf_render_rejects_non_pdf_session(client, uploaded_image_id):
    resp = client.post("/api/pdf-render", json={"image_id": uploaded_image_id})
    assert resp.status_code == 400

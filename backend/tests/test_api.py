"""
FoodPlate Vision - API Integration Tests (Phase 2 + Phase 3, Module 3.2)

Uses httpx.AsyncClient over ASGITransport so tests run entirely in-process.
Beanie is wired to a mongomock-motor in-memory client (see conftest.py).
No live MongoDB or network required.
"""
from __future__ import annotations

import io
import re

import numpy as np
import pytest
from PIL import Image as PilImage


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_png_bytes(width: int = 400, height: int = 300) -> bytes:
    """
    Generate a simple RGB PNG in memory using Pillow.

    Uses a gradient pattern so the image has non-trivial pixel values and
    OpenCV quality analysis can produce meaningful metrics.
    The returned bytes always start with the PNG magic bytes (\x89PNG...).
    """
    import numpy as np
    arr = np.zeros((height, width, 3), dtype="uint8")
    for y in range(height):
        for x in range(width):
            arr[y, x] = [
                int(x * 255 / width),
                int(y * 255 / height),
                128,
            ]
    pil = PilImage.fromarray(arr)
    buf = io.BytesIO()
    pil.save(buf, format="PNG")
    return buf.getvalue()


OBJECT_ID_RE = re.compile(r"^[0-9a-f]{24}$")


def _make_multiblock_png() -> bytes:
    """
    Generate a 600x400 PNG with 4 large solid-color rectangles:
      - top-left  (white)
      - top-right (green)
      - bot-left  (yellow)
      - bot-right (dark brown)

    These distinct color blocks ensure the demo detector's k-means clustering
    finds at least one region above the minimum-area threshold.
    """
    arr = np.zeros((400, 600, 3), dtype=np.uint8)
    # top-left quadrant: white (#FFFFFF -> BGR 255,255,255)
    arr[0:200, 0:300] = [255, 255, 255]
    # top-right quadrant: green (#4CAF50 -> BGR 80,175,76)
    arr[0:200, 300:600] = [80, 175, 76]
    # bottom-left quadrant: yellow (#FFE135 -> BGR 53,225,255)
    arr[200:400, 0:300] = [53, 225, 255]
    # bottom-right quadrant: dark brown (#3E1C0A -> BGR 10,28,62)
    arr[200:400, 300:600] = [10, 28, 62]
    pil = PilImage.fromarray(arr, mode="RGB")
    buf = io.BytesIO()
    pil.save(buf, format="PNG")
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Health endpoint
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_health_returns_ok(client):
    resp = await client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["service"] == "foodplate-vision"
    assert body["version"] == "0.4.0"


# ---------------------------------------------------------------------------
# Upload endpoint
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_upload_png_returns_image_record(client):
    png = _make_png_bytes()
    resp = await client.post(
        "/api/images/upload",
        files={"file": ("test_food.png", png, "image/png")},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()

    # id must be a 24-char hex ObjectId
    assert OBJECT_ID_RE.match(body["id"]), f"id not ObjectId: {body['id']}"

    # core fields
    assert body["filename"] == "test_food.png"
    assert body["content_type"] == "image/png"
    assert body["url"] == f"/api/images/{body['id']}/file"
    assert body["width"] == 400
    assert body["height"] == 300
    assert body["size_bytes"] > 0
    assert body["created_at"]  # non-empty ISO string

    # flagged and acknowledged fields
    assert "flagged" in body
    assert isinstance(body["flagged"], bool)
    assert "acknowledged" in body
    assert isinstance(body["acknowledged"], bool)

    # quality report
    q = body["quality"]
    assert q["overall"] in ("pass", "warn", "fail")
    assert 0 <= q["score"] <= 100
    assert q["basis"] == "measured"
    assert isinstance(q["summary"], str)
    assert len(q["metrics"]) == 8
    assert isinstance(q["messages"], list)

    # every metric
    for m in q["metrics"]:
        assert m["basis"] == "measured"
        assert m["status"] in ("pass", "warn", "fail")
        assert 0 <= m["score"] <= 100


@pytest.mark.asyncio
async def test_upload_unsupported_type_returns_400(client):
    resp = await client.post(
        "/api/images/upload",
        files={"file": ("doc.pdf", b"%PDF-fake", "application/pdf")},
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_upload_empty_file_returns_400(client):
    resp = await client.post(
        "/api/images/upload",
        files={"file": ("empty.png", b"", "image/png")},
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_upload_corrupt_bytes_returns_400(client):
    resp = await client.post(
        "/api/images/upload",
        files={"file": ("bad.png", b"not-an-image-at-all", "image/png")},
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_upload_rejects_bad_extension(client):
    """A .gif file must be rejected with 400 (extension not in allow-list)."""
    png = _make_png_bytes()
    resp = await client.post(
        "/api/images/upload",
        files={"file": ("photo.gif", png, "image/png")},
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_upload_rejects_non_image_magic_bytes(client):
    """A .png file containing non-image bytes must fail the magic-byte check."""
    resp = await client.post(
        "/api/images/upload",
        files={"file": ("photo.png", b"not-an-image", "image/png")},
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_upload_acknowledged_flag_persisted(client):
    """acknowledged=True sent at upload time must be stored and returned."""
    png = _make_png_bytes()
    resp = await client.post(
        "/api/images/upload",
        data={"acknowledged": "true"},
        files={"file": ("ack_test.png", png, "image/png")},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["acknowledged"] is True

    # Confirm the value is persisted — GET the record
    image_id = body["id"]
    get_resp = await client.get(f"/api/images/{image_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["acknowledged"] is True


# ---------------------------------------------------------------------------
# Analyze endpoint
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_analyze_endpoint_returns_report(client):
    """POST to /analyze returns a QualityReport with 8 metrics; nothing is saved."""
    png = _make_png_bytes()

    # Count records before
    list_before = await client.get("/api/images")
    count_before = len(list_before.json())

    resp = await client.post(
        "/api/images/analyze",
        files={"file": ("check.png", png, "image/png")},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()

    # Must look like a QualityReport
    assert "overall" in body
    assert body["overall"] in ("pass", "warn", "fail")
    assert "score" in body
    assert 0 <= body["score"] <= 100
    assert body["basis"] == "measured"
    assert isinstance(body["summary"], str)
    assert isinstance(body["messages"], list)

    # 8 metrics each with basis "measured" and a "fix" key
    assert len(body["metrics"]) == 8
    for m in body["metrics"]:
        assert m["basis"] == "measured"
        assert "fix" in m
        assert isinstance(m["fix"], str)

    # Count records after — must be unchanged (nothing saved)
    list_after = await client.get("/api/images")
    count_after = len(list_after.json())
    assert count_after == count_before, (
        f"analyze endpoint should not save records; before={count_before}, after={count_after}"
    )


@pytest.mark.asyncio
async def test_analyze_rejects_non_image_magic_bytes(client):
    """POST fake bytes as PNG to /analyze must return 400."""
    resp = await client.post(
        "/api/images/analyze",
        files={"file": ("fake.png", b"not-an-image", "image/png")},
    )
    assert resp.status_code == 400


# ---------------------------------------------------------------------------
# List endpoint
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_list_images_contains_uploaded(client):
    # Upload one image first
    png = _make_png_bytes()
    up = await client.post(
        "/api/images/upload",
        files={"file": ("list_test.png", png, "image/png")},
    )
    assert up.status_code == 200
    uploaded_id = up.json()["id"]

    resp = await client.get("/api/images")
    assert resp.status_code == 200
    items = resp.json()
    assert isinstance(items, list)
    ids = [i["id"] for i in items]
    assert uploaded_id in ids, f"Uploaded id {uploaded_id} not found in list"


@pytest.mark.asyncio
async def test_list_images_newest_first(client):
    """Upload two images and verify list returns newest first."""
    png = _make_png_bytes()
    r1 = await client.post(
        "/api/images/upload",
        files={"file": ("first.png", png, "image/png")},
    )
    r2 = await client.post(
        "/api/images/upload",
        files={"file": ("second.png", png, "image/png")},
    )
    assert r1.status_code == 200
    assert r2.status_code == 200
    id1, id2 = r1.json()["id"], r2.json()["id"]

    resp = await client.get("/api/images")
    items = resp.json()
    ids_in_order = [i["id"] for i in items]
    # id2 (later upload) should appear before id1 in newest-first list
    assert ids_in_order.index(id2) < ids_in_order.index(id1)


# ---------------------------------------------------------------------------
# Get single image
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_image_by_id(client):
    png = _make_png_bytes()
    up = await client.post(
        "/api/images/upload",
        files={"file": ("get_test.png", png, "image/png")},
    )
    image_id = up.json()["id"]

    resp = await client.get(f"/api/images/{image_id}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["id"] == image_id
    assert body["filename"] == "get_test.png"


@pytest.mark.asyncio
async def test_get_image_bad_id_returns_400(client):
    resp = await client.get("/api/images/not-a-valid-objectid")
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_get_image_missing_valid_id_returns_404(client):
    # A syntactically valid but non-existent ObjectId
    resp = await client.get("/api/images/aabbccddeeff001122334455")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# File streaming
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_image_file_streams_bytes(client):
    png = _make_png_bytes()
    up = await client.post(
        "/api/images/upload",
        files={"file": ("stream_test.png", png, "image/png")},
    )
    image_id = up.json()["id"]

    resp = await client.get(f"/api/images/{image_id}/file")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("image/png")
    assert len(resp.content) > 0


@pytest.mark.asyncio
async def test_get_image_file_bad_id_returns_400(client):
    resp = await client.get("/api/images/bad-id-string/file")
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_get_image_file_missing_id_returns_404(client):
    resp = await client.get("/api/images/aabbccddeeff001122334455/file")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Delete endpoint
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_delete_image(client):
    png = _make_png_bytes()
    up = await client.post(
        "/api/images/upload",
        files={"file": ("delete_test.png", png, "image/png")},
    )
    image_id = up.json()["id"]

    del_resp = await client.delete(f"/api/images/{image_id}")
    assert del_resp.status_code == 200
    assert del_resp.json() == {"deleted": True}

    # Confirm it is gone
    get_resp = await client.get(f"/api/images/{image_id}")
    assert get_resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_bad_id_returns_400(client):
    resp = await client.delete("/api/images/not-an-objectid")
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_delete_missing_valid_id_returns_404(client):
    resp = await client.delete("/api/images/aabbccddeeff001122334455")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Phase 3, Module 3.2 — Food detection & segmentation
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_foods_classes_endpoint(client):
    """GET /api/foods returns 200 with >= 40 food class entries."""
    resp = await client.get("/api/foods")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert "classes" in body
    classes = body["classes"]
    assert len(classes) >= 40, f"Expected >= 40 classes, got {len(classes)}"
    for c in classes:
        assert "name" in c and c["name"]
        assert "display" in c and c["display"]
        assert "color" in c and c["color"].startswith("#"), (
            f"color must start with '#', got: {c['color']}"
        )


@pytest.mark.asyncio
async def test_detect_then_get(client):
    """
    Full happy-path:
      1. Upload a multiblock image.
      2. GET detections -> 404 (not yet detected).
      3. POST detect -> 200, valid DetectionResult with >=1 region.
      4. GET detections -> 200 (now present).
      5. GET image record -> detection field non-null.
    """
    png = _make_multiblock_png()
    up = await client.post(
        "/api/images/upload",
        files={"file": ("multiblock.png", png, "image/png")},
    )
    assert up.status_code == 200, up.text
    image_id = up.json()["id"]

    # Before detect: 404
    no_det = await client.get(f"/api/images/{image_id}/detections")
    assert no_det.status_code == 404

    # Run detect
    det_resp = await client.post(f"/api/images/{image_id}/detect")
    assert det_resp.status_code == 200, det_resp.text
    det = det_resp.json()

    assert det["backend"] in {"demo", "maskrcnn"}
    assert det["basis"] == "estimated"
    assert isinstance(det["regions"], list)
    assert len(det["regions"]) >= 1, "Expected at least 1 detected region"

    for region in det["regions"]:
        assert "id" in region
        assert "label" in region
        assert 0.0 <= region["confidence"] <= 1.0
        assert isinstance(region["needs_review"], bool)
        assert len(region["bbox"]) == 4
        # polygon may be empty list for degenerate masks; if non-empty, >= 3 points
        poly = region["polygon"]
        assert isinstance(poly, list)
        if poly:
            assert len(poly) >= 3, f"polygon has only {len(poly)} points"
        assert region["color"].startswith("#")
        assert isinstance(region["alternatives"], list)
        for alt in region["alternatives"]:
            assert "label" in alt
            assert "confidence" in alt

    # GET detections now works
    get_det = await client.get(f"/api/images/{image_id}/detections")
    assert get_det.status_code == 200, get_det.text

    # GET image record includes detection
    img_resp = await client.get(f"/api/images/{image_id}")
    assert img_resp.status_code == 200
    assert img_resp.json()["detection"] is not None


@pytest.mark.asyncio
async def test_detect_threshold_controls_needs_review(client):
    """
    Threshold=0.99 -> every region needs_review True.
    Threshold=0.0  -> every region needs_review False.
    """
    png = _make_multiblock_png()
    up = await client.post(
        "/api/images/upload",
        files={"file": ("threshold_test.png", png, "image/png")},
    )
    assert up.status_code == 200
    image_id = up.json()["id"]

    # Threshold 0.99: all regions should be flagged for review
    high_resp = await client.post(
        f"/api/images/{image_id}/detect",
        params={"threshold": 0.99},
    )
    assert high_resp.status_code == 200, high_resp.text
    high_regions = high_resp.json()["regions"]
    assert len(high_regions) >= 1
    for r in high_regions:
        assert r["needs_review"] is True, (
            f"With threshold=0.99, region confidence={r['confidence']} should need review"
        )

    # Threshold 0.0: no region should need review
    low_resp = await client.post(
        f"/api/images/{image_id}/detect",
        params={"threshold": 0.0},
    )
    assert low_resp.status_code == 200, low_resp.text
    low_regions = low_resp.json()["regions"]
    assert len(low_regions) >= 1
    for r in low_regions:
        assert r["needs_review"] is False, (
            f"With threshold=0.0, region confidence={r['confidence']} should NOT need review"
        )


@pytest.mark.asyncio
async def test_detect_missing_image_404(client):
    """POST detect on a valid but non-existent ObjectId must return 404."""
    resp = await client.post("/api/images/aabbccddeeff001122334455/detect")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Module 3.3: Food database search & ingredient confirmation
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_foods_search_autocomplete(client):
    """GET /api/foods/search returns matching plate foods and hidden ingredients."""
    # Search for ghee (hidden ingredient)
    resp = await client.get("/api/foods/search", params={"q": "ghee"})
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert any(i["name"] == "ghee" and i["category"] == "hidden" for i in items)

    # Search for oil with kind=hidden
    oil_resp = await client.get("/api/foods/search", params={"q": "oil", "kind": "hidden"})
    assert oil_resp.status_code == 200
    oil_items = oil_resp.json()["items"]
    assert len(oil_items) >= 3
    assert all(i["category"] == "hidden" for i in oil_items)

    # Search for rice with kind=plate
    rice_resp = await client.get("/api/foods/search", params={"q": "rice", "kind": "plate"})
    assert rice_resp.status_code == 200
    rice_items = rice_resp.json()["items"]
    assert any(i["name"] == "rice" and i["category"] == "plate" for i in rice_items)


@pytest.mark.asyncio
async def test_confirm_ingredients_persists_regions_sources_and_hidden(client):
    """PUT /api/images/{id}/ingredients persists region edits, sources, and hidden ingredients."""
    png = _make_multiblock_png()
    up = await client.post(
        "/api/images/upload",
        files={"file": ("confirm_test.png", png, "image/png")},
    )
    assert up.status_code == 200
    image_id = up.json()["id"]

    # Run detection first
    det_resp = await client.post(f"/api/images/{image_id}/detect")
    assert det_resp.status_code == 200
    regions = det_resp.json()["regions"]
    assert len(regions) >= 1
    assert all(r["source"] == "detected" for r in regions)

    # Rename first region -> source: corrected; add a manual polygon region -> source: manually_added
    edited_region = dict(regions[0])
    edited_region["label"] = "paneer_curry"
    edited_region["source"] = "corrected"

    manual_region = {
        "id": 999,
        "label": "chapati",
        "confidence": 1.0,
        "needs_review": False,
        "bbox": [10, 10, 120, 120],
        "polygon": [[10, 10], [120, 10], [120, 120], [10, 120]],
        "area_px": 12100,
        "color": "#D2A679",
        "alternatives": [],
        "source": "manually_added",
    }

    hidden = [
        {
            "id": "hid-1",
            "name": "ghee",
            "display": "Ghee",
            "quantity": 1.5,
            "unit": "tsp",
            "source": "manually_added",
        },
        {
            "id": "hid-2",
            "name": "cooking_oil",
            "display": "Cooking Oil",
            "quantity": 10.0,
            "unit": "ml",
            "source": "manually_added",
        },
    ]

    put_resp = await client.put(
        f"/api/images/{image_id}/ingredients",
        json={"regions": [edited_region, manual_region], "hidden_ingredients": hidden},
    )
    assert put_resp.status_code == 200, put_resp.text
    body = put_resp.json()
    assert len(body["detection"]["regions"]) == 2
    assert body["detection"]["regions"][0]["source"] == "corrected"
    assert body["detection"]["regions"][0]["label"] == "paneer_curry"
    assert body["detection"]["regions"][1]["source"] == "manually_added"
    assert len(body["hidden_ingredients"]) == 2
    assert body["hidden_ingredients"][0]["unit"] == "tsp"
    assert body["hidden_ingredients"][1]["quantity"] == 10.0

    # Verify persistence via GET
    get_resp = await client.get(f"/api/images/{image_id}")
    assert get_resp.status_code == 200
    fetched = get_resp.json()
    assert len(fetched["detection"]["regions"]) == 2
    assert len(fetched["hidden_ingredients"]) == 2


@pytest.mark.asyncio
async def test_confirm_ingredients_without_prior_detect(client):
    """PUT /api/images/{id}/ingredients works even if /detect was never called."""
    png = _make_png_bytes()
    up = await client.post(
        "/api/images/upload",
        files={"file": ("manual_only.png", png, "image/png")},
    )
    assert up.status_code == 200
    image_id = up.json()["id"]

    payload = {
        "regions": [
            {
                "id": 1,
                "label": "rice",
                "confidence": 1.0,
                "needs_review": False,
                "bbox": [20, 20, 100, 100],
                "polygon": [[20, 20], [100, 20], [100, 100], [20, 100]],
                "area_px": 6400,
                "color": "#F5F5DC",
                "alternatives": [],
                "source": "manually_added",
            }
        ],
        "hidden_ingredients": [
            {
                "id": "hid-salt",
                "name": "salt",
                "display": "Salt",
                "quantity": 2.0,
                "unit": "g",
                "source": "manually_added",
            }
        ],
    }
    resp = await client.put(f"/api/images/{image_id}/ingredients", json=payload)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["detection"]["backend"] == "manual"
    assert body["detection"]["regions"][0]["source"] == "manually_added"
    assert body["hidden_ingredients"][0]["name"] == "salt"


# ---------------------------------------------------------------------------
# Module 3.4: Portion estimation & calibration
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_portion_config_endpoint(client):
    """GET /api/foods/portion-config returns presets, reference objects, and shape categories."""
    resp = await client.get("/api/foods/portion-config")
    assert resp.status_code == 200
    cfg = resp.json()
    assert cfg["plate_presets_cm"] == [24, 26, 28]
    assert "credit_card" in cfg["reference_objects"]
    assert cfg["reference_objects"]["credit_card"]["width_mm"] == 85.6
    assert cfg["reference_objects"]["credit_card"]["height_mm"] == 54.0
    assert set(cfg["shape_categories"].keys()) == {"flat", "mound", "bowl_liquid", "discrete"}


@pytest.mark.asyncio
async def test_portion_estimation_plate_reference_manual_and_density_guard(client):
    """
    POST /api/images/{id}/portion handles:
      - plate_diameter calibration
      - reference_object (credit_card) calibration
      - shape categories (mound, flat, bowl_liquid, discrete)
      - density guard: salad (density=null) returns grams=None (servings only)
      - manual quantity overrides (katori, pieces, g)
      - uncertainty ranges and formulas on every item
    """
    png = _make_png_bytes(width=600, height=400)
    up = await client.post(
        "/api/images/upload",
        files={"file": ("portion_test.png", png, "image/png")},
    )
    assert up.status_code == 200
    image_id = up.json()["id"]

    # Seed regions covering all 4 shape categories + 1 food with null density (salad)
    regions = [
        {
            "id": 1,
            "label": "rice",
            "confidence": 0.9,
            "needs_review": False,
            "bbox": [20, 20, 140, 140],
            "polygon": [[20, 20], [140, 20], [140, 140], [20, 140]],
            "area_px": 14400,
            "color": "#F5F5DC",
            "alternatives": [],
            "source": "detected",
        },
        {
            "id": 2,
            "label": "chapati",
            "confidence": 0.9,
            "needs_review": False,
            "bbox": [150, 20, 260, 130],
            "polygon": [[150, 20], [260, 20], [260, 130], [150, 130]],
            "area_px": 12100,
            "color": "#D2A679",
            "alternatives": [],
            "source": "detected",
        },
        {
            "id": 3,
            "label": "dal",
            "confidence": 0.85,
            "needs_review": False,
            "bbox": [280, 20, 380, 120],
            "polygon": [[280, 20], [380, 20], [380, 120], [280, 120]],
            "area_px": 10000,
            "color": "#E1AD01",
            "alternatives": [],
            "source": "detected",
        },
        {
            "id": 4,
            "label": "idli",
            "confidence": 0.92,
            "needs_review": False,
            "bbox": [20, 160, 90, 230],
            "polygon": [[20, 160], [90, 160], [90, 230], [20, 230]],
            "area_px": 4900,
            "color": "#FFFDF5",
            "alternatives": [],
            "source": "detected",
        },
        {
            "id": 5,
            "label": "salad",
            "confidence": 0.88,
            "needs_review": False,
            "bbox": [120, 160, 220, 260],
            "polygon": [[120, 160], [220, 160], [220, 260], [120, 260]],
            "area_px": 10000,
            "color": "#4CAF50",
            "alternatives": [],
            "source": "manually_added",
        },
    ]
    put_resp = await client.put(
        f"/api/images/{image_id}/ingredients",
        json={"regions": regions, "hidden_ingredients": []},
    )
    assert put_resp.status_code == 200

    # 1. Plate diameter calibration (26 cm)
    plate_resp = await client.post(
        f"/api/images/{image_id}/portion",
        json={
            "calibration": {
                "mode": "plate_diameter",
                "plate_diameter_cm": 26,
                "plate_px_diameter": 360,
            },
            "manual_overrides": {},
        },
    )
    assert plate_resp.status_code == 200, plate_resp.text
    p_body = plate_resp.json()
    assert p_body["px_per_cm"] is not None
    items_by_id = {it["region_id"]: it for it in p_body["items"]}

    # Rice (mound, has density) -> grams populated, spherical cap in formula
    assert items_by_id[1]["shape_category"] == "mound"
    assert items_by_id[1]["grams"] is not None
    assert "spherical cap" in items_by_id[1]["formula"]
    assert items_by_id[1]["grams_min"] < items_by_id[1]["grams"] < items_by_id[1]["grams_max"]

    # Chapati (flat, has density)
    assert items_by_id[2]["shape_category"] == "flat"
    assert items_by_id[2]["grams"] is not None
    assert "flat" in items_by_id[2]["formula"]

    # Dal (bowl_liquid, has density)
    assert items_by_id[3]["shape_category"] == "bowl_liquid"
    assert items_by_id[3]["grams"] is not None
    assert "fill level" in items_by_id[3]["formula"]

    # Idli (discrete, has density)
    assert items_by_id[4]["shape_category"] == "discrete"
    assert items_by_id[4]["grams"] == 45.0

    # Salad (density is null -> grams MUST be None, servings only)
    assert items_by_id[5]["density_g_per_cm3"] is None
    assert items_by_id[5]["grams"] is None
    assert items_by_id[5]["grams_min"] is None
    assert items_by_id[5]["servings"] > 0
    assert "no density data" in items_by_id[5]["formula"]

    # 2. Reference object calibration (credit card 85.6 x 54 mm) + manual overrides
    ref_resp = await client.post(
        f"/api/images/{image_id}/portion",
        json={
            "calibration": {
                "mode": "reference_object",
                "reference_type": "credit_card",
                "reference_bbox": [10, 10, 181, 118],
            },
            "manual_overrides": {
                "4": {"quantity": 3, "unit": "pieces"},
                "5": {"quantity": 1, "unit": "katori"},
            },
        },
    )
    assert ref_resp.status_code == 200, ref_resp.text
    r_body = ref_resp.json()
    r_by_id = {it["region_id"]: it for it in r_body["items"]}
    assert r_by_id[4]["shape_category"] == "manual"
    assert r_by_id[4]["grams"] == 135.0  # 3 * 45g idli
    assert r_by_id[5]["grams"] is None  # salad still has no density -> servings only

    # Verify persisted on GET /api/images/{id}
    get_resp = await client.get(f"/api/images/{image_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["portion_estimate"] is not None


# ---------------------------------------------------------------------------
# Module 3.5: Nutrition analysis & food composition database
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_seed_food_composition_and_query_endpoint(client):
    """Seed script populates >= 150 foods and GET /api/foods/composition returns them."""
    from scripts.seed_nutrition import seed_food_composition

    seeded_count = await seed_food_composition()
    assert seeded_count >= 150

    resp = await client.get("/api/foods/composition", params={"limit": 200})
    assert resp.status_code == 200, resp.text
    items = resp.json()["items"]
    assert len(items) >= 150

    sources = {it["source"] for it in items}
    assert "IFCT_2017" in sources
    assert "USDA_FDC" in sources

    # Verify all 19 nutrients exist on each entry
    expected_keys = {
        "energy_kcal", "protein_g", "carbohydrate_g", "total_fat_g",
        "saturated_fat_g", "fibre_g", "total_sugar_g", "calcium_mg",
        "iron_mg", "magnesium_mg", "potassium_mg", "sodium_mg", "zinc_mg",
        "vitamin_a_ug", "vitamin_c_mg", "vitamin_d_ug", "vitamin_b12_ug",
        "folate_ug", "water_g",
    }
    assert expected_keys.issubset(set(items[0]["per_100g"].keys()))


@pytest.mark.asyncio
async def test_nutrition_analysis_full_meal_and_inherited_labels(client):
    """
    POST /api/images/{id}/nutrition computes 19 nutrients, macro split,
    level badges, plate balance score (0-100), and inherits confidence labels.
    """
    png = _make_png_bytes(width=600, height=400)
    up = await client.post(
        "/api/images/upload",
        files={"file": ("nutrition_test.png", png, "image/png")},
    )
    assert up.status_code == 200
    image_id = up.json()["id"]

    # Confirm 2 plate regions + 1 hidden ingredient (ghee) + 1 hidden salt (triggers high/excess sodium)
    regions = [
        {
            "id": 1,
            "label": "chapati",
            "confidence": 0.9,
            "needs_review": False,
            "bbox": [20, 20, 140, 140],
            "polygon": [[20, 20], [140, 20], [140, 140], [20, 140]],
            "area_px": 14400,
            "color": "#D2A679",
            "alternatives": [],
            "source": "detected",
        },
        {
            "id": 2,
            "label": "dal",
            "confidence": 0.9,
            "needs_review": False,
            "bbox": [160, 20, 260, 120],
            "polygon": [[160, 20], [260, 20], [260, 120], [160, 120]],
            "area_px": 10000,
            "color": "#E1AD01",
            "alternatives": [],
            "source": "detected",
        },
    ]
    hidden = [
        {
            "id": "hid-ghee",
            "name": "ghee",
            "display": "Ghee",
            "quantity": 1.0,
            "unit": "tsp",
            "source": "manually_added",
        },
        {
            "id": "hid-salt",
            "name": "salt",
            "display": "Salt",
            "quantity": 3.0,
            "unit": "g",
            "source": "manually_added",
        },
    ]
    await client.put(
        f"/api/images/{image_id}/ingredients",
        json={"regions": regions, "hidden_ingredients": hidden},
    )

    # Run portion estimation (manual override on chapati -> CONFIRMED, dal -> ESTIMATED)
    await client.post(
        f"/api/images/{image_id}/portion",
        json={
            "calibration": {"mode": "plate_diameter", "plate_diameter_cm": 26},
            "manual_overrides": {"1": {"quantity": 80, "unit": "g"}},
        },
    )

    # Run nutrition analysis
    nut_resp = await client.post(f"/api/images/{image_id}/nutrition")
    assert nut_resp.status_code == 200, nut_resp.text
    body = nut_resp.json()

    assert body["confidence_label"] == "ESTIMATED"
    assert len(body["meal_nutrients"]) == 19
    assert len(body["items"]) == 4  # 2 plate + 2 hidden

    # Check inherited labels
    by_id = {it["item_id"]: it for it in body["items"]}
    assert by_id["region-1"]["confidence_label"] == "CONFIRMED"
    assert by_id["region-2"]["confidence_label"] == "ESTIMATED"
    assert by_id["hidden-hid-ghee"]["confidence_label"] == "CONFIRMED"

    # Macro split sums to ~100%
    ms = body["macro_split"]
    assert 99.0 <= ms["protein_pct"] + ms["carb_pct"] + ms["fat_pct"] <= 101.0

    # Sodium should be 'excess' because 3g salt > 1100mg > 667mg meal limit
    nut_by_key = {n["key"]: n for n in body["meal_nutrients"]}
    assert nut_by_key["sodium_mg"]["level"] == "excess"
    assert nut_by_key["energy_kcal"]["min_value"] < nut_by_key["energy_kcal"]["value"] < nut_by_key["energy_kcal"]["max_value"]

    # Plate balance score 0-100 with 5 breakdown components
    pb = body["plate_balance"]
    assert 0 <= pb["score"] <= 100
    assert len(pb["breakdown"]) == 5

    # Verify persisted on GET /api/images/{id}
    get_resp = await client.get(f"/api/images/{image_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["nutrition_analysis"] is not None


# ---------------------------------------------------------------------------
# Module 3.6: Health benefits
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_health_benefits_endpoint_and_wellness_guardrail(client):
    """
    GET /api/images/{id}/health-benefits returns curated, source-referenced
    general-wellness notes (2-4 per food) and 'Nutrients in this meal' roles.
    """
    import json
    from pathlib import Path

    # Guardrail check across the entire curated table
    hb_path = Path(__file__).resolve().parent.parent / "app" / "vision" / "health_benefits.json"
    hb_data = json.loads(hb_path.read_text(encoding="utf-8"))
    for food_key, entry in hb_data["foods"].items():
        assert 2 <= len(entry["notes"]) <= 4, f"{food_key} must have 2-4 notes"
        for note_obj in entry["notes"]:
            txt = note_obj["note"].lower()
            assert "cure" not in txt and "treat" not in txt and "prevent" not in txt, (
                f"Disease claim found in {food_key}: {note_obj['note']}"
            )
            assert note_obj["source"]
            assert len(note_obj["nutrients"]) >= 1

    png = _make_png_bytes(width=400, height=300)
    up = await client.post(
        "/api/images/upload",
        files={"file": ("hb_test.png", png, "image/png")},
    )
    assert up.status_code == 200
    image_id = up.json()["id"]

    await client.put(
        f"/api/images/{image_id}/ingredients",
        json={
            "regions": [
                {
                    "id": 1,
                    "label": "dal",
                    "confidence": 0.9,
                    "needs_review": False,
                    "bbox": [10, 10, 100, 100],
                    "polygon": [[10, 10], [100, 10], [100, 100], [10, 100]],
                    "area_px": 8100,
                    "color": "#E1AD01",
                    "alternatives": [],
                    "source": "detected",
                },
                {
                    "id": 2,
                    "label": "orange",
                    "confidence": 0.9,
                    "needs_review": False,
                    "bbox": [110, 10, 190, 90],
                    "polygon": [[110, 10], [190, 10], [190, 90], [110, 90]],
                    "area_px": 6400,
                    "color": "#FFA500",
                    "alternatives": [],
                    "source": "detected",
                },
            ],
            "hidden_ingredients": [],
        },
    )

    resp = await client.get(f"/api/images/{image_id}/health-benefits")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert len(body["food_benefits"]) == 2
    assert body["food_benefits"][0]["food_name"] == "dal"
    assert len(body["food_benefits"][0]["notes"]) >= 2
    assert len(body["nutrients_in_meal"]) >= 3
    assert "not intended to diagnose" in body["disclaimer"].lower()


# ---------------------------------------------------------------------------
# Module 3.7: Daily nutrition table, gap analysis & weekly view
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_profile_and_reference_standard_switching(client):
    """Profile defaults to ICMR-NIN 2020 and can switch to WHO / US_DV."""
    get_resp = await client.get("/api/nutrition/profile")
    assert get_resp.status_code == 200
    assert get_resp.json()["reference_standard"] == "ICMR_NIN_2020"

    put_resp = await client.put(
        "/api/nutrition/profile",
        json={
            "age_group": "adult",
            "sex": "female",
            "activity_level": "moderate",
            "diet_type": "vegetarian",
            "dietary_preferences": [],
            "reference_standard": "WHO",
        },
    )
    assert put_resp.status_code == 200
    assert put_resp.json()["reference_standard"] == "WHO"


@pytest.mark.asyncio
async def test_daily_and_weekly_nutrition_gap_analysis(client):
    """
    Logs breakfast + lunch on a date, verifies:
      - Daily table columns (breakfast, lunch, total_today, daily_target, status, data_basis)
      - WHAT'S MISSING (<80% ranked by gap) with vegetarian food suggestions (no meat/fish)
      - Food group checklist
      - Weekly view with recurring gaps (4+ days) and uncalibrated day flagging
    """
    png = _make_png_bytes(width=400, height=300)

    async def _log_meal(date_str: str, meal_type: str, label: str, grams: float | None):
        up = await client.post(
            "/api/images/upload",
            files={"file": (f"{meal_type}_{date_str}.png", png, "image/png")},
        )
        assert up.status_code == 200
        img_id = up.json()["id"]
        await client.patch(
            f"/api/images/{img_id}/meal-log",
            json={"meal_type": meal_type, "logged_date": date_str},
        )
        await client.put(
            f"/api/images/{img_id}/ingredients",
            json={
                "regions": [
                    {
                        "id": 1,
                        "label": label,
                        "confidence": 0.9,
                        "needs_review": False,
                        "bbox": [10, 10, 100, 100],
                        "polygon": [[10, 10], [100, 10], [100, 100], [10, 100]],
                        "area_px": 8100,
                        "color": "#D2A679",
                        "alternatives": [],
                        "source": "detected",
                    }
                ],
                "hidden_ingredients": [],
            },
        )
        if grams is not None:
            await client.post(
                f"/api/images/{img_id}/portion",
                json={
                    "calibration": {"mode": "plate_diameter", "plate_diameter_cm": 26},
                    "manual_overrides": {"1": {"quantity": grams, "unit": "g"}},
                },
            )
        await client.post(f"/api/images/{img_id}/nutrition")

    # Log 4 days in a week so recurring gaps (>=4 days) trigger
    dates = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04"]
    for d in dates:
        await _log_meal(d, "breakfast", "chapati", 120.0)
        await _log_meal(d, "lunch", "dal", 150.0)
    # Add an uncalibrated meal on 2026-12-04 (salad has no density -> grams=None -> UNCALIBRATED)
    await _log_meal("2026-12-04", "snacks", "salad", None)

    daily_resp = await client.get("/api/nutrition/daily", params={"date": "2026-12-04"})
    assert daily_resp.status_code == 200, daily_resp.text
    daily = daily_resp.json()
    assert daily["logged_meals_count"] == 3
    assert daily["has_uncalibrated_meals"] is True
    assert daily["reference_used"]["code"] == "ICMR_NIN_2020"

    rows_by_key = {r["key"]: r for r in daily["rows"]}
    assert rows_by_key["energy_kcal"]["breakfast"] > 0
    assert rows_by_key["energy_kcal"]["lunch"] > 0
    assert rows_by_key["energy_kcal"]["confirmed_pct"] == 100.0

    # WHAT'S MISSING should include vitamin C or vitamin D (low in chapati+dal)
    missing_keys = {m["key"] for m in daily["whats_missing"]}
    assert "vitamin_c_mg" in missing_keys or "vitamin_d_ug" in missing_keys
    for gap in daily["whats_missing"]:
        for sug in gap["suggestions"]:
            # Vegetarian profile must not suggest meat/fish
            assert sug["food_name"] not in {"chicken_curry", "fish_curry", "mutton_curry", "salmon"}

    # Checklist: whole_grains (chapati), pulses_legumes (dal), vegetables (salad)
    chk = {c["key"]: c["present"] for c in daily["food_group_checklist"]}
    assert chk["whole_grains"] is True
    assert chk["pulses_legumes"] is True
    assert chk["vegetables"] is True

    # Weekly view
    weekly_resp = await client.get("/api/nutrition/weekly", params={"end_date": "2026-12-04"})
    assert weekly_resp.status_code == 200, weekly_resp.text
    weekly = weekly_resp.json()
    assert weekly["included_days"] == 4
    assert len(weekly["days"]) == 7
    assert any(g["low_days"] >= 4 for g in weekly["recurring_gaps"])


# ---------------------------------------------------------------------------
# Module 3.9: Evaluation & Report Export (PDF / CSV)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_evaluation_sample_and_multipart_upload(client):
    """POST /api/evaluation/sample and /api/evaluation/run return full metrics."""
    sample_resp = await client.post("/api/evaluation/sample")
    assert sample_resp.status_code == 200, sample_resp.text
    body = sample_resp.json()
    det = body["detection"]
    assert det["map_50"] == 1.0
    assert det["mean_mask_iou"] > 0.7
    assert len(det["per_class"]) == 3
    assert len(det["confusion_matrix"]["matrix"]) == 3

    pn = body["portion_and_nutrition"]
    assert pn["matched_items"] == 4
    assert pn["portion_mae_g"] > 0
    assert pn["portion_mape_pct"] > 0
    assert len(pn["bland_altman"]["points"]) == 4
    assert pn["nutrition_error"]["kcal_mae"] > 0
    assert pn["nutrition_error"]["protein_mae_g"] > 0

    # Also test multipart upload to /api/evaluation/run
    import json
    from app.services.evaluation import get_sample_evaluation_inputs

    coco, csv_txt = get_sample_evaluation_inputs()
    run_resp = await client.post(
        "/api/evaluation/run",
        files={
            "coco_file": ("coco.json", json.dumps(coco).encode("utf-8"), "application/json"),
            "weighed_csv": ("weighed.csv", csv_txt.encode("utf-8"), "text/csv"),
        },
    )
    assert run_resp.status_code == 200, run_resp.text
    assert run_resp.json()["detection"]["map_50"] == 1.0


@pytest.mark.asyncio
async def test_meal_daily_and_weekly_pdf_csv_exports(client):
    """Export endpoints produce valid CSV and PDF bytes with required metadata."""
    png = _make_png_bytes(width=400, height=300)
    up = await client.post(
        "/api/images/upload",
        files={"file": ("export_test.png", png, "image/png")},
    )
    assert up.status_code == 200
    image_id = up.json()["id"]

    await client.patch(
        f"/api/images/{image_id}/meal-log",
        json={"meal_type": "lunch", "logged_date": "2026-12-04"},
    )
    await client.put(
        f"/api/images/{image_id}/ingredients",
        json={
            "regions": [
                {
                    "id": 1,
                    "label": "rice",
                    "confidence": 0.9,
                    "needs_review": False,
                    "bbox": [10, 10, 100, 100],
                    "polygon": [[10, 10], [100, 10], [100, 100], [10, 100]],
                    "area_px": 8100,
                    "color": "#F5F5DC",
                    "alternatives": [],
                    "source": "corrected",
                }
            ],
            "hidden_ingredients": [],
        },
    )
    await client.post(
        f"/api/images/{image_id}/portion",
        json={"calibration": {"mode": "plate_diameter", "plate_diameter_cm": 26}},
    )
    await client.post(f"/api/images/{image_id}/nutrition")

    # Meal CSV & PDF
    m_csv = await client.get(f"/api/images/{image_id}/export", params={"format": "csv"})
    assert m_csv.status_code == 200
    assert "corrected" in m_csv.text
    assert "ESTIMATED" in m_csv.text
    assert "ICMR-NIN 2020" in m_csv.text
    assert "General wellness information only" in m_csv.text

    m_pdf = await client.get(f"/api/images/{image_id}/export", params={"format": "pdf"})
    assert m_pdf.status_code == 200
    assert m_pdf.content.startswith(b"%PDF-1.4")

    # Daily CSV & PDF
    d_csv = await client.get("/api/nutrition/export/daily", params={"date": "2026-12-04", "format": "csv"})
    assert d_csv.status_code == 200
    assert "ICMR-NIN 2020" in d_csv.text

    d_pdf = await client.get("/api/nutrition/export/daily", params={"date": "2026-12-04", "format": "pdf"})
    assert d_pdf.status_code == 200
    assert d_pdf.content.startswith(b"%PDF-1.4")

    # Weekly CSV & PDF
    w_csv = await client.get("/api/nutrition/export/weekly", params={"end_date": "2026-12-04", "format": "csv"})
    assert w_csv.status_code == 200
    assert "Recurring Gaps" in w_csv.text

    w_pdf = await client.get("/api/nutrition/export/weekly", params={"end_date": "2026-12-04", "format": "pdf"})
    assert w_pdf.status_code == 200
    assert w_pdf.content.startswith(b"%PDF-1.4")


# ---------------------------------------------------------------------------
# Section 5: Versioned /api/v1 & OpenAPI docs
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_api_v1_end_to_end_and_openapi(client):
    """Exercises all /api/v1 routes and verifies OpenAPI docs are enabled."""
    # OpenAPI schema & Swagger UI
    docs_resp = await client.get("/docs")
    assert docs_resp.status_code == 200
    openapi_resp = await client.get("/openapi.json")
    assert openapi_resp.status_code == 200
    paths = openapi_resp.json()["paths"]
    assert "/api/v1/images/upload" in paths
    assert "/api/v1/meals/{meal_id}/nutrition" in paths
    assert "/api/v1/reports/daily/{date_str}.pdf" in paths

    # 1. Upload, quality, analyze
    png = _make_multiblock_png()
    up = await client.post(
        "/api/v1/images/upload",
        files={"file": ("v1_plate.png", png, "image/png")},
    )
    assert up.status_code == 200
    meal_id = up.json()["id"]

    qual = await client.post(f"/api/v1/images/{meal_id}/quality")
    assert qual.status_code == 200
    assert qual.json()["basis"] == "measured"

    det = await client.post(f"/api/v1/images/{meal_id}/analyze")
    assert det.status_code == 200
    assert len(det.json()["regions"]) >= 1

    # 2. Items GET/PUT + hidden ingredients + calibrate + portions + nutrition + benefits
    items_get = await client.get(f"/api/v1/meals/{meal_id}/items")
    assert items_get.status_code == 200

    await client.put(
        f"/api/v1/meals/{meal_id}/items",
        json={
            "regions": [
                {
                    "id": 1,
                    "label": "dal",
                    "confidence": 0.9,
                    "needs_review": False,
                    "bbox": [10, 10, 120, 120],
                    "polygon": [[10, 10], [120, 10], [120, 120], [10, 120]],
                    "area_px": 12100,
                    "color": "#E1AD01",
                    "alternatives": [],
                    "source": "corrected",
                }
            ],
            "hidden_ingredients": [],
        },
    )

    hid = await client.post(
        f"/api/v1/meals/{meal_id}/hidden-ingredients",
        json={
            "id": "v1-ghee",
            "name": "ghee",
            "display": "Ghee",
            "quantity": 1.0,
            "unit": "tsp",
            "source": "manually_added",
        },
    )
    assert hid.status_code == 200
    assert len(hid.json()["hidden_ingredients"]) == 1

    cal = await client.post(
        f"/api/v1/meals/{meal_id}/calibrate",
        json={"mode": "plate_diameter", "plate_diameter_cm": 28},
    )
    assert cal.status_code == 200

    port = await client.post(f"/api/v1/meals/{meal_id}/portions")
    assert port.status_code == 200
    assert port.json()["calibration"]["plate_diameter_cm"] == 28.0

    nut = await client.get(f"/api/v1/meals/{meal_id}/nutrition")
    assert nut.status_code == 200
    assert len(nut.json()["meal_nutrients"]) == 19

    ben = await client.get(f"/api/v1/meals/{meal_id}/benefits")
    assert ben.status_code == 200
    assert len(ben.json()["food_benefits"]) >= 1

    # 3. Meals filter, daily table/gaps, weekly, profile, foods search
    meals_list = await client.get("/api/v1/meals", params={"meal_type": up.json()["meal_type"]})
    assert meals_list.status_code == 200
    assert len(meals_list.json()) >= 1

    today_str = up.json()["logged_date"]
    d_tbl = await client.get(f"/api/v1/daily/{today_str}/table")
    assert d_tbl.status_code == 200
    d_gaps = await client.get(f"/api/v1/daily/{today_str}/gaps")
    assert d_gaps.status_code == 200
    wk = await client.get("/api/v1/weekly", params={"end": today_str})
    assert wk.status_code == 200

    prof = await client.get("/api/v1/profile")
    assert prof.status_code == 200
    prof_put = await client.put("/api/v1/profile", json=prof.json())
    assert prof_put.status_code == 200

    fs = await client.get("/api/v1/foods/search", params={"q": "ghee"})
    assert fs.status_code == 200
    assert len(fs.json()["items"]) >= 1

    # 4. Evaluation runs POST & GET by id
    import json
    from app.services.evaluation import get_sample_evaluation_inputs

    coco, csv_txt = get_sample_evaluation_inputs()
    ev_post = await client.post(
        "/api/v1/evaluation/runs",
        files={
            "coco_file": ("coco.json", json.dumps(coco).encode("utf-8"), "application/json"),
            "weighed_csv": ("weighed.csv", csv_txt.encode("utf-8"), "text/csv"),
        },
    )
    assert ev_post.status_code == 200
    run_id = ev_post.json()["id"]
    ev_get = await client.get(f"/api/v1/evaluation/runs/{run_id}")
    assert ev_get.status_code == 200
    assert ev_get.json()["detection"]["map_50"] == 1.0

    # 5. Reports (.pdf / .csv)
    assert (await client.get(f"/api/v1/reports/meal/{meal_id}.pdf")).content.startswith(b"%PDF-1.4")
    assert (await client.get(f"/api/v1/reports/meal/{meal_id}.csv")).status_code == 200
    assert (await client.get(f"/api/v1/reports/daily/{today_str}.pdf")).content.startswith(b"%PDF-1.4")
    assert (await client.get(f"/api/v1/reports/daily/{today_str}.csv")).status_code == 200

# FoodPlate Vision - Backend

FastAPI backend for the FoodPlate Vision food-plate computer-vision platform.

**Current version: 0.4.0**

## Stack

| Layer | Technology |
|---|---|
| Runtime | Python 3.11 |
| Framework | FastAPI + Uvicorn |
| ODM | Beanie (async, on Motor) |
| Database | MongoDB 7 |
| Quality analysis | OpenCV + NumPy |
| Detection (demo) | OpenCV k-means color segmentation (no torch) |
| Detection (ML) | torchvision Mask R-CNN COCO (optional, see requirements-ml.txt) |
| Validation | Pydantic v2 + pydantic-settings |
| Tests | pytest + pytest-asyncio + httpx + mongomock-motor |

---

## Prerequisites

- Python 3.11+
- MongoDB 7 (or use Docker)

```bash
# Start MongoDB via Docker
docker run -d -p 27017:27017 --name mongo mongo:7
```

---

## Local development (Windows PowerShell)

```powershell
cd d:\collegeprojects\Foodplatevision\backend

# Create and activate virtualenv
python -m venv .venv
.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Copy env file and edit if needed
cp .env.example .env

# Start the development server
uvicorn app.main:app --reload --port 8000
```

API: http://localhost:8000
Swagger docs: http://localhost:8000/docs

---

## Running tests

Tests use `mongomock-motor` — **no live MongoDB required**.

```bash
cd backend
pytest
# or verbose:
pytest -v
```

---

## API endpoints

| Method | Path | Description |
|---|---|---|
| GET | /api/health | Health check (returns version 0.4.0) |
| POST | /api/images/analyze | Validate + quality-check image WITHOUT saving (precheck) |
| POST | /api/images/upload | Upload + analyse image (multipart fields: file, acknowledged) |
| GET | /api/images | List all images (newest first) |
| GET | /api/images/{id} | Get single image record (ObjectId) |
| GET | /api/images/{id}/file | Stream original image bytes |
| DELETE | /api/images/{id} | Delete image + file from disk |
| POST | /api/images/{id}/detect | Run food detection & segmentation (optional ?threshold=float) |
| GET | /api/images/{id}/detections | Get stored detection result (404 if not yet run) |
| GET | /api/foods | List all 40 food categories (name, display, color) |

---

## Module 3.1 additions (Phase 2) — v0.3.0

### Eight quality checks
The quality service now computes **8 metrics** (up from 5):

| Key | What it measures |
|---|---|
| `resolution` | Megapixels (width × height / 1 M) |
| `sharpness` | Laplacian variance (edge contrast) |
| `brightness` | Mean grayscale level from histogram |
| `contrast` | Standard deviation from histogram |
| `exposure` | % near-black + near-white clipped pixels (histogram) |
| `glare` | % bright, desaturated (specular) pixels in HSV |
| `plate_visibility` | Largest contour/ellipse coverage and clipping |
| `camera_angle` | Plate ellipse axis ratio (1.0 = perfect top-down) |

Each metric dict now includes a `fix` field: a plain-language suggestion shown
to the user when status is not `"pass"`. Empty string when status is `"pass"`.

### Magic-byte validation
Every upload and analyze request is validated against known image file
signatures **before** pixel processing:

- JPEG: `\xff\xd8\xff`
- PNG: `\x89PNG\r\n\x1a\n`
- WebP: RIFF…WEBP

The sniffed MIME type is used as the **authoritative** `content_type` (not the
client-supplied Content-Type header). The stored file extension is derived from
the sniffed type.

### Upload size limit
Maximum upload size is now **10 MB** (down from 20 MB).

### `/api/images/analyze` precheck endpoint
`POST /api/images/analyze` accepts a multipart `file` field, runs all
validations and quality analysis, and returns a `QualityReport` **without
saving** anything to the database or disk. Useful as a client-side quality
check before committing the upload.

### `flagged` and `acknowledged` fields
`ImageRecord` now carries two additional boolean fields:

- `flagged`: set to `true` automatically when the quality overall status is not
  `"pass"` (computed server-side at upload time).
- `acknowledged`: set by the uploader via the `acknowledged` form field (default
  `false`). Allows clients to signal that the user was shown and accepted the
  quality warning.

---

## Project structure

```
backend/
  app/
    __init__.py
    main.py          # FastAPI app, CORS, lifespan (Beanie init)
    config.py        # pydantic-settings BaseSettings
    database.py      # Motor client + Beanie init_db/close_db
    models.py        # Beanie Document: ImageAsset + embedded quality models
    schemas.py       # Pydantic v2 API response schemas
    routers/
      health.py      # GET /api/health
      images.py      # All /api/images/* endpoints
    services/
      quality.py     # OpenCV + NumPy quality analysis (8 metrics)
      storage.py     # UUID file save/delete
      validation.py  # Magic-byte sniffing + extension allow-list
    vision/
      __init__.py        # Vision package description
      food_classes.json  # 40-class food category definitions
      labels.py          # Class utilities, HSV hints, COCO mapping
      base.py            # Shared helpers (mask_to_polygon, bbox_from_mask)
      demo.py            # DemoDetector (pure OpenCV/NumPy)
      maskrcnn.py        # MaskRCNNDetector (torchvision, lazy import)
      detector.py        # run_detection() dispatcher
  tests/
    conftest.py      # mongomock-motor fixtures
    test_quality.py  # pure quality service tests
    test_api.py      # async httpx API integration tests
  storage/
    uploads/         # Uploaded images (UUID-based filenames)
  requirements.txt
  requirements-ml.txt  # Optional: torch + torchvision for Mask R-CNN
  Dockerfile
  .dockerignore
  .env.example
  pytest.ini
  README.md
```

---

## Module 3.2 additions (Phase 3) — v0.4.0

### Food Detection & Segmentation

Two interchangeable backends are available behind the same `run_detection()` interface,
selected by the `DETECTOR_BACKEND` environment variable (default: `auto`).

#### Demo detector (always available, no extra install)
Pure OpenCV/NumPy pipeline:
1. Optionally downscales to 512 px for speed.
2. Converts to Lab colorspace and runs k-means (K≤6).
3. Morphological clean-up per cluster, connected component analysis.
4. Maps mean HSV of each kept region to a food label via HSV heuristic table.
5. Confidence is derived from color-to-prototype distance (deterministic).

#### Mask R-CNN detector (optional, requires requirements-ml.txt)
Uses `torchvision.models.detection.maskrcnn_resnet50_fpn` with COCO pre-trained weights.
Maps COCO category names to our 40-class vocabulary via `COCO_TO_FOOD`.

```bash
# Enable the real Mask R-CNN model
pip install -r requirements-ml.txt
export DETECTOR_BACKEND=maskrcnn   # or set in .env
```

The first run will download COCO weights (~178 MB) from torchvision.

#### 40-class food vocabulary
Defined in `app/vision/food_classes.json`. Each class has:
- `name`: snake_case identifier
- `display`: Human Readable label
- `color`: `#RRGGBB` hex code for visualization

#### DetectionResult schema
```json
{
  "backend": "demo",
  "model": "demo-color-segmenter",
  "threshold": 0.6,
  "image_width": 600,
  "image_height": 400,
  "basis": "estimated",
  "created_at": "2026-12-04T...",
  "regions": [
    {
      "id": 1,
      "label": "rice",
      "confidence": 0.82,
      "needs_review": false,
      "bbox": [0, 0, 300, 200],
      "polygon": [[0,0],[300,0],[300,200],[0,200]],
      "area_px": 60000,
      "color": "#F5F5DC",
      "alternatives": [
        {"label": "rice", "confidence": 0.82},
        {"label": "idli", "confidence": 0.75},
        {"label": "curd", "confidence": 0.68}
      ]
    }
  ]
}
```

### Configuration

New environment variables (see `.env.example`):

| Variable | Default | Description |
|---|---|---|
| `DETECTOR_BACKEND` | `auto` | `auto`, `demo`, or `maskrcnn` |
| `CONFIDENCE_THRESHOLD` | `0.6` | Regions below this get `needs_review: true` |

---

## Notes

- Image IDs are MongoDB ObjectIds (24-char hex strings).
- CORS is enabled for http://localhost:5173 and http://127.0.0.1:5173 (Vite dev server).
- Maximum upload size: 10 MB.
- Allowed types: image/jpeg, image/png, image/webp.
- File type is determined by magic-byte sniffing, not the client Content-Type header.
- torch/torchvision are NOT in requirements.txt — install requirements-ml.txt separately to enable Mask R-CNN.
- The demo backend is fully deterministic (cv2.setRNGSeed(42)) and works with no ML dependencies.

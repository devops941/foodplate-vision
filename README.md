# FoodPlate Vision

An AI-powered meal image ingredient, portion, and nutrition intelligence platform. Upload a plate photo to run image quality checks, food segmentation, interactive ingredient confirmation, calibrated portion estimation, 19-nutrient analysis, general-wellness insights, daily/weekly gap tracking, evaluation benchmarking, and PDF/CSV report exports.

## Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, FastAPI, Uvicorn, Beanie ODM, Motor, MongoDB 7 |
| Frontend | Vite + React + TypeScript + Tailwind CSS (served via nginx in Docker) |
| Vision & Quality | OpenCV + NumPy (Demo & optional Mask R-CNN backend) |
| Validation | Pydantic v2 + pydantic-settings |
| Infrastructure | Docker + docker-compose |

---

## One-command run (Docker Compose)

```bash
docker compose up --build
```

| Service | URL | Description |
|---|---|---|
| mongo | `localhost:27017` | MongoDB 7 (data persisted in `mongo_data` volume) |
| backend | `http://localhost:8000` | FastAPI API (`/api/v1` + `/api`) |
| frontend | `http://localhost:5173` | React app served by nginx |

API OpenAPI docs: `http://localhost:8000/docs` (ReDoc: `http://localhost:8000/redoc`).

---

## Manual local run (without Docker)

### 1. Backend

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env

# Seed 160 food composition entries (IFCT 2017 / USDA FDC) & RDA reference tables
python -m scripts.seed_nutrition

uvicorn app.main:app --reload --port 8000
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

---

## Evaluation CLI

```bash
cd backend
python -m scripts.evaluate --coco path/to/coco.json --weighed path/to/weighed.csv
```

Computes `mAP@0.5`, per-class precision/recall, mask IoU, confusion matrix, portion MAE/MAPE, Bland–Altman bias & limits of agreement, and kcal/protein error.

---

## Tests

```bash
# Backend (uses mongomock-motor; no live MongoDB required)
backend\.venv\Scripts\python.exe -m pytest backend/tests -v

# Frontend TypeScript + Vite build
cd frontend && npm run build
```

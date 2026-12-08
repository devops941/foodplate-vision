# FOODPLATE VISION

## Meal Image Ingredient, Portion & Nutrition Intelligence

**A Final Year Project Report**

Submitted in partial fulfillment of the requirements for the award of the degree of  
**[NOT PROVIDED — e.g., Bachelor of Engineering / Bachelor of Technology in Computer Science and Engineering]**

Submitted by:  
- **[NOT PROVIDED — Candidate Name 1]** (`[NOT PROVIDED — Register / Roll No.]`)
- **[NOT PROVIDED — Candidate Name 2]** (`[NOT PROVIDED — Register / Roll No.]`)

Under the Guidance of:  
**[NOT PROVIDED — Guide Name, Designation, Department]**

**[NOT PROVIDED — Department Name]**  
**[NOT PROVIDED — Institution Name]**  
**[NOT PROVIDED — Academic Year, e.g., 2025–2026]**

---

## Bonafide Certificate

Certified that this project report titled **"FOODPLATE VISION — Meal Image Ingredient, Portion & Nutrition Intelligence"** is the bonafide work of **[NOT PROVIDED — Candidate Name(s) & Roll Number(s)]** who carried out the project work under my supervision. Certified further that to the best of my knowledge, the work reported herein does not form part of any other project report or dissertation on the basis of which a degree or award was conferred on an earlier occasion on this or any other candidate.

| | |
| :--- | :--- |
| **Signature of the Guide** | **Signature of the Head of the Department** |
| Name: `[NOT PROVIDED]` | Name: `[NOT PROVIDED]` |
| Designation: `[NOT PROVIDED]` | Designation: `[NOT PROVIDED]` |
| Department: `[NOT PROVIDED]` | Department: `[NOT PROVIDED]` |

Submitted for the University Project Viva-Voce Examination held on: `[NOT PROVIDED]`

**Internal Examiner:** `______________________` &nbsp;&nbsp;&nbsp;&nbsp; **External Examiner:** `______________________`

---

## Declaration

I/We hereby declare that the project report entitled **"FOODPLATE VISION — Meal Image Ingredient, Portion & Nutrition Intelligence"** submitted to **[NOT PROVIDED — Institution Name]** is a record of an original work done by me/us under the guidance of **[NOT PROVIDED — Guide Name]**, and this project work is submitted in partial fulfillment of the requirements for the award of the degree of **[NOT PROVIDED — Degree Name]**. The results embodied in this report have not been submitted to any other university or institute for the award of any degree or diploma.

Date: `[NOT PROVIDED]`  
Place: `[NOT PROVIDED]`  
Signature(s) of the Candidate(s): `[NOT PROVIDED]`

---

## Acknowledgements

We express our sincere gratitude to **[NOT PROVIDED — Head of Institution / Principal]** and **[NOT PROVIDED — Head of Department]** for providing the infrastructure and academic environment necessary to complete this project.

We are deeply indebted to our project guide, **[NOT PROVIDED — Guide Name]**, for their continuous guidance, technical feedback, and encouragement throughout the design, implementation, and verification of **FoodPlate Vision**.

We also acknowledge the open-source communities behind FastAPI, Beanie/MongoDB, OpenCV, React, Konva, Recharts, and the public nutritional reference datasets published by the Indian Council of Medical Research – National Institute of Nutrition (ICMR-NIN / IFCT 2017), the USDA FoodData Central, and the World Health Organization (WHO).

---

## Abstract

Accurate dietary self-monitoring is notoriously difficult because manual food logging is tedious, portion sizes are frequently misjudged, and commercial calorie trackers often omit regional Indian meals, hidden cooking fats, and micronutrient adequacy. **FoodPlate Vision** is an end-to-end, full-stack meal image intelligence platform that transforms a single plate photograph into a transparent, auditable nutritional assessment.

The system implements a seven-stage pipeline backed by a **FastAPI** asynchronous REST API (`app/main.py`, `/api/v1`), **MongoDB** persistence via **Beanie ODM**, and a **React + TypeScript + Tailwind CSS** single-page application. First, uploaded images undergo SHA-256 deduplication and an **8-metric pixel-level quality inspection** (resolution, Laplacian sharpness, histogram brightness, contrast, clipped exposure, specular glare, plate-in-frame visibility, and camera tilt roundness) using OpenCV and NumPy. Next, a pluggable vision subsystem performs food localization and segmentation—supporting **Gemini Vision** (`gemini_detector.py`) with 8-point octagonal bounding polygons, an offline **OpenCV Lab/HSV color-shape-texture fallback detector** (`demo.py`), and an optional Mask R-CNN backend—followed by interactive human-in-the-loop region editing (`Select`, `Polygon`, `Brush` tools on a Konva canvas) and **hidden-ingredient entry** (cooking oils, ghee, butter, sugar, dressings).

Portion estimation enforces strict physical and domain guards: plate diameter presets (`24 cm`, `26 cm`, `28 cm`) or reference-object calibration (`coin`, `credit_card`, `spoon`) compute pixels-per-centimeter scale, while a **spherical-cap mound model** $V = \frac{h}{6}(3A + \pi h^2)$ estimates volume and converts to grams **only when a food-specific density exists** (otherwise reporting servings). Nutrition computation maps confirmed items against a **160-food composition database** (derived from IFCT 2017 NIN and USDA FoodData Central) across **19 nutrients**, flags **Protein / Carbs / Fibre** presence (`Yes` / `Missing`), computes a **0–100 Plate Balance Score**, attaches **curated general-wellness notes** without medical claims, and aggregates **Daily and 7-Day Weekly RDA Gap Analyses** against `ICMR_NIN_2020`, `WHO`, and `US_DV` reference tables. Finally, the platform provides an **Evaluation Suite** (`mAP@0.5`, IoU, portion MAE/MAPE, Bland–Altman agreement) and **pure-Python PDF 1.4 and CSV report exporters**.

---

## Table of Contents

1. **CHAPTER 1: INTRODUCTION**
   - 1.1 Nutritional & Dietary Assessment Background
   - 1.2 Problem Statement
   - 1.3 Project Objectives
   - 1.4 Project Scope
   - 1.5 Real-World Practical Applications
2. **CHAPTER 2: SYSTEM PROPOSAL**
   - 2.1 Comparative Analysis Matrix
   - 2.2 User Personas
   - 2.3 Role-Based Access Control (RBAC) & Interface Matrix
   - 2.4 System Lifecycle Pipeline
   - 2.5 User Interactive Journey (Meal Analysis & Daily Gap Flow)
   - 2.6 End-to-End System Architecture Diagram
   - 2.7 Meal Analysis & Data Integrity Pipeline Diagram
   - 2.8 Entity Relationship & MongoDB Document Schema Diagram
   - 2.9 REST API Communication Sequence Diagram
   - 2.10–2.19 System Modules (Modules 01–10)
   - 2.20 Mathematical Formulations
   - 2.21 Core MongoDB Document Schemas
   - 2.22 REST API Endpoint Catalog
   - 2.23 Literature Survey
3. **CHAPTER 3: SYSTEM REQUIREMENTS AND TESTING**
   - 3.1 Functional Requirements (FR)
   - 3.2 Non-Functional Requirements (NFR)
   - 3.3 Development & Server Hardware Requirements
   - 3.4 Software Runtime Requirements
   - 3.5 Testing Philosophy & Quality Assurance
   - 3.6 Physical Boundary & Density Guard Enforcement
   - 3.7 Input Sanitization, MIME Sniffing & Exception Handling
   - 3.8 Security & Cross-Origin Configuration
   - 3.9 Database Indexing & Reference Caching Strategy
   - 3.10 Production Server & Container Configuration
4. **CHAPTER 4: RESULTS AND DISCUSSION**
5. **CHAPTER 5: CONCLUSION**
6. **CHAPTER 6: FUTURE ENHANCEMENT**
7. **CHAPTER 7: SAMPLE CODING AND DEPLOYMENT**
8. **CHAPTER 8: SAMPLE SCREENSHOTS AND OUTPUTS**
9. **CHAPTER 9: REFERENCES**

---

## CHAPTER 1: INTRODUCTION

### 1.1 Nutritional & Dietary Assessment Background

Balanced nutrition is a primary determinant of metabolic health, energy regulation, and long-term wellness. In both clinical nutrition and everyday self-tracking, individuals struggle to translate visually complex meals—especially multi-item plates such as South Asian thalis, rice-and-curry combinations, salads, and mixed bowls—into reliable macro- and micronutrient intake figures. Traditional dietary assessment methods rely on 24-hour dietary recalls or manual food-diary entry, both of which suffer from recall bias, estimation fatigue, and large portion-size errors.

Recent advances in computer vision and multimodal AI enable automated food recognition directly from smartphone photographs. However, raw object detection alone is insufficient for trustworthy nutrition intelligence: a blurry or off-angle photo distorts projected food area, unconfirmed detections propagate classification errors, invisible cooking fats (oil, ghee, butter) heavily skew energy totals, and pixel areas cannot be converted to grams without scale calibration and food-specific density data. **FoodPlate Vision** addresses these gaps by combining deterministic OpenCV image-quality gating, multimodal/heuristic food segmentation, interactive user confirmation, calibrated 3D portion geometry, and an auditable 19-nutrient composition engine.

### 1.2 Problem Statement

Existing consumer nutrition applications exhibit four critical limitations:
1. **Opaque "Black-Box" Estimates:** Many apps output a single calorie number without distinguishing measured values from uncalibrated estimates or showing which ingredients contributed to the total.
2. **Poor Support for Composite & Indian Meals:** Barcode-centric trackers fail on home-cooked plates (e.g., *rice*, *sambar*, *dal*, *chapati*, *dosa*, *paneer curry*, *poriyal/sabzi*) where multiple dishes share a single plate.
3. **Unchecked Image Quality & Missing Scale Calibration:** Uploading low-resolution, glared, or severely tilted images leads to silent area distortion; furthermore, converting 2D pixel area into mass without plate-size or reference-object calibration produces arbitrary gram values.
4. **Lack of Nutrient-Gap & Key-Macro Actionability:** Users rarely receive clear feedback on whether a meal covers **Protein, Carbs, and Fibre** (`Yes` / `Missing`), or how their daily intake compares against regional Recommended Dietary Allowances (`ICMR_NIN_2020`, `WHO`, `US_DV`).

### 1.3 Project Objectives

The primary objectives of **FoodPlate Vision** are:
- **Objective 1 — Automated Image Quality Gating:** Evaluate every uploaded meal image across 8 measurable pixel metrics (`resolution`, `sharpness`, `brightness`, `contrast`, `exposure`, `glare`, `plate_visibility`, `camera_angle`) and provide plain-language corrective tips.
- **Objective 2 — Pluggable Food Localization & Interactive Confirmation:** Detect and segment meal items via Gemini Vision or an offline OpenCV Lab/HSV fallback, and allow users to refine polygons/brushes, swap labels from a 160-food catalog, and log hidden ingredients.
- **Objective 3 — Calibrated, Density-Guarded Portion Estimation:** Support plate-preset (`24/26/28 cm`) and reference-object (`coin`, `credit_card`, `spoon`) scale calibration, spherical-cap mound volume estimation, and strict density-guard enforcement (grams reported only when density is defined).
- **Objective 4 — Transparent 19-Nutrient & Daily/Weekly Gap Analysis:** Compute macro splits, Protein/Carbs/Fibre availability flags, a 0–100 Plate Balance Score, general-wellness notes, and daily/weekly RDA adequacy against `ICMR_NIN_2020`, `WHO`, and `US_DV` standards.
- **Objective 5 — Scientific Evaluation & Portable Reporting:** Provide a built-in evaluation engine (`mAP@0.5`, IoU, MAE/MAPE, Bland–Altman) and pure-Python PDF/CSV export without external binary dependencies.

### 1.4 Project Scope

The scope of **FoodPlate Vision** covers:
- **Backend API (`backend/`):** FastAPI `0.115.5` asynchronous server with Beanie `1.26.0` / Motor `3.6.0` ODM targeting MongoDB 7, OpenCV `4.10.0.84` / NumPy `2.1.3` vision and quality pipelines, and `/api/v1` REST endpoints with Swagger/OpenAPI documentation (`/docs`, `/redoc`).
- **Frontend SPA (`frontend/`):** React `18.3.1` + TypeScript `5.6.3` + Vite `5.4.9` + Tailwind CSS `3.4.14` application featuring interactive `react-konva` polygon/brush segmentation overlays, `recharts` visualizations, and dedicated pages for Dashboard, Image Detail, Daily/Weekly Nutrition, History, Evaluation, and Profile.
- **Nutrition & Reference Knowledge Base:** 160 curated food composition records (`nutrition_db.json`), curated general-wellness notes (`health_benefits.json`), portion geometry configs (`portion_config.json`), and 3 RDA standards (`rda_reference_tables.json`).
- **Out of Scope:** Medical diagnosis, disease-cure/prevention prescriptions, or clinical EHR integration; all health benefit notes are strictly framed as general wellness information.

### 1.5 Real-World Practical Applications

1. **Personal Dietary Self-Monitoring:** Enables users to photograph home-cooked meals, verify Protein/Carbs/Fibre presence at a glance, and track recurring 7-day micronutrient shortfalls (e.g., Iron, Calcium, Vitamin D, Fibre).
2. **Dietitian & Nutritionist Consultation Support:** Generates downloadable multi-page PDF and CSV meal/daily reports showing `confirmed` vs. `estimated` data basis and uncalibrated vs. calibrated portion confidence.
3. **Nutrition Research & Computer Vision Benchmarking:** Provides an integrated evaluation dashboard (`EvaluationPage`) to benchmark detection (`mAP@0.5`, confusion matrices) and portion estimation (`MAE`, `MAPE`, Bland–Altman bias and limits of agreement) on labeled ground-truth datasets.

---

## CHAPTER 2: SYSTEM PROPOSAL

### 2.1 Comparative Analysis Matrix

| Feature / Capability | Manual Food Diary | Barcode / Packaged Apps | Generic AI Calorie Apps | **FoodPlate Vision (Proposed)** |
| :--- | :--- | :--- | :--- | :--- |
| **Image Quality Gate (8 Metrics)** | None | None | None or binary reject | **8 OpenCV/NumPy checks + actionable tips** |
| **Multi-Item Plate Segmentation** | Manual entry | Barcode only | Bounding box / opaque tag | **Interactive Konva Polygon & Brush editing** |
| **Offline Vision Fallback** | N/A | Requires cloud DB | Cloud-only | **Gemini Vision + OpenCV Lab/HSV fallback** |
| **Hidden Ingredients (Oil/Ghee/Sugar)** | Often forgotten | N/A | Rarely prompted | **Dedicated hidden-ingredient & recipe-oil layer** |
| **Scale Calibration & Density Guard** | User guesses | Package weight | Uncalibrated guess | **Plate/Coin/Card/Spoon calibration + density guard** |
| **Indian & Regional Dish Coverage** | Varies | Poor for cooked meals | Limited | **160-food DB (IFCT 2017 NIN + USDA FDC)** |
| **Key-Macro & Daily RDA Gap Analysis** | Manual lookup | Calories + 3 macros | Basic macros | **Protein/Carbs/Fibre check + 19 nutrients + ICMR/WHO/US_DV** |
| **Auditability (Measured vs Estimated)** | N/A | N/A | Hidden | **Explicit `measured`/`estimated`/`confirmed` badges** |
| **Evaluation & PDF/CSV Export** | None | Paid export | None | **Built-in `mAP@0.5` / Bland–Altman + PDF/CSV** |

### 2.2 User Personas

1. **Persona A — Everyday Health-Conscious User:** Photographs lunch or dinner plates, checks if Protein, Carbs, and Fibre are present, adjusts mislabeled regions or hidden cooking oil, and reviews daily/weekly nutrient gaps.
2. **Persona B — Nutritionist / Dietitian Reviewer:** Inspects meal history, verifies whether portions were calibrated (`CALIBRATED` vs. `UNCALIBRATED`) and ingredients confirmed, and exports PDF/CSV summaries for client review.
3. **Persona C — ML / Vision Engineer:** Runs ground-truth evaluation batches (`POST /api/v1/evaluation/runs`), inspects `mAP@0.5`, confusion matrices, and Bland–Altman portion bias, and switches detector backends (`auto`, `gemini`, `maskrcnn`, `demo`).

### 2.3 Role-Based Access Control (RBAC) & Interface Matrix

FoodPlate Vision currently operates as a single-tenant workspace application with profile-driven personalization (`UserProfile` in MongoDB) and clean separation between user-facing meal workflows and benchmarking/admin endpoints:

| Role / Context | Permitted Workflows | Primary UI Routes & API Scopes |
| :--- | :--- | :--- |
| **Standard User** | Upload images, run quality checks, confirm/edit ingredients, calibrate portions, view nutrition/benefits, log daily/weekly meals, update dietary profile, export PDF/CSV | `/`, `/images/:id`, `/daily`, `/weekly`, `/history`, `/profile` (`/api/v1/images/*`, `/meals/*`, `/daily/*`, `/weekly`, `/profile`, `/reports/*`) |
| **Researcher / Evaluator** | Run detection & portion benchmark suites against ground truth, inspect confusion matrices and Bland–Altman statistics | `/evaluation` (`/api/v1/evaluation/runs`, `POST /api/evaluation/run`, CLI `python -m scripts.evaluate`) |
| **System Administrator** | Seed nutrition & RDA databases, configure `.env` (`GEMINI_API_KEY`, `DETECTOR_BACKEND`, `MONGO_URI`), manage Docker services | `scripts/seed_nutrition.py`, `/api/health`, `/docs` |

### 2.4 System Lifecycle Pipeline

FoodPlate Vision enforces an explicit **7-step meal lifecycle** visible in the UI progress stepper:
1. **Upload:** Client uploads JPEG/PNG/WebP image (`<= 10 MB`), validated for MIME type and deduplicated by SHA-256 hash.
2. **Check (Quality):** OpenCV computes 8 pixel metrics and an overall `0–100` score (`pass`, `warn`, `fail`). Images failing checks can still be saved with `Flagged — saved with warnings`.
3. **Detect:** Vision backend (`gemini` -> `maskrcnn` -> `demo` in `auto` mode) generates food regions with polygons, confidence scores, and top-3 candidate labels.
4. **Confirm:** User reviews regions on the Konva canvas, swaps labels, draws/edits polygons or brushes, and adds hidden ingredients (e.g., cooking oil, ghee, sugar).
5. **Portion:** User optionally selects a plate preset (`24/26/28 cm`) or reference object (`coin`, `credit_card`, `spoon`), and the portion service computes area, volume, and density-guarded mass with uncertainty bounds.
6. **Nutrition & Benefits:** System aggregates 19 nutrients, Protein/Carbs/Fibre `Yes`/`Missing` flags, macro kcal split, 0–100 Plate Balance Score, and general-wellness notes.
7. **Save & Daily/Weekly Tracking:** Meal persists in MongoDB (`ImageAsset`) and feeds into `/daily` and `/weekly` RDA gap dashboards and PDF/CSV exports.

### 2.5 User Interactive Journey (Meal Analysis & Daily Gap Flow)

1. User lands on `/` (`DashboardPage`), selects meal slot (`breakfast`, `lunch`, `dinner`, `snack`) and date, and drags or selects a meal photo.
2. Quality Report renders compact 2-row metric cards (4 cards per row) alongside the uploaded thumbnail and actionable photo tips.
3. User clicks **Analyze / Confirm** to enter `/images/:id` (`ImageDetailPage`), where the left panel displays the interactive Konva polygon overlay and the right panel organizes **Items**, **Portions**, **Nutrition & Benefits**, and **Meal Summary** tabs.
4. User confirms ingredients, optionally calibrates plate size, and views the **Key Nutrients Check (Protein, Carbs, Fibre)**, **Meal macro split** donut chart, **Plate balance score**, and **Health benefits**.
5. User navigates to `/daily` or `/weekly` (`DailyNutritionPage`) to review their 19-nutrient adequacy table, "What's Missing" diet-filtered suggestions, and 7-day recurring gaps, or downloads a PDF/CSV report.

### 2.6 End-to-End System Architecture Diagram

```mermaid
flowchart TD
    U["User Browser (React 18 + TypeScript + Vite)"] -->|"HTTP / JSON & Multipart"| API["FastAPI Backend (/api/v1 & /api)"]
    U -->|"Interactive Canvas"| KV["Konva Polygon & Brush Editor"]
    U -->|"Charts"| RC["Recharts Macro & Trend Visualizations"]

    API --> QS["Quality Service (OpenCV + NumPy)"]
    API --> DS["Detection Orchestrator (auto / gemini / maskrcnn / demo)"]
    API --> PS["Portion & Calibration Service (Spherical Cap + Density Guard)"]
    API --> NS["Nutrition & Health Benefits Service (160 Foods, 19 Nutrients)"]
    API --> GS["Daily & Weekly RDA Gap Service (ICMR_NIN_2020 / WHO / US_DV)"]
    API --> ES["Evaluation & Pure-Python PDF/CSV Exporter"]

    DS -->|"REST generateContent"| GEM["Gemini Vision API"]
    DS -->|"Offline Fallback"| CV["OpenCV Lab k-means + HSV Segmenter"]

    API -->|"Beanie ODM / Motor"| DB[("MongoDB 7")]
    API -->|"Image Storage"| FS["Local Uploads Directory (SHA-256)"]
```

### 2.7 Meal Analysis & Data Integrity Pipeline Diagram

```mermaid
flowchart LR
    A["1. Image Upload & SHA-256"] --> B["2. 8-Metric Quality Gate"]
    B --> C["3. Vision Detection (Gemini / Demo)"]
    C --> D["4. User Confirmation & Hidden Items"]
    D --> E["5. Scale Calibration & Density Guard"]
    E --> F["6. 19-Nutrient & Macro Split Calc"]
    F --> G["7. Daily/Weekly RDA & PDF/CSV"]
```

### 2.8 Entity Relationship & MongoDB Document Schema Diagram

```mermaid
erDiagram
    IMAGE_ASSET ||--o{ DETECTED_REGION : contains
    IMAGE_ASSET ||--o{ CONFIRMED_ITEM : confirms
    IMAGE_ASSET ||--o{ HIDDEN_INGREDIENT : includes
    IMAGE_ASSET ||--o| CALIBRATION_STATE : uses
    IMAGE_ASSET ||--o| NUTRITION_SUMMARY : computes
    FOOD_COMPOSITION ||--o{ CONFIRMED_ITEM : "maps nutrition_id"
    RDA_REFERENCE_TABLE ||--o{ USER_PROFILE : "selected via rda_standard"

    IMAGE_ASSET {
        ObjectId id PK
        string sha256
        string file_path
        string meal_type
        string meal_date
        object quality_report
        datetime created_at
    }
    FOOD_COMPOSITION {
        ObjectId id PK
        string food_key UK
        string display_name
        string category
        float density_g_per_ml
        object nutrients_per_100g
        string source
    }
    RDA_REFERENCE_TABLE {
        ObjectId id PK
        string standard_code UK
        string standard_name
        object nutrients
    }
    USER_PROFILE {
        ObjectId id PK
        string profile_key UK
        string rda_standard
        string diet_type
        float default_plate_cm
    }
    EVALUATION_RUN {
        ObjectId id PK
        string run_name
        string detector_backend
        object detection_metrics
        object portion_metrics
        object nutrition_metrics
    }
```

### 2.9 REST API Communication Sequence Diagram

```mermaid
sequenceDiagram
    participant C as React SPA
    participant F as FastAPI (/api/v1)
    participant Q as OpenCV Quality
    participant V as Gemini / Demo Detector
    participant M as MongoDB (Beanie)

    C->>F: POST /api/v1/images/upload (multipart)
    F->>F: Validate MIME & size (<=10MB), compute SHA-256
    F->>M: Save ImageAsset
    F-->>C: 201 Created (image_id)

    C->>F: POST /api/v1/images/{id}/quality
    F->>Q: Compute 8 pixel metrics
    F->>M: Persist quality_report
    F-->>C: QualityReport (score 0-100, tips)

    C->>F: POST /api/v1/images/{id}/analyze
    F->>V: Detect regions & polygons
    F->>M: Persist detected_regions & initial confirmed_items
    F-->>C: Regions + Candidate Labels

    C->>F: PUT /api/v1/meals/{id}/items & POST /calibrate
    F->>M: Update confirmed_items, calibration, portions
    C->>F: GET /api/v1/meals/{id}/nutrition
    F-->>C: 19 Nutrients, Key Macro Check, Balance Score
```

### 2.10 Module 01: Image Ingestion & Cryptographic Integrity Engine
Implemented in `backend/app/routers/images.py`, `backend/app/routers/v1.py`, and `backend/app/storage.py`. Validates file extensions and actual image readability via Pillow, enforces `max_upload_size = 10 MB`, computes a deterministic **SHA-256** digest to detect duplicate uploads, extracts pixel dimensions, and persists metadata as an `ImageAsset` document in MongoDB.

### 2.11 Module 02: 8-Metric Pixel-Level Image Quality Assessment Service
Implemented in `backend/app/services/quality.py`. Evaluates uploaded images directly from decoded OpenCV BGR/grayscale arrays and histograms across 8 metrics: `resolution` (megapixels), `sharpness` (Laplacian variance), `brightness` (grayscale histogram mean), `contrast` (grayscale histogram standard deviation), `exposure` (clipped dark/bright pixel percentage), `glare` (bright specular highlight ratio), `plate_visibility` (contour detection), and `camera_angle` (fitted ellipse roundness). Each metric returns `status` (`pass`/`warn`/`fail`), `score` (`0–100`), `basis: "measured"`, and a plain-language `fix`.

### 2.12 Module 03: Multi-Backend Food Detection & Polygon Segmentation Engine
Implemented in `backend/app/vision/detector.py`, `gemini_detector.py`, `demo.py`, and `maskrcnn.py`. Supports `detector_backend` modes `auto`, `gemini`, `maskrcnn`, and `demo`.
- **`GeminiVisionDetector`:** Calls the Gemini REST `generateContent` endpoint with the meal image (MIME-sniffed from magic bytes), requesting structured JSON with `label`, `confidence`, `alternatives`, and `box_2d` (`[ymin, xmin, ymax, xmax]` normalized `0–1000`), which is converted into an 8-point octagonal polygon.
- **`DemoDetector`:** Offline OpenCV pipeline using **CIELAB k-means clustering**, **HSV color profiling**, **circularity**, **aspect ratio**, and **Laplacian texture variance** to segment plate regions and classify common dishes without network calls.

### 2.13 Module 04: Interactive Ingredient Confirmation & Hidden-Ingredient Engine
Implemented across `ImageDetailPage.tsx`, `Konva` canvas overlays, and `PUT /api/v1/meals/{id}/items` + `POST /api/v1/meals/{id}/hidden-ingredients`. Users can toggle `Select`, `Polygon`, and `Brush` tools, swap predicted food labels against the 160-food search endpoint (`GET /api/v1/foods/search`), mark items as `confirmed`, and add hidden ingredients (cooking oil, ghee, butter, sugar, dressings) that are often invisible in photographs.

### 2.14 Module 05: Geometric Portion Estimation & Scale Calibration Service
Implemented in `backend/app/services/portion.py` and `portion_config.json`. Converts 2D polygon pixel areas into real-world $\text{cm}^2$ using either plate-diameter presets (`24 cm`, `26 cm`, `28 cm`) or reference objects (`coin` 25 mm, `credit_card` 85.6 × 54 mm, `spoon` 160 mm). Shape categories (`flat`, `mound`, `bowl_liquid`, `discrete`) govern height and volume calculation, and a strict **density guard** ensures grams are computed **only when `density_g_per_ml` exists** in `FoodComposition` (otherwise returning serving counts only).

### 2.15 Module 06: 19-Nutrient Composition, Key-Macro Check & Plate Balance Engine
Implemented in `backend/app/services/nutrition.py` and `nutrition_db.json` (160 foods per 100 g from IFCT 2017 NIN & USDA FoodData Central). Computes totals for **19 nutrients** (energy, protein, carbs, fat, saturated fat, fibre, sugar, sodium, potassium, calcium, iron, zinc, magnesium, vitamins A, C, D, B12, folate, cholesterol), evaluates **Protein / Carbs / Fibre** presence (`Yes` / `Missing`), computes macro energy percentages, and scores plate balance out of **100 points** (25 veg/fruit + 25 protein + 15 whole grains + 15 fibre + 20 sodium/sugar/sat-fat limits).

### 2.16 Module 07: Curated General-Wellness Health Benefits Engine
Implemented in `backend/app/services/health_benefits.py` and `health_benefits.json`. Attaches 2–4 source-referenced general-wellness notes per confirmed food item alongside a "Nutrients in this meal and why they matter" summary. Disease cure/treatment/prevention claims are explicitly excluded.

### 2.17 Module 08: Daily & Weekly RDA Gap Analysis Engine
Implemented in `backend/app/services/daily_nutrition.py` and `rda_reference_tables.json`. Aggregates all meals for a selected date (`GET /api/v1/daily/{date}/table`, `gaps`) or 7-day window (`GET /api/v1/weekly`) against DB-stored `ICMR_NIN_2020` (default), `WHO`, or `US_DV` reference tables. Classifies each nutrient as `Deficient` (`<50%`), `Low` (`50–79%`), `Adequate` (`80–120%`), `High` (`>120%`), or `Excess` (`> upper limit`), reports `% confirmed` vs. `% estimated` data basis, generates diet-filtered "What's Missing" food suggestions, and tracks recurring gaps (`4+ of 7 days`).

### 2.18 Module 09: Evaluation Suite & Pure-Python PDF/CSV Exporter
Implemented in `backend/app/services/evaluation.py` and `export.py`. Computes COCO-style `mAP@0.5`, mask/box IoU, precision/recall, confusion matrices, portion MAE/MAPE, Bland–Altman bias/SD/$\pm 1.96\sigma$ limits of agreement, and calorie/protein MAE/MAPE. Exports meal and daily reports as CSV or **pure-Python PDF 1.4** (`GET /api/v1/reports/meal/{id}.pdf|.csv` and `daily/{date}.pdf|.csv`) without requiring headless browsers or `wkhtmltopdf`.

### 2.19 Module 10: Automated Verification & Test Harness
Implemented in `backend/tests/` using `pytest`, `pytest-asyncio`, `httpx`, and `mongomock-motor`, plus TypeScript type-checking (`tsc && vite build`) in `frontend/`. Covers quality metrics, detection, portion geometry & density guards, 19-nutrient calculations, daily/weekly RDA gaps, evaluation metrics, and PDF/CSV export.

### 2.20 Mathematical Formulations

#### 1. Piecewise Linear Quality Metric Scoring (`quality.py`)
For a raw metric $x$ with fail threshold $t_f$, warn threshold $t_w$, and ideal cap $c$:
$$S(x) = \begin{cases} 0 & x \le 0 \\ \text{clamp}\!\left(\frac{x}{t_f}\cdot 29\right) & 0 < x < t_f \\ \text{clamp}\!\left(29 + \frac{x - t_f}{t_w - t_f}\cdot 30\right) & t_f \le x < t_w \\ \text{clamp}\!\left(60 + \frac{x - t_w}{c - t_w}\cdot 40\right) & t_w \le x < c \\ 100 & x \ge c \end{cases}$$
Sharpness is measured by the variance of the 2D Laplacian of the grayscale image $I$:
$$\text{Sharpness} = \text{Var}\!\left(\nabla^2 I\right)$$

#### 2. Calibrated Portion Geometry & Spherical-Cap Mound Volume (`portion.py`)
Given known physical width $W_{\text{cm}}$ and measured pixel width $W_{\text{px}}$ (from plate preset or reference object), scale $s$ (cm/px) and real food area $A$ ($\text{cm}^2$) from polygon pixel area $A_{\text{px}}$ are:
$$s = \frac{W_{\text{cm}}}{W_{\text{px}}}, \qquad A = A_{\text{px}} \cdot s^2$$
For mounded foods (e.g., rice, curry mounds) with estimated height $h$ (cm), volume $V$ ($\text{ml} = \text{cm}^3$) uses the spherical-cap formula:
$$V = \frac{h}{6}\left(3A + \pi h^2\right)$$
Mass $m$ (grams) is computed **if and only if** food density $\rho$ ($\text{g/ml}$) is defined:
$$m = V \cdot \rho$$

#### 3. Macro Energy Split & Plate Balance Score (`nutrition.py`)
Macronutrient energy contributions follow Atwater factors:
$$E_{\text{macro}} = 4 \cdot m_{\text{protein}} + 4 \cdot m_{\text{carbs}} + 9 \cdot m_{\text{fat}}$$
Plate Balance Score ($0\text{–}100$) sums five bounded sub-scores:
$$\text{Score} = S_{\text{veg/fruit}}(25) + S_{\text{protein}}(25) + S_{\text{whole\_grain}}(15) + S_{\text{fibre}}(15) + S_{\text{limits}}(20)$$

#### 4. Evaluation Metrics (`evaluation.py`)
- **Intersection over Union (IoU):** $\text{IoU} = \frac{|P \cap G|}{|P \cup G|}$
- **Mean Absolute Error (MAE) & MAPE:**
  $$\text{MAE} = \frac{1}{n}\sum_{i=1}^{n} |\hat{y}_i - y_i|, \qquad \text{MAPE} = \frac{100}{n}\sum_{i=1}^{n} \left|\frac{\hat{y}_i - y_i}{y_i}\right|$$
- **Bland–Altman Limits of Agreement (LoA):** For differences $d_i = \hat{y}_i - y_i$ with mean bias $\bar{d}$ and standard deviation $s_d$:
  $$\text{LoA} = \bar{d} \pm 1.96\, s_d$$

### 2.21 Core MongoDB Document Schemas

1. **`ImageAsset` (`image_assets`):** Stores `sha256`, `original_filename`, `file_path`, `width`, `height`, `meal_type`, `meal_date`, `quality_report`, `detected_regions`, `confirmed_items`, `hidden_ingredients`, `calibration`, `portion_summary`, `nutrition_summary`, and `health_benefits`.
2. **`FoodComposition` (`food_compositions`):** Stores `food_key` (unique), `display_name`, `category`, `density_g_per_ml`, `default_serving_g`, `shape_category`, `nutrients_per_100g` (19 fields), and `source` (`IFCT 2017 NIN` / `USDA FDC`).
3. **`RdaReferenceTable` (`rda_reference_tables`):** Stores `standard_code` (`ICMR_NIN_2020`, `WHO`, `US_DV`), `standard_name`, and per-nutrient `target`, `unit`, and `upper_limit`.
4. **`UserProfile` (`user_profiles`):** Stores `profile_key`, `rda_standard`, `diet_type` (`omnivore`, `vegetarian`, `vegan`, `eggetarian`), `allergies`, `default_plate_cm`, and calorie/macro goals.
5. **`EvaluationRun` (`evaluation_runs`):** Stores `run_name`, `detector_backend`, `sample_count`, `detection_metrics`, `portion_metrics`, `nutrition_metrics`, and `created_at`.

### 2.22 REST API Endpoint Catalog

| Method & Path (`/api/v1`) | Description |
| :--- | :--- |
| `POST /images/upload` | Upload meal image, validate MIME & size, compute SHA-256 |
| `POST /images/{id}/quality` | Run 8-metric OpenCV quality inspection |
| `POST /images/{id}/analyze` | Run food detection & segmentation (`auto`/`gemini`/`demo`) |
| `GET /meals` | List saved meal records with date/meal-type filters |
| `GET / PUT /meals/{id}/items` | Fetch or update confirmed regions, labels, and polygons |
| `POST /meals/{id}/hidden-ingredients` | Add hidden ingredients (oil, ghee, butter, sugar) |
| `POST /meals/{id}/calibrate` | Apply plate preset or reference-object scale calibration |
| `POST /meals/{id}/portions` | Compute calibrated, density-guarded portion masses |
| `GET /meals/{id}/nutrition` | Compute 19-nutrient breakdown, Protein/Carbs/Fibre flags, balance score |
| `GET /meals/{id}/benefits` | Retrieve curated general-wellness notes for confirmed foods |
| `GET /daily/{date}/table` & `gaps` | Daily 19-nutrient RDA adequacy table & "What's Missing" |
| `GET /weekly` | 7-day rolling intake summary & recurring nutrient gaps |
| `GET / PUT /profile` | Read or update user RDA standard, diet preference, and plate preset |
| `GET /foods/search` | Search the 160-food composition database |
| `POST /evaluation/runs` & `GET /evaluation/runs/{id}` | Execute and inspect detection/portion/nutrition benchmarks |
| `GET /reports/meal/{id}.pdf\|.csv` & `daily/{date}.pdf\|.csv` | Export pure-Python PDF 1.4 or CSV reports |

### 2.23 Literature Survey

1. **IFCT 2017 (Longvah et al., ICMR–NIN):** Provides authoritative nutrient composition values for Indian raw and cooked foods, resolving gaps left by Western-only databases.
2. **USDA FoodData Central:** Supplies standardized micronutrient, fatty-acid, and amino-acid profiles used to complement international dishes in `nutrition_db.json`.
3. **ICMR–NIN (2020) Nutrient Requirements for Indians & WHO Guidelines:** Establish age/sex-neutral baseline Reference Dietary Allowances and upper tolerable limits for `rda_reference_tables.json`.
4. **Multimodal Vision-Language Models & Classical Contour/Color Segmentation:** Recent vision-language models (Gemini Vision) provide zero-shot dish localization via normalized bounding boxes, while classical CIELAB/HSV clustering and Laplacian variance remain essential for deterministic quality gating and offline fallback.
5. **Bland–Altman Agreement Analysis (Bland & Altman, 1986):** Standard statistical method for evaluating agreement between image-estimated portion weights and ground-truth scale weights beyond simple correlation.

---

## CHAPTER 3: SYSTEM REQUIREMENTS AND TESTING

### 3.1 Functional Requirements (FR)

- **FR-01:** System shall accept JPEG, PNG, and WebP meal images up to `10 MB` and reject malformed or oversized files.
- **FR-02:** System shall compute 8 pixel-level quality metrics (`resolution`, `sharpness`, `brightness`, `contrast`, `exposure`, `glare`, `plate_visibility`, `camera_angle`) with `pass`/`warn`/`fail` statuses.
- **FR-03:** System shall detect food regions with bounding polygons and confidence scores using Gemini Vision or the offline OpenCV fallback.
- **FR-04:** System shall allow users to interactively edit polygons, swap food labels via search, and add hidden ingredients.
- **FR-05:** System shall support plate-preset (`24/26/28 cm`) and reference-object (`coin`, `credit_card`, `spoon`) calibration.
- **FR-06:** System shall enforce density guarding so grams are output only when `density_g_per_ml` is present.
- **FR-07:** System shall compute 19 nutrients, Protein/Carbs/Fibre `Yes`/`Missing` indicators, macro kcal split, and a `0–100` Plate Balance Score.
- **FR-08:** System shall provide general-wellness notes without disease-treatment claims.
- **FR-09:** System shall compute daily and 7-day weekly RDA gaps against `ICMR_NIN_2020`, `WHO`, and `US_DV`.
- **FR-10:** System shall export meal and daily reports in PDF and CSV formats and run quantitative evaluation suites.

### 3.2 Non-Functional Requirements (NFR)

- **NFR-01 (Transparency & Auditability):** Every metric must clearly distinguish `measured` vs. `estimated` and `CALIBRATED` vs. `UNCALIBRATED`.
- **NFR-02 (Graceful Offline Fallback):** If `GEMINI_API_KEY` is absent or external API calls fail in `auto` mode, the system must seamlessly fall back to `DemoDetector`.
- **NFR-03 (Data Integrity):** Duplicate uploads are tracked via SHA-256; MongoDB unique indexes prevent duplicate `food_key` or `standard_code` entries.
- **NFR-04 (Usability & Responsiveness):** Full-width responsive layout with minimal vertical scroll on desktop viewports (`Quality Report` 2-row 4-column metric grid, tabbed `ImageDetailPage`).
- **NFR-05 (Maintainability):** Modular router/service separation in FastAPI and typed React Query hooks in TypeScript.

### 3.3 Development & Server Hardware Requirements

| Component | Minimum Specification | Recommended Specification |
| :--- | :--- | :--- |
| **Processor (CPU)** | Dual-core x86_64 (`2.0 GHz+`) | Quad-core x86_64 (`2.8 GHz+`) |
| **Memory (RAM)** | `4 GB` | `8 GB+` (for concurrent MongoDB + Vite + OpenCV) |
| **Storage** | `2 GB` free disk space | `10 GB+` SSD (for uploaded meal images & Docker images) |
| **Network** | Localhost only (offline `demo` mode) | Broadband internet (for Gemini Vision API calls) |

### 3.4 Software Runtime Requirements

- **Operating System:** Windows 10/11, Linux (Ubuntu 22.04+), or macOS
- **Backend Runtime:** Python `3.11+` with `fastapi==0.115.5`, `uvicorn[standard]==0.32.1`, `beanie==1.26.0`, `motor==3.6.0`, `pydantic==2.10.3`, `pydantic-settings==2.6.1`, `pillow==11.0.0`, `opencv-python-headless==4.10.0.84`, `numpy==2.1.3`, `pandas==2.2.3`, `python-multipart==0.0.20`
- **Database:** MongoDB `7.0` (`mongo:7` in Docker Compose)
- **Frontend Runtime:** Node.js `20+`, `react@^18.3.1`, `react-router-dom@^6.26.2`, `@tanstack/react-query@^5.59.0`, `recharts@^2.12.7`, `konva@^9.3.6`, `react-konva@^18.2.10`, `tailwindcss@^3.4.14`, `typescript@^5.6.3`, `vite@^5.4.9`
- **Test Toolchain:** `pytest==8.3.4`, `pytest-asyncio==0.24.0`, `httpx==0.27.2`, `mongomock-motor==0.0.34`

### 3.5 Testing Philosophy & Quality Assurance

The verification strategy combines **isolated asynchronous API/service unit-integration tests** (using `mongomock-motor` so tests execute deterministically without requiring a live MongoDB daemon) and **static TypeScript + Vite production bundle compilation** (`tsc && vite build`).

### 3.6 Physical Boundary & Density Guard Enforcement

Portion estimation (`portion.py`) enforces physical bounds: negative pixel areas, zero calibration widths, or missing densities never produce fabricated gram values. When `density_g_per_ml` is `None`, the engine outputs serving counts with an explicit uncertainty range instead of assuming `1.0 g/ml`.

### 3.7 Input Sanitization, MIME Sniffing & Exception Handling

Uploaded files are checked against `max_upload_size` (`10 MB`) and decoded via Pillow before persistence. In `gemini_detector.py`, actual image bytes are MIME-sniffed via magic headers (`\x89PNG`, `\xff\xd8\xff`, `RIFF...WEBP`) rather than trusting filename extensions, preventing external API `400 INVALID_ARGUMENT` errors.

### 3.8 Security & Cross-Origin Configuration

`app/main.py` configures FastAPI `CORSMiddleware` using `settings.cors_origins` (defaulting to Vite dev origins) with explicit method and header policies, while sensitive API keys (`GEMINI_API_KEY`, `GROQ_API_KEY`) are loaded solely from environment variables via `pydantic-settings` and never exposed in frontend bundles.

### 3.9 Database Indexing & Reference Caching Strategy

`FoodComposition` (`food_key`) and `RdaReferenceTable` (`standard_code`) are seeded idempotently via `python -m scripts.seed_nutrition` and indexed in MongoDB for fast lookup during meal recalculation and `/foods/search` queries.

### 3.10 Production Server & Container Configuration

`docker-compose.yml` orchestrates three containers:
1. `mongo` (`mongo:7`, port `27017`, persistent volume `mongo_data`)
2. `backend` (Uvicorn FastAPI server on port `8000`, connected via `MONGO_URI`)
3. `frontend` (Nginx serving the compiled Vite static bundle on host port `5173` -> container port `80`)

---

## CHAPTER 4: RESULTS AND DISCUSSION

### 4.1 Automated Backend Verification Results

Backend quality and service logic were verified with `pytest`:

- **Quality Suite Command:** `backend\.venv\Scripts\python.exe -m pytest backend/tests/test_quality.py -q`
- **Verified Result:** **25 passed in 1.30s** (`exit code 0`), covering resolution, Laplacian sharpness, brightness, contrast, clipped exposure, specular glare, plate visibility, camera angle roundness, and composite scoring.
- **Note on Async Integration Suites (`test_api.py`, `test_services.py`):** These suites use `pytest-asyncio` + `mongomock-motor` to test `/api/v1` endpoints, portion geometry, 19-nutrient calculation, daily/weekly RDA gaps, evaluation metrics, and PDF/CSV export (70 tests total collected across `backend/tests/`); in the current sandboxed Windows session, the async `mongomock-motor` fixtures stalled without completing.

### 4.2 Frontend Type-Check & Production Build Verification

- **Command:** `cd frontend; npm run build` (`tsc && vite build`)
- **Verified Result:** Exited with code `0`; `✓ 1703 modules transformed`, `dist/index.html` (`0.81 kB`), `dist/assets/index-BdvNrlBt.css` (`41.97 kB`), `dist/assets/index-CyA8ndUM.js` (`479.69 kB`), `✓ built in 5.62s`.

### 4.3 System Capabilities & Architectural Discussion

1. **Multi-Backend Detection Flexibility:** In `auto` mode, FoodPlate Vision uses Gemini Vision when `GEMINI_API_KEY` is configured and gracefully falls back to `DemoDetector` (OpenCV Lab k-means + HSV) when offline, guaranteeing zero downtime during demonstrations or network outages.
2. **Explicit Uncertainty & Data Basis:** Unlike consumer trackers that hide estimation error, every quality metric, portion weight, and daily nutrient bar reports whether its basis is `measured`, `confirmed`, or `estimated`, alongside `CALIBRATED` vs. `UNCALIBRATED` indicators.
3. **Limitations:** Single-image 2D-to-3D volume estimation relies on shape-category height heuristics (`flat`, `mound`, `bowl_liquid`) rather than true LiDAR/stereo depth; additionally, user confirmation of overlapping dishes improves accuracy over zero-shot detection alone.

---

## CHAPTER 5: CONCLUSION

**FoodPlate Vision** successfully delivers a complete, transparent, end-to-end meal intelligence system tailored to both everyday dietary tracking and quantitative nutrition research. By combining an **8-metric OpenCV image-quality gate**, **pluggable Gemini/OpenCV food segmentation with interactive Konva polygon editing**, **scale-calibrated and density-guarded portion geometry**, a **160-food / 19-nutrient composition engine** with **Protein/Carbs/Fibre verification**, **daily/weekly RDA gap tracking** (`ICMR_NIN_2020`, `WHO`, `US_DV`), and **built-in `mAP@0.5` / Bland–Altman evaluation and PDF/CSV export**, the platform resolves the key transparency, calibration, and regional-meal gaps present in existing dietary tools.

---

## CHAPTER 6: FUTURE ENHANCEMENT

1. **Depth-Camera & Multi-Angle Reconstruction:** Integrate smartphone LiDAR/ARCore depth maps or two-angle stereo capture to replace heuristic mound heights with measured 3D mesh volumes.
2. **Fine-Tuned Regional Indian Segmentation Weights:** Train and host dedicated Mask R-CNN / YOLOv8-seg weights on an expanded South and North Indian thali dataset for higher offline segmentation precision.
3. **Barcode & Packaged-Food Hybrid Lookup:** Add optional EAN/UPC barcode scanning alongside plate photography for mixed packaged-and-cooked meals.
4. **Multi-User Authentication & Cloud Object Storage:** Add JWT/OAuth2 multi-user accounts and S3-compatible object storage for horizontal cloud scaling.

---

## CHAPTER 7: SAMPLE CODING AND DEPLOYMENT

### 7.1 FastAPI Application & Lifespan Initialization (`backend/app/main.py`)

```python
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Initialise Beanie (MongoDB) on startup; close connection on shutdown."""
    await database.init_db()
    yield
    await database.close_db()

app = FastAPI(
    title=settings.app_title,
    description=settings.app_description,
    version=settings.app_version,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)
```

### 7.2 Spherical-Cap Portion & Density Guard Logic (`backend/app/services/portion.py`)

```python
# Spherical cap volume for mounded foods: V = (h / 6) * (3 * A + pi * h^2)
volume_ml = (height_cm / 6.0) * (3.0 * area_cm2 + math.pi * (height_cm ** 2))
# Density guard: report grams ONLY when food-specific density exists
if density_g_per_ml is not None and density_g_per_ml > 0:
    grams = round(volume_ml * density_g_per_ml, 1)
```

### 7.3 Docker Compose Deployment (`docker-compose.yml`)

```yaml
services:
  mongo:
    image: mongo:7
    ports: ["27017:27017"]
    volumes: ["mongo_data:/data/db"]
  backend:
    build: ./backend
    ports: ["8000:8000"]
    environment:
      MONGO_URI: mongodb://mongo:27017
      MONGO_DB_NAME: foodplate_vision
    depends_on: [mongo]
  frontend:
    build: ./frontend
    ports: ["5173:80"]
    depends_on: [backend]
```

### 7.4 Manual Local Run Commands

```powershell
# 1. Seed 160 foods + 3 RDA reference tables
cd backend
python -m scripts.seed_nutrition

# 2. Start FastAPI backend
uvicorn app.main:app --reload --port 8000

# 3. Start Vite React frontend
cd ../frontend
npm run dev
```

---

## CHAPTER 8: SAMPLE SCREENSHOTS AND OUTPUTS

The implemented React SPA (`frontend/src/App.tsx`) provides six primary user interfaces:

1. **Dashboard & Upload (`/` — `DashboardPage`):** Features the meal-slot/date selector, drag-and-drop image uploader, 7-step pipeline progress bar, and the compact **2-row Quality Report** displaying 8 measured pixel metrics (`Resolution`, `Sharpness`, `Brightness`, `Contrast`, `Exposure`, `Glare`, `Plate in Frame`, `Camera Angle`) with actionable tips.
2. **Food Detection, Portion & Nutrition Workspace (`/images/:id` — `ImageDetailPage`):** Two-column layout pairing the interactive **Konva** `Select` / `Polygon` / `Brush` canvas on the left with four organized tabs on the right (**Items**, **Portions**, **Nutrition & Benefits**, **Meal Summary**), including the **Key Nutrients Check (Protein, Carbs, Fibre)**, **Meal macro split** donut chart, **Plate balance score**, and **Health benefits**.
3. **Daily & Weekly Nutrition Dashboard (`/daily`, `/weekly` — `DailyNutritionPage`):** Displays the 19-nutrient RDA adequacy table (`Deficient`, `Low`, `Adequate`, `High`, `Excess`), `% confirmed` vs. `% estimated` data basis, "What's Missing" diet-filtered food suggestions, 7-day rolling trends, and PDF/CSV export buttons.
4. **Meal History (`/history` — `HistoryPage`):** Chronological gallery of analyzed meals with status badges, calorie totals, and direct links back to detail views.
5. **Evaluation Suite (`/evaluation` — `EvaluationPage`):** Runs and visualizes detection (`mAP@0.5`, precision/recall, confusion matrix) and portion (`MAE`, `MAPE`, Bland–Altman) benchmarks.
6. **User Profile (`/profile` — `ProfilePage`):** Configures active RDA standard (`ICMR_NIN_2020`, `WHO`, `US_DV`), dietary preference, and default plate size (`24/26/28 cm`).

---

## CHAPTER 9: REFERENCES

1. Longvah, T., Ananthan, R., Bhaskarachary, K., & Venkaiah, K. (2017). *Indian Food Composition Tables (IFCT 2017)*. National Institute of Nutrition (ICMR), Hyderabad, India.
2. U.S. Department of Agriculture, Agricultural Research Service. (2019–2024). *FoodData Central*. https://fdc.nal.usda.gov/
3. Indian Council of Medical Research – National Institute of Nutrition (ICMR–NIN). (2020). *Nutrient Requirements for Indians — Recommended Dietary Allowances and Estimated Average Requirements*.
4. World Health Organization (WHO). *Healthy Diet & Micronutrient Guidelines*. https://www.who.int/
5. U.S. Food and Drug Administration (FDA). *Daily Value on the Nutrition and Supplement Facts Labels*.
6. Bradski, G. (2000). *The OpenCV Library*. Dr. Dobb's Journal of Software Tools.
7. Ramírez, S. *FastAPI Framework Documentation*. https://fastapi.tiangolo.com/
8. Bland, J. M., & Altman, D. G. (1986). Statistical methods for assessing agreement between two methods of clinical measurement. *The Lancet*, 327(8476), 307–310.

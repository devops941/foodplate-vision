"""
FoodPlate Vision - Evaluation Router (Phase 3, Module 3.9)

Endpoints:
  POST /api/evaluation/run      Upload COCO JSON + optional weighed CSV + optional predictions JSON
  POST /api/evaluation/sample   Run built-in sample evaluation for quick verification
"""
from __future__ import annotations

import json
from typing import Any, Optional

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.models import ImageAsset
from app.services import evaluation as eval_svc

router = APIRouter()


@router.post("/run")
async def run_evaluation_endpoint(
    coco_file: UploadFile = File(...),
    weighed_csv: Optional[UploadFile] = File(default=None),
    predictions_file: Optional[UploadFile] = File(default=None),
) -> dict[str, Any]:
    try:
        coco_gt = json.loads((await coco_file.read()).decode("utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid COCO JSON: {exc}")

    preds = None
    if predictions_file is not None:
        try:
            preds = json.loads((await predictions_file.read()).decode("utf-8"))
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid predictions JSON: {exc}")

    weighed_text: str | None = None
    if weighed_csv is not None:
        weighed_text = (await weighed_csv.read()).decode("utf-8")

    # Build lookup of stored predicted grams from ImageAssets in case CSV omits pred_grams
    predicted_grams: dict[tuple[str, str], float] = {}
    assets = await ImageAsset.find_all().to_list()
    for a in assets:
        if a.portion_estimate:
            for it in a.portion_estimate.items:
                if it.grams is not None:
                    key_food = it.label.strip().lower().replace(" ", "_")
                    predicted_grams[(str(a.id), key_food)] = float(it.grams)
                    predicted_grams[(a.filename, key_food)] = float(it.grams)

    return eval_svc.run_full_evaluation(
        coco_gt=coco_gt,
        weighed_csv_text=weighed_text,
        predictions=preds,
        predicted_grams_by_key=predicted_grams,
    )


@router.post("/sample")
async def run_sample_evaluation() -> dict[str, Any]:
    coco, weighed_csv = eval_svc.get_sample_evaluation_inputs()
    return eval_svc.run_full_evaluation(coco_gt=coco, weighed_csv_text=weighed_csv)

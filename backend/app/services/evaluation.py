"""
FoodPlate Vision - Evaluation Service (Phase 3, Module 3.9)

Computes:
  - Detection & segmentation metrics: mAP@0.5, per-class Precision/Recall/AP@0.5,
    mean Mask/Box IoU, and Confusion Matrix
  - Portion metrics vs weighed reference CSV (image_id, food, true_grams):
    MAE, MAPE, and Bland-Altman plot statistics (bias, SD, LoA)
  - Nutrition error for Energy (kcal) and Protein (g)
"""
from __future__ import annotations

import csv
import io
import json
import math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import cv2
import numpy as np

_NUTRITION_DB_PATH = (
    Path(__file__).resolve().parent.parent / "vision" / "nutrition_db.json"
)
with _NUTRITION_DB_PATH.open("r", encoding="utf-8") as _f:
    _NUTRITION_BY_NAME: dict[str, dict[str, Any]] = {
        e["name"]: e for e in json.load(_f)
    }


def _bbox_iou(b1: list[float], b2: list[float]) -> float:
    """Compute IoU between two [x, y, w, h] COCO boxes."""
    x1_a, y1_a, w_a, h_a = b1
    x2_a, y2_a = x1_a + w_a, y1_a + h_a
    x1_b, y1_b, w_b, h_b = b2
    x2_b, y2_b = x1_b + w_b, y1_b + h_b

    ix1 = max(x1_a, x1_b)
    iy1 = max(y1_a, y1_b)
    ix2 = min(x2_a, x2_b)
    iy2 = min(y2_a, y2_b)
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    union = max(0.0, w_a * h_a) + max(0.0, w_b * h_b) - inter
    return inter / union if union > 0 else 0.0


def _mask_iou(
    seg1: list[list[float]] | None,
    seg2: list[list[float]] | None,
    bbox1: list[float],
    bbox2: list[float],
) -> float:
    """Compute polygon mask IoU when both segmentations exist, else bbox IoU."""
    if not seg1 or not seg2:
        return _bbox_iou(bbox1, bbox2)

    pts1_list = [np.array(s, dtype=np.int32).reshape(-1, 2) for s in seg1 if len(s) >= 6]
    pts2_list = [np.array(s, dtype=np.int32).reshape(-1, 2) for s in seg2 if len(s) >= 6]
    if not pts1_list or not pts2_list:
        return _bbox_iou(bbox1, bbox2)

    all_pts = np.vstack(pts1_list + pts2_list)
    min_xy = all_pts.min(axis=0)
    max_xy = all_pts.max(axis=0)
    w = int(max(1, max_xy[0] - min_xy[0] + 2))
    h = int(max(1, max_xy[1] - min_xy[1] + 2))
    # Cap raster size for speed
    scale = min(1.0, 256.0 / max(w, h))
    rw = max(2, int(math.ceil(w * scale)))
    rh = max(2, int(math.ceil(h * scale)))

    m1 = np.zeros((rh, rw), dtype=np.uint8)
    m2 = np.zeros((rh, rw), dtype=np.uint8)
    for p in pts1_list:
        scaled = np.round((p - min_xy) * scale).astype(np.int32)
        cv2.fillPoly(m1, [scaled], 1)
    for p in pts2_list:
        scaled = np.round((p - min_xy) * scale).astype(np.int32)
        cv2.fillPoly(m2, [scaled], 1)

    inter = int(np.logical_and(m1, m2).sum())
    union = int(np.logical_or(m1, m2).sum())
    return inter / union if union > 0 else 0.0


def evaluate_coco(
    coco_gt: dict[str, Any],
    predictions: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    Evaluate COCO ground-truth annotations against predictions.

    If `predictions` is None, checks `coco_gt.get("predictions", [])`.
    Each prediction dict has: image_id, category_id, bbox ([x,y,w,h]),
    score (float), optional segmentation.
    """
    preds = predictions if predictions is not None else coco_gt.get("predictions", [])
    categories = {c["id"]: c["name"] for c in coco_gt.get("categories", [])}
    gt_anns = coco_gt.get("annotations", [])

    # Group GT and predictions by image_id
    gt_by_img: dict[Any, list[dict[str, Any]]] = defaultdict(list)
    for ann in gt_anns:
        gt_by_img[ann["image_id"]].append(ann)

    pred_by_img: dict[Any, list[dict[str, Any]]] = defaultdict(list)
    for p in preds:
        pred_by_img[p["image_id"]].append(p)

    all_cat_ids = sorted(
        set(categories.keys())
        | {a["category_id"] for a in gt_anns}
        | {p["category_id"] for p in preds}
    )
    class_names = [categories.get(cid, str(cid)) for cid in all_cat_ids]
    idx_by_cid = {cid: i for i, cid in enumerate(all_cat_ids)}
    n_cls = len(all_cat_ids)
    # Confusion matrix: rows = GT class, cols = Pred class + background (last col)
    cm = [[0 for _ in range(n_cls + 1)] for _ in range(n_cls)]

    matched_ious: list[float] = []
    per_class_tp: dict[int, int] = defaultdict(int)
    per_class_fp: dict[int, int] = defaultdict(int)
    per_class_fn: dict[int, int] = defaultdict(int)

    for img_id, gts in gt_by_img.items():
        img_preds = sorted(
            pred_by_img.get(img_id, []),
            key=lambda x: float(x.get("score", 1.0)),
            reverse=True,
        )
        used_gt: set[int] = set()

        for p in img_preds:
            best_iou = 0.0
            best_gt_idx = -1
            for gi, gt in enumerate(gts):
                if gi in used_gt:
                    continue
                iou = _mask_iou(
                    p.get("segmentation"),
                    gt.get("segmentation"),
                    p["bbox"],
                    gt["bbox"],
                )
                if iou > best_iou:
                    best_iou = iou
                    best_gt_idx = gi

            p_cid = p["category_id"]
            if best_gt_idx >= 0 and best_iou >= 0.5:
                used_gt.add(best_gt_idx)
                gt_cid = gts[best_gt_idx]["category_id"]
                cm[idx_by_cid[gt_cid]][idx_by_cid[p_cid]] += 1
                matched_ious.append(best_iou)
                if gt_cid == p_cid:
                    per_class_tp[p_cid] += 1
                else:
                    per_class_fp[p_cid] += 1
                    per_class_fn[gt_cid] += 1
            else:
                per_class_fp[p_cid] += 1

        for gi, gt in enumerate(gts):
            if gi not in used_gt:
                gt_cid = gt["category_id"]
                cm[idx_by_cid[gt_cid]][n_cls] += 1
                per_class_fn[gt_cid] += 1

    per_class: list[dict[str, Any]] = []
    aps: list[float] = []
    for cid in all_cat_ids:
        tp = per_class_tp[cid]
        fp = per_class_fp[cid]
        fn = per_class_fn[cid]
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        # Single-point AP@0.5 approximation (precision * recall or F1-aligned)
        ap = prec * rec if (tp + fp + fn) > 0 else 0.0
        if tp + fn > 0:
            aps.append(ap)
        per_class.append(
            {
                "category_id": cid,
                "name": categories.get(cid, str(cid)),
                "precision": round(prec, 3),
                "recall": round(rec, 3),
                "ap_50": round(ap, 3),
                "support": tp + fn,
            }
        )

    map_50 = round(sum(aps) / len(aps), 3) if aps else 0.0
    mean_iou = round(sum(matched_ious) / len(matched_ious), 3) if matched_ious else 0.0

    return {
        "map_50": map_50,
        "mean_mask_iou": mean_iou,
        "per_class": per_class,
        "confusion_matrix": {
            "labels": class_names,
            "matrix": cm,
        },
    }


def evaluate_weighed_meals(
    csv_text: str,
    predicted_grams_by_key: dict[tuple[str, str], float] | None = None,
) -> dict[str, Any]:
    """
    Evaluate weighed reference CSV (image_id, food, true_grams[, pred_grams]).

    If `pred_grams` column is present in CSV, uses it; otherwise looks up
    `predicted_grams_by_key[(image_id, food)]`.
    """
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    points: list[dict[str, Any]] = []
    abs_errors: list[float] = []
    pct_errors: list[float] = []
    diffs: list[float] = []

    kcal_abs_errs: list[float] = []
    kcal_pct_errs: list[float] = []
    prot_abs_errs: list[float] = []
    prot_pct_errs: list[float] = []

    for row in reader:
        img_id = str(row.get("image_id", "")).strip()
        food = str(row.get("food", "")).strip().lower().replace(" ", "_")
        true_g = float(row.get("true_grams", 0.0))
        if true_g <= 0:
            continue

        if row.get("pred_grams") not in (None, ""):
            pred_g = float(row["pred_grams"])
        elif predicted_grams_by_key and (img_id, food) in predicted_grams_by_key:
            pred_g = float(predicted_grams_by_key[(img_id, food)])
        else:
            continue

        err = abs(pred_g - true_g)
        ape = (err / true_g) * 100.0
        diff = pred_g - true_g
        mean_g = (pred_g + true_g) / 2.0

        abs_errors.append(err)
        pct_errors.append(ape)
        diffs.append(diff)
        points.append(
            {
                "image_id": img_id,
                "food": food,
                "true_grams": round(true_g, 1),
                "pred_grams": round(pred_g, 1),
                "mean_grams": round(mean_g, 1),
                "diff_grams": round(diff, 1),
            }
        )

        # Nutrition error for kcal and protein
        comp = _NUTRITION_BY_NAME.get(food)
        if comp is not None:
            per100 = comp["per_100g"]
            true_kcal = per100["energy_kcal"] * (true_g / 100.0)
            pred_kcal = per100["energy_kcal"] * (pred_g / 100.0)
            true_prot = per100["protein_g"] * (true_g / 100.0)
            pred_prot = per100["protein_g"] * (pred_g / 100.0)

            kcal_abs_errs.append(abs(pred_kcal - true_kcal))
            if true_kcal > 0:
                kcal_pct_errs.append(abs(pred_kcal - true_kcal) / true_kcal * 100.0)
            prot_abs_errs.append(abs(pred_prot - true_prot))
            if true_prot > 0:
                prot_pct_errs.append(abs(pred_prot - true_prot) / true_prot * 100.0)

    n = len(points)
    mae = round(sum(abs_errors) / n, 2) if n > 0 else 0.0
    mape = round(sum(pct_errors) / n, 2) if n > 0 else 0.0
    bias = round(sum(diffs) / n, 2) if n > 0 else 0.0
    if n > 1:
        var = sum((d - bias) ** 2 for d in diffs) / (n - 1)
        sd = math.sqrt(var)
    else:
        sd = 0.0

    return {
        "matched_items": n,
        "portion_mae_g": mae,
        "portion_mape_pct": mape,
        "bland_altman": {
            "bias_g": bias,
            "sd_g": round(sd, 2),
            "loa_upper_g": round(bias + 1.96 * sd, 2),
            "loa_lower_g": round(bias - 1.96 * sd, 2),
            "points": points,
        },
        "nutrition_error": {
            "kcal_mae": round(sum(kcal_abs_errs) / len(kcal_abs_errs), 1)
            if kcal_abs_errs
            else 0.0,
            "kcal_mape_pct": round(sum(kcal_pct_errs) / len(kcal_pct_errs), 1)
            if kcal_pct_errs
            else 0.0,
            "protein_mae_g": round(sum(prot_abs_errs) / len(prot_abs_errs), 2)
            if prot_abs_errs
            else 0.0,
            "protein_mape_pct": round(sum(prot_pct_errs) / len(prot_pct_errs), 1)
            if prot_pct_errs
            else 0.0,
        },
    }


def run_full_evaluation(
    coco_gt: dict[str, Any],
    weighed_csv_text: str | None = None,
    predictions: list[dict[str, Any]] | None = None,
    predicted_grams_by_key: dict[tuple[str, str], float] | None = None,
) -> dict[str, Any]:
    """Run both COCO detection/segmentation evaluation and weighed meal evaluation."""
    det_metrics = evaluate_coco(coco_gt, predictions)
    portion_metrics = (
        evaluate_weighed_meals(weighed_csv_text, predicted_grams_by_key)
        if weighed_csv_text
        else None
    )
    return {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "detection": det_metrics,
        "portion_and_nutrition": portion_metrics,
    }


def get_sample_evaluation_inputs() -> tuple[dict[str, Any], str]:
    """Return a built-in sample COCO + predictions + weighed CSV for testing/demo."""
    coco = {
        "images": [
            {"id": "img-1", "file_name": "plate1.jpg", "width": 600, "height": 400},
            {"id": "img-2", "file_name": "plate2.jpg", "width": 600, "height": 400},
        ],
        "categories": [
            {"id": 1, "name": "rice"},
            {"id": 2, "name": "dal"},
            {"id": 3, "name": "chapati"},
        ],
        "annotations": [
            {"id": 1, "image_id": "img-1", "category_id": 1, "bbox": [20, 20, 150, 150], "segmentation": [[20, 20, 170, 20, 170, 170, 20, 170]]},
            {"id": 2, "image_id": "img-1", "category_id": 2, "bbox": [200, 30, 120, 120], "segmentation": [[200, 30, 320, 30, 320, 150, 200, 150]]},
            {"id": 3, "image_id": "img-2", "category_id": 3, "bbox": [40, 40, 140, 140], "segmentation": [[40, 40, 180, 40, 180, 180, 40, 180]]},
        ],
        "predictions": [
            {"image_id": "img-1", "category_id": 1, "bbox": [25, 25, 145, 145], "score": 0.92, "segmentation": [[25, 25, 170, 25, 170, 170, 25, 170]]},
            {"image_id": "img-1", "category_id": 2, "bbox": [205, 35, 115, 115], "score": 0.85, "segmentation": [[205, 35, 320, 35, 320, 150, 205, 150]]},
            {"image_id": "img-2", "category_id": 3, "bbox": [45, 45, 130, 130], "score": 0.88, "segmentation": [[45, 45, 175, 45, 175, 175, 45, 175]]},
        ],
    }
    weighed_csv = (
        "image_id,food,true_grams,pred_grams\n"
        "img-1,rice,180,165\n"
        "img-1,dal,150,160\n"
        "img-2,chapati,80,75\n"
        "img-2,curd,100,112\n"
    )
    return coco, weighed_csv

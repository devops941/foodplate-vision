"""
FoodPlate Vision - Evaluation CLI Script (Phase 3, Module 3.9)

Usage (from backend/):
    python -m scripts.evaluate --coco path/to/coco.json --weighed path/to/weighed.csv
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.services.evaluation import run_full_evaluation


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate FoodPlate Vision COCO detections and weighed meals."
    )
    parser.add_argument("--coco", required=True, help="Path to COCO ground-truth JSON")
    parser.add_argument("--weighed", required=False, help="Path to weighed meals CSV")
    parser.add_argument("--predictions", required=False, help="Optional predictions JSON")
    parser.add_argument("--out", required=False, help="Optional output JSON report path")
    args = parser.parse_args()

    coco_gt = json.loads(Path(args.coco).read_text(encoding="utf-8"))
    preds = (
        json.loads(Path(args.predictions).read_text(encoding="utf-8"))
        if args.predictions
        else None
    )
    weighed_text = (
        Path(args.weighed).read_text(encoding="utf-8") if args.weighed else None
    )

    report = run_full_evaluation(
        coco_gt=coco_gt,
        weighed_csv_text=weighed_text,
        predictions=preds,
    )

    det = report["detection"]
    print(f"mAP@0.5:       {det['map_50']}")
    print(f"Mean Mask IoU: {det['mean_mask_iou']}")
    for c in det["per_class"]:
        print(
            f"  - {c['name']}: P={c['precision']} R={c['recall']} AP@0.5={c['ap_50']} (n={c['support']})"
        )

    pn = report.get("portion_and_nutrition")
    if pn:
        ba = pn["bland_altman"]
        ne = pn["nutrition_error"]
        print(f"Portion MAE:   {pn['portion_mae_g']} g")
        print(f"Portion MAPE:  {pn['portion_mape_pct']}%")
        print(
            f"Bland-Altman:  bias={ba['bias_g']} g, LoA=[{ba['loa_lower_g']}, {ba['loa_upper_g']}] g"
        )
        print(
            f"Nutrition Err: kcal MAE={ne['kcal_mae']} ({ne['kcal_mape_pct']}%), "
            f"protein MAE={ne['protein_mae_g']} g ({ne['protein_mape_pct']}%)"
        )

    if args.out:
        Path(args.out).write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"Saved report to {args.out}")


if __name__ == "__main__":
    main()

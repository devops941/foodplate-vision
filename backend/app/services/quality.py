"""
FoodPlate Vision - Image Quality Analysis Service (Phase 2, Module 3.1)
Eight checks computed from real pixels with OpenCV + NumPy. Each metric carries a
plain-language `fix`. brightness/contrast/exposure derive from the grayscale histogram.
plate_visibility & camera_angle use contour + ellipse detection.
"""
from __future__ import annotations
import numpy as np
import cv2


def _clamp(value: float, lo: float = 0.0, hi: float = 100.0) -> int:
    return int(max(lo, min(hi, value)))


def _linear_score(value: float, fail_t: float, warn_t: float, cap: float) -> int:
    if value <= 0:
        return 0
    if value >= cap:
        return 100
    if value < fail_t:
        return _clamp((value / fail_t) * 29)
    if value < warn_t:
        ratio = (value - fail_t) / (warn_t - fail_t)
        return _clamp(29 + ratio * 30)
    ratio = (value - warn_t) / (cap - warn_t)
    return _clamp(60 + ratio * 40)


# ---- individual metrics -----------------------------------------------------

def _metric_resolution(width: int, height: int) -> dict:
    mp = (width * height) / 1_000_000.0
    status = "fail" if mp < 0.15 else ("warn" if mp < 0.5 else "pass")
    score = _linear_score(mp, 0.15, 0.5, 12.0)
    fix = "" if status == "pass" else "Shoot at a higher resolution or move a little closer so the plate fills more of the frame."
    return {"key": "resolution", "label": "Resolution",
            "value": f"{width} × {height} ({mp:.2f} MP)", "raw": round(mp, 4),
            "score": score, "status": status, "basis": "measured", "fix": fix,
            "detail": "Width × height in megapixels. Minimum recommended: 0.5 MP."}


def _metric_sharpness(gray: np.ndarray) -> dict:
    lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    status = "fail" if lap_var < 50.0 else ("warn" if lap_var < 120.0 else "pass")
    score = _linear_score(lap_var, 50.0, 120.0, 400.0)
    fix = "" if status == "pass" else "Hold the camera steady and tap to focus before shooting; avoid moving during the shot."
    return {"key": "sharpness", "label": "Sharpness",
            "value": f"Laplacian var {lap_var:.1f}", "raw": round(lap_var, 2),
            "score": score, "status": status, "basis": "measured", "fix": fix,
            "detail": "Variance of the Laplacian (edge contrast). Above 120 is sharp; below 50 is blurry."}


def _metric_brightness(hist: np.ndarray, total: float) -> dict:
    levels = np.arange(256)
    mean_val = float((levels * hist).sum() / total) if total > 0 else 0.0
    status = "fail" if (mean_val < 40.0 or mean_val > 215.0) else ("warn" if (mean_val < 70.0 or mean_val > 185.0) else "pass")
    score = _clamp(100.0 - (abs(mean_val - 128.0) / 88.0) * 100.0)
    if status == "pass":
        fix = ""
    elif mean_val < 128.0:
        fix = "The photo is too dark — add light or shoot near a window."
    else:
        fix = "The photo is too bright — reduce exposure or avoid very strong direct light."
    return {"key": "brightness", "label": "Brightness",
            "value": f"Mean {mean_val:.1f} / 255", "raw": round(mean_val, 2),
            "score": score, "status": status, "basis": "measured", "fix": fix,
            "detail": "Mean grayscale level from the histogram (0=black, 255=white). Ideal 70-185."}


def _metric_contrast(hist: np.ndarray, total: float, mean_val: float) -> dict:
    levels = np.arange(256)
    variance = float(((levels - mean_val) ** 2 * hist).sum() / total) if total > 0 else 0.0
    std_val = float(np.sqrt(variance))
    status = "fail" if std_val < 25.0 else ("warn" if std_val < 40.0 else "pass")
    score = _linear_score(std_val, 25.0, 40.0, 80.0)
    fix = "" if status == "pass" else "Improve lighting so the food stands out — the image looks flat and low-contrast."
    return {"key": "contrast", "label": "Contrast",
            "value": f"Std dev {std_val:.1f}", "raw": round(std_val, 2),
            "score": score, "status": status, "basis": "measured", "fix": fix,
            "detail": "Spread of pixel intensities from the histogram. Low (<25) looks flat."}


def _metric_exposure(hist: np.ndarray, total: float) -> dict:
    shadow = float(hist[:16].sum())
    highlight = float(hist[240:].sum())
    clipped_pct = 100.0 * (shadow + highlight) / total if total > 0 else 0.0
    status = "fail" if clipped_pct > 25.0 else ("warn" if clipped_pct > 10.0 else "pass")
    score = _clamp(100.0 - (clipped_pct / 25.0) * 100.0)
    fix = "" if status == "pass" else "Parts of the photo are pure black or pure white — adjust exposure or avoid harsh direct light."
    return {"key": "exposure", "label": "Exposure",
            "value": f"{clipped_pct:.1f}% clipped", "raw": round(clipped_pct, 2),
            "score": score, "status": status, "basis": "measured", "fix": fix,
            "detail": "Share of near-black (<16) + near-white (>240) pixels from the histogram. Keep < 10%."}


def _metric_glare(hsv: np.ndarray) -> dict:
    s = hsv[:, :, 1]
    v = hsv[:, :, 2]
    glare_mask = (v > 245) & (s < 35)
    glare_pct = 100.0 * float(glare_mask.sum()) / float(v.size)
    status = "fail" if glare_pct >= 3.0 else ("warn" if glare_pct >= 1.0 else "pass")
    score = _clamp(100.0 - (glare_pct / 3.0) * 100.0)
    fix = "" if status == "pass" else "Bright glare/reflection detected — avoid direct flash or overhead light, or shoot from a slight angle."
    return {"key": "glare", "label": "Glare",
            "value": f"{glare_pct:.2f}% bright specular", "raw": round(glare_pct, 3),
            "score": score, "status": status, "basis": "measured", "fix": fix,
            "detail": "Share of very bright, desaturated pixels (specular highlights). Keep low."}


def _detect_plate(gray: np.ndarray) -> dict:
    h, w = gray.shape[:2]
    area_img = float(w * h)
    blur = cv2.GaussianBlur(gray, (7, 7), 0)
    _, th = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    best_area = 0.0
    best_contour = None
    for mask in (th, cv2.bitwise_not(th)):
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for c in contours:
            area = cv2.contourArea(c)
            if area < 0.05 * area_img or len(c) < 5:
                continue
            if area > best_area:
                best_area = area
                best_contour = c
    if best_contour is None:
        return {"detected": False, "coverage": 0.0, "axis_ratio": 0.0, "clipped": False}
    ellipse = cv2.fitEllipse(best_contour)
    (_, _), (d1, d2), _ = ellipse
    major = max(d1, d2)
    minor = min(d1, d2)
    axis_ratio = (minor / major) if major > 0 else 0.0
    x, y, bw, bh = cv2.boundingRect(best_contour)
    margin = 2
    clipped = x <= margin or y <= margin or (x + bw) >= (w - margin) or (y + bh) >= (h - margin)
    return {"detected": True, "coverage": best_area / area_img,
            "axis_ratio": float(axis_ratio), "clipped": bool(clipped)}


def _metric_plate_visibility(plate: dict) -> dict:
    if not plate["detected"]:
        status, score, value = "warn", 40, "No clear plate detected"
        fix = "Couldn't detect the plate — make sure the whole plate is visible, centered, and well-lit."
    elif plate["clipped"]:
        status, score = "fail", 25
        value = f"Plate cut off ({plate['coverage'] * 100:.0f}% of frame)"
        fix = "The plate is cut off at the edge — move back so the entire plate is inside the frame."
    else:
        cov = plate["coverage"]
        if cov < 0.08:
            status, score = "warn", 55
            value = f"Plate looks small ({cov * 100:.0f}% of frame)"
            fix = "Move a little closer so the whole plate fills more of the frame."
        else:
            status = "pass"
            score = _clamp(60 + cov * 120)
            value = f"Whole plate visible ({cov * 100:.0f}% of frame)"
            fix = ""
    return {"key": "plate_visibility", "label": "Plate in frame",
            "value": value, "raw": round(float(plate["coverage"]), 4),
            "score": score, "status": status, "basis": "measured", "fix": fix,
            "detail": "Largest ellipse/contour is checked for being fully inside the frame and large enough."}


def _metric_camera_angle(plate: dict) -> dict:
    if not plate["detected"]:
        return {"key": "camera_angle", "label": "Camera angle",
                "value": "Angle not assessed", "raw": 0.0,
                "score": 50, "status": "warn", "basis": "measured",
                "fix": "Shoot top-down (from directly above) so portions can be measured accurately.",
                "detail": "Estimated from how round the plate looks (1.00 = perfect top-down)."}
    ratio = plate["axis_ratio"]
    status = "pass" if ratio >= 0.80 else ("warn" if ratio >= 0.60 else "fail")
    score = _clamp(ratio * 100)
    fix = "" if status == "pass" else "Shoot from above at about 45–90° (top-down) — the plate looks tilted/flattened."
    return {"key": "camera_angle", "label": "Camera angle",
            "value": f"Roundness {ratio:.2f} (1.00 = top-down)", "raw": round(ratio, 3),
            "score": score, "status": status, "basis": "measured", "fix": fix,
            "detail": "Estimated from the plate ellipse axis ratio; a tilted plate looks flattened."}


_WEIGHTS = {
    "sharpness": 0.22, "brightness": 0.13, "contrast": 0.12, "resolution": 0.15,
    "exposure": 0.08, "glare": 0.10, "plate_visibility": 0.12, "camera_angle": 0.08,
}


def analyse_image(image_bytes: bytes) -> dict:
    if not image_bytes:
        raise ValueError("Could not decode image bytes with OpenCV.")
    nparr = np.frombuffer(image_bytes, np.uint8)
    if nparr.size == 0:
        raise ValueError("Could not decode image bytes with OpenCV.")
    bgr = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if bgr is None:
        raise ValueError("Could not decode image bytes with OpenCV.")

    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    height, width = gray.shape[:2]

    hist = cv2.calcHist([gray], [0], None, [256], [0, 256]).flatten()
    total = float(hist.sum())
    levels = np.arange(256)
    mean_val = float((levels * hist).sum() / total) if total > 0 else 0.0

    plate = _detect_plate(gray)

    metrics = [
        _metric_resolution(width, height),
        _metric_sharpness(gray),
        _metric_brightness(hist, total),
        _metric_contrast(hist, total, mean_val),
        _metric_exposure(hist, total),
        _metric_glare(hsv),
        _metric_plate_visibility(plate),
        _metric_camera_angle(plate),
    ]

    score_map = {m["key"]: m["score"] for m in metrics}
    weighted = sum(score_map.get(k, 0) * w for k, w in _WEIGHTS.items())
    overall_score = _clamp(weighted)

    statuses = [m["status"] for m in metrics]
    overall_status = "fail" if "fail" in statuses else ("warn" if "warn" in statuses else "pass")

    fail_labels = [m["label"] for m in metrics if m["status"] == "fail"]
    warn_labels = [m["label"] for m in metrics if m["status"] == "warn"]
    if overall_status == "pass":
        summary = f"Image quality is good (score {overall_score}/100) — ready for food analysis."
    elif overall_status == "warn":
        summary = f"Image quality is acceptable (score {overall_score}/100) but check: {', '.join(warn_labels)}."
    else:
        summary = f"Image quality needs attention (score {overall_score}/100) — issues: {', '.join(fail_labels + warn_labels)}."

    messages: list[str] = []
    for m in metrics:
        if m["fix"] and m["fix"] not in messages:
            messages.append(m["fix"])

    return {"overall": overall_status, "score": overall_score, "basis": "measured",
            "summary": summary, "metrics": metrics, "messages": messages}

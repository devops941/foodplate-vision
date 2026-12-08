"""
FoodPlate Vision - Vision Package

Phase 3, Module 3.2: Food Detection & Segmentation
---------------------------------------------------
Provides two interchangeable detection backends behind a single interface:

  vision/
    food_classes.json  — 40-class food category definitions
    labels.py          — class name utilities, HSV hints, COCO mapping
    base.py            — shared helpers (mask_to_polygon, bbox_from_mask)
    demo.py            — DemoDetector (pure OpenCV/NumPy, no torch)
    maskrcnn.py        — MaskRCNNDetector (torchvision, lazy import)
    detector.py        — run_detection() dispatcher (auto/demo/maskrcnn)

Install requirements-ml.txt and set DETECTOR_BACKEND=maskrcnn to enable the
real Mask R-CNN model.  The default "auto" backend falls back to the demo
color-segmenter when torch is not installed.
"""

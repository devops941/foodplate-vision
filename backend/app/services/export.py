"""
FoodPlate Vision - PDF & CSV Report Export Service (Phase 3, Module 3.9)

Generates per-meal, daily, and weekly reports in CSV and PDF (1.4) formats,
preserving user corrections, each estimate's basis & assumptions,
CONFIRMED/ESTIMATED/UNCALIBRATED labels, reference standard used, and disclaimer.
"""
from __future__ import annotations

import csv
import io
from typing import Any

DISCLAIMER = (
    "General wellness information only. Not intended to diagnose, treat, cure, "
    "or prevent any disease. Nutrition estimates carry portion uncertainty."
)


def _pdf_escape(text: str) -> str:
    """Escape special characters for PDF literal strings and normalize non-ASCII."""
    ascii_text = (
        text.replace("µ", "u")
        .replace("±", "+/-")
        .replace("→", "->")
        .replace("²", "2")
        .replace("³", "3")
        .replace("×", "x")
        .replace("≈", "~")
        .replace("–", "-")
        .replace("—", "-")
        .encode("latin-1", "replace")
        .decode("latin-1")
    )
    return ascii_text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def render_lines_pdf(title: str, lines: list[str]) -> bytes:
    """
    Pure-Python minimal PDF 1.4 writer producing multi-page selectable-text PDFs
    using the built-in Helvetica Type1 font.
    """
    page_w, page_h = 612, 792  # US Letter
    margin_x, top_y, bottom_y, line_h = 44, 748, 48, 13
    max_lines_per_page = (top_y - bottom_y) // line_h

    # Wrap long lines at ~92 chars
    wrapped: list[tuple[str, bool]] = [(title, True), ("", False)]
    for raw in lines:
        if len(raw) <= 92:
            wrapped.append((raw, False))
        else:
            words = raw.split(" ")
            cur = ""
            for w in words:
                if len(cur) + len(w) + 1 <= 92:
                    cur = f"{cur} {w}".strip()
                else:
                    wrapped.append((cur, False))
                    cur = w
            if cur:
                wrapped.append((cur, False))

    pages_content: list[list[tuple[str, bool]]] = []
    for i in range(0, len(wrapped), max_lines_per_page):
        pages_content.append(wrapped[i : i + max_lines_per_page])

    # Build PDF objects:
    # 1: Catalog, 2: Pages, 3: Font (Helvetica), 4: FontBold (Helvetica-Bold)
    # Then pairs of (Page, ContentStream) starting at obj 5
    objects: list[bytes] = []
    objects.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")

    page_obj_ids: list[int] = []
    next_id = 5
    page_and_stream_objs: list[bytes] = []

    for p_lines in pages_content:
        p_id = next_id
        s_id = next_id + 1
        next_id += 2
        page_obj_ids.append(p_id)

        stream_cmds = ["BT", f"/F1 9.5 Tf"]
        y = top_y
        for txt, is_bold in p_lines:
            font = "/F2 13 Tf" if is_bold else "/F1 9.5 Tf"
            stream_cmds.append(font)
            stream_cmds.append(f"1 0 0 1 {margin_x} {y} Tm")
            stream_cmds.append(f"({_pdf_escape(txt)}) Tj")
            y -= line_h
        stream_cmds.append("ET")
        stream_bytes = "\n".join(stream_cmds).encode("latin-1")

        page_obj = (
            f"{p_id} 0 obj\n"
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {page_w} {page_h}] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {s_id} 0 R >>\n"
            f"endobj\n"
        ).encode("latin-1")
        stream_obj = (
            f"{s_id} 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("latin-1")
            + stream_bytes
            + b"\nendstream\nendobj\n"
        )
        page_and_stream_objs.append(page_obj)
        page_and_stream_objs.append(stream_obj)

    kids_str = " ".join(f"{pid} 0 R" for pid in page_obj_ids)
    objects.append(
        f"2 0 obj\n<< /Type /Pages /Kids [{kids_str}] /Count {len(page_obj_ids)} >>\nendobj\n".encode(
            "latin-1"
        )
    )
    objects.append(
        b"3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n"
    )
    objects.append(
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>\nendobj\n"
    )
    objects.extend(page_and_stream_objs)

    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n")
    offsets: list[int] = []
    for obj in objects:
        offsets.append(buf.tell())
        buf.write(obj)

    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    buf.write(b"0000000000 65535 f \n")
    for off in offsets:
        buf.write(f"{off:010d} 00000 n \n".encode("latin-1"))

    buf.write(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
            "latin-1"
        )
    )
    return buf.getvalue()


def export_meal_csv(record: dict[str, Any], reference_label: str) -> str:
    """Export per-meal report as CSV keeping user corrections, assumptions, labels & disclaimer."""
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["FoodPlate Vision - Meal Report"])
    writer.writerow(["Image ID", record["id"], "Filename", record["filename"]])
    writer.writerow(["Meal Type", record.get("meal_type", "lunch"), "Date", record.get("logged_date", "")])
    writer.writerow(["Reference Standard", reference_label])
    writer.writerow([])

    # Regions & User Corrections
    writer.writerow(["--- Plate Regions & Hidden Ingredients ---"])
    writer.writerow(["Type", "Item", "Source", "Confidence/Label", "Grams", "Basis & Assumptions"])
    det_regions = (record.get("detection") or {}).get("regions", [])
    portion_items = {
        it["region_id"]: it
        for it in ((record.get("portion_estimate") or {}).get("items", []))
    }
    nut_items = {
        it["item_id"]: it
        for it in ((record.get("nutrition_analysis") or {}).get("items", []))
    }

    for r in det_regions:
        p = portion_items.get(r["id"])
        n = nut_items.get(f"region-{r['id']}")
        writer.writerow([
            "plate",
            r["label"],
            r.get("source", "detected"),
            n["confidence_label"] if n else ("CONFIRMED" if p and p.get("manual_override") else "ESTIMATED"),
            p["grams"] if p and p.get("grams") is not None else "uncalibrated",
            p["formula"] if p else "not estimated",
        ])

    for h in record.get("hidden_ingredients", []):
        n = nut_items.get(f"hidden-{h['id']}")
        writer.writerow([
            "hidden",
            f"{h['display']} ({h['quantity']} {h['unit']})",
            h.get("source", "manually_added"),
            "CONFIRMED",
            n["grams_used"] if n else "",
            f"User-entered {h['quantity']} {h['unit']}",
        ])

    nut = record.get("nutrition_analysis")
    if nut:
        writer.writerow([])
        writer.writerow(["--- Meal Nutrition Summary ---", "Confidence Label", nut["confidence_label"]])
        writer.writerow(["Nutrient", "Value", "Min", "Max", "Unit", "Meal Share %", "Level"])
        for row in nut["meal_nutrients"]:
            writer.writerow([
                row["label"], row["value"], row["min_value"], row["max_value"],
                row["unit"], row["pct_of_meal_share"], row["level"],
            ])

    writer.writerow([])
    writer.writerow(["Disclaimer", DISCLAIMER])
    return out.getvalue()


def export_meal_pdf(record: dict[str, Any], reference_label: str) -> bytes:
    """Export per-meal report as PDF."""
    lines = [
        f"Image: {record['filename']} (ID: {record['id']})",
        f"Meal: {record.get('meal_type', 'lunch')} | Date: {record.get('logged_date', '')}",
        f"Reference Standard: {reference_label}",
        "",
        "PLATE ITEMS & ASSUMPTIONS:",
    ]
    det_regions = (record.get("detection") or {}).get("regions", [])
    portion_items = {
        it["region_id"]: it
        for it in ((record.get("portion_estimate") or {}).get("items", []))
    }
    nut_items = {
        it["item_id"]: it
        for it in ((record.get("nutrition_analysis") or {}).get("items", []))
    }
    for r in det_regions:
        p = portion_items.get(r["id"])
        n = nut_items.get(f"region-{r['id']}")
        lbl = n["confidence_label"] if n else "ESTIMATED"
        formula = p["formula"] if p else "Portion not estimated"
        lines.append(f"- {r['label']} [{r.get('source', 'detected')} | {lbl}]: {formula}")

    for h in record.get("hidden_ingredients", []):
        lines.append(
            f"- {h['display']} ({h['quantity']} {h['unit']}) [{h.get('source', 'manually_added')} | CONFIRMED]"
        )

    nut = record.get("nutrition_analysis")
    if nut:
        lines.append("")
        lines.append(f"MEAL NUTRITION ({nut['confidence_label']}):")
        for row in nut["meal_nutrients"]:
            lines.append(
                f"  {row['label']}: {row['value']} {row['unit']} "
                f"({row['min_value']}-{row['max_value']} {row['unit']}) | "
                f"{row['pct_of_meal_share']}% meal target [{row['level'].upper()}]"
            )

    lines.append("")
    lines.append(f"Disclaimer: {DISCLAIMER}")
    return render_lines_pdf("FoodPlate Vision - Meal Nutrition Report", lines)


def export_daily_csv(daily: dict[str, Any]) -> str:
    """Export Daily Nutrition Table as CSV."""
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["FoodPlate Vision - Daily Nutrition Report"])
    writer.writerow(["Date", daily["date"], "Meals Logged", daily["logged_meals_count"]])
    writer.writerow(["Reference Standard", daily["reference_used"]["label"]])
    writer.writerow(["Has Uncalibrated Meals", daily["has_uncalibrated_meals"]])
    writer.writerow([])
    writer.writerow([
        "Nutrient", "Unit", "Breakfast", "Lunch", "Snacks", "Dinner",
        "Total Today", "Daily Target", "% of Target", "Status", "Confirmed %", "Estimated %",
    ])
    for r in daily["rows"]:
        writer.writerow([
            r["label"], r["unit"], r["breakfast"], r["lunch"], r["snacks"], r["dinner"],
            r["total_today"], r["daily_target"], r["pct_of_target"], r["status"],
            r["confirmed_pct"], r["estimated_pct"],
        ])
    writer.writerow([])
    writer.writerow(["Disclaimer", DISCLAIMER])
    return out.getvalue()


def export_daily_pdf(daily: dict[str, Any]) -> bytes:
    """Export Daily Nutrition Table & Gap Analysis as PDF."""
    lines = [
        f"Date: {daily['date']} | Meals Logged: {daily['logged_meals_count']}",
        f"Reference Standard: {daily['reference_used']['label']}",
        f"Uncalibrated Meals Present: {'Yes' if daily['has_uncalibrated_meals'] else 'No'}",
        "",
        "DAILY NUTRIENT SUMMARY:",
    ]
    for r in daily["rows"]:
        lines.append(
            f"- {r['label']}: {r['total_today']} / {r['daily_target']} {r['unit']} "
            f"({r['pct_of_target']}%) [{r['status'].upper()}] | "
            f"Basis: {r['confirmed_pct']}% CONFIRMED / {r['estimated_pct']}% ESTIMATED"
        )
    if daily["whats_missing"]:
        lines.append("")
        lines.append("WHAT'S MISSING (<80% OF TARGET):")
        for g in daily["whats_missing"][:8]:
            lines.append(f"- {g['gap_text']} | Tip: {g['tip']}")

    lines.append("")
    lines.append(f"Disclaimer: {DISCLAIMER}")
    return render_lines_pdf(f"FoodPlate Vision - Daily Report ({daily['date']})", lines)


def export_weekly_csv(weekly: dict[str, Any], reference_label: str) -> str:
    """Export 7-Day Weekly Summary as CSV."""
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["FoodPlate Vision - Weekly Nutrition Report"])
    writer.writerow(["End Date", weekly["end_date"], "Included Days", weekly["included_days"]])
    writer.writerow(["Reference Standard", reference_label])
    writer.writerow([])
    writer.writerow(["Date", "Enough Data", "Meals", "Has Uncalibrated", "Calories (kcal)"])
    for d in weekly["days"]:
        writer.writerow([
            d["date"], d["enough_data"], d["logged_meals_count"],
            d["has_uncalibrated_meals"], d["total_kcal"],
        ])
    writer.writerow([])
    writer.writerow(["Recurring Gaps (4+ of 7 days)"])
    for g in weekly["recurring_gaps"]:
        writer.writerow([g["label"], f"{g['low_days']}/{g['included_days']} days"])
    writer.writerow([])
    writer.writerow(["Disclaimer", DISCLAIMER])
    return out.getvalue()


def export_weekly_pdf(weekly: dict[str, Any], reference_label: str) -> bytes:
    """Export 7-Day Weekly Summary as PDF."""
    lines = [
        f"7-Day Window Ending: {weekly['end_date']} | Included Days: {weekly['included_days']}/7",
        f"Reference Standard: {reference_label}",
        "",
        "DAILY BREAKDOWN:",
    ]
    for d in weekly["days"]:
        flag = " [Uncalibrated]" if d["has_uncalibrated_meals"] else ""
        status = f"{round(d['total_kcal'])} kcal{flag}" if d["enough_data"] else "Insufficient data"
        lines.append(f"- {d['date']}: {status}")
    if weekly["recurring_gaps"]:
        lines.append("")
        lines.append("RECURRING GAPS (4+ DAYS):")
        for g in weekly["recurring_gaps"]:
            lines.append(f"- {g['label']}: low on {g['low_days']} of {g['included_days']} days")
    lines.append("")
    lines.append(f"Disclaimer: {DISCLAIMER}")
    return render_lines_pdf(f"FoodPlate Vision - Weekly Report ({weekly['end_date']})", lines)

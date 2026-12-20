"""Temiz piksel özeti, görsel fark (visual_diff) ve SoM/ızgara katmanları.

Saf Python stdlib + Pillow 11 ile çalışır; girdi görsellerini ASLA değiştirmez.
"""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Optional

from PIL import Image, ImageChops, ImageDraw, ImageFont

_BILINEAR = getattr(Image, "Resampling", Image).BILINEAR

_SOM_COLORS: tuple[tuple[int, int, int], ...] = (
    (217, 38, 38),    # kırmızı
    (0, 102, 204),    # mavi
    (30, 142, 62),    # yeşil
    (217, 102, 0),    # turuncu
    (123, 31, 162),   # mor
    (0, 121, 107),    # camgöbeği
    (176, 0, 96),     # bordo
    (57, 73, 171),    # çivit
    (93, 64, 55),     # kahve
    (38, 50, 56),     # arduvaz
)


def clean_image_hash(img: Any) -> str:
    """Ham RGB piksel verisinin SHA-256 özeti (PNG üstverisi/sıkıştırmadan bağımsız)."""
    return hashlib.sha256(img.convert("RGB").tobytes()).hexdigest()


def overlay_map_hash(overlay_map: dict) -> str:
    """Katman eşleme sözlüğünün kısa, kararlı SHA-256 özeti (16 hex karakter)."""
    payload = json.dumps(overlay_map or {}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def visual_diff(
    before_img: Any,
    after_img: Any,
    focus_point: Optional[tuple[float, float]] = None,
    focus_radius: int = 48,
    cell_thresh: int = 6,
    local_thresh: int = 12,
    local_min_pixels: int = 24,
    global_min_ratio: float = 0.015,
) -> dict:
    """İki görüntü arasındaki küresel (128x72 ızgara) ve yerel (odak kırpım) farkı ölç."""
    hash_before = clean_image_hash(before_img)
    hash_after = clean_image_hash(after_img)

    before_gray = before_img.convert("L")
    after_gray = after_img.convert("L")
    orig_bw, orig_bh = before_gray.size
    resized = False
    if before_gray.size != after_gray.size:
        before_gray = before_gray.resize(after_gray.size, _BILINEAR)
        resized = True

    grid_w, grid_h = 128, 72
    b_small = before_gray.resize((grid_w, grid_h), _BILINEAR)
    a_small = after_gray.resize((grid_w, grid_h), _BILINEAR)
    diffs = ImageChops.difference(b_small, a_small).tobytes()
    total = len(diffs)
    mad = (sum(diffs) / (total * 255.0)) if total else 0.0
    changed_cells = [i for i, d in enumerate(diffs) if d > cell_thresh]
    changed_ratio = (len(changed_cells) / total) if total else 0.0

    changed_bbox: Optional[list[int]] = None
    after_w, after_h = after_gray.size
    if changed_cells and after_w > 0 and after_h > 0:
        cols = [idx % grid_w for idx in changed_cells]
        rows = [idx // grid_w for idx in changed_cells]
        sx = after_w / float(grid_w)
        sy = after_h / float(grid_h)
        x0 = max(0, int(math.floor(min(cols) * sx)))
        y0 = max(0, int(math.floor(min(rows) * sy)))
        x1 = min(after_w, int(math.ceil((max(cols) + 1) * sx)))
        y1 = min(after_h, int(math.ceil((max(rows) + 1) * sy)))
        changed_bbox = [x0, y0, max(1, x1 - x0), max(1, y1 - y0)]

    local_changed_pixels = 0
    local_mad = 0.0
    if focus_point is not None:
        fx, fy = focus_point
        r = max(0, int(focus_radius))
        if resized and orig_bw > 0 and orig_bh > 0:
            rx = after_w / float(orig_bw)
            ry = after_h / float(orig_bh)
            fx = fx * rx
            fy = fy * ry
            r = max(16, min(128, round(r * max(rx, ry))))
        cx, cy = round(fx), round(fy)
        lx0 = max(0, cx - r)
        ly0 = max(0, cy - r)
        lx1 = min(after_w, cx + r)
        ly1 = min(after_h, cy + r)
        if lx1 > lx0 and ly1 > ly0:
            b_crop = before_gray.crop((lx0, ly0, lx1, ly1))
            a_crop = after_gray.crop((lx0, ly0, lx1, ly1))
            ldiffs = ImageChops.difference(b_crop, a_crop).tobytes()
            if ldiffs:
                local_changed_pixels = sum(1 for d in ldiffs if d > local_thresh)
                local_mad = sum(ldiffs) / (len(ldiffs) * 255.0)

    changed = bool(
        changed_ratio >= global_min_ratio
        or (focus_point is not None and local_changed_pixels >= local_min_pixels)
    )
    return {
        "changed": changed,
        "mad": round(mad, 6),
        "changed_ratio": round(changed_ratio, 6),
        "changed_bbox": changed_bbox,
        "local_changed_pixels": local_changed_pixels,
        "local_mad": round(local_mad, 6),
        "hash_before": hash_before,
        "hash_after": hash_after,
        "resized": resized,
    }


def _rects_overlap(
    a: tuple[int, int, int, int],
    b: tuple[int, int, int, int],
) -> bool:
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]


def _overlap_area(
    a: tuple[int, int, int, int],
    b: tuple[int, int, int, int],
) -> int:
    ix0 = max(a[0], b[0])
    iy0 = max(a[1], b[1])
    ix1 = min(a[2], b[2])
    iy1 = min(a[3], b[3])
    if ix1 <= ix0 or iy1 <= iy0:
        return 0
    return (ix1 - ix0) * (iy1 - iy0)


def _clamp_badge(
    x: int,
    y: int,
    bw: int,
    bh: int,
    img_w: int,
    img_h: int,
) -> tuple[int, int, int, int]:
    max_x = max(0, img_w - bw)
    max_y = max(0, img_h - bh)
    px = max(0, min(max_x, x))
    py = max(0, min(max_y, y))
    return (px, py, px + bw, py + bh)


def _place_badge(
    rx0: int,
    ry0: int,
    bw: int,
    bh: int,
    img_w: int,
    img_h: int,
    placed: list[tuple[int, int, int, int]],
) -> tuple[int, int, int, int]:
    dx = bw + 2
    dy = bh + 2
    candidates = [
        (rx0, ry0),
        (rx0, ry0 - bh - 1),
        (rx0, ry0 + dy),
        (rx0 + dx, ry0),
        (rx0, ry0 + 2 * dy),
        (rx0 + 2 * dx, ry0),
        (rx0 + dx, ry0 + dy),
    ]
    for step_y in range(1, 7):
        for step_x in range(0, 5):
            candidates.append((rx0 + step_x * dx, ry0 + step_y * dy))
    for step_x in range(1, 7):
        candidates.append((rx0 + step_x * dx, ry0))

    best_rect: Optional[tuple[int, int, int, int]] = None
    best_cost: Optional[int] = None
    for cx, cy in candidates:
        rect = _clamp_badge(cx, cy, bw, bh, img_w, img_h)
        if not any(_rects_overlap(rect, p) for p in placed):
            return rect
        cost = sum(_overlap_area(rect, p) for p in placed)
        if best_cost is None or cost < best_cost:
            best_cost = cost
            best_rect = rect
    return best_rect if best_rect is not None else _clamp_badge(rx0, ry0, bw, bh, img_w, img_h)


def _contrast_ink(rgb: tuple[int, int, int]) -> tuple[int, int, int]:
    lum = (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]) / 255.0
    return (0, 0, 0) if lum > 0.62 else (255, 255, 255)


def draw_som_overlay(
    img: Any,
    items: list[dict],
    max_items: int = 80,
) -> tuple[Any, dict[str, dict]]:
    """Öğe kutuları ve numaralı rozetlerle Set-of-Mark katmanı çiz (girdiyi değiştirmez)."""
    out = img.convert("RGB").copy()
    img_w, img_h = out.size
    if img_w <= 0 or img_h <= 0 or max_items <= 0:
        return out, {}

    clipped: list[tuple[float, float, float, float, dict]] = []
    for item in items or []:
        bounds = item.get("bounds_shot")
        if not isinstance(bounds, (list, tuple)) or len(bounds) != 4:
            continue
        x, y, w, h = bounds
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in (x, y, w, h)):
            continue
        if w <= 0 or h <= 0:
            continue
        bx0 = max(0.0, float(x))
        by0 = max(0.0, float(y))
        bx1 = min(float(img_w), float(x) + float(w))
        by1 = min(float(img_h), float(y) + float(h))
        if bx1 <= bx0 or by1 <= by0:
            continue
        clipped.append((by0, bx0, bx1, by1, item))

    clipped.sort(key=lambda t: (t[0], t[1]))
    clipped = clipped[: int(max_items)]

    draw = ImageDraw.Draw(out)
    font = ImageFont.load_default()
    overlay_map: dict[str, dict] = {}
    placed_boxes: list[tuple[int, int, int, int, int, tuple[int, int, int], str]] = []

    for idx, (by0, bx0, bx1, by1, item) in enumerate(clipped, 1):
        color = _SOM_COLORS[(idx - 1) % len(_SOM_COLORS)]
        rx0 = max(0, min(img_w - 1, round(bx0)))
        ry0 = max(0, min(img_h - 1, round(by0)))
        rx1 = max(rx0, min(img_w - 1, round(bx1) - 1))
        ry1 = max(ry0, min(img_h - 1, round(by1) - 1))
        draw.rectangle([rx0, ry0, rx1, ry1], outline=color, width=2)

        bw = bx1 - bx0
        bh = by1 - by0
        cx = bx0 + bw / 2.0
        cy = by0 + bh / 2.0
        sx, sy = item["center_screen"]
        overlay_map[str(idx)] = {
            "ref": item["ref"],
            "role": item.get("role", ""),
            "name": item.get("name", ""),
            "center_shot": [round(cx, 1), round(cy, 1)],
            "center_screen": [round(sx), round(sy)],
            "bounds_shot": [round(bx0), round(by0), round(bw), round(bh)],
        }
        placed_boxes.append((idx, rx0, ry0, rx1, ry1, color, str(idx)))

    placed_badges: list[tuple[int, int, int, int]] = []
    pad_x, pad_y = 4, 2
    for _, rx0, ry0, _, _, color, label in placed_boxes:
        tx0, ty0, tx1, ty1 = draw.textbbox((0, 0), label, font=font)
        tw = max(1, tx1 - tx0)
        th = max(1, ty1 - ty0)
        badge_w = tw + 2 * pad_x
        badge_h = th + 2 * pad_y
        rect = _place_badge(rx0, ry0, badge_w, badge_h, img_w, img_h, placed_badges)
        placed_badges.append(rect)
        draw.rounded_rectangle(rect, radius=3, fill=color, outline=(255, 255, 255), width=1)
        draw.text(
            (rect[0] + pad_x - tx0, rect[1] + pad_y - ty0),
            label,
            fill=_contrast_ink(color),
            font=font,
        )

    return out, overlay_map


def draw_grid_overlay(img: Any, step: Optional[int] = None) -> Any:
    """Çekim piksel koordinatlarında yarı saydam ızgara ve eksen etiketleri çiz."""
    if step is None:
        step_val = 100 if img.width <= 1200 else 200
    else:
        if isinstance(step, bool) or not isinstance(step, int) or step < 10:
            raise ValueError(f"step en az 10 olan bir tam sayı olmalı, gelen: {step!r}")
        step_val = step

    base = img.convert("RGBA").copy()
    w, h = base.size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    font = ImageFont.load_default()

    major_step = step_val * 2
    minor_color = (0, 175, 235, 95)
    major_color = (0, 145, 220, 155)
    pill_edge_bg = (16, 22, 32, 215)
    pill_mid_bg = (16, 22, 32, 165)
    edge_fg = (255, 255, 255, 255)
    mid_fg = (220, 245, 255, 235)

    for x in range(step_val, w, step_val):
        col = major_color if x % major_step == 0 else minor_color
        draw.line([(x, 0), (x, h - 1)], fill=col, width=1)

    for y in range(step_val, h, step_val):
        col = major_color if y % major_step == 0 else minor_color
        draw.line([(0, y), (w - 1, y)], fill=col, width=1)

    def draw_tag(px: int, py: int, text: str, bg: tuple[int, int, int, int], fg: tuple[int, int, int, int]) -> None:
        tx0, ty0, tx1, ty1 = draw.textbbox((0, 0), text, font=font)
        tw = tx1 - tx0
        th = ty1 - ty0
        bx0 = max(0, min(max(0, w - (tw + 4)), px))
        by0 = max(0, min(max(0, h - (th + 2)), py))
        draw.rectangle([bx0, by0, bx0 + tw + 3, by0 + th + 1], fill=bg)
        draw.text((bx0 + 2 - tx0, by0 + 1 - ty0), text, fill=fg, font=font)

    for x in range(step_val, w, step_val):
        draw_tag(x + 2, 2, str(x), pill_edge_bg, edge_fg)

    for y in range(step_val, h, step_val):
        draw_tag(2, y + 2, str(y), pill_edge_bg, edge_fg)

    for y in range(major_step, h, major_step):
        for x in range(major_step, w, major_step):
            draw_tag(x + 3, y + 3, f"{x},{y}", pill_mid_bg, mid_fg)

    return Image.alpha_composite(base, layer).convert("RGB")

#!/usr/bin/env python3
"""draw_som_overlay ve draw_grid_overlay birim testleri."""
from __future__ import annotations

import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "core"))

from computer_use_linux.overlay import (  # noqa: E402
    _SOM_COLORS,
    clean_image_hash,
    draw_grid_overlay,
    draw_som_overlay,
)

fails = 0
checks = 0


def check(name: str, ok: bool, info: str = "") -> None:
    global fails, checks
    checks += 1
    print(f"  {'✓' if ok else '✗'} {name}" + (f"  — {info}" if info and not ok else ""))
    if not ok:
        fails += 1


def raises(fn, exc) -> bool:
    try:
        fn()
    except exc:
        return True
    return False


print("SOM OVERLAY")
canvas = Image.new("RGB", (400, 300), (250, 250, 250))
orig_hash = clean_image_hash(canvas)
items = [
    {"ref": "@s1:e2", "role": "button", "name": "Alt", "bounds_shot": (100, 120, 80, 30), "center_screen": (1140, 235)},
    {"ref": "@s1:e1", "role": "button", "name": "Üst", "bounds_shot": (20, 10, 60, 24), "center_screen": (1050, 122)},
    {"ref": "@s1:e3", "role": "link", "name": "Taşan", "bounds_shot": (-15, 20, 50, 30), "center_screen": (1010, 135)},
    {"ref": "@s1:e4", "role": "button", "name": "Dışarıda", "bounds_shot": (500, 500, 40, 20), "center_screen": (1520, 610)},
    {"ref": "@s1:e5", "role": "button", "name": "SıfırAlan", "bounds_shot": (10, 10, 0, 20), "center_screen": (1010, 120)},
    {"ref": "@s1:e6", "role": "button", "name": "Negatif", "bounds_shot": (10, 10, 30, -5), "center_screen": (1025, 110)},
]
som_img, omap = draw_som_overlay(canvas, items)
check("draw_som_overlay girdi görüntüsünü değiştirmez",
      clean_image_hash(canvas) == orig_hash and som_img is not canvas)
check("dışarıda / sıfır / negatif öğeler elenir (3 öğe kalır)",
      len(omap) == 3, str(omap))
check("sıralama yukarıdan aşağı, soldan sağa",
      [omap[str(i)]["ref"] for i in (1, 2, 3)] == ["@s1:e1", "@s1:e3", "@s1:e2"], str(omap))
check("overlay_map shot/screen koordinatları doğru",
      omap["1"]["center_shot"] == [50.0, 22.0]
      and omap["1"]["center_screen"] == [1050, 122]
      and omap["1"]["bounds_shot"] == [20, 10, 60, 24], str(omap["1"]))
check("kısmen taşan öğe kırpılır",
      omap["2"]["bounds_shot"] == [0, 20, 35, 30]
      and omap["2"]["center_shot"] == [17.5, 35.0], str(omap["2"]))
check("çıktı görüntüsü aynı boyutta ve RGB",
      som_img.size == canvas.size and som_img.mode == "RGB")

# max_items sınırı
many = [
    {"ref": f"@s1:e{i}", "role": "button", "name": f"B{i}",
     "bounds_shot": ((i % 10) * 35, (i // 10) * 25, 28, 18),
     "center_screen": ((i % 10) * 35 + 14, (i // 10) * 25 + 9)}
    for i in range(25)
]
_, omap_cap = draw_som_overlay(canvas, many, max_items=7)
check("max_items=7 sınırına uyar", len(omap_cap) == 7, str(len(omap_cap)))

# Çakışan rozetleri kaydırma (nudging)
blank = Image.new("RGB", (200, 200), (255, 255, 255))
overlap_items = [
    {"ref": "@s1:e1", "role": "button", "name": "A", "bounds_shot": (40, 40, 60, 30), "center_screen": (70, 55)},
    {"ref": "@s1:e2", "role": "button", "name": "B", "bounds_shot": (40, 40, 60, 30), "center_screen": (70, 55)},
]
ov_img, ov_map = draw_som_overlay(blank, overlap_items)
c1, c2 = _SOM_COLORS[0], _SOM_COLORS[1]
px = ov_img.load()
c1_pts = [(x, y) for y in range(200) for x in range(200) if px[x, y] == c1]
c2_pts = [(x, y) for y in range(200) for x in range(200) if px[x, y] == c2]
# İlk öğenin rozeti ikinci öğenin rengi tarafından tamamen kapatılmamış olmalı;
# ayrıca her iki renk de farklı rozet konumlarında görünür olmalı.
c1_avg_y = sum(y for _, y in c1_pts) / len(c1_pts) if c1_pts else -1
c2_avg_y = sum(y for _, y in c2_pts) / len(c2_pts) if c2_pts else -1
check("çakışan öğelerde rozetler ayrı konumlara kaydırılır",
      len(ov_map) == 2 and len(c1_pts) > 20 and len(c2_pts) > 20 and abs(c1_avg_y - c2_avg_y) > 2.0,
      f"n1={len(c1_pts)} avg_y1={c1_avg_y:.1f}, n2={len(c2_pts)} avg_y2={c2_avg_y:.1f}")

# RGBA girdi de mutasyona uğramaz
rgba_in = Image.new("RGBA", (120, 80), (10, 20, 30, 200))
rgba_before = rgba_in.tobytes()
rgba_out, _ = draw_som_overlay(rgba_in, [{"ref": "@s1:e1", "role": "button", "name": "X",
                                          "bounds_shot": (10, 10, 40, 20), "center_screen": (30, 20)}])
check("RGBA girdi mutasyona uğramaz, çıktı RGB olur",
      rgba_in.tobytes() == rgba_before and rgba_out.mode == "RGB")

print("GRID OVERLAY")
g_base = Image.new("RGB", (600, 400), (245, 245, 245))
g_orig_hash = clean_image_hash(g_base)
g_auto = draw_grid_overlay(g_base)
check("draw_grid_overlay boyutu ve RGB modunu korur",
      g_auto.size == g_base.size and g_auto.mode == "RGB")
check("draw_grid_overlay girdi görüntüsünü değiştirmez",
      clean_image_hash(g_base) == g_orig_hash and g_auto is not g_base)
# Otomatik step <= 1200 için 100 px: x=100 ve x=200 çizgileri görünür olmalı
gp = g_auto.load()
check("auto step=100: x=100 ve x=200'de görünür çizgi var",
      gp[100, 50] != (245, 245, 245) and gp[200, 50] != (245, 245, 245) and gp[50, 50] == (245, 245, 245),
      f"x100={gp[100, 50]} x200={gp[200, 50]} x50={gp[50, 50]}")

g_wide = Image.new("RGB", (1400, 300), (245, 245, 245))
g_wide_out = draw_grid_overlay(g_wide)
wp = g_wide_out.load()
check("auto step=200 (width>1200): x=200'de çizgi var, x=100'de yok",
      wp[200, 50] != (245, 245, 245) and wp[100, 50] == (245, 245, 245),
      f"x200={wp[200, 50]} x100={wp[100, 50]}")

g_step = draw_grid_overlay(g_base, step=50)
sp = g_step.load()
check("özel step=50 çizgisi görünür",
      sp[50, 125] != (245, 245, 245) and sp[25, 125] == (245, 245, 245),
      f"x50={sp[50, 125]} x25={sp[25, 125]}")

for bad in (0, -20, 9, True, 50.5, "100"):
    check(f"geçersiz step={bad!r} reddedilir",
          raises(lambda b=bad: draw_grid_overlay(g_base, step=b), ValueError))

print(f"\nOVERLAY SONUÇ: {checks - fails}/{checks} GEÇTİ" + (f" ({fails} BAŞARISIZ)" if fails else ""))
sys.exit(1 if fails else 0)

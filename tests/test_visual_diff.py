#!/usr/bin/env python3
"""visual_diff, clean_image_hash ve overlay_map_hash birim testleri."""
from __future__ import annotations

import io
import os
import sys

from PIL import Image, ImageDraw, PngImagePlugin

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "core"))

from computer_use_linux.overlay import (  # noqa: E402
    clean_image_hash,
    overlay_map_hash,
    visual_diff,
)

fails = 0
checks = 0


def check(name: str, ok: bool, info: str = "") -> None:
    global fails, checks
    checks += 1
    print(f"  {'✓' if ok else '✗'} {name}" + (f"  — {info}" if info and not ok else ""))
    if not ok:
        fails += 1


print("VISUAL DIFF — temel senaryolar")
base = Image.new("RGB", (1280, 720), (240, 240, 240))
same = base.copy()
res = visual_diff(base, same)
check("özdeş görüntüler: changed=False", res["changed"] is False, str(res))
check("özdeş görüntüler: mad==0, ratio==0, bbox=None",
      res["mad"] == 0.0 and res["changed_ratio"] == 0.0 and res["changed_bbox"] is None, str(res))
check("özdeş görüntüler: hash eşleşir, resized=False",
      res["hash_before"] == res["hash_after"] and res["resized"] is False, str(res))

# Yanıp sönen 2px imleç (2x10 = 20 piksel < local_min_pixels=24)
caret = base.copy()
ImageDraw.Draw(caret).rectangle([400, 300, 401, 309], fill=(0, 0, 0))
res_caret_global = visual_diff(base, caret)
check("yanıp sönen 2px imleç (küresel): changed=False",
      res_caret_global["changed"] is False, str(res_caret_global))
res_caret_local = visual_diff(base, caret, focus_point=(400, 305))
check("yanıp sönen 2px imleç (odaklı): changed=False",
      res_caret_local["changed"] is False and res_caret_local["local_changed_pixels"] < 24,
      str(res_caret_local))

# 14x14 onay kutusu değişimi (focus_point üzerinde)
checkbox = base.copy()
ImageDraw.Draw(checkbox).rectangle([200, 150, 213, 163], fill=(20, 90, 200))
res_cb = visual_diff(base, checkbox, focus_point=(207, 157))
check("14x14 onay kutusu (odaklı): changed=True ve local_changed_pixels>=24",
      res_cb["changed"] is True and res_cb["local_changed_pixels"] >= 24, str(res_cb))
check("14x14 onay kutusu: local_mad > 0", res_cb["local_mad"] > 0.0, str(res_cb))
res_cb_far = visual_diff(base, checkbox, focus_point=(900, 500))
check("14x14 onay kutusu (uzak odak): changed=False",
      res_cb_far["changed"] is False and res_cb_far["local_changed_pixels"] == 0, str(res_cb_far))

# Büyük bölge / sayfa değişimi
page = base.copy()
ImageDraw.Draw(page).rectangle([200, 100, 599, 399], fill=(30, 30, 30))
res_page = visual_diff(base, page)
check("büyük bölge değişimi: changed=True", res_page["changed"] is True, str(res_page))
bbox = res_page["changed_bbox"]
check("büyük bölge değişimi: changed_bbox doğru",
      bbox is not None
      and abs(bbox[0] - 200) <= 10
      and abs(bbox[1] - 100) <= 10
      and abs(bbox[2] - 400) <= 20
      and abs(bbox[3] - 300) <= 20,
      f"bbox={bbox}")

# Farklı boyutlu görüntüler
small_before = Image.new("RGB", (640, 360), (240, 240, 240))
large_after = page.copy()
res_sz = visual_diff(small_before, large_after)
check("farklı boyutlu görüntüler: resized=True ve changed=True",
      res_sz["resized"] is True and res_sz["changed"] is True, str(res_sz))
check("farklı boyutlu görüntüler: hash_before != hash_after",
      res_sz["hash_before"] != res_sz["hash_after"], str(res_sz))

# Yeniden boyutlandırılmış görselde focus_point ölçeklenmesi (1000x500 -> 2000x1000)
b_1k = Image.new("RGB", (1000, 500), (240, 240, 240))
a_2k = Image.new("RGB", (2000, 1000), (240, 240, 240))
ImageDraw.Draw(a_2k).rectangle([1600, 800, 1619, 819], fill=(20, 20, 20))
res_fp_scale = visual_diff(b_1k, a_2k, focus_point=(800, 400))
check("resized görüntüde focus_point ölçeklenir: changed=True ve local_changed_pixels>=24",
      res_fp_scale["resized"] is True and res_fp_scale["changed"] is True
      and res_fp_scale["local_changed_pixels"] >= 24, str(res_fp_scale))

print("CLEAN HASH & OVERLAY MAP HASH")
grad = Image.new("RGB", (160, 120))
px = grad.load()
for y in range(120):
    for x in range(160):
        px[x, y] = ((x * 3) % 256, (y * 5) % 256, (x + y) % 256)

buf1 = io.BytesIO()
meta1 = PngImagePlugin.PngInfo()
meta1.add_text("Software", "writer-a")
grad.save(buf1, format="PNG", compress_level=1, pnginfo=meta1)
buf1.seek(0)
img1 = Image.open(buf1)

buf9 = io.BytesIO()
meta9 = PngImagePlugin.PngInfo()
meta9.add_text("Software", "writer-b-longer-metadata")
grad.save(buf9, format="PNG", compress_level=9, pnginfo=meta9)
buf9.seek(0)
img9 = Image.open(buf9)

check("PNG compress_level 1 vs 9 baytları farklı",
      buf1.getvalue() != buf9.getvalue())
check("clean_image_hash compress_level 1 vs 9 + metadata sonrası aynı",
      clean_image_hash(img1) == clean_image_hash(img9) == clean_image_hash(grad),
      f"{clean_image_hash(img1)} vs {clean_image_hash(img9)}")

h_rgba = clean_image_hash(grad.convert("RGBA"))
check("clean_image_hash RGB ve RGBA için aynı",
      h_rgba == clean_image_hash(grad))

m1 = {"2": {"ref": "b", "x": 1}, "1": {"ref": "a", "y": 2}}
m2 = {"1": {"y": 2, "ref": "a"}, "2": {"x": 1, "ref": "b"}}
hm1, hm2 = overlay_map_hash(m1), overlay_map_hash(m2)
check("overlay_map_hash sıra-bağımsız ve 16 hex karakter",
      hm1 == hm2 and len(hm1) == 16 and all(c in "0123456789abcdef" for c in hm1),
      f"{hm1} vs {hm2}")
check("overlay_map_hash boş sözlükte çalışır",
      len(overlay_map_hash({})) == 16)

print(f"\nVISUAL_DIFF SONUÇ: {checks - fails}/{checks} GEÇTİ" + (f" ({fails} BAŞARISIZ)" if fails else ""))
sys.exit(1 if fails else 0)

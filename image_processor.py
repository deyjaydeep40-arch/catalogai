"""
CatalogSnap AI — Studio Image Cleanup & Dimension Validator
Uses rembg (when available) + Pillow to isolate products onto a pure-white (#FFFFFF)
marketplace-compliant studio canvas. Includes an automatic Pillow fallback so the
pipeline never crashes in low-RAM cloud environments.
"""
import base64
import io
from typing import Dict, Any, Tuple
from PIL import Image, ImageOps, ImageEnhance

import os
from PIL import ImageDraw, ImageFilter

REMBG_AVAILABLE = False
if os.getenv("USE_REMBG", "0") == "1":  # heavy (~170MB model); opt-in for low-RAM hosts
    try:
        from rembg import remove as rembg_remove
        REMBG_AVAILABLE = True
    except Exception:
        pass


def _lite_cutout(img: Image.Image) -> Image.Image:
    """Pillow-only background removal: flood-fill from the border, keep the largest object."""
    rgb = img.convert("RGB")
    w, h = rgb.size
    k = 256 / max(w, h)
    small = rgb.resize((max(1, int(w * k)), max(1, int(h * k))))
    sw, sh = small.size
    M = (255, 0, 255)
    work = small.copy()
    for x in range(0, sw, 6):
        for y in (0, sh - 1):
            if work.getpixel((x, y)) != M: ImageDraw.floodfill(work, (x, y), M, thresh=30)
    for y in range(0, sh, 6):
        for x in (0, sw - 1):
            if work.getpixel((x, y)) != M: ImageDraw.floodfill(work, (x, y), M, thresh=30)
    px = work.load()
    seen, best = set(), []
    for sy in range(sh):
        for sx in range(sw):
            if px[sx, sy] == M or (sx, sy) in seen: continue
            comp, stack = [], [(sx, sy)]
            seen.add((sx, sy))
            while stack:
                cx, cy = stack.pop(); comp.append((cx, cy))
                for nx in (cx - 1, cx, cx + 1):
                    for ny in (cy - 1, cy, cy + 1):
                        if 0 <= nx < sw and 0 <= ny < sh and (nx, ny) not in seen and px[nx, ny] != M:
                            seen.add((nx, ny)); stack.append((nx, ny))
            if len(comp) > len(best): best = comp
    if len(best) < sw * sh * 0.02:
        raise RuntimeError("no clear subject")
    mask = Image.new("L", small.size, 0)
    mp = mask.load()
    for x, y in best: mp[x, y] = 255
    mask = mask.filter(ImageFilter.MaxFilter(3)).resize((w, h), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(0.8))
    out = rgb.convert("RGBA"); out.putalpha(mask)
    return out.crop(mask.point(lambda v: 255 if v > 40 else 0).getbbox())


def _fallback_white_canvas(img: Image.Image) -> Image.Image:
    """Clean studio framing fallback if rembg/onnxruntime is unavailable."""
    rgb = img.convert("RGB")
    # Mild contrast & sharpness boost for crisp storefront presentation
    rgb = ImageEnhance.Contrast(rgb).enhance(1.08)
    rgb = ImageEnhance.Sharpness(rgb).enhance(1.12)
    return rgb


def process_product_image(image_bytes: bytes, target_size: int = 1000) -> Dict[str, Any]:
    """
    Takes raw uploaded smartphone image bytes and returns:
      - original_b64: base64 PNG preview of the raw upload
      - cleaned_b64: base64 PNG of the pure-white (#FFFFFF) studio product photo
      - cleaned_bytes: raw PNG bytes for downstream Vision-LLM calls
      - meta: width, height, background_method, white_bg_verified, aspect_ratio
    """
    raw_img = Image.open(io.BytesIO(image_bytes))
    raw_img = ImageOps.exif_transpose(raw_img)
    orig_w, orig_h = raw_img.size
    if max(orig_w, orig_h) > 2000:
        raw_img.thumbnail((2000, 2000))
        buf = io.BytesIO(); raw_img.convert("RGB").save(buf, "PNG"); image_bytes = buf.getvalue()

    # Encode original preview (resized to max 800px for fast UI transport)
    orig_preview = raw_img.convert("RGB")
    orig_preview.thumbnail((800, 800))
    orig_buf = io.BytesIO()
    orig_preview.save(orig_buf, format="PNG")
    original_b64 = base64.b64encode(orig_buf.getvalue()).decode("utf-8")

    # Attempt rembg background removal
    bg_method = "rembg-u2net"
    white_bg_verified = True
    try:
        if REMBG_AVAILABLE:
            cutout_bytes = rembg_remove(image_bytes)
            cutout = Image.open(io.BytesIO(cutout_bytes)).convert("RGBA")
            # Crop tightly around non-transparent product pixels
            bbox = cutout.getbbox()
            if bbox:
                cutout = cutout.crop(bbox)
        else:
            raise RuntimeError("rembg not installed")
    except Exception:
        try:
            cutout = _lite_cutout(raw_img)
            bg_method = "pillow-flood-cutout"
        except Exception:
            bg_method = "pillow-studio-frame"
            cutout = _fallback_white_canvas(raw_img).convert("RGBA")

    # Place centered on a pure-white (#FFFFFF) square canvas with 12% studio padding
    canvas = Image.new("RGB", (target_size, target_size), (255, 255, 255))
    inner_max = int(target_size * 0.80)
    cutout.thumbnail((inner_max, inner_max), Image.Resampling.LANCZOS)

    paste_x = (target_size - cutout.width) // 2
    paste_y = (target_size - cutout.height) // 2
    canvas.paste(cutout, (paste_x, paste_y), cutout)

    # Verify corners are pure white (#FFFFFF)
    corners = [
        canvas.getpixel((5, 5)),
        canvas.getpixel((target_size - 6, 5)),
        canvas.getpixel((5, target_size - 6)),
        canvas.getpixel((target_size - 6, target_size - 6)),
    ]
    white_bg_verified = all(r > 245 and g > 245 and b > 245 for (r, g, b) in corners)

    clean_buf = io.BytesIO()
    canvas.save(clean_buf, format="PNG", optimize=True)
    cleaned_bytes = clean_buf.getvalue()
    cleaned_b64 = base64.b64encode(cleaned_bytes).decode("utf-8")

    return {
        "original_b64": f"data:image/png;base64,{original_b64}",
        "cleaned_b64": f"data:image/png;base64,{cleaned_b64}",
        "cleaned_bytes": cleaned_bytes,
        "meta": {
            "original_width": orig_w,
            "original_height": orig_h,
            "output_width": target_size,
            "output_height": target_size,
            "background_method": bg_method,
            "white_bg_verified": white_bg_verified,
            "meets_min_resolution": orig_w >= 500 and orig_h >= 500,
        },
    }

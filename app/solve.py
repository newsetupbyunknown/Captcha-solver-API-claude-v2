from __future__ import annotations
from collections import Counter
import time
import cv2
import numpy as np

from .preprocess import decode_image
from .engines import run_ddddocr, run_tesseract, try_math, clean

GENTLE_UPSCALE_MAX_SIDE = 300


def _gentle_variants(img: np.ndarray):
    h, w = img.shape[:2]
    out = [("original", img)]
    if max(h, w) < GENTLE_UPSCALE_MAX_SIDE:
        up = cv2.resize(img, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)
        out.append(("upscale2x", up))
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l2 = clahe.apply(l)
    contrast = cv2.cvtColor(cv2.merge([l2, a, b]), cv2.COLOR_LAB2BGR)
    out.append(("contrast", contrast))
    return out


def solve(image_bytes: bytes, charset: str | None = None, min_len: int = 0, max_len: int = 12,
          try_math_expr: bool = True) -> dict:
    t0 = time.time()
    img = decode_image(image_bytes)

    variants = _gentle_variants(img)
    candidates: list[str] = []
    per_variant: dict[str, str] = {}
    for name, arr in variants:
        try:
            text = run_ddddocr(arr, charset)
        except Exception:
            text = ""
        per_variant[name] = text
        if text:
            candidates.append(text)

    engine_used = "ddddocr"
    final_text = ""
    if candidates:
        counts = Counter(candidates)
        final_text, _ = counts.most_common(1)[0]
    if (not final_text or len(final_text) < min_len) and try_math_expr:
        for name, arr in variants:
            tess = run_tesseract(arr, None, psm="7")
            math_ans = try_math(tess)
            if math_ans:
                final_text = math_ans
                engine_used = "tesseract+math"
                per_variant[name + "_tesseract"] = tess
                break
    if len(final_text) > max_len:
        final_text = final_text[:max_len]

    agreement = per_variant and len([v for v in per_variant.values() if v == final_text]) / max(1, len(per_variant))
    return {
        "text": final_text,
        "confidence": round(float(agreement or 0) * 100, 1),
        "engine": engine_used,
        "variants": per_variant,
        "ms": round((time.time() - t0) * 1000, 1),
    }

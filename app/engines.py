from __future__ import annotations
import re
import cv2
import numpy as np
import ddddocr
import pytesseract

_ddd = None


def _get_ddd():
    global _ddd
    if _ddd is None:
        _ddd = ddddocr.DdddOcr(show_ad=False)
    return _ddd


def _encode_png(arr: np.ndarray) -> bytes:
    ok, buf = cv2.imencode(".png", arr)
    if not ok:
        raise ValueError("could not encode variant for OCR")
    return buf.tobytes()


# Common OCR confusions, used to repair a character when it is NOT in the caller-given
# charset but its visual twin IS — directly targets complaints like "it reads 5 as S".
CONFUSABLES = {
    "S": "5", "5": "S", "O": "0", "0": "O", "o": "0",
    "I": "1", "l": "1", "1": "I", "Z": "2", "2": "Z",
    "B": "8", "8": "B", "G": "6", "6": "G", "g": "9",
    "D": "0", "U": "V", "V": "U",
}


def clean(text: str, charset: str | None) -> str:
    text = text.strip()
    if not charset:
        return text
    allowed = set(charset)
    out = []
    for c in text:
        if c in allowed:
            out.append(c)
            continue
        twin = CONFUSABLES.get(c)
        if twin and twin in allowed:
            out.append(twin)
        # else: drop the character — it is not valid in this charset and has no known fix
    return "".join(out)


def run_ddddocr(arr: np.ndarray, charset: str | None) -> str:
    raw = _get_ddd().classification(_encode_png(arr))
    return clean(raw, charset)


def run_tesseract(arr: np.ndarray, charset: str | None, psm: str = "7") -> str:
    cfg = f"--psm {psm}"
    if charset:
        cfg += f" -c tessedit_char_whitelist={charset}"
    raw = pytesseract.image_to_string(arr, config=cfg)
    return clean(raw, charset)


MATH_RE = re.compile(r"^\s*(\d+)\s*([+\-xX*])\s*(\d+)\s*=?\s*\??\s*$")


def try_math(text: str) -> str | None:
    m = MATH_RE.match(text.replace(" ", " "))
    if not m:
        return None
    a, op, b = int(m.group(1)), m.group(2).lower(), int(m.group(3))
    if op in ("x", "*"):
        return str(a * b)
    if op == "+":
        return str(a + b)
    if op == "-":
        return str(a - b)
    return None

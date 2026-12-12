from __future__ import annotations
import base64
import os
import re
from typing import Optional

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from .solve import solve
from .generate import generate_captcha, DEFAULT_CHARSET

API_KEY = os.environ.get("API_KEY", "")
app = FastAPI(title="Private CAPTCHA Solver")

DATA_URL_RE = re.compile(r"^data:image/\w+;base64,")


def check_auth(authorization: Optional[str], x_api_key: Optional[str]):
    if not API_KEY:
        return  # no key configured — open (fine only for strictly local/dev use)
    token = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:]
    token = token or x_api_key
    if token != API_KEY:
        raise HTTPException(status_code=401, detail="Missing or wrong API key.")


def _decode_b64(s: str) -> bytes:
    s = DATA_URL_RE.sub("", s.strip())
    try:
        return base64.b64decode(s, validate=False)
    except Exception:
        raise HTTPException(status_code=400, detail="image_base64 is not valid base64.")


@app.get("/health")
def health():
    return {"ok": True}


# One endpoint, both input styles: multipart file upload (field "image") OR a raw JSON body
# {"image_base64": "..."}. Branches manually on content-type instead of relying on FastAPI's
# automatic multi-shape binding, which is fragile across the two very different request shapes.
@app.post("/api/solve")
async def api_solve(request: Request, authorization: Optional[str] = Header(None), x_api_key: Optional[str] = Header(None)):
    check_auth(authorization, x_api_key)
    ctype = request.headers.get("content-type", "")
    img_bytes = None
    charset = None
    min_len, max_len = 0, 12
    if ctype.startswith("multipart/form-data"):
        form = await request.form()
        file = form.get("image")
        if file is not None:
            img_bytes = await file.read()
        charset = form.get("charset") or charset
        min_len = int(form.get("min_len") or min_len)
        max_len = int(form.get("max_len") or max_len)
    else:
        try:
            data = await request.json()
        except Exception:
            data = {}
        b64 = data.get("image_base64") or data.get("image")
        if b64:
            img_bytes = _decode_b64(b64)
        charset = data.get("charset") or charset
        min_len = int(data.get("min_len") or min_len)
        max_len = int(data.get("max_len") or max_len)

    if not img_bytes:
        raise HTTPException(status_code=400, detail='Provide a file upload field "image" (captcha.png/.jpg) OR JSON {"image_base64": "..."}.')
    try:
        result = solve(img_bytes, charset=charset, min_len=min_len, max_len=max_len)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return JSONResponse(result)


@app.get("/api/sample")
def api_sample(difficulty: str = "medium", length: int = 5,
               authorization: Optional[str] = Header(None), x_api_key: Optional[str] = Header(None)):
    check_auth(authorization, x_api_key)
    if difficulty not in ("easy", "medium", "hard"):
        difficulty = "medium"
    length = max(3, min(10, length))
    text, png = generate_captcha(length=length, difficulty=difficulty)
    return {"text": text, "image_base64": "data:image/png;base64," + base64.b64encode(png).decode()}


class SelfTestBody(BaseModel):
    rounds: int = 30
    difficulty: str = "medium"
    length: int = 5


@app.post("/api/self-test")
def api_self_test(body: SelfTestBody, authorization: Optional[str] = Header(None), x_api_key: Optional[str] = Header(None)):
    check_auth(authorization, x_api_key)
    n = max(1, min(100, body.rounds))
    difficulty = body.difficulty if body.difficulty in ("easy", "medium", "hard") else "medium"
    length = max(3, min(10, body.length))
    exact = 0
    char_ok = 0
    total_chars = 0
    samples = []
    for _ in range(n):
        truth, png = generate_captcha(length=length, difficulty=difficulty)
        r = solve(png)
        guess = (r["text"] or "").upper()
        ok = guess == truth
        if ok:
            exact += 1
        cm = sum(1 for a, b in zip(truth, guess) if a == b)
        char_ok += cm
        total_chars += len(truth)
        samples.append({"text": truth, "guess": guess, "ok": ok})
    return {
        "rounds": n,
        "difficulty": difficulty,
        "exactMatchRate": round(exact / n * 100, 1),
        "charAccuracy": round(char_ok / max(1, total_chars) * 100, 1),
        "samples": samples,
    }

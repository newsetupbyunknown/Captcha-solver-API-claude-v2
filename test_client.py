#!/usr/bin/env python3
"""Quick test client: python3 test_client.py path/to/captcha.png

Set these two values (or pass as env vars API_URL / API_KEY) before running.
"""
import base64
import os
import sys
import json
import urllib.request

API_URL = os.environ.get("API_URL", "http://127.0.0.1:8090")  # change to your deployed URL
API_KEY = os.environ.get("API_KEY", "")  # same value you set on the server


def solve_file(path: str):
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    body = json.dumps({"image_base64": b64}).encode()
    req = urllib.request.Request(
        API_URL.rstrip("/") + "/api/solve",
        data=body,
        headers={"content-type": "application/json", "authorization": f"Bearer {API_KEY}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 test_client.py path/to/captcha.png")
        sys.exit(1)
    result = solve_file(sys.argv[1])
    print(json.dumps(result, indent=2))

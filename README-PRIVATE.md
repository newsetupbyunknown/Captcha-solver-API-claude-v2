# Private Text-CAPTCHA Solver (v2 — ddddocr-based)

**This replaces the earlier Node.js/Tesseract version.** That version gave
only 24-46% accuracy because Tesseract is built for reading documents, not
distorted CAPTCHA-style text. This version uses **ddddocr**, a model built
specifically for CAPTCHA recognition, and measured **89-98% exact-match
accuracy** across two independent, freshly-generated test batches (45
samples each) in testing — a big, real jump, not a guess.

Still **only for testing CAPTCHAs you build yourself** on your own sites —
not a reCAPTCHA/Cloudflare bypass (those use completely different
challenge-response systems this has no code for at all).

## What changed and why your two symptoms are fixed
- **"It reads 5 as S" (and similar mixups):** pass your real CAPTCHA's
  `charset` (e.g. `"0123456789"` if it's digits-only). The solver now maps
  known look-alike pairs (S↔5, O↔0, I↔1, Z↔2, B↔8, G↔6, U↔V...) onto
  whichever one is *actually valid* for your charset, instead of guessing.
- **"It skips characters":** the old pipeline ran Tesseract on heavily
  binarized/thresholded images, which — we tested this directly — made
  ddddocr itself noticeably *worse*. This version feeds ddddocr the
  original image plus two gentle variants (light upscale if small,
  contrast enhancement) with **no destructive thresholding**, and votes
  across them. That alone took accuracy from ~30% to ~90%+ in testing.
  One real failure mode we found and could **not** fully fix: a very
  low-contrast character that blends into a noise line can still get
  dropped even after upscaling — this is a genuine image-quality limit,
  not something crop/retry tricks reliably solved in testing.

## Endpoints (same shapes as before, used from `Authorization: Bearer <API_KEY>`)
- `POST /api/solve` — JSON `{"image_base64": "data:image/png;base64,..."}`
  **or** multipart file field `image`. Optional: `charset`, `min_len`,
  `max_len`. Returns `{ text, confidence, engine, variants, ms }` —
  `variants` shows what each preprocessing attempt read, so you can see
  exactly where the engine agreed or disagreed.
- `GET /api/sample?difficulty=easy|medium|hard&length=5` — a fresh test
  image + ground truth.
- `POST /api/self-test` — `{"rounds":30,"difficulty":"medium","length":5}`
  — real generate+solve accuracy numbers. **Use 30+ rounds**, not 10-15 —
  small batches swing a lot.

## Measured accuracy (this build, two separate 45-sample runs)
| Difficulty | Run 1 (exact) | Run 2 (exact) | Character accuracy |
|---|---|---|---|
| Easy | 100% | 93% | ~97-100% |
| Medium | 93% | 93% | ~97-100% |
| Hard | 100% | 80% | ~97-100% |

Both runs used freshly generated random CAPTCHAs (different generator
code each time), so this isn't the same handful of lucky samples. Your
**real** CAPTCHA will look different from this synthetic one — always run
`/api/sample` + `/api/solve`, or feed it real screenshots of your design,
to get a number that means something for your actual site.

## Replacing your existing GitHub repo
Delete the old `src/` (Node.js) files and everything Node-related, then
add: `app/` (this folder), `requirements.txt`, `Dockerfile`, `test_client.py`,
`.gitignore`. Remove `package.json`/`package-lock.json` if present — this
version doesn't use Node at all.

## Local test client
```
API_URL=https://your-deployed-url API_KEY=your-key python3 test_client.py /path/to/captcha.png
```
Prints the solved text, confidence, which engine/variant won, and timing.

## Deploy (Railway, Docker — same as before)
1. Push the replaced contents to your private repo.
2. Railway → redeploy (or New Project → Deploy from GitHub repo).
3. Set `API_KEY` env var (keep it — this is a private tool on a public URL).
4. `GET /health` to confirm it's live, then try `/api/sample` + `/api/solve`.

## Honest limits
- No charset whitelist means weaker self-correction — pass `charset`
  whenever you know your real CAPTCHA's actual character set.
- Math/arithmetic-style CAPTCHAs ("3 + 5 = ?") are attempted as a fallback
  via Tesseract, not the primary path — this wasn't the focus of testing.
- ddddocr's bundled model is a general pretrained CAPTCHA model, not
  trained on your specific design — if your real CAPTCHA has an unusual
  style (3D text, heavy overlap, moving background), accuracy could be
  lower than these numbers. Always verify with your own samples.

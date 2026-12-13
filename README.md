# ask-free

A tiny, stdlib-only CLI that asks a question through an **ordered
fallback chain** of OpenAI-compatible LLM routes: try route 1, and if it
errors or returns empty content, fall through to route 2, and so on.

By Suraj Singh. Apache-2.0.

## Why

Free and low-cost model routes are individually flaky — rate limits,
renamed models, downtime — but a chain of them is dependable. The chain
is configuration, not code, so reordering or swapping providers never
means editing the tool.

## Quick start

```bash
cp routes.example.json routes.local.json   # edit: your routes, in order
export EXAMPLE_A_API_KEY=...               # keys live in env only
python3 ask_free.py --list                 # labels, models, key presence
python3 ask_free.py "Explain fallback chains in one sentence."
echo "Summarise: ..." | python3 ask_free.py
```

The answer goes to stdout; which route served it (`[via label]`) and any
per-route failures go to stderr, so piping stays clean.

## Route format

```json
[
  {"label": "example-a", "base_url": "https://api.example-a.invalid/v1",
   "api_key_env": "EXAMPLE_A_API_KEY", "model": "example-model-1"}
]
```

Order is priority. Routes whose `api_key_env` is unset are skipped.
Keys are read from the environment, sent only to that route's
`base_url`, and never printed. Keep your real chain in
`routes.local.json` (git-ignored); only placeholder examples belong in
version control. Set `ASK_FREE_CONFIG` to use a different path.

## Behaviour

- Per-route timeout (default 40s, `--timeout`).
- HTTP errors, timeouts, malformed JSON, and empty content all fall
  through to the next route.
- Exit 0 on an answer, 1 if every route fails, 2 on config/prompt errors.

## Tests

```bash
python3 -m pytest tests/ -q
```

See `docs/ARCHITECTURE.md` for the design and its limits.

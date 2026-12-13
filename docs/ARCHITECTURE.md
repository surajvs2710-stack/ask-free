# Architecture

Three layers, one file:

1. **Config (data)** — an ordered JSON list of routes
   (`label`, `base_url`, `api_key_env`, `model`). Validation requires
   all four fields per route.
2. **Selection** — `usable_routes` filters to routes whose key env var
   is set, preserving configured order. Order is the whole policy:
   cheapest/most-preferred first.
3. **Execution** — `ask` walks the usable routes, POSTing an
   OpenAI-compatible `/chat/completions` payload. Any exception or
   empty content falls through to the next route; the first non-empty
   answer wins. Failures are reported to stderr by label and exception
   type only — never with keys or response bodies.

## Deliberate limits

- Sequential, not parallel: a fallback chain optimises for cost and
  simplicity, not latency. Worst case is `timeout x routes`.
- No retries within a route and no backoff: a 429 means "next route",
  which is the correct response for rate-limited free tiers.
- No streaming, no conversation state, no tool calls — one prompt in,
  one answer out. Compose it in shell pipelines instead.

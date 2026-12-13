#!/usr/bin/env python3
"""Ask a question through an ordered fallback chain of LLM routes.

Routes are data, not code: a JSON list of {label, base_url, api_key_env,
model}. Each route is tried in order until one returns non-empty content.
Keys come from the environment only and are never printed.
"""
import argparse, json, os, sys, urllib.error, urllib.request

def load_routes(path):
    with open(path, encoding="utf-8") as fh:
        routes = json.load(fh)
    if not isinstance(routes, list) or not routes:
        raise ValueError("routes file must be a non-empty JSON list")
    for i, route in enumerate(routes):
        for field in ("label", "base_url", "api_key_env", "model"):
            if not route.get(field):
                raise ValueError(f"route {i}: missing {field}")
    return routes

def usable_routes(routes, env=None):
    """Routes whose key env var is set, preserving configured order."""
    env = os.environ if env is None else env
    return [r for r in routes if env.get(r["api_key_env"])]

def extract_content(body):
    try:
        return (body["choices"][0]["message"]["content"] or "").strip()
    except (KeyError, IndexError, TypeError, AttributeError):
        return ""

def ask_route(route, prompt, timeout=40, env=None):
    env = os.environ if env is None else env
    payload = json.dumps({
        "model": route["model"],
        "messages": [{"role": "user", "content": prompt}],
    }).encode()
    req = urllib.request.Request(
        str(route["base_url"]).rstrip("/") + "/chat/completions",
        data=payload,
        headers={"Authorization": f"Bearer {env[route['api_key_env']]}",
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return extract_content(json.loads(resp.read() or b"{}"))

def ask(routes, prompt, timeout=40, env=None, asker=ask_route):
    """Try usable routes in order; return (label, content) or (None, '')."""
    for route in usable_routes(routes, env=env):
        try:
            content = asker(route, prompt, timeout=timeout, env=env)
        except Exception as e:  # HTTP error, timeout, bad JSON: fall through
            print(f"[{route['label']}] failed: {type(e).__name__}", file=sys.stderr)
            continue
        if content:
            return route["label"], content
        print(f"[{route['label']}] empty response", file=sys.stderr)
    return None, ""

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("prompt", nargs="*", help="question text (or pipe via stdin)")
    ap.add_argument("--config", default=os.environ.get("ASK_FREE_CONFIG", "routes.local.json"))
    ap.add_argument("--timeout", type=float, default=40)
    ap.add_argument("--list", action="store_true", help="list routes and key presence, then exit")
    args = ap.parse_args(argv)
    try:
        routes = load_routes(args.config)
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr); return 2
    if args.list:
        for r in routes:
            print(f"{r['label']}\t{r['model']}\tkey={'yes' if os.environ.get(r['api_key_env']) else 'no'}")
        return 0
    prompt = " ".join(args.prompt).strip() or sys.stdin.read().strip()
    if not prompt:
        print("error: empty prompt", file=sys.stderr); return 2
    label, content = ask(routes, prompt, timeout=args.timeout)
    if not content:
        print("error: all routes failed or returned empty", file=sys.stderr); return 1
    print(content)
    print(f"[via {label}]", file=sys.stderr)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

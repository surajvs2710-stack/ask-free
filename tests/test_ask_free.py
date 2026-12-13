import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import ask_free

ROUTES = [
    {"label": "a", "base_url": "https://a.invalid/v1", "api_key_env": "A_KEY", "model": "m1"},
    {"label": "b", "base_url": "https://b.invalid/v1", "api_key_env": "B_KEY", "model": "m2"},
]

def test_usable_preserves_order_and_skips_missing_keys():
    assert [r["label"] for r in ask_free.usable_routes(ROUTES, env={"B_KEY": "x"})] == ["b"]

def test_fallback_until_non_empty():
    calls = []
    def fake(route, prompt, timeout=40, env=None):
        calls.append(route["label"])
        return "" if route["label"] == "a" else "answer"
    label, content = ask_free.ask(ROUTES, "q", env={"A_KEY": "x", "B_KEY": "y"}, asker=fake)
    assert (label, content) == ("b", "answer") and calls == ["a", "b"]

def test_all_fail_returns_none():
    def boom(route, prompt, timeout=40, env=None):
        raise RuntimeError("down")
    assert ask_free.ask(ROUTES, "q", env={"A_KEY": "x", "B_KEY": "y"}, asker=boom) == (None, "")

def test_extract_content():
    assert ask_free.extract_content({"choices": [{"message": {"content": " hi "}}]}) == "hi"
    assert ask_free.extract_content({}) == ""

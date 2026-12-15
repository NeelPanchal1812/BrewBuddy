"""LLM wrapper: real Anthropic call when ANTHROPIC_API_KEY is set, otherwise a labelled dry run."""
import json, math, os, time
from pathlib import Path

DATA = Path(__file__).parent / "data"
DEFAULTS = {
    "model": "claude-haiku-5-5",
    "price_in_per_mtok": 1.0,    # USD per million input tokens. EDIT to match your model's current pricing.
    "price_out_per_mtok": 5.0,   # USD per million output tokens. EDIT likewise.
    "max_tokens": 220, "top_k": 3, "min_score": 0.10,
    "cache_enabled": True, "force_dry_run": False,
}

def load_settings() -> dict:
    p = DATA / "settings.json"
    return {**DEFAULTS, **(json.loads(p.read_text()) if p.exists() else {})}

def save_settings(s: dict) -> dict:
    merged = {**load_settings(), **{k: v for k, v in s.items() if k in DEFAULTS}}
    (DATA / "settings.json").write_text(json.dumps(merged, indent=2))
    return merged

def is_live(s: dict | None = None) -> bool:
    s = s or load_settings()
    return bool(os.getenv("ANTHROPIC_API_KEY")) and not s["force_dry_run"]

def cost_usd(inp: int, out: int, s: dict | None = None) -> float:
    s = s or load_settings()
    return inp * s["price_in_per_mtok"] / 1e6 + out * s["price_out_per_mtok"] / 1e6

def complete(system: str, user: str, max_tokens: int, s: dict, mock_text: str = "") -> dict:
    """Returns text, input_tokens, output_tokens, latency_ms, measured (True only for real API usage)."""
    t0 = time.perf_counter()
    if is_live(s):
        import anthropic
        r = anthropic.Anthropic().messages.create(
            model=s["model"], max_tokens=max_tokens, system=system,
            messages=[{"role": "user", "content": user}])
        return {"text": "".join(b.text for b in r.content if b.type == "text"),
                "input_tokens": r.usage.input_tokens, "output_tokens": r.usage.output_tokens,
                "latency_ms": (time.perf_counter() - t0) * 1000, "measured": True}
    est = lambda t: max(1, math.ceil(len(t) / 4))   # rough estimate: ~4 characters per token
    return {"text": mock_text, "input_tokens": est(system + user), "output_tokens": est(mock_text),
            "latency_ms": (time.perf_counter() - t0) * 1000, "measured": False}

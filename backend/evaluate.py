"""Runs the 15-question test on the baseline and the improved pipeline and saves real measurements."""
import json, re, time
from pathlib import Path
import assistant, baseline
from llm import cost_usd, is_live, load_settings

DATA = Path(__file__).parent / "data"

def quality(text: str, must: list[str]) -> float:
    return sum(bool(re.search(p, text, re.I)) for p in must) / len(must)

def side(r: dict, must: list[str], s: dict) -> dict:
    inp, out = r["input_tokens"], r["output_tokens"]
    return {"text": r["text"], "input_tokens": inp, "output_tokens": out,
            "cost_usd": r.get("cost_usd", cost_usd(inp, out, s)), "latency_ms": round(r["latency_ms"], 1),
            "llm_called": r.get("llm_called", True), "quality": quality(r["text"], must)}

def summarize(rows: list[dict]) -> dict:
    def agg(k):
        v = [r[k] for r in rows]
        return {"input_tokens": sum(x["input_tokens"] for x in v), "output_tokens": sum(x["output_tokens"] for x in v),
                "cost_usd": sum(x["cost_usd"] for x in v), "avg_latency_ms": sum(x["latency_ms"] for x in v) / len(v),
                "llm_calls": sum(x["llm_called"] for x in v), "avg_quality": sum(x["quality"] for x in v) / len(v)}
    b, i = agg("baseline"), agg("improved")
    red = lambda a, c: round((1 - c / a) * 100, 1) if a else 0.0
    return {"baseline": b, "improved": i, "reduction_pct": {
        "input_tokens": red(b["input_tokens"], i["input_tokens"]), "output_tokens": red(b["output_tokens"], i["output_tokens"]),
        "cost": red(b["cost_usd"], i["cost_usd"]), "latency": red(b["avg_latency_ms"], i["avg_latency_ms"])},
        "retrieval_hit_rate": sum(r["retrieval_ok"] for r in rows) / len(rows),
        "route_accuracy": sum(r["route_ok"] for r in rows) / len(rows)}

def run_eval() -> dict:
    s = load_settings(); assistant.clear_cache(); rows = []
    for q in json.loads((DATA / "eval_questions.json").read_text()):
        imp = assistant.answer(q["q"], use_cache=False)
        base = baseline.answer(q["q"])
        ids = [k["id"] for k in imp["kb"]]
        rows.append({"id": q["id"], "question": q["q"], "expected_route": q["route"], "route": imp["route"],
                     "route_ok": imp["route"] == q["route"], "expect_kb": q["expect_kb"], "retrieved": ids,
                     "retrieval_ok": all(e in ids for e in q["expect_kb"]),
                     "baseline": side(base, q["must"], s), "improved": side(imp, q["must"], s)})
    res = {"ran_at": time.strftime("%Y-%m-%d %H:%M:%S"), "live": is_live(s), "model": s["model"],
           "rows": rows, "summary": summarize(rows)}
    (DATA / "eval_results.json").write_text(json.dumps(res, indent=2))
    return res

if __name__ == "__main__":
    r = run_eval(); print(json.dumps(r["summary"], indent=2))

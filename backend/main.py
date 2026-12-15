import json, time
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import assistant, baseline
from evaluate import run_eval
from llm import cost_usd, is_live, load_settings, save_settings
from retrieval import KB

DATA = Path(__file__).parent / "data"
app = FastAPI(title="Brew Buddy API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

class Chat(BaseModel):
    question: str
    mode: str = "improved"   # "improved" | "baseline"

def _log(entry: dict):
    with open(DATA / "logs.jsonl", "a") as f: f.write(json.dumps(entry) + "\n")

def _logs() -> list[dict]:
    p = DATA / "logs.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []

def _eval():
    p = DATA / "eval_results.json"
    return json.loads(p.read_text()) if p.exists() else None

@app.post("/api/chat")
def chat(body: Chat):
    if body.mode == "baseline":
        s = load_settings(); r = baseline.answer(body.question)
        res = {"text": r["text"], "route": "baseline_llm", "kb": [], "input_tokens": r["input_tokens"], "output_tokens": r["output_tokens"],
               "cost_usd": cost_usd(r["input_tokens"], r["output_tokens"], s), "latency_ms": r["latency_ms"], "llm_called": True,
               "measured": r.get("measured", True), "handover": False, "cache_hit": False}
    else:
        res = assistant.answer(body.question)
    res["live"] = is_live(); res["mode"] = body.mode
    _log({"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "question": body.question, **{k: v for k, v in res.items() if k != "text"}})
    return res

@app.get("/api/kb")
def kb(): return KB

@app.get("/api/settings")
def get_settings(): return {**load_settings(), "live": is_live()}

@app.put("/api/settings")
def put_settings(body: dict):
    s = save_settings(body); assistant.clear_cache(); return {**s, "live": is_live(s)}

@app.post("/api/eval/run")
def eval_run(): return run_eval()

@app.get("/api/eval")
def eval_get(): return _eval()

@app.get("/api/overview")
def overview():
    logs, ev = _logs(), _eval()
    n = len(logs)
    return {"live": is_live(), "model": load_settings()["model"], "eval": ev["summary"] if ev else None,
            "live_chat": {"conversations": n, "llm_calls": sum(l["llm_called"] for l in logs),
                          "handovers": sum(l.get("handover", False) for l in logs),
                          "cost_usd": sum(l["cost_usd"] for l in logs),
                          "avg_latency_ms": (sum(l["latency_ms"] for l in logs) / n) if n else 0,
                          "routes": {r: sum(l["route"] == r for l in logs) for r in {l["route"] for l in logs}}},
            "recent": logs[-8:][::-1]}

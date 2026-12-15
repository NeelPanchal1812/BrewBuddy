"""Improved pipeline: route -> (fixed reply | retrieve top-k -> short prompt -> LLM). Fixed replies make zero LLM calls."""
import re, time
from llm import complete, cost_usd, load_settings
from retrieval import retrieve

SYSTEM = ("You are Brew Buddy, Daily Brew's support assistant. Answer in at most 3 short sentences using only the "
          "context. If the context does not contain the answer, say you don't know.")

ORDER_RE = re.compile(r"(where('s| is)|track|status of|check)\b.*\b(my )?(order|parcel|package|delivery)\b|\border (status|tracking|number)\b", re.I)
MED_RE = re.compile(r"pregnan|breast ?feed|nursing|medicat|medicine|prescription|doctor|blood pressure|hypertension|heart|diabet|anxiety|insomnia|ulcer|epilep|symptom|health condition|safe for (me|my)", re.I)

HANDOVER = ("I can't see live order details, so I'm passing this to our support team. Please share your order ID and the "
            "email used at checkout, and they'll check the status for you.")
UNKNOWN = ("I'm sorry, I don't have a reliable answer for that and I'd rather not guess. I'm connecting you with our "
           "support team, who can help.")
MEDICAL = ("I can't give medical advice, so please check with your doctor or pharmacist, especially if you're pregnant, "
           "nursing, have a heart or blood-pressure condition or take medication. For reference, a Classic can has about "
           "80 mg of caffeine and a Hazelnut can about 75 mg.")
NUT_NOTE = " Also, Hazelnut Cold Brew uses a hazelnut-derived flavour and is not suitable for nut allergies."

_cache: dict[str, dict] = {}

def clear_cache(): _cache.clear()

def _result(text, route, kb, t0, **kw):
    base = dict(text=text, route=route, kb=kb, input_tokens=0, output_tokens=0, cost_usd=0.0, llm_called=False,
                measured=True, handover=False, cache_hit=False, latency_ms=(time.perf_counter() - t0) * 1000)
    return {**base, **kw}

def answer(question: str, use_cache: bool = True) -> dict:
    t0, s = time.perf_counter(), load_settings()
    key = " ".join(question.lower().split())
    if use_cache and s["cache_enabled"] and key in _cache:
        return {**_cache[key], "cache_hit": True, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0,
                "llm_called": False, "latency_ms": (time.perf_counter() - t0) * 1000}
    if MED_RE.search(question):
        text = MEDICAL + (NUT_NOTE if re.search(r"allerg|nut", question, re.I) else "")
        return _result(text, "medical", [{"id": "kb-013", "title": "Health and medical questions", "score": None}], t0)
    if ORDER_RE.search(question):
        return _result(HANDOVER, "order_handover", [{"id": "kb-014", "title": "Order tracking and order status", "score": None}], t0, handover=True)
    hits = retrieve(question, s["top_k"])
    if not hits or hits[0]["score"] < s["min_score"]:
        return _result(UNKNOWN, "unknown", [{k: h[k] for k in ("id", "title", "score")} for h in hits[:1]], t0, handover=True)
    ctx = "\n".join(f"[{h['id']}] {h['text']}" for h in hits)
    r = complete(SYSTEM, f"Context:\n{ctx}\n\nQuestion: {question}", s["max_tokens"], s, mock_text=hits[0]["text"])
    out = _result(r["text"], "llm", [{k: h[k] for k in ("id", "title", "score")} for h in hits], t0,
                  input_tokens=r["input_tokens"], output_tokens=r["output_tokens"],
                  cost_usd=cost_usd(r["input_tokens"], r["output_tokens"], s), llm_called=True, measured=r["measured"])
    out["latency_ms"] = (time.perf_counter() - t0) * 1000
    if s["cache_enabled"]: _cache[key] = out
    return out

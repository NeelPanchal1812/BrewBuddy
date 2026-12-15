"""
STAND-IN for the provided baseline.py. REPLACE this file with your original and do not edit it afterwards.

What this stand-in does (the usual naive approach): no routing, no retrieval. It pastes the ENTIRE
knowledge base into every prompt, uses a long system prompt and a large max_tokens.

Contract expected by evaluate.py: answer(question) -> dict with keys
text, input_tokens, output_tokens, latency_ms (and optionally measured).
If your original has a different interface, adapt it in evaluate.py, not here.
"""
from llm import complete, load_settings
from retrieval import KB, retrieve

SYSTEM = (
    "You are Brew Buddy, a friendly, warm and highly professional customer support assistant for Daily Brew, "
    "a premium cold brew coffee brand. Always be polite and thorough. Use the knowledge base below to answer the "
    "customer's question as completely as you can. If an answer is not in the knowledge base, say so politely. "
    "Never give medical advice. If the customer asks about an order, help them as best you can."
)

def answer(question: str) -> dict:
    s = load_settings()
    kb_dump = "\n\n".join(f"[{e['id']}] {e['title']}\n{e['text']}" for e in KB)
    user = f"Knowledge base:\n{kb_dump}\n\nCustomer question: {question}"
    return complete(SYSTEM, user, 1024, s, mock_text=retrieve(question, 1)[0]["text"])

import json
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

KB = json.loads((Path(__file__).parent / "data" / "kb.json").read_text())
_vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
_mat = _vec.fit_transform([f"{e['title']} {e['title']} {e['text']} {e['keywords']}" for e in KB])

def retrieve(question: str, k: int = 3) -> list[dict]:
    sims = cosine_similarity(_vec.transform([question]), _mat)[0]
    order = sims.argsort()[::-1][:k]
    return [{"id": KB[i]["id"], "title": KB[i]["title"], "text": KB[i]["text"], "score": round(float(sims[i]), 4)} for i in order]

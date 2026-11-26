import re
from collections import Counter
from typing import List, Dict, Any, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

STOP = {
    "the","a","an","and","or","but","is","are","was","were","be","been","being",
    "of","to","in","on","for","by","with","as","at","from","that","this","it",
    "its","their","his","her","they","he","she","we","you","i","has","have","had",
    "will","would","can","could","may","might","must","should","not","no"
}
NEGATIONS = {"not","never","no","without","failed","didn't","doesn't","cannot","can't"}
OPPOSITES = [
    ({"increased","rose","grew","higher"}, {"decreased","fell","declined","lower"}),
    ({"approved","accepted","authorized"}, {"rejected","denied","refused"}),
    ({"completed","finished"}, {"incomplete","unfinished","pending"}),
    ({"true","confirmed"}, {"false","unconfirmed","denied"}),
    ({"present","available"}, {"absent","unavailable","missing"}),
]

def clean_text(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()

def split_sentences(text: str) -> List[str]:
    # Conservative sentence splitting suitable for an explainable baseline.
    chunks = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])|\n+", text)
    out = []
    for c in chunks:
        c = clean_text(c)
        if 5 <= len(c.split()) <= 65 and len(c) >= 35:
            out.append(c)
    return out

def extract_claims(documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    claims = []
    for doc in documents:
        for item in doc["pages"]:
            for sentence in split_sentences(item["text"]):
                words = re.findall(r"\b[\w'-]+\b", sentence)
                if len(words) < 6:
                    continue
                # Exclude obvious headings and fragments.
                if sentence.endswith(":"):
                    continue
                claims.append({
                    "id": f"c{len(claims)+1}",
                    "document_id": doc["id"],
                    "document": doc["name"],
                    "location": item["location"],
                    "text": sentence,
                    "word_count": len(words)
                })
    return claims

def content_tokens(text: str):
    return [w.lower() for w in re.findall(r"[A-Za-z0-9'-]+", text)
            if w.lower() not in STOP and len(w) > 2]

def values(text: str):
    # Dates, years, percentages, currency and standalone quantities.
    return set(re.findall(
        r"\b(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}|(?:₹|\$|€)\s?\d[\d,]*(?:\.\d+)?|\d[\d,]*(?:\.\d+)?\s?%)\b",
        text
    ))

def has_negation(text: str):
    toks = set(content_tokens(text))
    raw = set(re.findall(r"[a-z']+", text.lower()))
    return bool(raw & NEGATIONS)

def conflict_reason(a: str, b: str) -> Tuple[bool, str]:
    va, vb = values(a), values(b)
    if va and vb and va.isdisjoint(vb):
        return True, f"Different explicit values: {', '.join(sorted(va))} vs {', '.join(sorted(vb))}"

    na, nb = has_negation(a), has_negation(b)
    if na != nb:
        return True, "One claim contains an explicit negation while the other does not"

    ta, tb = set(content_tokens(a)), set(content_tokens(b))
    for left, right in OPPOSITES:
        if (ta & left and tb & right) or (ta & right and tb & left):
            return True, "Opposing factual terms detected"

    return False, ""

def analyze_claims(claims: List[Dict[str, Any]], threshold: float = 0.20):
    if len(claims) < 2:
        return [], []
    corpus = [c["text"] for c in claims]
    matrix = TfidfVectorizer(ngram_range=(1,2), stop_words="english").fit_transform(corpus)
    sims = cosine_similarity(matrix)
    contradictions, related = [], []
    for i in range(len(claims)):
        for j in range(i+1, len(claims)):
            a, b = claims[i], claims[j]
            if a["document_id"] == b["document_id"]:
                continue
            sim = float(sims[i, j])
            if sim < threshold:
                continue
            related.append({
                "source": a["id"], "target": b["id"], "similarity": round(sim, 3),
                "relation": "related"
            })
            conflict, reason = conflict_reason(a["text"], b["text"])
            if conflict:
                # Similarity and explicit conflict evidence form a transparent heuristic score.
                score = min(0.98, 0.50 + sim * 0.40 + 0.08)
                contradictions.append({
                    "id": f"x{len(contradictions)+1}",
                    "claim_a": a, "claim_b": b,
                    "similarity": round(sim, 3),
                    "confidence": round(score, 2),
                    "reason": reason,
                    "severity": "High" if score >= 0.75 else "Medium"
                })
    return contradictions, related

def make_graph(claims, contradictions, related):
    nodes = []
    for c in claims:
        nodes.append({
            "id": c["id"], "label": c["text"][:62] + ("…" if len(c["text"]) > 62 else ""),
            "type": "claim", "document": c["document"], "location": c["location"]
        })
    edges = []
    for r in related:
        edges.append({"from": r["source"], "to": r["target"], "label": "related", "type": "related"})
    for x in contradictions:
        edges.append({"from": x["claim_a"]["id"], "to": x["claim_b"]["id"],
                      "label": "contradicts", "type": "contradiction"})
    return {"nodes": nodes, "edges": edges}

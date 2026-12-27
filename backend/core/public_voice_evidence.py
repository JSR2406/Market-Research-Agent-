"""Small curated public document index for the public voice advisor.

Never opens the private evidence database or accepts user-uploaded documents.
Corpus entries contain short verbatim passages from publicly available official
sources and editorial retrieval keywords. Keywords are not an answer.
"""
import json
from pathlib import Path

from backend.core.corrective_rag import answer, terms
from backend.core.portfolio_retrieval import Index

_CORPUS = Path(__file__).resolve().parents[1] / "data" / "voice_evidence.json"
_OWNER = "public-voice-corpus"
# Require at least two meaningful terms and high query coverage. A generic
# request ("help my shop") must not receive a seemingly relevant quotation.
_GENERAL = {"help", "my", "your", "me", "we", "our", "shop", "business", "tell", "about", "want", "need"}
def retrieve_public_voice_evidence(question: str) -> list[dict]:
    if len(terms(question) - _GENERAL) < 2:
        return []
    rows = json.loads(_CORPUS.read_text(encoding="utf-8"))
    sources = {row["id"]: row for row in rows}
    db = Index(":memory:")
    try:
        for row in rows:
            db.put(_OWNER, row["id"], 1, " ".join((row["title"], row["keywords"], row["quote"])))
        result = answer(db, _OWNER, question, max_attempts=1, min_coverage=0.75)
        # Never expose index keywords as evidence, or quote an unapproved doc.
        selected = []
        for hit in result["evidence"]:
            row = sources[hit["document"]]
            overlap = (terms(question) - _GENERAL) & terms(row["keywords"] + " " + row["quote"])
            if len(overlap) >= 2:
                selected.append({"title": row["title"], "url": row["url"], "quote": row["quote"]})
        return selected[:2]
    finally:
        db.close()

def format_public_evidence(rows: list[dict]) -> str:
    excerpts = "\n\n".join(f'{row["title"]}: “{row["quote"]}”\nSource: {row["url"]}' for row in rows)
    return "The language model is unavailable. Retrieved public source excerpts only, not a generated recommendation:\n\n" + excerpts

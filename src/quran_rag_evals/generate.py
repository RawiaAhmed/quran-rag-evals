"""Answer questions two ways: with retrieved verses (rag) and from the model's memory (closed_book)."""

from __future__ import annotations

from .citations import parse_claim
from .llm import chat

# Asked for citations inline ("... [2:153]"), the model often left them out. So the schema makes it pick at least
# one well-formed reference before writing each claim. It can still pick a wrong or non-existent verse.
CLAIM = {
    "type": "object",
    "properties": {
        "verses": {"type": "array", "items": {"type": "string", "pattern": "^[0-9]{1,3}:[0-9]{1,3}$"}, "minItems": 1, "maxItems": 5},
        "text": {"type": "string"},
    },
    "required": ["verses", "text"],
}


def _reply(found: bool, claims: dict) -> dict:
    return {"type": "object", "properties": {"found": {"const": found}, "claims": {"type": "array", "items": CLAIM, **claims}},
            "required": ["found", "claims"]}


# Either an answer with 1-3 claims or a refusal with none. Without this the model sometimes said "found" and gave nothing.
SCHEMA = {"anyOf": [_reply(True, {"minItems": 1, "maxItems": 3}), _reply(False, {"maxItems": 0})]}

RAG_SYSTEM = """You answer questions about the Quran using only the verses you are given.

Rules:
- Use only what the verses say. Do not add facts, names or numbers from your own knowledge.
- Answer with 1 to 3 claims. For each claim, first list the verses it comes from, as they are numbered in the list, like "2:153".
- Then write the claim: one short sentence in the language of the question, in your own words.
- If the verses do not answer the question, set "found" to false and leave "claims" empty."""

CLOSED_BOOK_SYSTEM = """You answer questions about the Quran from memory.

Rules:
- Answer with 1 to 3 claims. For each claim, first list the verses it comes from, as surah number and verse number, like "2:153".
- Then write the claim: one short sentence in the language of the question, in your own words.
- If the Quran does not answer the question, set "found" to false and leave "claims" empty."""


def format_context(verse_ids: list[str], verses: dict[str, dict], lang: str) -> str:
    """One verse per line. Arabic questions also get the diacritic-free Arabic text."""
    lines = []
    for vid in verse_ids:
        v = verses[vid]
        arabic = f"{v['text_ar_plain']} | " if lang == "ar" else ""
        lines.append(f"[{vid}] {arabic}{v['text_en']}")
    return "\n".join(lines)


def answer(question: dict, context_ids: list[str] | None, verses: dict[str, dict]) -> dict:
    """{"found": bool, "claims": [{"text", "refs"}]}"""
    if context_ids is None:
        reply = chat(CLOSED_BOOK_SYSTEM, f"Question: {question['text']}", SCHEMA)
    else:
        context = format_context(context_ids, verses, question["lang"])
        reply = chat(RAG_SYSTEM, f"Verses:\n{context}\n\nQuestion: {question['text']}", SCHEMA)
    return {"found": reply["found"], "claims": [parse_claim(c["text"], c["verses"]) for c in reply["claims"]]}

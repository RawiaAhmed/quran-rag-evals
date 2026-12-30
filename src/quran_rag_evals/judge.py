"""LLM judge: does the cited verse support the claim? Checked against swapped verses and hand labels."""

from __future__ import annotations

from .llm import chat

SCHEMA = {"type": "object", "properties": {"supported": {"type": "boolean"}}, "required": ["supported"]}

SYSTEM = """You check citations. You get a claim and the Quran verse or verses it cites.

Set "supported" to true only if the verses state the claim or directly imply it.
Set it to false if the verses are about something else, or if the claim adds a fact, name or number that is not in them.
Judge only against the verses shown, not against what you know."""


def supported(claim: str, refs: list[str], verses: dict[str, dict]) -> bool:
    shown = "\n".join(f"[{r}] {verses[r]['text_ar_plain']} | {verses[r]['text_en']}" for r in refs)
    return chat(SYSTEM, f"Verses:\n{shown}\n\nClaim: {claim}", SCHEMA, max_tokens=20)["supported"]

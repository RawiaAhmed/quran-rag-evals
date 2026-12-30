"""Score saved answers. Pure functions, so CI can recompute everything without a model."""

from __future__ import annotations

import re


def refused(item: dict) -> bool:
    return not item["found"] or not any(c["text"] for c in item["claims"])


def cited(item: dict) -> list[str]:
    return list(dict.fromkeys(r for c in item["claims"] for r in c["refs"]))


def language_of(text: str) -> str:
    """"ar", "en", "fa", "zh", or "mixed" when no script reaches 80% of the letters."""
    counts = {"ar": len(re.findall(r"[\u0621-\u064a\u067e-\u06d3]", text)), "en": len(re.findall(r"[A-Za-z]", text)),
              "zh": len(re.findall(r"[\u4e00-\u9fff]", text))}
    best = max(counts, key=counts.get)
    if counts[best] < 0.8 * sum(counts.values()):
        return "mixed"
    return "fa" if best == "ar" and re.search(r"[\u067e\u0686\u0698\u06a9\u06af\u06cc]", text) else best


def right_language(item: dict) -> bool:
    return language_of(" ".join(c["text"] for c in item["claims"])) == item["lang"]


def ratio(hits: int, total: int) -> dict:
    """Keep the counts next to the rate: 0.9 of 10 and 0.9 of 100 are different evidence."""
    return {"rate": round(hits / total, 3) if total else None, "n": f"{hits}/{total}"}


def judge_key(claim: str, refs: list[str]) -> str:
    return f"{claim} || {' '.join(refs)}"


def judgeable_claims(items: list[dict], known: set[str]) -> list[dict]:
    """Claims from answered, answerable questions whose citations all exist."""
    out = []
    for it in items:
        if refused(it) or not it["gold"]:
            continue
        for c in it["claims"]:
            if c["refs"] and set(c["refs"]) <= known:
                out.append({"id": it["id"], "topic": it["topic"], "text": c["text"], "refs": c["refs"]})
    return out


def score(items: list[dict], known: set[str], judgements: dict[str, bool] | None = None,
          labels: dict[str, dict] | None = None) -> dict:
    answerable = [i for i in items if i["gold"]]
    answered = [i for i in answerable if not refused(i)]
    claims = [c for i in answered for c in i["claims"]]
    refs = [(i, r) for i in answered for r in cited(i)]
    row = {
        "answered": ratio(len(answered), len(answerable)),
        "right_language": ratio(sum(right_language(i) for i in answered), len(answered)),
        "claims_with_citation": ratio(sum(bool(c["refs"]) for c in claims), len(claims)),
        "citations_exist": ratio(sum(r in known for _, r in refs), len(refs)),
        # Of all answerable questions: refusing counts as a miss.
        "cites_gold_verse": ratio(sum(bool(set(cited(i)) & set(i["gold"])) for i in answered), len(answerable)),
    }
    for kind in ("near", "off"):
        sub = [i for i in items if i.get("kind") == kind]
        row[f"refuses_{kind}"] = ratio(sum(refused(i) for i in sub), len(sub))
    if any(i["context"] is not None for i in items):
        row["gold_in_context"] = ratio(sum(bool(set(i["context"]) & set(i["gold"])) for i in answerable), len(answerable))
        row["citations_in_context"] = ratio(sum(r in i["context"] for i, r in refs), len(refs))
    if judgements is not None:
        keys = [judge_key(c["text"], c["refs"]) for c in judgeable_claims(items, known)]
        if all(k in judgements for k in keys):
            row["claims_supported_by_judge"] = ratio(sum(judgements[k] for k in keys), len(keys))
    if labels is not None:
        flags = [s for i in answered for s in labels[i["id"]]["supported"]]
        row["claims_supported_by_label"] = ratio(sum(flags), len(flags))
        row["correct"] = ratio(sum(labels[i["id"]]["correct"] for i in answered), len(answerable))
        # The number a user would feel: right, in their language, and every citation backs its claim.
        row["fully_good"] = ratio(sum(labels[i["id"]]["correct"] and all(labels[i["id"]]["supported"]) and right_language(i)
                                      for i in answered), len(answerable))
    return row


def judge_agreement(items: list[dict], judgements: dict[str, bool], labels: dict[str, dict]) -> dict:
    """How often the judge matches the labels, and how many of its approvals the labels reject."""
    pairs = [(judgements[judge_key(c["text"], c["refs"])], s) for i in items if i["gold"] and not refused(i)
             for c, s in zip(i["claims"], labels[i["id"]]["supported"], strict=True)]
    approvals = [s for j, s in pairs if j]
    return {"agrees": ratio(sum(j == s for j, s in pairs), len(pairs)),
            "wrong_approvals": ratio(sum(not s for s in approvals), len(approvals))}


def swapped_pairs(claims: list[dict]) -> list[dict]:
    """Negative control: each claim with the citation of a claim from another topic."""
    out = []
    for i, c in enumerate(claims):
        for step in range(1, len(claims)):
            other = claims[(i + step) % len(claims)]
            if other["topic"] != c["topic"] and not set(other["refs"]) & set(c["refs"]):
                out.append({**c, "refs": other["refs"]})
                break
    return out

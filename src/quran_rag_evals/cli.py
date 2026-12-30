"""Stages: retrieve -> generate -> judge -> report. Every stage resumes where it stopped."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from . import generate, judge, retrieve
from .citations import KNOWN_VERSES
from .llm import MODEL, NUM_CTX
from .metrics import judge_agreement, judge_key, judgeable_claims, score, swapped_pairs

CONTEXTS, ANSWERS = Path("results/contexts.json"), Path("results/answers.json")
JUDGEMENTS, REPORT = Path("results/judgements.json"), Path("results/report.json")
LABELS = Path("results/labels.json")
MODES = ["rag", "closed_book"]


def read_jsonl(path: str) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def load_questions() -> list[dict]:
    return read_jsonl("questions.jsonl") + [{**q, "gold": []} for q in read_jsonl("unanswerable.jsonl")]


def fingerprint() -> str:
    """Changes whenever the prompts, questions or generation settings change."""
    parts = [generate.RAG_SYSTEM, generate.CLOSED_BOOK_SYSTEM, json.dumps(generate.SCHEMA), judge.SYSTEM,
             str(retrieve.TOP_WINDOWS), str(NUM_CTX),
             Path("questions.jsonl").read_text(encoding="utf-8"), Path("unanswerable.jsonl").read_text(encoding="utf-8")]
    return hashlib.sha256("\x00".join(parts).encode()).hexdigest()[:16]


def load(path: Path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def save(data, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def load_verses() -> dict[str, dict]:
    from arabic_embed_bench.bench import load_verses as load_all

    return {v["id"]: v for v in load_all(Path("data"))}


def run_retrieve() -> None:
    save(retrieve.retrieve(load_questions(), list(load_verses().values()), Path("cache")), CONTEXTS)


def run_generate(mode: str) -> None:
    data = load(ANSWERS, {})
    if data.get("fingerprint") != fingerprint() or data.get("model") != MODEL:
        data = {"model": MODEL, "fingerprint": fingerprint(), "items": {m: {} for m in MODES}}
    contexts, verses = load(CONTEXTS, {}), load_verses()
    for q in load_questions():
        if q["id"] in data["items"][mode]:
            continue
        context = contexts[q["id"]] if mode == "rag" else None
        reply = generate.answer(q, context, verses)
        data["items"][mode][q["id"]] = {**q, "context": context, **reply}
        save(data, ANSWERS)
        print(f"{mode} {q['id']}: {reply['claims'] if reply['found'] else '(refused)'}", flush=True)


def items_by_mode() -> dict[str, list[dict]]:
    return {mode: list(items.values()) for mode, items in load(ANSWERS, {})["items"].items()}


def run_judge() -> None:
    verses, done = load_verses(), load(JUDGEMENTS, {})
    by_mode = {m: judgeable_claims(items, KNOWN_VERSES) for m, items in items_by_mode().items()}
    for c in by_mode["rag"] + swapped_pairs(by_mode["rag"]) + by_mode["closed_book"]:
        key = judge_key(c["text"], c["refs"])
        if key not in done:
            done[key] = judge.supported(c["text"], c["refs"], verses)
            save(done, JUDGEMENTS)


def build_report() -> dict:
    answers, judgements, labels = load(ANSWERS, {}), load(JUDGEMENTS, {}), load(LABELS, {})
    report: dict = {"model": answers["model"], "fingerprint": answers["fingerprint"], "modes": {}}
    for mode, items in items_by_mode().items():
        report["modes"][mode] = {"all": score(items, KNOWN_VERSES, judgements, labels.get(mode))}
        for lang in ("ar", "en"):
            report["modes"][mode][lang] = score([i for i in items if i["lang"] == lang], KNOWN_VERSES, judgements,
                                                 labels.get(mode))
    swapped = [judge_key(c["text"], c["refs"]) for c in swapped_pairs(judgeable_claims(items_by_mode()["rag"], KNOWN_VERSES))]
    judged = [judgements[k] for k in swapped if k in judgements]
    report["judge_rejects_swapped"] = f"{sum(not j for j in judged)}/{len(judged)}"
    if labels:
        report["judge_vs_labels"] = {m: judge_agreement(items, judgements, labels[m]) for m, items in items_by_mode().items()}
    return report


def markdown(report: dict) -> str:
    cols = [(m, s) for m in report["modes"] for s in ("ar", "en", "all")]
    lines = ["| metric | " + " | ".join(f"{m} {s}" for m, s in cols) + " |", "|---" * (len(cols) + 1) + "|"]
    names = list(dict.fromkeys(k for m in report["modes"].values() for k in m["all"]))
    for name in names:
        cells = []
        for m, s in cols:
            v = report["modes"][m][s].get(name)
            cells.append("–" if not v or v["rate"] is None else f"{v['rate']:.2f} ({v['n']})")
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + f"\n\njudge rejects swapped citations: {report['judge_rejects_swapped']}\njudge vs labels: {report.get('judge_vs_labels')}"


def main() -> None:
    parser = argparse.ArgumentParser(prog="quran-rag-evals")
    parser.add_argument("stage", choices=["retrieve", "generate", "judge", "report"])
    parser.add_argument("--mode", choices=MODES, help="generate only one mode")
    args = parser.parse_args()
    if args.stage == "retrieve":
        run_retrieve()
    elif args.stage == "generate":
        for mode in [args.mode] if args.mode else MODES:
            run_generate(mode)
    elif args.stage == "judge":
        run_judge()
    else:
        report = build_report()
        save(report, REPORT)
        print(markdown(report))


if __name__ == "__main__":
    main()

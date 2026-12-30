"""Day 4's practical setup: hybrid top 20, small cross-encoder, keep the best 5 windows."""

from __future__ import annotations

from pathlib import Path

from quran_dataset.chunk import by_window

TOP_WINDOWS = 5


def retrieve(questions: list[dict], verses: list[dict], cache: Path) -> dict[str, list[str]]:
    """Verse ids given to the model for each question, best window first."""
    from arabic_embed_bench.bench import _device
    from quran_hybrid.bench import retrieve_all
    from quran_hybrid.fusion import rrf
    from quran_rerank.bench import POOLS, passage_texts
    from quran_rerank.rerank import RERANKERS, CrossEncoderRanker

    chunks = by_window(verses)
    texts = passage_texts(chunks)
    runs = retrieve_all(questions, chunks, cache)
    ranker = CrossEncoderRanker(next(r for r in RERANKERS if r.name == "mmarco-minilm"), _device())
    out = {}
    for i, q in enumerate(questions):
        pool = rrf([runs[r][i] for r in POOLS["hybrid"]], limit=20)
        ranked, _ = ranker.rerank(q["text"], pool, texts[q["lang"]])
        ids = [vid for c in ranked[:TOP_WINDOWS] for vid in chunks[c]["verse_ids"]]
        out[q["id"]] = list(dict.fromkeys(ids))  # windows overlap by one verse
    return out

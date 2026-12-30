# quran-rag-evals

[![CI](https://github.com/RawiaAhmed/quran-rag-evals/actions/workflows/ci.yml/badge.svg)](https://github.com/RawiaAhmed/quran-rag-evals/actions/workflows/ci.yml)

Can you trust the answers of a small, free, local model about the Quran? This repo tests one (Qwen 2.5 7B on a laptop) with 70 questions in Arabic and English, once with retrieved verses and once from memory.

**Retrieval doubles the answers you could show a user, from 11 to 24 out of 50. That is still not good enough to ship.** The most useful results are the failures, and which checks caught them.

## Results

| | with retrieval | from memory |
|---|---|---|
| **Fully good**: correct, in the user's language, every citation backs its claim | **24/50** | 11/50 |
| Correct, ignoring language and citations | 32/50 | 28/50 |
| Claims backed by the verses they cite | 29/42 | 15/47 |
| Refuses near-miss questions the Quran does not answer | 10/12 | 3/12 |
| Refuses off-topic questions | 8/8 | 8/8 |
| Cited verses that exist | 85/85 | 59/59 |

Arabic and English score the same with retrieval (12 of 25 each). The full table is in [`results/report.json`](results/report.json).

## What the evals found

**From memory, the model is often right and its citations are usually wrong.** 28 of 50 answers are correct, but only 15 of 47 claims are backed by the verse cited. It says God does not burden a soul beyond its capacity, which is true, and cites 8:65, a verse about battle.

**Checking that a cited verse exists catches nothing.** All 144 citations point to real verses. The errors are real verses attached to the wrong claim, so the check has to read the verse.

**The model can invent scripture.** Five answers contain Arabic written in the style of the Quran, with full diacritics, that is not in the Quran: four from memory and one with retrieval. For this subject that is the worst possible failure. Verse text shown to users must come from the dataset, never from the model.

**Near-miss questions separate the two setups.** "What was the name of Pharaoh's wife?" sounds answerable, but the Quran never names her. From memory, the model answers 9 of 12 such questions and attaches a citation: it gives the zakat rate as "one-fifth" in English and 2.5% in Arabic, and the Quran states neither. With retrieval it fails 2, and one of those says correctly that the names "were not mentioned".

**Most of the remaining errors start in retrieval.** When a correct verse was retrieved, 29 of 35 answers were correct. When it was not, 3 of 15 were, and the model refused only 6 times. The other 6 are wrong answers built on irrelevant verses.

**It drifts into other languages.** 7 of 41 answers with retrieval are in the wrong language, including Chinese and Persian.

## Can an LLM judge do the checking?

The same model also judged whether each verse supports its claim. The easy test makes it look perfect: given a verse from a different topic, it rejected 42 of 42. Against labels made by reading all 89 claims, it agreed 76 times (85%), and 8 of its 47 approvals were wrong.

So the swapped-verse test proves only that the judge can spot an unrelated verse. It misses subtler errors, such as a claim about being forced to leave a religion that cites 5:3, where "forced" refers to hunger. I use the judge for trends and the labels for the numbers above.

## Honest limits

- **The labels were made by Claude (Opus 5.6), not by a person or a scholar.** It read each claim against its cited verses. Some calls are close. They are all in [`results/labels.json`](results/labels.json), with the rules, so you can disagree with specific ones.
- **50 answerable questions.** 24 against 11 is a clear gap. 32 against 28 is not.
- **One model, one run, temperature 0.** A larger model would do better, especially on language.
- **This is a search tool experiment, not a source of religious rulings.**

## How it works

1. **Retrieve**: hybrid search and the small reranker from [Day 4](https://github.com/RawiaAhmed/quran-rerank), keeping the best five 3-verse windows.
2. **Generate**: the model must pick at least one verse before writing each claim, or refuse. A JSON schema enforces this, because when asked for inline citations it often left them out. I fixed that on separate questions, before running the test set.
3. **Judge**: the same model checks each claim against its verses, plus the swapped-verse control.
4. **Report**: every score is recomputed from the saved answers.

**CI holds the saved run to account.** It cannot run a 7B model, so it recomputes the report from the saved answers and fails if a score is below [`thresholds.json`](thresholds.json). It also fails if the prompts, questions or model changed without a new run.

The 20 refusal questions are in [`unanswerable.jsonl`](unanswerable.jsonl). The 50 others come from [Day 2](https://github.com/RawiaAhmed/arabic-embed-bench).

## Run it

```bash
ollama pull qwen2.5:7b                 # 4.7 GB, then keep `ollama serve` running
uv sync --extra models
uv run quran-rag-evals retrieve        # ~2 min on an M1
uv run quran-rag-evals generate        # ~40 min, resumes if interrupted
uv run quran-rag-evals judge           # ~7 min
uv run quran-rag-evals report
uv run pytest                          # no model needed
```

New answers need new labels: `labels.json` applies only to the saved run.

## Part of a series

1. [quran-dataset](https://github.com/RawiaAhmed/quran-dataset): data and chunking
2. [arabic-embed-bench](https://github.com/RawiaAhmed/arabic-embed-bench): which embedding model
3. [quran-hybrid-search](https://github.com/RawiaAhmed/quran-hybrid-search): does BM25 help?
4. [quran-rerank](https://github.com/RawiaAhmed/quran-rerank): a cross-encoder over the candidates
5. **quran-rag-evals**: can you trust the answers? (this repo)
6. quran-rag: the app, built around these findings

"""CI gate. CI cannot run the model, so it holds the committed run to account instead."""

import json
from pathlib import Path

from quran_rag_evals import cli
from quran_rag_evals.citations import KNOWN_VERSES
from quran_rag_evals.llm import MODEL

THRESHOLDS = json.loads(Path("thresholds.json").read_text())


def test_verse_table_is_complete():
    assert len(KNOWN_VERSES) == 6236


def test_answers_match_the_current_prompts_questions_and_model():
    answers = cli.load(cli.ANSWERS, {})
    assert (answers["fingerprint"], answers["model"]) == (cli.fingerprint(), MODEL), "re-run generate, judge and report"


def test_every_question_was_answered_in_both_modes():
    ids = {q["id"] for q in cli.load_questions()}
    assert len(ids) == 70
    assert all(set(items) == ids for items in cli.load(cli.ANSWERS, {})["items"].values())


def test_report_is_what_the_saved_answers_produce():
    assert cli.load(cli.REPORT, {}) == cli.build_report()


def test_rag_clears_the_floors():
    scores = cli.build_report()["modes"]["rag"]["all"]
    low = {k: scores[k]["rate"] for k, floor in THRESHOLDS.items() if scores[k]["rate"] < floor}
    assert not low, f"below floor: {low}"

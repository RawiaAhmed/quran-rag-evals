from quran_rag_evals.metrics import judge_key, judgeable_claims, language_of, refused, score, swapped_pairs

KNOWN = {"2:45", "2:153", "94:5"}


def item(id, gold, claims, found=True, context=None, kind=None, lang="en"):
    claims = [{"text": text, "refs": refs} for text, refs in claims]
    return {"id": id, "topic": id, "lang": lang, "gold": gold, "claims": claims, "found": found,
            "context": context, "kind": kind}


def test_refused_when_not_found_or_empty():
    assert refused(item("a", [], [("text", [])], found=False)) and refused(item("a", [], []))
    assert not refused(item("a", [], [("text", [])]))


def test_language_of():
    assert language_of("الصبر [2:153]") == "ar" and language_of("Patience [2:153]") == "en"


def test_score_counts_invented_and_out_of_context_citations():
    items = [item("a", ["2:153"], [("Be patient.", ["2:153"]), ("Also this.", ["2:999"])], context=["2:153", "2:154"]),
             item("b", ["94:5"], [], found=False, context=["94:5"])]
    s = score(items, KNOWN)
    assert s["answered"]["n"] == "1/2"
    assert s["citations_exist"]["n"] == "1/2"
    assert s["citations_in_context"]["n"] == "1/2"
    assert s["gold_in_context"]["n"] == "2/2"
    assert s["cites_gold_verse"]["n"] == "1/2"  # the refusal counts as a miss


def test_refusals_are_scored_by_kind():
    items = [item("a", [], [("Asiyah.", ["28:9"])], context=[], kind="near"), item("b", [], [], found=False, context=[], kind="off")]
    s = score(items, KNOWN)
    assert s["refuses_near"]["n"] == "0/1" and s["refuses_off"]["n"] == "1/1"


def test_support_uses_only_claims_with_real_citations():
    items = [item("a", ["2:153"], [("Be patient.", ["2:153"]), ("Invented.", ["2:999"]), ("No citation.", [])], context=["2:153"])]
    assert [c["text"] for c in judgeable_claims(items, KNOWN)] == ["Be patient."]
    s = score(items, KNOWN, {judge_key("Be patient.", ["2:153"]): True})
    assert s["claims_supported_by_judge"]["n"] == "1/1"


def test_swapped_pairs_never_reuse_the_same_topic():
    claims = [{"id": "a", "topic": "a", "text": "x", "refs": ["2:45"]}, {"id": "b", "topic": "b", "text": "y", "refs": ["94:5"]}]
    assert [c["refs"] for c in swapped_pairs(claims)] == [["94:5"], ["2:45"]]


def test_language_of_other_scripts():
    assert language_of("亚当的两个儿子") == "zh"
    assert language_of("هیچ کس نمی‌میرد") == "fa"
    assert language_of("الله يعلم and also everything in the heavens") == "mixed"


def test_fully_good_needs_correct_supported_and_right_language():
    items = [item("a", ["2:153"], [("Be patient.", ["2:153"])]), item("b", ["94:5"], [("الفرج قريب", ["94:5"])]),
             item("c", ["2:45"], [("Pray.", ["94:5"])])]
    labels = {"a": {"correct": True, "supported": [True]}, "b": {"correct": True, "supported": [True]},
              "c": {"correct": True, "supported": [False]}}
    s = score(items, KNOWN, labels=labels)
    assert s["correct"]["n"] == "3/3" and s["fully_good"]["n"] == "1/3"

from quran_rag_evals.citations import find_refs, parse_claim, strip_refs


def test_finds_single_multiple_and_ranges():
    assert find_refs("Patience [2:153], and ease [94:5-6].") == ["2:153", "94:5", "94:6"]
    assert find_refs("[2:45, 2:153]") == ["2:45", "2:153"]


def test_reads_arabic_digits():
    assert find_refs("استعينوا بالصبر [٢:١٥٣]") == ["2:153"]


def test_keeps_refs_that_do_not_exist_so_they_can_be_counted():
    assert find_refs("[2:999]") == ["2:999"]


def test_ignores_times_and_backwards_ranges():
    assert find_refs("at 12:30:45") == []
    assert find_refs("[2:10-5]") == ["2:10"]


def test_strip_refs_leaves_clean_text():
    assert strip_refs("Allah is with the patient [2:153].") == "Allah is with the patient."


def test_parse_claim_merges_listed_and_inline_refs():
    assert parse_claim("Prayer helps [2:45].", ["2:153", "2:45"]) == {"text": "Prayer helps.", "refs": ["2:153", "2:45"]}


def test_parse_claim_without_a_reference():
    assert parse_claim("Prayer helps.", ["Al-Baqarah"]) == {"text": "Prayer helps.", "refs": []}

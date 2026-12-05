"""Direct-mode tests for FlatFigure. No network, no Studio: the GenVM runs in memory.

ASCII only.
"""

import pytest

PROMPT = r"(?s).*You are reading one document to find the sentences that state a figure.*"

# s1 revenue 1200 / s2 headcount 42 / s3 no figure at all
FLAT_DOC = (
    "Revenue for the quarter was 1,200 thousand. "
    "Headcount closed the quarter at 42 people. "
    "The board met once in the quarter."
)

# s1 approximately 1200 / s2 projected to reach 47
HEDGE_DOC = (
    "Revenue of approximately 1,200 thousand is expected. "
    "Headcount is projected to reach 47 people next year."
)

# s1 flat 1200 / s2 up to 3000
MIXED_DOC = (
    "Revenue for the quarter was 1,200 thousand. "
    "Losses of up to 3,000 were absorbed by the reserve."
)


def _run(direct_deploy, label="treasury"):
    return direct_deploy("contracts/flat_figure.py", label)


def _say(*sentences):
    return '{"sentences": [' + ", ".join(str(item) for item in sentences) + "]}"


# --------------------------------------------------------------- the flat figure
def test_plain_figures_are_flat(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1, 2))

    assert gate.check("f1", FLAT_DOC) == "FLAT"
    assert gate.flat_of("f1") == "s1:1200|s2:42"
    assert gate.hedged_of("f1") == ""
    assert gate.marked_of("f1") == ""
    assert gate.counts_of("f1") == "2,0"
    assert gate.is_flat("f1") is True


def test_a_comma_separated_thousand_is_reported_as_one_figure(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))

    assert gate.check("f2", FLAT_DOC) == "FLAT"
    assert gate.flat_of("f2") == "s1:1200"


def test_two_figures_in_one_sentence_are_both_kept(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    text = "The range ran from 42 to 47 people in the quarter."
    direct_vm.mock_llm(PROMPT, _say(1))

    assert gate.check("f3", text) == "FLAT"
    assert gate.flat_of("f3") == "s1:42+47"


# ------------------------------------------------------------------ the qualifiers
def test_a_marker_before_the_figure_qualifies_it(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1, 2))

    assert gate.check("h1", HEDGE_DOC) == "HEDGED"
    assert gate.hedged_of("h1") == "s1:1200|s2:47"
    assert gate.flat_of("h1") == ""
    assert gate.marked_of("h1") == "s1=approximately|s2=projected"
    assert gate.marker_of("h1", 1) == "approximately"
    assert gate.marker_of("h1", 2) == "projected"
    assert gate.is_flat("h1") is False


def test_a_two_word_marker_only_fires_as_two_words(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1, 2))

    assert gate.check("h2", MIXED_DOC) == "MIXED"
    assert gate.hedged_of("h2") == "s2:3000"
    assert gate.marker_of("h2", 2) == "up to"


def test_a_marker_after_the_figure_qualifies_it(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    text = "Revenue for the quarter reached 1,200 (estimated) on the draft."
    direct_vm.mock_llm(PROMPT, _say(1))

    assert gate.check("h3", text) == "HEDGED"
    assert gate.marker_of("h3", 1) == "estimated"


def test_a_marker_far_from_the_figure_does_not_qualify_it(direct_vm, direct_deploy):
    """`about` in "a report about the quarter" is four words away from the figure."""
    gate = _run(direct_deploy)
    text = "A report about the quarter states revenue of 1,200 thousand."
    direct_vm.mock_llm(PROMPT, _say(1))

    assert gate.check("h4", text) == "FLAT"
    assert gate.flat_of("h4") == "s1:1200"
    assert gate.marker_of("h4", 1) == ""


def test_a_partial_word_is_not_a_marker(direct_vm, direct_deploy):
    """`update` is not the marker `up to`."""
    gate = _run(direct_deploy)
    text = "The update to the plan cost 500 in the quarter."
    direct_vm.mock_llm(PROMPT, _say(1))

    assert gate.check("h5", text) == "FLAT"
    assert gate.marker_of("h5", 1) == ""


def test_a_marker_in_capitals_still_counts(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    text = "Revenue was APPROXIMATELY 900 thousand for the quarter."
    direct_vm.mock_llm(PROMPT, _say(1))

    assert gate.check("h6", text) == "HEDGED"
    assert gate.marker_of("h6", 1) == "approximately"


def test_some_flat_and_some_qualified_is_mixed(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1, 2))

    assert gate.check("m1", MIXED_DOC) == "MIXED"
    assert gate.flat_of("m1") == "s1:1200"
    assert gate.hedged_of("m1") == "s2:3000"
    assert gate.counts_of("m1") == "1,1"
    assert gate.is_flat("m1") is False


# ------------------------------------------------------------------ the silence
def test_a_document_with_no_figure_is_not_flat(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say())

    assert gate.check("n1", FLAT_DOC) == "NO_FIGURES"
    assert gate.flat_of("n1") == ""
    assert gate.counts_of("n1") == "0,0"
    assert gate.is_flat("n1") is False


def test_a_sentence_without_a_figure_never_counts(direct_vm, direct_deploy):
    """The model naming a sentence is not enough: the contract has to find a figure."""
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1, 3))

    assert gate.check("n2", FLAT_DOC) == "FLAT"
    assert gate.flat_of("n2") == "s1:1200"
    assert gate.counts_of("n2") == "1,0"


def test_a_marked_sentence_without_a_figure_is_dropped_entirely(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    text = "Revenue was approximately as discussed at the meeting last week."
    direct_vm.mock_llm(PROMPT, _say(1))

    assert gate.check("n3", text) == "NO_FIGURES"
    assert gate.hedged_of("n3") == ""
    assert gate.marked_of("n3") == ""


def test_the_same_sentence_named_twice_counts_once(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1, 1))

    assert gate.check("n4", FLAT_DOC) == "FLAT"
    assert gate.flat_of("n4") == "s1:1200"
    assert gate.counts_of("n4") == "1,0"


# ---------------------------------------------------------------- unusable reads
def test_prose_instead_of_numbers_is_unusable(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, "Sentences two and five both carry figures.")

    assert gate.check("u1", FLAT_DOC) == "UNUSABLE"
    assert gate.is_flat("u1") is False
    assert gate.counts_of("u1") == "0,0"
    assert gate.flat_of("u1") == ""


def test_a_payload_without_sentences_is_unusable(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, '{"figures": [1, 2]}')

    assert gate.check("u2", FLAT_DOC) == "UNUSABLE"


def test_a_sentence_number_as_text_is_unusable(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, '{"sentences": ["1"]}')

    assert gate.check("u3", FLAT_DOC) == "UNUSABLE"


def test_a_sentence_number_of_zero_is_unusable(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(0))

    assert gate.check("u4", FLAT_DOC) == "UNUSABLE"


def test_a_sentence_outside_the_document_is_unusable(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(9))

    assert gate.check("u5", FLAT_DOC) == "UNUSABLE"


def test_a_true_value_instead_of_a_number_is_unusable(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, '{"sentences": [true]}')

    assert gate.check("u6", FLAT_DOC) == "UNUSABLE"


# -------------------------------------------------------------------- validator
def test_validator_agrees_on_the_derived_signal(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1, 2))
    gate.check("v1", FLAT_DOC)

    assert direct_vm.run_validator() is True


def test_validator_rejects_a_sentence_the_leader_invented(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    gate.check("v2", FLAT_DOC)

    assert direct_vm.run_validator(leader_result={"signal": "OK:s1+s3"}) is False


def test_validator_rejects_a_reading_reported_as_unusable(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    gate.check("v3", FLAT_DOC)

    assert direct_vm.run_validator(leader_result={"signal": "UNUSABLE"}) is False


def test_validator_rejects_a_broken_reading_reported_as_good(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, "Revenue and headcount are both in the document.")
    gate.check("v4", FLAT_DOC)

    assert direct_vm.run_validator(leader_result={"signal": "OK:s1"}) is False


def test_validator_rejects_a_payload_without_a_signal(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    gate.check("v5", FLAT_DOC)

    assert direct_vm.run_validator(leader_result={"sentences": "s1"}) is False


def test_validator_rejects_a_leader_that_errored(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    gate.check("v6", FLAT_DOC)

    assert direct_vm.run_validator(leader_error=RuntimeError("boom")) is False


# --------------------------------------------------------------------- refusals
def test_an_unknown_case_fails_closed(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    assert gate.is_flat("never-seen") is False
    assert gate.verdict_of("never-seen") == ""
    assert gate.flat_of("never-seen") == ""
    assert gate.marker_of("never-seen", 1) == ""


def test_a_case_is_checked_once(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    gate.check("x1", FLAT_DOC)
    with direct_vm.expect_revert("CASE_EXISTS"):
        gate.check("x1", FLAT_DOC)


def test_a_case_id_with_spaces_is_refused(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    with direct_vm.expect_revert("BAD_CASE_ID"):
        gate.check("bad id", FLAT_DOC)


def test_a_short_document_is_refused(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    with direct_vm.expect_revert("BAD_TEXT"):
        gate.check("x2", "too short")


def test_a_document_with_no_words_is_refused(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    with direct_vm.expect_revert("NO_UNITS"):
        gate.check("x3", "." * 24)


def test_a_document_with_too_many_sentences_is_refused(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    pieces = []
    for index in range(61):
        pieces.append("Item " + str(index) + " was noted in the review.")
    with direct_vm.expect_revert("TOO_MANY_UNITS"):
        gate.check("x4", " ".join(pieces))


# ----------------------------------------------------------------------- views
def test_the_views_describe_the_deployment(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    assert gate.site_name() == "treasury"
    assert gate.case_count() == 0
    assert gate.config() == "treasury|0 cases"


def test_the_sentences_are_readable_after_the_check(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1, 2))
    gate.check("y1", HEDGE_DOC)

    assert gate.unit_count_of("y1") == 2
    assert gate.unit_text("y1", 1) == (
        "revenue of approximately 1,200 thousand is expected"
    )
    assert gate.unit_text("y1", 2) == "headcount is projected to reach 47 people next year"
    assert gate.unit_text("y1", 3) == ""
    assert gate.case_count() == 1
    assert gate.config() == "treasury|1 cases"


def test_a_short_site_label_is_refused(direct_vm, direct_deploy):
    with pytest.raises(Exception, match="BAD_SITE_LABEL"):
        direct_deploy("contracts/flat_figure.py", "ab")

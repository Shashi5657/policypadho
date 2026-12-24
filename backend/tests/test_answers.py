from policypadho.answers import (
    OPTIONS_DIFFER, OPTIONS_DIFFER_SUMMARY, PLANS_DIFFER, PLANS_DIFFER_SUMMARY,
    NOT_FOUND, UNVERIFIED, ModelAnswer, ModelPoint, check_reply, find_quote,
)
from policypadho.llm import LLM
from policypadho.store import FoundChunk

CHUNKS = [
    FoundChunk(0, 8, "3.2 Joint Replacement", "Knee replacement surgery is covered up to INR\n2,00,000."),
    FoundChunk(1, 21, "5.2 Waiting Period", "Excluded until the expiry of 24 months of coverage."),
]


def reply(*points, status="answered", summary="Yes, after 24 months."):
    return ModelAnswer(list_check="none", status=status, summary=summary, points=list(points))


def point(excerpt, quote):
    return ModelPoint(kind="covered", text="Knee surgery is covered.", excerpt=excerpt, quote=quote)


def test_page_and_clause_come_from_the_database():
    answer = check_reply(reply(point(2, "until the expiry of 24 months")), CHUNKS)
    assert (answer.points[0].page, answer.points[0].clause) == (21, "5.2 Waiting Period")
    assert answer.summary == "Yes, after 24 months."


def test_line_breaks_in_the_pdf_do_not_break_a_real_quote():
    assert check_reply(reply(point(1, "covered up to INR 2,00,000")), CHUNKS).points


def test_invented_quote_is_removed_and_the_summary_is_not_trusted():
    answer = check_reply(
        reply(point(1, "Knee replacement surgery is covered"), point(2, "there is no waiting period")),
        CHUNKS,
    )
    assert len(answer.points) == 1 and answer.removed_points == 1
    assert "Only part" in answer.summary


def test_changed_number_is_caught():
    answer = check_reply(reply(point(1, "covered up to INR 5,00,000")), CHUNKS)
    assert (answer.status, answer.summary) == ("unverified", UNVERIFIED)


def test_real_quote_with_a_wrong_excerpt_number_gets_the_true_page():
    for wrong_number in (-1, 0, 1, 9):
        answer = check_reply(reply(point(wrong_number, "until the expiry of 24 months")), CHUNKS)
        assert (answer.points[0].page, answer.points[0].clause) == (21, "5.2 Waiting Period")


def test_answer_without_evidence_is_not_shown():
    assert check_reply(reply(), CHUNKS).status == "unverified"


def test_not_found_uses_our_fixed_sentence():
    assert check_reply(reply(status="not_found"), CHUNKS).summary == NOT_FOUND


def test_api_key_is_never_printed():
    assert "secret" not in repr(LLM("groq", "model", "secret"))


POLICY_TEXT = "Pre-existing disease is excluded until\n36 months (unless specified otherwise) of continuous coverage."


def test_shortened_quote_is_shown_in_full():
    quote = "excluded until 36 months ... of continuous coverage"
    assert find_quote(quote, POLICY_TEXT) == (
        "excluded until 36 months (unless specified otherwise) of continuous coverage"
    )


def test_shortened_quote_cannot_join_the_wrong_parts():
    assert find_quote("of continuous coverage ... Pre-existing disease", POLICY_TEXT) is None  # wrong order
    assert find_quote("excluded until ... is fully covered", POLICY_TEXT) is None  # invented end
    far = "Knee surgery is covered." + " Other text." * 60 + " There is no waiting period."
    assert find_quote("Knee surgery is ... no waiting period", far) is None  # too far apart


def test_claim_that_there_is_no_waiting_period_is_not_shown():
    claim = "Covered in the first year, with no waiting period or specific exclusion mentioned."
    answer = check_reply(reply(point(1, "Knee replacement surgery is covered"), summary=claim), CHUNKS)
    assert "no waiting period" not in answer.summary
    assert answer.points


def test_stream_waits_when_the_ai_is_busy_for_a_moment(monkeypatch):
    from conftest import FakeLLM

    from policypadho import answers
    from policypadho.errors import LLMLimitError

    waited = []
    monkeypatch.setattr(answers.time, "sleep", waited.append)
    monkeypatch.setattr(answers, "find_relevant", lambda *_: CHUNKS)

    class BusyOnce(FakeLLM):
        def stream(self, **request):
            if not waited:
                raise LLMLimitError("busy", retry_after=12)
            yield from super().stream(**request)

    reply = ModelAnswer(list_check="", status="not_found", points=[], summary="Not in this policy.")
    events = list(answers.stream_answer(None, "Question?", BusyOnce(answer=lambda _: reply)))
    assert [e["type"] for e in events] == ["searching", "reading", "waiting", "answer"]
    assert waited == [13]


def test_empty_reply_is_asked_again_with_less_thinking(monkeypatch):
    from conftest import FakeLLM

    from policypadho import answers

    monkeypatch.setattr(answers, "find_relevant", lambda *_: CHUNKS)
    efforts = []

    class ThinksTooLong(FakeLLM):
        def stream(self, *, effort, **request):
            efforts.append(effort)
            if effort == "low":
                yield from super().stream(**request)

    reply = ModelAnswer(list_check="", status="off_topic", points=[], summary="-")
    events = list(answers.stream_answer(None, "Question?", ThinksTooLong(answer=lambda _: reply)))
    assert events[-1]["answer"]["status"] == "off_topic"
    assert efforts == ["medium", "low"]


def test_ai_is_told_where_unusual_words_are():
    from policypadho.answers import _word_places

    filler = [FoundChunk(1, 1, "Benefits", "The insurer pays for surgery in a hospital.")] * 6
    table = FoundChunk(2, 29, "Waiting Periods", "Gout | Cataract and disorders of lens | Hernia")
    hint = _word_places([*filler, table], "Is cataract surgery covered?")
    assert 'excerpt 7, under "Waiting Periods"' in hint
    assert '"surgery"' not in hint  # it is everywhere, so it says nothing


PORT_TEXT = (
    "The Insured Person will have the option to port the Policy to other insurers by applying\n"
    "to such Insurer to port the entire policy along with all the members of the family, if any,\n"
    "at least 30 days before, but not earlier than 60 days from the policy renewal date as per\n"
    "guidelines. If such person has been continuously covered, the proposed Insured Person will get\n"
    "the accrued continuity benefits in waiting periods."
)


def test_a_harmless_missing_word_is_accepted_and_shown():
    quote = (
        "option to port the Policy to other insurers ... at least 30 days before, but not earlier than "
        "60 days from the policy renewal date ... the Insured Person will get the accrued continuity benefits"
    )
    assert "the proposed Insured Person will get" in find_quote(quote, PORT_TEXT)


def test_a_missing_word_that_changes_the_meaning_is_refused():
    text = "The Company shall not pay the claim. Refund is given only within 30 days of the start date."
    assert find_quote("The Company shall pay the claim", text) is None
    assert find_quote("Refund is given within 30 days of the start", text) is None
    assert find_quote("Refund is given only within days of the start", text) is None
    assert find_quote("The Company shall gladly pay the claim", text) is None  # an added word


PLAN_CHUNKS = [
    FoundChunk(1, 13, "SECTION B > 1.6. Post-Hospitalization Expenses", "incurred upto 180 days after discharge"),
    FoundChunk(2, 50, "Plan Chart: > 1.6 Post-Hospitalization", "1.6 Post-Hospitalization 180 days 180 days 60 days"),
]


def test_a_different_plan_limit_is_added_even_if_the_ai_overlooks_it():
    answer = check_reply(reply(point(1, "incurred upto 180 days"), summary="180 days."), PLAN_CHUNKS)
    assert [p.page for p in answer.points] == [13, 50]
    assert answer.points[1].text == PLANS_DIFFER
    assert answer.summary == PLANS_DIFFER_SUMMARY


def test_ai_cannot_say_which_plan_has_which_value():
    wrong = ModelPoint(kind="limit", text="Only Global Plus has 60 days.", excerpt=2, quote="180 days 60 days")
    answer = check_reply(reply(wrong, summary="60 days for Global Plus."), PLAN_CHUNKS)
    assert "Global Plus" not in str(answer)


def test_no_warning_when_all_plans_are_the_same():
    same = [PLAN_CHUNKS[0], FoundChunk(2, 50, "Plan Chart: > 1.6 Post-Hospitalization", "1.6 Post 180 days 180 days")]
    answer = check_reply(reply(point(1, "incurred upto 180 days"), summary="180 days."), same)
    assert answer.summary == "180 days." and len(answer.points) == 1


def test_plan_warning_is_added_even_when_another_point_was_removed():
    invented = ModelPoint(kind="limit", text="Lite: 60.", excerpt=2, quote="this sentence is not in the policy")
    answer = check_reply(reply(point(1, "incurred upto 180 days"), invented), PLAN_CHUNKS)
    assert answer.removed_points == 1
    assert (answer.summary, answer.points[-1].text) == (PLANS_DIFFER_SUMMARY, PLANS_DIFFER)


NO_PAYMENT = "In case the Life Insured survives till Date of\nMaturity of Policy, no additional benefit is payable, and the Policy ends."
PAYMENT = "a) Life Promise Plus\n100% of the Total Premiums Paid shall be payable, provided the Life Insured survives"


def test_an_option_that_pays_nothing_is_shown_even_if_the_ai_overlooks_it():
    chunks = [FoundChunk(0, 4, "Option 1", NO_PAYMENT), FoundChunk(1, 20, "IV. Maturity Benefit", PAYMENT)]
    paid, nothing = point(2, "provided the Life Insured survives"), point(1, "no additional benefit is payable")
    answer = check_reply(reply(paid, summary="Yes, you get it all back."), chunks)
    assert answer.summary == OPTIONS_DIFFER_SUMMARY
    assert (answer.points[-1].text, answer.points[-1].page) == (OPTIONS_DIFFER, 4)
    assert "no additional benefit is payable" in answer.points[-1].quote
    # Nothing to add if no option is without payment, or the question is about something else.
    assert len(check_reply(reply(paid), chunks[1:] * 2).points) == 1
    assert len(check_reply(reply(nothing), chunks).points) >= 1
    assert len(check_reply(reply(point(1, "covered up to INR 2,00,000")), [CHUNKS[0], chunks[0]]).points) == 1

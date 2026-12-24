import pytest
from conftest import FakeLLM
from sample_pdfs import NEWS_ARTICLE, RECIPE, RENTAL_AGREEMENT, RESUME, SAMPLE_POLICY, make_pdf

from policypadho.errors import DocumentRejected, LLMError
from policypadho.guard import check_is_insurance
from policypadho.pdf_reader import read_pages


def test_policy_is_accepted():
    assert check_is_insurance(read_pages(make_pdf(SAMPLE_POLICY)), FakeLLM()) == "health"


@pytest.mark.parametrize("document", [RESUME, RENTAL_AGREEMENT, RECIPE])
def test_other_documents_are_rejected_without_using_the_ai(document):
    llm = FakeLLM()
    with pytest.raises(DocumentRejected, match="does not look like"):
        check_is_insurance(read_pages(make_pdf(document)), llm)
    assert llm.calls == []


def test_article_about_insurance_reaches_the_ai_and_is_rejected():
    llm = FakeLLM(kind="not_insurance")
    with pytest.raises(DocumentRejected):
        check_is_insurance(read_pages(make_pdf(NEWS_ARTICLE)), llm)
    assert len(llm.calls) == 1


def test_a_few_insurance_pages_do_not_hide_a_different_document():
    pages = read_pages(make_pdf(SAMPLE_POLICY[:1] + RECIPE * 9))
    llm = FakeLLM()
    with pytest.raises(DocumentRejected):
        check_is_insurance(pages, llm)
    assert llm.calls == []


def test_document_is_not_accepted_when_the_ai_is_down():
    class BrokenLLM:
        def ask(self, **_):
            raise LLMError("down")

    with pytest.raises(LLMError):
        check_is_insurance(read_pages(make_pdf(SAMPLE_POLICY)), BrokenLLM())

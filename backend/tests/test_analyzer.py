"""Input analyzer and complexity estimator tests."""

from app.core.constants import AttachmentKind, TaskCategory
from app.engine.complexity_estimator import estimate_complexity
from app.engine.input_analyzer import analyze_input
from app.schemas.query import AttachmentRef, QueryRequest


def test_detects_math_documents_and_images():
    math_res = analyze_input(QueryRequest(query="What is 17 * 24 + 9?"))
    assert math_res.task_category == TaskCategory.MATH
    assert math_res.needs_calculator is True
    assert math_res.math_expression == "17 * 24 + 9"

    pdf_res = analyze_input(
        QueryRequest(
            query="Summarize section 2",
            attachments=[
                AttachmentRef(file_id="0" * 32, kind=AttachmentKind.PDF, filename="report.pdf")
            ],
        )
    )
    assert pdf_res.task_category == TaskCategory.DOCUMENT_QA
    assert pdf_res.needs_retrieval is True

    img_res = analyze_input(
        QueryRequest(
            query="How many circles are shown?",
            attachments=[
                AttachmentRef(file_id="a" * 32, kind=AttachmentKind.IMAGE, filename="chart.png")
            ],
        )
    )
    assert img_res.task_category == TaskCategory.MULTIMODAL
    assert img_res.needs_vision is True


def test_complexity_scores_reasoning_higher_than_simple_fact():
    simple_q = "What is the chemical symbol for gold?"
    complex_q = (
        "Compare microservices and modular monolith architectures, analyze trade-offs "
        "in latency and cost, and justify a step-by-step migration plan."
    )
    simple_score = estimate_complexity(simple_q, analyze_input(QueryRequest(query=simple_q))).score
    complex_score = estimate_complexity(
        complex_q, analyze_input(QueryRequest(query=complex_q))
    ).score
    assert 0.0 <= simple_score < complex_score <= 1.0

"""Calculator tests."""

import asyncio

import pytest

from app.tools.calculator import Calculator, extract_expression, safe_eval


def test_evaluates_arithmetic_and_compound_interest():
    res = asyncio.run(Calculator().run({"expression": "17 * 24 + 9"}))
    assert res.ok and res.output["formatted"] == "417"

    expr = extract_expression(
        "What is the compound amount on 10000 at 5% per year for 3 years, compounded annually?"
    )
    assert expr is not None
    assert safe_eval(expr) == pytest.approx(11576.25)


@pytest.mark.parametrize(
    "bad_expr",
    [
        "__import__('os').system('echo hi')",
        "open('secret.txt').read()",
        "x + 1",
        "2 ** 5000",
        "1 / 0",
        "1 + " * 100,
    ],
)
def test_rejects_names_calls_and_huge_exponents(bad_expr):
    res = asyncio.run(Calculator().run({"expression": bad_expr}))
    assert not res.ok

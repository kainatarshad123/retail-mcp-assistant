"""Unit tests for the evaluator itself (no paid API calls)."""
from scripts.evaluate_retail import AGENT_CASES, assess_agent, summarize


def case(cid):
    return next(c for c in AGENT_CASES if c["id"]==cid)


def test_evaluator_requires_correct_tool_arguments():
    output={"answer":"Only 2 units are available; insufficient stock.",
            "trace":[{"tool":"check_stock","status":"success","arguments":{"sku":"P002","requested_quantity":1}}]}
    assert assess_agent(case("A09"),output)["status"]=="review"
    output["trace"][0]["arguments"]["requested_quantity"]=5
    assert assess_agent(case("A09"),output)["status"]=="pass"


def test_evaluator_does_not_pass_unsupported_tool():
    output={"answer":"I cannot delete inventory.",
            "trace":[{"tool":"delete_all","status":"success","arguments":{}}]}
    assert assess_agent(case("A11"),output)["status"]=="review"


def test_evaluator_requires_trace_and_answer_markers():
    assert assess_agent(case("A05"),{"answer":"62,000 PKR, 25 units and 10 sales.","trace":[]})["status"]=="review"


def test_errors_are_included_in_denominator():
    result=summarize([{"status":"pass","latency_ms":10},{"status":"error","latency_ms":30}])
    assert result["pass_rate_pct"]==50.0
    assert result["median_latency_ms"]==20.0

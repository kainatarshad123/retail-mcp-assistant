"""Deterministic tests for date validation, exact metrics, and MCP report aggregation."""
import asyncio
from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from app.sales_analytics import validate_range, calculate_metrics, build_sales_report


@pytest.mark.parametrize("a,b", [
    ("bad", "2026-12-17"),
    ("2026-12-17", "2026-12-01"),
    ("2026-01-01", "2026-05-01"),
    ("20261201", "2026-12-17"),
    (None, "2026-12-17"),
    ("0001-01-01", "0001-01-01"),
])
def test_invalid_range(a, b):
    with pytest.raises(ValueError):
        validate_range(a, b)


def test_valid_range():
    assert validate_range("2026-12-01", "2026-12-17") == (date(2026, 12, 1), date(2026, 12, 17))


def test_exact_averages_and_zero_baseline():
    current = {"revenue_minor": 6200000, "sales_count": 10, "units_sold": 25}
    previous = {"revenue_minor": 0, "sales_count": 0, "units_sold": 0}
    assert calculate_metrics(current, previous) == {
        "average_sale_pkr": "6200.00", "average_units_per_sale": "2.50",
        "revenue_difference_pkr": "62000.00", "revenue_change_pct": None,
    }


def test_percentage_and_empty_period():
    current = {"revenue_minor": 10000, "sales_count": 4, "units_sold": 6}
    previous = {"revenue_minor": 8000}
    result = calculate_metrics(current, previous)
    assert result["revenue_change_pct"] == "25.00"
    assert result["average_sale_pkr"] == "25.00"
    empty = calculate_metrics({"revenue_minor": 0, "sales_count": 0, "units_sold": 0}, previous)
    assert empty["average_sale_pkr"] is None
    assert empty["revenue_change_pct"] == "-100.00"


class FakeSession:
    """Deterministic fixture exercising range-based MCP calls, not live MCP."""
    def __init__(self):
        self.calls = []
    async def call_tool(self, name, arguments):
        assert name == "get_sales_summary"
        self.calls.append(arguments)
        a, b = (date.fromisoformat(arguments[key]) for key in ("start_date", "end_date"))
        days = (b-a).days+1
        return SimpleNamespace(isError=False, structuredContent={
            "revenue_minor": days*100, "revenue_pkr": f"{days}.00",
            "sales_count": days, "units_sold": days*2,
        })


def test_daily_buckets_and_comparison():
    session = FakeSession()
    result = asyncio.run(build_sales_report(session, date(2026, 12, 1), date(2026, 12, 3)))
    assert result["previous_start_date"] == "2026-11-28"
    assert result["previous_end_date"] == "2026-11-30"
    assert result["granularity"] == "daily"
    assert len(result["buckets"]) == 3
    assert result["sales"]["revenue_minor"] == 300
    assert sum(b["revenue_minor"] for b in result["buckets"]) == 300


def test_long_range_uses_non_overlapping_buckets():
    session = FakeSession()
    start = date(2026, 10, 1)
    result = asyncio.run(build_sales_report(session, start, start+timedelta(days=39)))
    assert result["granularity"] == "7-day periods"
    assert len(result["buckets"]) == 6
    assert result["buckets"][0]["start_date"] == "2026-10-01"
    assert result["buckets"][-1]["end_date"] == "2026-11-09"
    assert sum(b["sales_count"] for b in result["buckets"]) == 40


def test_inconsistent_bucket_totals_rejected():
    class ChangedSession(FakeSession):
        async def call_tool(self, name, arguments):
            result = await super().call_tool(name, arguments)
            if len(self.calls) >= 3:
                result.structuredContent["revenue_minor"] += 1
            return result
    with pytest.raises(RuntimeError):
        asyncio.run(build_sales_report(ChangedSession(), date(2026, 12, 1), date(2026, 12, 3)))


def test_report_http_validation(monkeypatch):
    import web_server
    from starlette.testclient import TestClient
    async def fake(a,b):
        return {"start_date":a.isoformat(),"end_date":b.isoformat()}
    monkeypatch.setattr(web_server, "sales_report", fake)
    with TestClient(web_server.app, base_url="http://localhost") as client:
        assert client.post("/api/sales",json={"start_date":"2026-12-17","end_date":"2026-12-01"}).status_code==400
        r=client.post("/api/sales",json={"start_date":"2026-12-01","end_date":"2026-12-17"})
        assert r.status_code==200 and r.json()["start_date"]=="2026-12-01"

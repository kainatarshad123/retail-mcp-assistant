"""Read-only sales analysis, calculated from MCP summary results."""
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

MAX_REPORT_DAYS = 90


def validate_range(start_date: object, end_date: object) -> tuple[date, date]:
    if not isinstance(start_date, str) or not isinstance(end_date, str):
        raise ValueError("Provide start and end dates in YYYY-MM-DD format.")
    try:
        start, end = date.fromisoformat(start_date), date.fromisoformat(end_date)
    except ValueError as exc:
        raise ValueError("Provide valid dates in YYYY-MM-DD format.") from exc
    if start.isoformat() != start_date or end.isoformat() != end_date:
        raise ValueError("Use YYYY-MM-DD date format.")
    if start > end:
        raise ValueError("Start date cannot be after end date.")
    days = (end - start).days + 1
    if days > MAX_REPORT_DAYS:
        raise ValueError(f"Choose a date range of {MAX_REPORT_DAYS} days or less.")
    if (start - date.min).days < days:
        raise ValueError("Date range is too early for the comparison.")
    return start, end


def decimal_text(amount: Decimal) -> str:
    return str(amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def calculate_metrics(current: dict, previous: dict) -> dict:
    """Use exact minor-unit amounts; never divide by zero or invent growth."""
    revenue = Decimal(int(current["revenue_minor"])) / 100
    prior = Decimal(int(previous["revenue_minor"])) / 100
    count = int(current["sales_count"])
    return {
        "average_sale_pkr": decimal_text(revenue / count) if count else None,
        "average_units_per_sale": decimal_text(Decimal(int(current["units_sold"])) / count) if count else None,
        "revenue_difference_pkr": decimal_text(revenue - prior),
        "revenue_change_pct": decimal_text((revenue - prior) * 100 / prior) if prior else None,
    }


async def build_sales_report(session, start: date, end: date) -> dict:
    """Get current and previous matching periods, then exact non-overlapping buckets."""
    async def summary(a: date, b: date) -> dict:
        result = await session.call_tool("get_sales_summary", arguments={
            "start_date": a.isoformat(), "end_date": b.isoformat(),
        })
        if result.isError or not isinstance(result.structuredContent, dict):
            raise RuntimeError("MCP sales summary unavailable.")
        return result.structuredContent

    days = (end - start).days + 1
    previous_end = start - timedelta(days=1)
    previous_start = previous_end - timedelta(days=days-1)
    current, previous = await summary(start, end), await summary(previous_start, previous_end)
    size = 1 if days <= 31 else 7
    buckets = []
    cursor = start
    while True:
        bucket_end = cursor + timedelta(days=min(size-1, (end-cursor).days))
        result = current if cursor == start and bucket_end == end else await summary(cursor, bucket_end)
        buckets.append({
            "start_date": cursor.isoformat(), "end_date": bucket_end.isoformat(),
            "sales_count": int(result["sales_count"]), "units_sold": int(result["units_sold"]),
            "revenue_minor": int(result["revenue_minor"]), "revenue_pkr": result["revenue_pkr"],
        })
        if bucket_end == end:
            break
        cursor = bucket_end + timedelta(days=1)
    if any(sum(row[field] for row in buckets) != int(current[field])
           for field in ("sales_count", "units_sold", "revenue_minor")):
        raise RuntimeError("Sales data changed while the report was generated. Refresh the report.")
    return {
        "start_date": start.isoformat(), "end_date": end.isoformat(),
        "previous_start_date": previous_start.isoformat(), "previous_end_date": previous_end.isoformat(),
        "sales": current, "previous_sales": previous,
        "metrics": calculate_metrics(current, previous),
        "granularity": "daily" if size == 1 else "7-day periods", "buckets": buckets,
    }


async def sales_report(start: date, end: date) -> dict:
    from app.web_runtime import open_mcp_session
    async with open_mcp_session() as session:
        return await build_sales_report(session, start, end)

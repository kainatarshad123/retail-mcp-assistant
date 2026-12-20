"""Browser-facing MCP adapters.

The MCP server, CLI agent and database service remain the source of business
logic. The browser has no direct database or Gemini credentials access.
"""
import os
from datetime import date, timedelta

from app.web_runtime import answer_question, extract_result, open_mcp_session


async def dashboard_data() -> dict:
    """Read the current month and its individual daily sales via MCP."""
    today = date.today()
    first = today.replace(day=1)
    async with open_mcp_session() as session:
        discovered = await session.list_tools()
        inventory = extract_result(await session.call_tool("get_inventory_summary", arguments={}))
        low_stock = extract_result(await session.call_tool("get_low_stock_products", arguments={"limit": 50}))
        sales = extract_result(await session.call_tool("get_sales_summary", arguments={
            "start_date": first.isoformat(), "end_date": today.isoformat(),
        }))
        daily = []
        day = first
        while day <= today:
            period = day.isoformat()
            summary = sales if first == today else extract_result(await session.call_tool(
                "get_sales_summary", arguments={"start_date": period, "end_date": period}
            ))
            daily.append({"date": period, "revenue_pkr": summary["revenue_pkr"]})
            day += timedelta(days=1)
    return {
        "inventory": inventory, "low_stock": low_stock, "sales": sales,
        "daily_sales": daily, "start_date": first.isoformat(), "end_date": today.isoformat(),
        "tool_count": len(discovered.tools),
        "model": os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite"),
        "ai_configured": bool(os.getenv("GEMINI_API_KEY")),
    }


async def search_inventory(query: str) -> dict:
    async with open_mcp_session() as session:
        return extract_result(await session.call_tool("search_products", arguments={
            "query": query, "limit": 50,
        }))


async def inspect_product(sku: str, quantity: int) -> dict:
    async with open_mcp_session() as session:
        detail = await session.call_tool("get_product_details", arguments={"sku": sku})
        if detail.isError:
            return {"found": False, "message": "Product not found or SKU invalid."}
        stock = await session.call_tool("check_stock", arguments={
            "sku": sku, "requested_quantity": quantity,
        })
        return {"found": True, "product": extract_result(detail), "availability": extract_result(stock)}

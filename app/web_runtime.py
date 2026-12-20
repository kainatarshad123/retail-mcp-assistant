"""MCP-backed runtime for the browser dashboard.

The existing CLI agent, MCP tool server and database services remain unchanged.
"""
import os
import sys
from contextlib import asynccontextmanager
from datetime import date, timedelta
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from agent_client import ask_agent

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


@asynccontextmanager
async def open_mcp_session():
    """Start a local MCP server and negotiate a client session."""
    parameters = StdioServerParameters(
        command=sys.executable,
        args=[str(BASE_DIR / "mcp_server.py")],
    )
    async with stdio_client(parameters) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session


def extract_result(result) -> dict:
    """Require an actual successful structured MCP result."""
    if result.isError:
        raise RuntimeError("A business tool returned an error.")
    if not isinstance(result.structuredContent, dict):
        raise RuntimeError("Business tool did not return structured data.")
    return result.structuredContent


async def load_dashboard() -> dict:
    """Get dashboard facts only through the MCP protocol."""
    today = date.today()
    month_start = today.replace(day=1)

    async with open_mcp_session() as session:
        discovered = await session.list_tools()
        inventory = extract_result(
            await session.call_tool("get_inventory_summary", arguments={})
        )
        low_stock = extract_result(
            await session.call_tool(
                "get_low_stock_products", arguments={"limit": 50}
            )
        )
        sales = extract_result(
            await session.call_tool(
                "get_sales_summary",
                arguments={
                    "start_date": month_start.isoformat(),
                    "end_date": today.isoformat(),
                },
            )
        )

        # Non-overlapping seven-day buckets measured from the first of the
        # month. Every value is returned by the existing sales MCP tool.
        trend = []
        start = month_start
        while start <= today:
            end = min(start + timedelta(days=6), today)
            if start == month_start and end == today:
                bucket = sales
            else:
                bucket = extract_result(
                    await session.call_tool(
                        "get_sales_summary",
                        arguments={
                            "start_date": start.isoformat(),
                            "end_date": end.isoformat(),
                        },
                    )
                )
            trend.append({
                "period": f"{start:%d}–{end:%d %b}",
                "revenue_pkr": bucket["revenue_pkr"],
            })
            start = end + timedelta(days=1)

    return {
        "sales_trend": trend,
        "tool_count": len(discovered.tools),
        "inventory": inventory,
        "low_stock": low_stock,
        "sales": sales,
        "start_date": month_start.isoformat(),
        "end_date": today.isoformat(),
    }


class TracedSession:
    """Wrap the real MCP session to capture executed tool calls."""

    def __init__(self, session: ClientSession):
        self.session = session
        self.events: list[dict] = []

    async def call_tool(self, name: str, arguments: dict | None = None):
        args = arguments or {}
        result = await self.session.call_tool(name, arguments=args)

        if result.isError:
            outcome = {
                "error": " ".join(
                    getattr(item, "text", "") for item in result.content
                )
            }
        else:
            outcome = result.structuredContent

        self.events.append(
            {
                "tool": name,
                "arguments": args,
                "status": "error" if result.isError else "success",
                "result": outcome,
            }
        )
        return result


async def answer_question(question: str) -> dict:
    """Reuse the existing agent's model-driven MCP tool execution."""
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("Configure GEMINI_API_KEY in your local .env file.")

    model = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
    async with genai.Client(api_key=key).aio as client:
        async with open_mcp_session() as session:
            discovered = await session.list_tools()
            traced = TracedSession(session)

            answer = await ask_agent(
                client,
                traced,
                discovered.tools,
                model,
                question,
            )
            return {
                "answer": answer,
                "trace": traced.events,
            }

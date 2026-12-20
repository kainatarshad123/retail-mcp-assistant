
import sys

from contextlib import asynccontextmanager

import pytest

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.database import BASE_DIR


@pytest.fixture
def anyio_backend():
    """Use the asyncio backend for MCP integration tests."""
    return "asyncio"


@asynccontextmanager
async def connect_to_mcp(sample_db):
    """Start an isolated MCP server and connect a client."""

    server = StdioServerParameters(
        command=sys.executable,
        args=[str(BASE_DIR / "mcp_server.py")],
        env={
            "RETAILMCP_DB_PATH": str(sample_db)
        }
    )

    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:

            await session.initialize()

            yield session


@pytest.mark.anyio
async def test_mcp_tool_discovery(sample_db):
    async with connect_to_mcp(sample_db) as session:

        result = await session.list_tools()

        tool_names = {
            tool.name for tool in result.tools
        }

        expected_tools = {
            "search_products",
            "get_product_details",
            "check_stock",
            "get_low_stock_products",
            "get_sales_summary",
            "get_inventory_summary",
        }

        assert tool_names == expected_tools


@pytest.mark.anyio
async def test_mcp_product_tools(sample_db):
    async with connect_to_mcp(sample_db) as session:

        result = await session.call_tool(
            "search_products",
            arguments={"query": "mouse"}
        )

        assert not result.isError
        assert result.structuredContent["count"] == 1

        assert (
            result.structuredContent["products"][0]["sku"]
            == "P002"
        )

        details = await session.call_tool(
            "get_product_details",
            arguments={"sku": "P003"}
        )

        assert not details.isError

        assert (
            details.structuredContent["name"]
            == "Headphones"
        )


@pytest.mark.anyio
async def test_mcp_stock_tools(sample_db):
    async with connect_to_mcp(sample_db) as session:

        stock = await session.call_tool(
            "check_stock",
            arguments={
                "sku": "P002",
                "requested_quantity": 5
            }
        )

        assert not stock.isError
        assert stock.structuredContent["can_fulfill"] is False

        low_stock = await session.call_tool(
            "get_low_stock_products",
            arguments={}
        )

        assert not low_stock.isError
        assert low_stock.structuredContent["total_count"] == 4


@pytest.mark.anyio
async def test_mcp_summary_tools(sample_db):
    async with connect_to_mcp(sample_db) as session:

        sales = await session.call_tool(
            "get_sales_summary",
            arguments={
                "start_date": "2026-12-01",
                "end_date": "2026-12-31"
            }
        )

        assert not sales.isError
        assert sales.structuredContent["revenue_minor"] == 6200000

        inventory = await session.call_tool(
            "get_inventory_summary",
            arguments={}
        )

        assert not inventory.isError
        assert inventory.structuredContent["total_units"] == 70


@pytest.mark.anyio
async def test_mcp_error_handling(sample_db):
    async with connect_to_mcp(sample_db) as session:

        result = await session.call_tool(
            "get_product_details",
            arguments={"sku": "P999"}
        )

        assert result.isError

        message = " ".join(
            getattr(item, "text", "")
            for item in result.content
        )

        assert "not found" in message.lower()

        invalid_date = await session.call_tool(
            "get_sales_summary",
            arguments={
                "start_date": "2026-12-31",
                "end_date": "2026-12-01"
            }
        )

        assert invalid_date.isError

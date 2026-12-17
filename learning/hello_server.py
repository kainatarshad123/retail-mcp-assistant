
from mcp.server.fastmcp import FastMCP

# Initialize the MCP server
mcp = FastMCP("RetailMCP Learning Server")


@mcp.tool()
def greet(name: str) -> str:
    """Greet a user by their name."""
    return f"Hello, {name}! Welcome to RetailMCP."


if __name__ == "__main__":
    mcp.run(transport="stdio")

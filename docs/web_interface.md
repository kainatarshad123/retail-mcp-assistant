# Web interface

The final RetailMCP workspace is served by web_server.py (Starlette/Uvicorn) using web/index.html, web/app.js and web/styles.css. It replaces the earlier Streamlit UI as the recommended interface.

```cmd
python -m uvicorn web_server:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. If occupied, use port 8001. The shared app/web_runtime.py is not an obsolete UI: it provides MCP session and agent runtime functions used by the final workspace and evaluator.

For features, architecture, context handling and responsive checks, see [browser_workspace.md](browser_workspace.md), [architecture.md](architecture.md) and [test_plan.md](test_plan.md).

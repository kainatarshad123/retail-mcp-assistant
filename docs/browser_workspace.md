# RetailMCP browser workspace

This is the recommended final browser frontend. It supersedes the older Streamlit prototype. The command-line client and shared app/web_runtime.py remain part of the architecture.

## Stack

- HTML, CSS, JavaScript and a canvas chart: no Node build or external CDNs.
- Starlette and Uvicorn serve the local HTTP interface. Install the repository requirements in the virtual environment.
- Existing MCP tool server, SQLite services, existing Gemini agent, and its tracing adapter.

The browser calls a local HTTP adapter. The adapter opens an MCP stdio connection and calls the existing six tools. It never executes SQL directly. The chat path reuses the existing Gemini-driven agent. A chart of month-to-date cumulative sales is calculated from individual daily sales summaries returned by MCP, including zero-sale days. No sales values are hardcoded.

## Run in Windows CMD

Activate the project's virtual environment and confirm the seed database and private .env file already exist.

```cmd
python -m uvicorn web_server:app --host 127.0.0.1 --port 8000
```

Then open http://127.0.0.1:8000 in Chrome. Keep it local; no cloud deployment is required.

## Tests

```cmd
python -m pytest -v
```

The added route tests use mocked runtime responses to test HTTP handling independently of Gemini and MCP. The existing tests verify service and MCP behavior. A real browser and agent smoke test is still required.

## Smoke test

1. Verify the dashboard with your seeded sample CSVs: 8 products, 70 units, 4 products at/below threshold (including one out of stock), 222,600 PKR inventory value and 62,000 PKR revenue in December 2026 after the last fixture sale. Cumulative daily revenue should finish at 62,000 PKR.
2. On Inventory, search for Headphones; inspect SKU P003. Check P002 with quantity 5; expect a shortage (2 available).
3. On AI assistant, choose Check an order and inspect the actual MCP execution details. Answer and trace should match the real tool results. Submit a short follow-up such as 'when will it be restocked?' or 'five units' and verify that the prior product is understood, current facts are verified through MCP, and no unavailable restock schedules are invented. If the assistant asks which item, reply with only its name and check that the previous question is answered.
4. Ask for an invalid SKU and verify a clear error. Confirm read-only tools cannot modify inventory.
5. New chat should clear the displayed history. Refresh should reload dashboard data without invoking Gemini.

## Security and limitations

The launch command binds to loopback only; the HTTP adapter rejects other host names and non-local browser origins on JSON POSTs. Requests and selected quantities are bounded and tool results are rendered as text, not injected as HTML. The UI does not expose the API key and sends questions and selected business data to Gemini only through the existing agent. The UI retains displayed messages and the six most recent completed question/answer pairs in browser memory. Those bounded text pairs accompany each new question to the existing agent for context; they are not proof of current business data. The browser transmits no raw historical tool traces, and the application does not store conversation memory on disk. New chat, closing the tab or refreshing the page discards context. Gemini receives this recent history when another question is asked. This is a local sample-data assessment, not a production multi-user application.

The final 59-test suite passed, including route and analytics checks; the manual visual checklist still needs a separate final browser smoke review.

## Responsive interface

The same interface adapts to desktop, tablet, and mobile. Wide screens use a sidebar and multi-column dashboard; smaller screens stack panels, and phones use labeled bottom navigation and inventory rows presented as readable cards. The assistant's scrollable conversation area and bottom composer remain available without making the entire conversation the page scrollbar. Check at 320, 390, 768, 1024, and 1440 CSS pixels in Chrome DevTools, including long answers and the tool-activity panel.

## Sales analytics and theme

The Sales page provides a selected date range (at most 90 days), actual MCP totals, equal-length previous-period comparison and non-overlapping daily or seven-day revenue buckets. Financial averages and comparison percentages use integer minor units and Decimal arithmetic; zero denominators return unavailable values. The report checks bucket totals against the full-period summary. Exports are generated locally in the browser and formula-like text is escaped. The Inventory page reports exact stock shortfalls and minimum quantity needed to exceed the reorder threshold (not a purchasing forecast). Both themes preserve data and visual status semantics; the browser remembers only the theme selection across reloads.

See evaluation_protocol.md for benchmark commands and test_plan.md for the manual UI checklist.

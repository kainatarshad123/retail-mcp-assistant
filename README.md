# RetailMCP | Business Inventory & Sales Assistant

RetailMCP is a local, read-only inventory and sales workspace for a small retail business. It combines a browser dashboard and a Gemini-powered natural-language assistant with six Model Context Protocol (MCP) tools. The language model selects tools and explains results; deterministic Python and SQLite services calculate business facts.

**Author:** Kainat Arshad  
**Assessment:** Wickygenius AI Automation & Agentic AI Internship  
**Data:** Fictional electronics-store fixtures (8 products, 10 sales records)  
**Status:** Local assessment prototype; final technical benchmark completed on December 21, 2026.

## Features

- **Overview:** inventory totals, stock health, cumulative month-to-date revenue and restocking priorities.
- **Inventory:** case-insensitive search, product details, order quantity checks, shortages and restocking thresholds.
- **Sales:** inclusive date range, totals, previous equal-length period comparison, revenue buckets and CSV export.
- **AI assistant:** Gemini-driven MCP tool selection, multi-step tool calls, bounded recent conversation context, visible execution traces and clear handling of missing data.
- **Interface:** light and dark themes, responsive desktop/tablet/phone layout and collapsible desktop navigation.
- **Reliability:** validated tool inputs, read-only business operations, bounded model/tool loops and connection-error retry.

## Architecture

```mermaid
flowchart LR
    B["Browser: HTML / CSS / JS"] --> W["Local Starlette HTTP adapter"]
    W --> R["Workspace and analytics runtime"]
    W --> A["Agent runtime"]
    T["CLI"] --> A
    A <-->|"Function declarations and results"| G["Gemini API"]
    A --> C["MCP client"]
    R --> C
    C <-->|"Local stdio"| M["FastMCP server: 6 tools"]
    M --> S["Validation + services"]
    S --> D[("Read-only SQLite")]
    F["Fictional CSV fixtures"] --> I["Seed script"]
    I --> D
```

The dashboard and reports obtain data through MCP without involving the language model. The natural-language path uses the same tools and sends relevant questions, context and results to Gemini. See [architecture](docs/architecture.md) for details.

## MCP tools

| Tool | Capability |
|---|---|
| `search_products` | Find products by name, SKU or category |
| `get_product_details` | Retrieve a known SKU and its price, stock and threshold |
| `check_stock` | Verify whether a requested quantity is available |
| `get_low_stock_products` | Find products at or below their reorder threshold |
| `get_sales_summary` | Total sales records, units and revenue within an inclusive date range |
| `get_inventory_summary` | Product and unit counts, low/out-of-stock counts and retail stock value |

See [tool contracts and examples](docs/mcp_tools.md).

## Quick start (Windows CMD)

Verified environment: Windows, Python 3.14.6, MCP SDK 1.30.0 and pytest 9.2.0. Other environments have not been formally tested. Install compatible dependencies from the repository's requirements file.

From the repository root:

```cmd
py -3.14 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python -m scripts.seed_database
```

For the AI assistant only, create a private environment file if it does not already exist:

```cmd
copy .env.example .env
```

Configure your own API key and supported model in that file:

```dotenv
GEMINI_API_KEY=YOUR_OWN_KEY
GEMINI_MODEL=gemini-3.1-flash-lite
```

Never commit real credentials. Gemini availability, quota and network access depend on your account and connection.

### Launch the browser workspace

```cmd
python -m uvicorn web_server:app --host 127.0.0.1 --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Leave the server terminal running. If port 8000 is occupied, use `--port 8001` and open the corresponding URL. The dashboard, inventory and sales paths do not require Gemini generation. The assistant does.

### Optional CLI and MCP Inspector

```cmd
python agent_client.py
```

The standalone MCP server communicates over stdio, not through a browser port. To inspect tool schemas and invoke individual tools, install Node.js/npm and run:

```cmd
npx -y @modelcontextprotocol/inspector "%CD%\.venv\Scripts\python.exe" "%CD%\mcp_server.py"
```

Inspector launches its own MCP subprocess. Keep Inspector access tokens private.

## Example questions

- Find headphones and tell me the SKU.
- Can I fulfill an order of five wireless mice? Find the product and check availability.
- Which products need restocking?
- What was our revenue from December 1 through December 17, 2026?
- Give me an inventory overview.
- Show product P999.

For contextual follow-ups in the browser, ask about a product and then refer to it using a short phrase or quantity. The assistant should verify current facts and admit when information is unavailable.

## Verified fixture values

| Metric | Expected result |
|---|---:|
| Distinct products | 8 |
| Units currently in stock | 70 |
| Low stock (includes out of stock) | 4 |
| Out of stock | 1 |
| Retail inventory value | PKR 222,600.00 |
| Revenue, Dec 1–17, 2026 | PKR 62,000.00 |
| Units sold, same period | 25 |
| Sales records, same period | 10 |
| Revenue, November 2026 | PKR 0.00 |

Current stock is a snapshot, not calculated by subtracting recorded sales. Revenue uses historical sale prices; retail inventory value uses current retail prices. Neither is profit. Future restock dates are not present in the fixtures.

## Evaluation

| Evaluation | Observed result | Latency / duration |
|---|---:|---:|
| Automated pytest suite | 59/59 passed | 10.77 s total |
| Deterministic MCP tool benchmark | 16/16 passed | 11.85 ms median |
| Initial live agent benchmark | 5/12 passed; 2 review; 5 errors | 3,688.86 ms median |
| Improved live agent benchmark | 12/12 passed | 3,633.98 ms median |
| Manual review of improved answers | 12/12 consistent with fixture criteria | — |

The automatic agent check rate rose from 41.67% to 100% on the same 12 fixture-specific scenarios. Improvements included bounded connection retry, clearer unsupported-operation responses and deterministic missing-SKU handling. The later run also used a five-second inter-case pause. Network conditions, nondeterministic model behavior and pacing may affect the comparison. These results do not establish general AI accuracy or production readiness.

Reproduce the tests and generate fresh reports without overwriting the recorded baseline:

```cmd
python -m pytest -v
python -m scripts.evaluate_retail --mode tools --output reports\tool_evaluation_rerun.json
python -m scripts.evaluate_retail --mode agent --pause 5 --output reports\agent_evaluation_rerun.json
```

The first two commands do not require Gemini generation. The live agent benchmark calls Gemini and may consume API quota. See [evaluation protocol and results](docs/evaluation_protocol.md) and the original JSON/Markdown evidence in `reports/`.

## Repository map

```text
app/             Database, validation, services, context, model retry and analytics
data/            CSV fixtures; locally generated SQLite database
docs/            Requirements, architecture, evaluation, security and walkthrough
reports/         Baseline and improved benchmark evidence
scripts/         Database seeding and evaluation runner
tests/           Service, MCP, web, conversation, analytics, retry and evaluator tests
web/             index.html, app.js, styles.css
agent_client.py  Terminal agent and model-driven tool loop
mcp_server.py    FastMCP stdio server
web_server.py    Local Starlette adapter
.env.example     Credential placeholders only
requirements.txt Project dependencies
```

The earlier Streamlit UI is superseded by the browser workspace. The shared `app/web_runtime.py` remains necessary for MCP sessions and agent tracing.

## Security, privacy and limitations

- Read-only SQLite connections and parameterized queries; no arbitrary SQL or business write tool.
- Local loopback binding, trusted hosts, JSON input validation and bounded execution.
- Credentials stay server-side; use fictional or otherwise authorized data with Gemini.
- Conversation context is bounded and kept in browser memory; reload or New chat clears it. Theme preference can persist locally.
- No production authentication, multi-tenant access control, inventory mutations, procurement scheduling, real-time supplier feed or persistent chat history.
- The tests and benchmarks are scoped to the provided fixtures. Responsive layout and browser flows also need visual/manual smoke checks, not only unit tests.

See [security](docs/security.md), [PRD](docs/PRD.md), [browser workspace](docs/browser_workspace.md), [test plan](docs/test_plan.md), [AI use disclosure](docs/ai_use_disclosure.md) and [demo guide](docs/demo_script.md).

## References

- [Panaversity Learn MCP](https://github.com/panaversity/learn-mcp) — initial learning and tool design.
- [MCP Python SDK v1](https://py.sdk.modelcontextprotocol.io/v1/) — tool server and client APIs.
- [Google Gen AI SDK](https://googleapis.github.io/python-genai/) — model function calling.
- [MCP Inspector](https://github.com/modelcontextprotocol/inspector) — manual tool discovery and invocation.

**Developer:** [Kainat Arshad](https://github.com/kainatarshad123)

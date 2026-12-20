# Technical Architecture

## Components

| File | Responsibility |
|---|---|
| `app/database.py` | SQLite schema, connection configuration, read-only default, foreign keys and indexes |
| `app/schemas.py` | Request validation and Pydantic response models |
| `app/services.py` | Parameterized queries and deterministic business logic |
| `mcp_server.py` | FastMCP tool registration, metadata, service dispatch and sanitized errors |
| `agent_client.py` | Gemini-backed tool selection loop, MCP client session, terminal rendering |
| `scripts/seed_database.py` | CSV parsing, date validation, transactional upserts |
| `app/conversation.py` | Validate recent question/answer pairs and build contextual prompts |
| `app/model_retry.py` | Bounded retry for connection errors/timeouts |
| `app/web_runtime.py` | Shared MCP sessions, Gemini invocation and trace adapter |
| `app/workspace_runtime.py` | MCP-backed dashboard, search and stock adapters |
| `app/sales_analytics.py` | Date validation, report buckets, comparison and exact averages |
| `web_server.py` | Local Starlette HTTP adapter, validation and request bounds |
| `web/` | Browser application, styling, rendering and exports |
| `scripts/evaluate_retail.py` | Deterministic MCP and live model benchmarks |
| `tests/` | Service, MCP, web, analytics, conversation, retry and evaluator tests |

## System flow

```mermaid
sequenceDiagram
    participant U as User
    participant A as Agent client
    participant G as Gemini model
    participant M as MCP server
    participant S as Business services
    participant D as SQLite
    U->>A: Can I fulfill five wireless mice?
    A->>M: List available tools
    M-->>A: Tool schemas
    A->>G: Question and function declarations
    G-->>A: Request search_products
    A->>M: call_tool(search_products)
    M->>S: Validate and execute search
    S->>D: Parameterized SELECT
    D-->>S: SKU P002
    S-->>M: Structured product result
    M-->>A: Tool result
    A->>G: Product result
    G-->>A: Request check_stock(P002, 5)
    A->>M: call_tool(check_stock)
    M->>S: Check available quantity
    S->>D: Parameterized lookup
    D-->>S: Quantity 2
    S-->>M: can_fulfill false
    M-->>A: Structured stock result
    A->>G: Stock result
    G-->>A: Explanation
    A-->>U: Cannot fulfill: only 2 units available
```

The agent discovers tools at connection initialization and uses their schemas. The model proposes calls; Python restricts execution to the intersection of discovered and explicitly approved business tools. Each answer is bounded by six reasoning rounds and ten tool calls. Structured tool results are returned to the model. A successful expected business-tool error (for example an absent SKU) is handled as an error rather than invented data.

## Browser paths and context

```mermaid
flowchart TD
    B["Browser workspace"] --> H["Starlette / Uvicorn — loopback"]
    H --> O["Overview / inventory adapter"]
    H --> S["Sales analytics adapter"]
    H --> C["Chat + validated recent context"]
    O --> M["Shared local MCP session"]
    S --> M
    C --> A["Agent loop"]
    A <-->|"Bounded model retry"| G["Gemini API"]
    A --> M
    M --> T["Six FastMCP tools"]
    T --> D[("SQLite / read-only")]
```

The browser retains up to six recent completed question/answer pairs for contextual prompts. It does not retain prior raw tool traces as factual evidence in future prompts. Fresh queries retrieve current data from MCP. Reloading or starting a new chat discards the conversation. Overview, inventory and analytics use deterministic adapters without Gemini. Analytics aggregates daily or seven-day summaries and checks bucket totals against the requested full-period result.

The HTTP adapter serves static assets and local APIs: GET / and /api/dashboard; POST /api/search, /api/product, /api/sales and /api/chat. Requests are validated and concurrent business operations are bounded. The assistant's model requests use at most three connection attempts per generation, with two- and four-second backoff delays; other errors propagate instead of being retried indefinitely.

## Data model

```mermaid
erDiagram
    PRODUCTS ||--o{ SALES : has
    PRODUCTS {
        text sku PK
        text name
        text category
        integer price_minor
        integer stock_quantity
        integer reorder_threshold
    }
    SALES {
        text sale_id PK
        text product_sku FK
        text sale_date
        integer quantity
        integer unit_price_minor
    }
```

- PKR amounts are stored in integer paisa and presented as exact decimal strings.
- Stock fields are current snapshots, independent of sales history.
- Prices on sales records are historical; discounts remain represented correctly.
- Foreign keys, primary keys and CHECK constraints support relational integrity.
- Sales date and product indexes support common lookups.
- `RETAILMCP_DB_PATH` optionally selects a test database. Normal usage defaults to `data/retail.db`.

## Tool contracts

| Tool | Arguments | Output |
|---|---|---|
| search_products | query, optional limit (1–50) | Returned count and matching products |
| get_product_details | sku | Product record or tool error |
| check_stock | sku, optional positive requested_quantity | Availability, status and can_fulfill |
| get_low_stock_products | optional limit (1–50) | Total low-stock count, returned count, product list |
| get_sales_summary | start_date, end_date (YYYY-MM-DD) | Sales records, units, revenue |
| get_inventory_summary | none | Product, unit, low/out-of-stock and retail value aggregates |

## Security controls

1. Database connections default to read-only; only the separate local seed script writes.
2. Parameterized SQL binds inputs rather than concatenating user-provided values.
3. Escaped wildcard characters make search terms literal.
4. Pydantic checks lengths, quantity, limits and date format/order.
5. Tool annotations describe read-only behavior; enforcement is in the actual database connection and server capabilities.
6. Expected errors are converted to MCP tool errors. Internal database failures are logged locally and sanitized for users.
7. The client restricts execution to approved discovered tools and enforces maximum reasoning rounds and calls.
8. Private keys remain in .env. Only fictional data is included in this project.

## Design tradeoffs

- SQLite and stdio keep setup lightweight for a small local assessment. A remote deployment would require additional authentication, authorization, monitoring and hardened configuration.
- Deterministic SQL is more suitable for quantities and money than language-model arithmetic.
- Explicit model-driven MCP execution makes tool-call logs visible for the walkthrough. LangGraph is not necessary for this limited workflow.
- The optional Gemini service enables natural language but adds external provider dependency and data disclosure considerations. The MCP server and its tests remain independent.
- This prototype is read-only and has bounded in-session context, not persistent conversation memory. It should not be presented as a production-ready ERP system.

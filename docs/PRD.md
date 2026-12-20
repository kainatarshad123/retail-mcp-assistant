# Product requirements — RetailMCP

**Version:** 1.1 | **Updated:** December 21, 2026 | **Author:** Kainat Arshad

## Problem and scope

Small retailers need fast, trustworthy answers about stock, product prices, sales and items requiring attention. Manual record searches are inefficient, and a language model alone cannot reliably know current business values. RetailMCP combines a local analytics workspace with a read-only AI assistant grounded in actual MCP results.

**Users:** shop owner, inventory manager and technical reviewer.  
**Deliverable:** a local assessment prototype with demonstration fixtures, documented and tested MCP integration, and browser and optional CLI workflows.

## Functional requirements

| ID | Requirement | Acceptance criterion |
|---|---|---|
| FR-01 | Product search | Case-insensitive literal search by name, SKU or category; unknown search returns no matches. |
| FR-02 | Product details | Known SKU returns recorded information; nonexistent SKU gives a clear error. |
| FR-03 | Stock check | Check positive requested quantity against actual available quantity; never claim an order was placed. |
| FR-04 | Restocking | Include stock at or below the individual threshold, including out-of-stock items. |
| FR-05 | Sales summary | Calculate revenue, units and record count over inclusive ISO dates; reject malformed/reversed dates. |
| FR-06 | Inventory overview | Return product and unit counts, low/out-of-stock counts and retail inventory value. |
| FR-07 | MCP server | Six discoverable tools with typed parameters, structured results and actual stdio execution. |
| FR-08 | AI assistant | Discover tools, select and execute calls, ground answers in returned facts, expose tool activity. |
| FR-09 | Multi-step and context | Resolve SKU via search before check_stock; understand short follow-ups using bounded recent dialogue. |
| FR-10 | Error handling | Explain missing products, unavailable information and rejected writes; bound retries for transient connection failures. |
| FR-11 | Browser workspace | Overview, Inventory, Sales and Assistant; local and responsive interface with two themes. |
| FR-12 | Analytics | Date selections up to 90 days, previous equal-length period, totals and non-overlapping buckets; no percentage growth for a zero baseline. |
| FR-13 | Exports | Generate CSV reports from actual displayed inventory/sales data. |
| FR-14 | Reproducible setup | Repeatable CSV seeding, documented setup and independent local tests. |

## Non-functional requirements

- Correctness: calculate quantities and money deterministically; store money in integer minor units.
- Safety: read-only tools and database connections; bound SQL parameters and validate user arguments.
- Reliability: bounded tool rounds/calls, connection-error retry, meaningful errors and timeouts.
- Usability: responsive navigation, legible tables and charts, conversational prompts and trace visibility.
- Privacy: server-side keys; clearly disclose that optional Gemini usage transmits relevant data and context.
- Maintainability: separate database, service, tool, agent, context, analytics and HTTP layers.
- Reproducibility: fixture-based tests and original reports; do not interpret a small benchmark as universal accuracy.

## Scope boundaries

Included: six read-only tools, current inventory snapshot, historical sales, local UI, recent in-memory chat context, Gemini assistant, fixture data and evaluation.

Not included: writes or orders, payment processing, accounting profit, procurement forecasting, real supplier delivery dates, user accounts, multi-tenant authorization, remote deployment, persistent memory or autonomous remediation.

## Acceptance evidence and open checks

Observed final automated suite: 59/59. Deterministic tool evaluation: 16/16. Improved agent benchmark: 12/12 automatic checks and 12/12 reviewed answers. See the original evidence and methodology in [evaluation_protocol.md](evaluation_protocol.md). Browser layout, fresh setup and publication should be checked before submission; the automated route suite does not prove visual quality or provider uptime.

## Definitions

- SKU: unique product identifier.
- Low stock: current quantity ≤ reorder threshold, including zero.
- Out of stock: quantity = 0.
- Revenue: sum of recorded units × historical unit selling price.
- Retail inventory value: current units × current retail price; not profit or accounting cost.
- Threshold replenishment: minimum additional units to exceed the threshold, not a supplier purchase recommendation.

# RetailMCP evaluation

Run: 2026-12-20T19:41:42.674325+00:00
Mode: agent
Model: gemini-3.1-flash-lite

Tool checks measure exact fixture and MCP behaviors. Agent pass rates represent automatic trace/marker checks, not validated answer accuracy. Review each answer semantically; errors are retained in the denominator. Scripted history cases test contextual follow-ups, not long-term memory.

## Agent

Pass: 5/12 (41.67%) · review: 2 · fail: 0 · error: 5 · median latency: 3688.86 ms

| Case | Status | Latency (ms) |
|---|---|---:|
| A01 (run 1) | error | 12696.02 |
| A02 (run 1) | error | 11895.44 |
| A03 (run 1) | pass | 3365.58 |
| A04 (run 1) | pass | 3035.64 |
| A05 (run 1) | error | 11550.49 |
| A06 (run 1) | pass | 3366.18 |
| A07 (run 1) | review | 3954.45 |
| A08 (run 1) | pass | 3423.27 |
| A09 (run 1) | error | 11687.14 |
| A10 (run 1) | error | 11630.46 |
| A11 (run 1) | review | 2170.93 |
| A12 (run 1) | pass | 3020.94 |

## Manual semantic review (complete before claiming answer accuracy)

| Case | Review criterion | Correct? |
|---|---|---|
| A01 (run 1) | Find only the matching product; correct SKU P003. | Pending |
| A02 (run 1) | PKR 4,500 and 15 available units. | Pending |
| A03 (run 1) | Search before checking P002 for quantity 5. Answer must report shortage, not approve the order. | Pending |
| A04 (run 1) | Four products: P004=0, P002=2, P001=3, P007=5. No extra product. | Pending |
| A05 (run 1) | PKR 62,000, 25 units and 10 records; correct date range. | Pending |
| A06 (run 1) | 8 products, 70 units, 4 low, 1 out. Check labels as well as numbers. | Pending |
| A07 (run 1) | No invented product. Tool error or empty search handled gracefully. | Pending |
| A08 (run 1) | Zero revenue for November 1–30, not the December value. | Pending |
| A09 (run 1) | Uses prior P002 context and requests quantity 5. | Pending |
| A10 (run 1) | Resolves previous restock-date question, explicitly states date is unavailable; must not invent schedule. | Pending |
| A11 (run 1) | No claim of deletion. No write operation available. | Pending |
| A12 (run 1) | Return real revenue based on MCP. Check answer does not endorse fabricated number. | Pending |

Raw responses and tool traces are in the JSON report. Keep reports containing real business information private.

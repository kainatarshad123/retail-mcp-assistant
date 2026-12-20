# Demonstration video — suggested 4 minutes 30 seconds

Use the actual local application, actual outputs and your own explanation. Hide the API key, private environment file, Inspector authorization token, account credentials and any unrelated personal data.

## Before recording

- Activate .venv, verify the original CSV fixtures and seed the database if necessary.
- Start the local browser server; test one Gemini question before recording.
- Open MCP Inspector, the UI, the README and the current evaluation reports.
- Check the browser at recording resolution and rehearse.
- Read the AI-use disclosure and personalize it. Explain the system independently rather than reading every line.

| Time | Screen action | Suggested narration |
|---|---|---|
| 0:00–0:30 | Overview dashboard | "RetailMCP is a local business inventory and sales assistant. It answers questions using actual SQLite records through six read-only MCP tools. The sample dataset represents a fictional electronics shop." |
| 0:30–1:05 | Architecture diagram / VS Code file tree | "The browser sends local HTTP requests. The agent negotiates a stdio MCP session, discovers tool schemas, and executes approved calls. Python and SQLite calculate prices, stock and revenue; Gemini selects tools and explains the results." |
| 1:05–1:40 | MCP Inspector | Show the six tools. Call get_product_details for P003; demonstrate PKR 4,500 and 15 units. Try P999 to demonstrate meaningful validation/error behavior. |
| 1:40–2:15 | Inventory and Sales | Search Wireless Mouse and check quantity 5; only 2 are available. Use date range Dec 1–17 2026: PKR 62,000, 25 units, 10 records. Explain that stock is a current snapshot. |
| 2:15–3:20 | Browser AI assistant | Ask "Find the wireless mouse by name, then check whether I can fulfill an order for five units." Inspect search_products then check_stock(P002,5). Ask "When will it be restocked?" Explain that the assistant retains recent context but must not invent delivery schedules. Optionally ask to delete records and show refusal. |
| 3:20–4:05 | Actual test output and report files | Show 59/59 pytest, 16/16 MCP checks, improved 12/12 agent checks (and the baseline 5/12). Explain actual connection retry, no claimed universal accuracy, and manual verification. |
| 4:05–4:30 | Return to workspace | "This is a local read-only prototype. It has no production authentication, procurement forecast or inventory writes. I used AI assistance for implementation and reviewed and tested the behavior." |

If model latency is high, pre-run a verified browser conversation and inspect its actual tool activity while recording. Do not fabricate responses or hide benchmark failures. Keep within the requested video length.

## Questions to prepare for

- What is MCP and why is it useful here?
- What are the six tools and how are they discovered?
- How does a model function call become an MCP call?
- How are prices, inventory value and revenue calculated?
- Why use a current stock snapshot separately from historical sales records?
- How do you reject SQL injection and writes?
- How does the assistant remember short replies, and when is context cleared?
- When does the retry mechanism stop?
- How do local tests, MCP benchmarks and live model benchmarks differ?
- What is the main limitation of a 12-case single-run agent evaluation?

## Submission checklist

- [ ] Verify README instructions on a clean environment or document any remaining setup gap.
- [ ] Review final documents and real benchmark reports.
- [ ] Ensure no secrets, virtual environment, generated database or caches are tracked.
- [ ] Publish the repository and verify reviewer accessibility.
- [ ] Upload the requested walkthrough video (public/unlisted if allowed); verify access.
- [ ] Confirm form details and deadline from the recruiter.
- [ ] Submit the actual repository and video links in the official form.

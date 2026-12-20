"""HTTP adapter tests, isolated from Gemini and the MCP subprocess."""
from starlette.testclient import TestClient

import web_server


def test_workspace_serves_frontend():
    with TestClient(web_server.app, base_url="http://localhost") as client:
        assert "RetailMCP" in client.get("/").text
        assert client.get("/assets/styles.css").status_code == 200
        assert client.get("/assets/app.js").status_code == 200


def test_dashboard_adapter(monkeypatch):
    async def fake_dashboard():
        return {"tool_count": 6, "sales": {"revenue_pkr": "62000.00"}}
    monkeypatch.setattr(web_server, "dashboard_data", fake_dashboard)
    with TestClient(web_server.app, base_url="http://localhost") as client:
        response = client.get("/api/dashboard")
        assert response.status_code == 200
        assert response.json()["sales"]["revenue_pkr"] == "62000.00"


def test_search_adapter(monkeypatch):
    async def fake_search(query):
        assert query == "Headphones"
        return {"products": [{"sku": "P003"}]}
    monkeypatch.setattr(web_server, "search_inventory", fake_search)
    with TestClient(web_server.app, base_url="http://localhost") as client:
        response = client.post("/api/search", json={"query": " Headphones "})
        assert response.status_code == 200
        assert response.json()["products"][0]["sku"] == "P003"


def test_stock_validation(monkeypatch):
    async def fake_product(sku, quantity):
        assert (sku, quantity) == ("P002", 5)
        return {"found": True, "availability": {"can_fulfill": False}}
    monkeypatch.setattr(web_server, "inspect_product", fake_product)
    with TestClient(web_server.app, base_url="http://localhost") as client:
        assert client.post("/api/product", json={"sku": "P002", "quantity": -1}).status_code == 400
        assert client.post("/api/product", json={"sku": "P002", "quantity": True}).status_code == 400
        response = client.post("/api/product", json={"sku": "P002", "quantity": 5})
        assert response.status_code == 200
        assert response.json()["availability"]["can_fulfill"] is False


def test_chat_isolation_and_validation(monkeypatch):
    async def fake_answer(question):
        return {"answer": question, "trace": [{"tool": "get_inventory_summary"}]}
    monkeypatch.setattr(web_server, "answer_question", fake_answer)
    with TestClient(web_server.app, base_url="http://localhost") as client:
        r = client.post("/api/chat", json={"question": "inventory overview"})
        assert r.status_code == 200
        assert r.json()["trace"][0]["tool"] == "get_inventory_summary"
        assert '"inventory overview"' in r.json()["answer"]
        followup = client.post("/api/chat", json={
            "question": "wireless mouse",
            "history": [{
                "question": "When will it be restocked?",
                "answer": "Which product are you asking about?",
            }],
        })
        assert followup.status_code == 200
        prompt = followup.json()["answer"]
        assert "When will it be restocked?" in prompt
        assert "Which product are you asking about?" in prompt
        assert prompt.endswith('"wireless mouse"')
        assert client.post("/api/chat", json={
            "question": "hi", "history": [{"question": "hi", "answer": "x" * 1801}],
        }).status_code == 400
        fresh = client.post("/api/chat", json={"question": "wireless mouse", "history": []})
        assert "When will it be restocked?" not in fresh.json()["answer"]
        assert client.post("/api/chat", json={"question": " "}).status_code == 400
        assert client.post("/api/chat", json={"question": "hi"}, headers={"Origin": "https://example.com"}).status_code == 400


def test_non_local_host_rejected():
    with TestClient(web_server.app, base_url="http://untrusted.example") as client:
        assert client.get("/").status_code == 400

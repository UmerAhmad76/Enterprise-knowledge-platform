"""Smoke test against a running local demo API. No dependency overrides."""
import httpx

with httpx.Client(base_url="http://localhost:8000", timeout=30, trust_env=False) as client:
    assert client.get("/health").status_code == 200
    assert client.get("/health/db").status_code == 200
    assert client.post("/chat", json={"question": "leave"}).status_code == 401

    def login(email):
        result = client.post("/auth/dev-token", json={"tenant_slug": "acme", "email": email})
        result.raise_for_status()
        return {"Authorization": f"Bearer {result.json()['access_token']}"}

    alice = login("alice@acme.test")
    bob = login("bob@acme.test")
    response = client.post("/chat", headers=alice, json={"question": "How many days of annual leave do employees get?"})
    response.raise_for_status()
    answer = response.json()
    assert "twenty days" in answer["answer"] and answer["citations"]
    chunk_url = "/chunks/" + answer["citations"][0]["chunk_id"]
    assert client.get(chunk_url, headers=alice).status_code == 200
    assert client.get(chunk_url, headers=bob).status_code == 404
    result = client.post("/search", headers=alice, json={"question": "salary reviews"})
    result.raise_for_status()
    assert all(item["title"] != "Salary Reviews" for item in result.json())
    feedback = {"query_id": answer["query_id"], "rating": -1, "comment": "Smoke test"}
    assert client.post("/feedback", headers=bob, json=feedback).status_code == 404
    assert client.post("/feedback", headers=alice, json=feedback).status_code == 200
    result = client.post("/chat", headers=bob, json={"question": "When are salary reviews held?"})
    result.raise_for_status()
    assert "every March" in result.json()["answer"]
    assert all(c["title"] != "Leave Policy" for c in result.json()["citations"])
print("Live HTTP smoke: PASS")

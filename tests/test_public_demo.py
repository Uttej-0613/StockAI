from fastapi.testclient import TestClient
from backend.public_demo import app

def test_demo():
    with TestClient(app) as client:
        assert client.get("/api/v1/health").json()["mode"] == "fictional_sample"
        snapshot = client.get("/api/v1/market/DEMO").json()
        assert len(snapshot["history"]) == 60 and snapshot["sma50"] is not None
        assert client.get("/api/v1/market/AAPL").status_code == 404
        result = client.post("/api/v1/chat", json={"question":"What risks did the fictional company report?","symbol":"DEMO","top_k":5})
        assert result.status_code == 200
        assert result.json()["mode"] == "retrieval_only"
        assert result.json()["sources"]
        assert client.post("/api/v1/documents/ingest").status_code in (404,405)
        assert client.post("/api/v1/watchlist").status_code in (404,405)

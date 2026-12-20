import time
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
import render_app as public
from backend.config import get_settings

class GuestTests(unittest.TestCase):
    def setUp(self):
        self.a = TestClient(public.app, base_url="https://test.example")
        self.b = TestClient(public.app, base_url="https://test.example")

    def tearDown(self):
        self.a.close()
        self.b.close()
        for g in public.guests.values():
            g.last_seen -= public.IDLE_SECONDS + 1
        public.prune()

    def test_guest_access_isolation_and_no_paid_calls(self):
        cfg = get_settings()
        with patch.object(cfg, "api_key", "test-only"), patch.object(cfg, "openai_api_key", "test-only"), patch("backend.services.rag.OpenAI") as provider:
            root = self.a.get("/")
            self.assertEqual(root.status_code, 200)
            self.assertNotIn("www-authenticate", root.headers)
            self.assertIn("HttpOnly", root.headers["set-cookie"])
            self.assertEqual(self.a.get("/api/v1/documents").json(), {"documents": []})
            self.assertEqual(self.b.get("/api/v1/documents").json(), {"documents": []})
            r = self.a.post("/api/v1/documents/ingest", files={"file":("private.txt", b"UniqueZebraRevenue grew because of subscription renewals.", "text/plain")})
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(r.json()["embedding"], "lexical_fallback")
            query = {"question":"UniqueZebraRevenue"}
            one = self.a.post("/api/v1/chat", json=query).json()
            two = self.b.post("/api/v1/chat", json=query).json()
            self.assertEqual(one["mode"], "retrieval_only")
            self.assertEqual(one["sources"][0]["source"], "private.txt")
            self.assertEqual(two["sources"], [])
            self.assertEqual(self.b.get("/api/v1/documents").json(), {"documents":[]})
            self.a.post("/api/v1/watchlist", json={"symbol":"AAPL"})
            self.assertEqual(self.a.get("/api/v1/watchlist").json()["symbols"], ["AAPL"])
            self.assertEqual(self.b.get("/api/v1/watchlist").json()["symbols"], [])
            self.b.delete("/api/v1/watchlist/AAPL")
            self.assertEqual(self.a.get("/api/v1/watchlist").json()["symbols"], ["AAPL"])
            provider.assert_not_called()

    def test_limits_cookie_and_expiration(self):
        self.a.get("/api/v1/documents")
        key = self.a.cookies.get(public.COOKIE).split(".")[0]
        g = public.guests[key]
        self.assertTrue(g.path.exists())
        self.assertEqual(self.a.post("/api/v1/watchlist", json={"symbol":"AAPL"}, headers={"Origin":"https://evil.example"}).status_code, 403)
        self.assertEqual(self.a.post("/api/v1/chat", content="x"*20000).status_code, 413)
        self.assertEqual(self.a.post("/api/v1/documents/ingest", files={"file":("big.txt", b"x"*(5*1024*1024+1))}).status_code, 413)
        g.last_seen -= public.IDLE_SECONDS + 1
        public.prune()
        self.assertFalse(g.path.exists())
        self.assertEqual(self.a.get("/api/v1/watchlist").json(), {"symbols":[]})

    def test_local_auth_unchanged(self):
        cfg=get_settings()
        with patch.object(cfg, "api_key", "test-only"):
            local = TestClient(public.inner)
            self.assertEqual(local.get("/").status_code, 401)

if __name__ == "__main__":
    unittest.main()

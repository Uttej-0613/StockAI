"""Read-only fictional market and evidence demo. No external API calls."""
import os
os.environ["OPENAI_API_KEY"] = ""
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import math
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from backend.config import get_settings
from backend.schemas import ChatRequest
from backend.services import storage
from backend.services.market import _rsi
from backend.services.rag import ingest, answer

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = b"""Fictional Example Industries: training report. The fictional company reported three risks: rising input costs, supply delays, and customer concentration. Its simulated mitigation plan diversifies suppliers and maintains inventory buffers. These are invented educational examples, not information about a real security."""
@asynccontextmanager
async def lifespan(app):
    with tempfile.TemporaryDirectory(prefix="stockai-demo-") as directory:
        settings = get_settings()
        settings.database_path = str(Path(directory) / "sample.sqlite")
        settings.openai_api_key = None
        storage.initialize()
        ingest("fictional-example-report.txt", SAMPLE)
        yield

app = FastAPI(title="StockAI Fictional Demonstration", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

@app.middleware("http")
async def bounded_demo(request: Request, call_next):
    if request.method == "POST" and request.url.path == "/api/v1/chat":
        length = request.headers.get("content-length", "")
        if not length.isdecimal() or int(length) > 8192:
            return JSONResponse(status_code=413, content={"detail":"Demo request is too large."})
    return await call_next(request)

@app.get("/api/v1/health")
def health():
    return {"status":"ok","mode":"fictional_sample"}

@app.get("/api/v1/market/{symbol}")
def market(symbol: str):
    if symbol.upper() != "DEMO":
        raise HTTPException(404, "Public demo supports only the fictional DEMO ticker.")
    days = pd.date_range("2025-01-01", periods=60, freq="B")
    close = pd.Series([round(100 + i * 0.21 + 4 * math.sin(i * 0.41), 2) for i in range(60)], index=days)
    price, prior = float(close.iloc[-1]), float(close.iloc[-2])
    return {"symbol":"DEMO","company":"Fictional Example Industries","currency":"USD",
            "price":price,"previous_close":prior,"change":round(price-prior,2),
            "change_percent":round((price-prior)/prior*100,2),"volume":10000,
            "sector":"Fictional example","market_cap":None,"pe_ratio":None,
            "sma20":round(float(close.rolling(20).mean().iloc[-1]),2),
            "sma50":round(float(close.rolling(50).mean().iloc[-1]),2),
            "rsi14":round(float(_rsi(close).iloc[-1]),2),
            "history":[{"date":i.strftime("%Y-%m-%d"),"close":float(v)} for i,v in close.items()],
            "as_of_utc":days[-1].tz_localize("UTC").isoformat(),
            "source":"Synthetic series — not live stock prices"}

@app.get("/api/v1/documents")
def documents():
    return {"documents":storage.list_documents()}

@app.post("/api/v1/chat")
def chat(request: ChatRequest):
    return answer(request.question, "DEMO", None, request.top_k)

@app.get("/")
def dashboard():
    return FileResponse(ROOT / "frontend" / "index.html")

# StockAI public demo

This branch exposes the existing market dashboard and retrieval pipeline with a clearly fictional sample price series and report. The RSI implementation and moving-average calculations are real; no prices are live or refer to actual securities. The backend does not expose file uploads, shared watchlist writes or paid model inference, and it performs no external market-data requests. The main branch remains unchanged.

Docker: `docker build -f Dockerfile.demo -t stockai-demo .`, then `docker run --rm -p 10000:10000 stockai-demo`. Verify the health endpoint, analyze DEMO, and ask about the fictional company's risks. Deploy only the free instance configuration and do not configure provider keys.

"""Render-only, fail-closed, single-owner demo authentication."""
import base64
import binascii
import hmac
import os
from backend.main import app as inner
from starlette.responses import JSONResponse

async def app(scope, receive, send):
    if scope["type"] != "http" or scope["path"] in ["/api/v1/health","/api/v1/ready"]:
        return await inner(scope, receive, send)
    password = os.environ.get("DEMO_PASSWORD", "")
    headers = dict(scope.get("headers", []))
    auth = headers.get(b"authorization", b"")
    allowed = False
    if password and auth.startswith(b"Basic "):
        try:
            supplied = base64.b64decode(auth[6:], validate=True)
            allowed = hmac.compare_digest(supplied, ("demo:" + password).encode())
        except (ValueError, binascii.Error):
            pass
    if not allowed:
        response = JSONResponse({"detail": "Owner access required"}, status_code=401, headers={"WWW-Authenticate": 'Basic realm="Project demo", charset="UTF-8"', "Cache-Control": "no-store"})
        return await response(scope, receive, send)
    scope = dict(scope)
    scope["headers"] = [(key, value) for key, value in scope["headers"] if key != b"x-api-key"] + [(b"x-api-key", os.environ["STOCKAI_API_KEY"].encode())]
    return await inner(scope, receive, send)

import os
from uuid import uuid4
from fastapi import Header, HTTPException, Request

API_KEY = os.getenv("API_KEY", "synthetic-demo-key-change-me")

async def require_api_key(x_api_key: str | None = Header(default=None)) -> str:
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail={"code": "unauthorized", "message": "A valid X-API-Key is required"})
    return x_api_key

async def request_id_middleware(request: Request, call_next):
    request.state.request_id = request.headers.get("X-Request-ID", str(uuid4()))
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    return response

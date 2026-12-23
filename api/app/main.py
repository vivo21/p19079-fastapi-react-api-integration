"""FastAPI 入口。

uvicorn app.main:app --port 8010
"""
from __future__ import annotations

from fastapi import FastAPI

from .routers.approvals import router

app = FastAPI(title="Approvals console API", version="1.0.0")
app.include_router(router)


@app.get("/healthz")
async def healthz() -> dict:
    return {"ok": True}

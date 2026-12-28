from __future__ import annotations

import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import (
    admin,
    auth,
    dashboard,
    evaluations,
    intelligence,
    materials,
    quotations,
    rfqs,
    vendors,
    workflow,
)
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.seed.seed_data import seed_database

# In-memory lightweight sliding window rate limiter
_rate_buckets: dict[str, deque[float]] = defaultdict(deque)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="ProcureAI API",
    description="Intelligent Procurement and Vendor Management for Rolling Stock Manufacturing (TechTriad Hackathon, Kshitij 2027)",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_and_rate_limit_middleware(request: Request, call_next):
    client_ip = request.client.host if request.client else "127.0.0.1"
    now = time.time()
    bucket = _rate_buckets[client_ip]
    while bucket and now - bucket[0] > 60:
        bucket.popleft()
    if len(bucket) >= settings.RATE_LIMIT_REQUESTS_PER_MINUTE:
        return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded. Please retry shortly."})
    bucket.append(now)

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    # Allow same-origin/dev-origin PDF iframe embedding for document viewer
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


# WebSocket connections for real-time notifications
_ws_clients: list[WebSocket] = []


@app.websocket("/ws/notifications")
async def ws_notifications(websocket: WebSocket):
    await websocket.accept()
    _ws_clients.append(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        if websocket in _ws_clients:
            _ws_clients.remove(websocket)


app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(materials.router)
app.include_router(rfqs.router)
app.include_router(quotations.router)
app.include_router(evaluations.router)
app.include_router(vendors.router)
app.include_router(intelligence.router)
app.include_router(workflow.router)
app.include_router(admin.router)


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "service": "ProcureAI Backend",
        "version": settings.APP_VERSION,
        "database": "postgresql" if settings.is_postgres else "sqlite",
        "ai_provider": settings.AI_PROVIDER,
    }

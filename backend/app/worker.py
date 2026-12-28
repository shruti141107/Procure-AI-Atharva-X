from __future__ import annotations

from celery import Celery

from app.core.config import settings
from app.core.database import SessionLocal
from app.services.rag_service import rebuild_knowledge_index
from app.services.risk_engine import run_risk_intelligence_scan

celery_app = Celery("procureai", broker=settings.REDIS_URL, backend=settings.REDIS_URL)
celery_app.conf.task_always_eager = settings.CELERY_TASK_ALWAYS_EAGER
celery_app.conf.task_serializer = "json"


@celery_app.task(name="procureai.run_risk_scan")
def task_run_risk_scan() -> dict:
    db = SessionLocal()
    try:
        flags = run_risk_intelligence_scan(db, persist=True)
        return {"flags_detected": len(flags)}
    finally:
        db.close()


@celery_app.task(name="procureai.rebuild_rag_index")
def task_rebuild_rag_index() -> dict:
    db = SessionLocal()
    try:
        cnt = rebuild_knowledge_index(db)
        return {"chunks_indexed": cnt}
    finally:
        db.close()

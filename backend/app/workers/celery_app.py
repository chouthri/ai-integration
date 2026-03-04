"""Celery application configuration"""

import os
from celery import Celery
from app.config import get_settings

settings = get_settings()

# Point Oracle client to the wallet directory so TLS/mTLS connections work
if settings.ORACLE_WALLET_LOCATION:
    os.environ.setdefault("TNS_ADMIN", settings.ORACLE_WALLET_LOCATION)

# Create Celery app using Oracle as broker and result backend
celery_app = Celery(
    "ai_integration",
    broker=settings.get_celery_broker_url(),
    backend=settings.get_celery_result_backend(),
    include=[
        "app.workers.workflow_executor",
        "app.workers.document_processor"
    ]
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 1 hour
    task_soft_time_limit=3300,  # 55 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=100,
    broker_connection_retry_on_startup=True,
)

# Beat schedule (populated dynamically)
celery_app.conf.beat_schedule = {}

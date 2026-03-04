"""Transaction logging service"""

import logging
from typing import Optional, Dict, Any
from datetime import datetime
from app.database import get_db_cursor

logger = logging.getLogger(__name__)


async def log_transaction(
    execution_id: int,
    log_level: str,
    message: str,
    details: Optional[Dict[str, Any]] = None
):
    """Log a transaction event"""
    try:
        query = """
            INSERT INTO transaction_logs (
                execution_id, log_level, message, details
            ) VALUES (
                :execution_id, :log_level, :message, :details
            )
        """

        with get_db_cursor() as cursor:
            cursor.execute(query, {
                "execution_id": execution_id,
                "log_level": log_level,
                "message": message,
                "details": str(details) if details else None
            })

        logger.debug(f"Logged {log_level} for execution {execution_id}: {message}")

    except Exception as e:
        # Don't raise exception for logging failures
        logger.error(f"Failed to log transaction: {e}")


async def log_info(execution_id: int, message: str, details: Optional[Dict[str, Any]] = None):
    """Log INFO level message"""
    await log_transaction(execution_id, "INFO", message, details)


async def log_warning(execution_id: int, message: str, details: Optional[Dict[str, Any]] = None):
    """Log WARNING level message"""
    await log_transaction(execution_id, "WARNING", message, details)


async def log_error(execution_id: int, message: str, details: Optional[Dict[str, Any]] = None):
    """Log ERROR level message"""
    await log_transaction(execution_id, "ERROR", message, details)


async def log_debug(execution_id: int, message: str, details: Optional[Dict[str, Any]] = None):
    """Log DEBUG level message"""
    await log_transaction(execution_id, "DEBUG", message, details)

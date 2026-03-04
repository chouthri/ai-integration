"""Transaction logs API endpoints"""

from fastapi import APIRouter, HTTPException
from typing import Optional
import logging

from app.database import execute_query

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("")
async def list_logs(
    integration_id: Optional[int] = None,
    execution_id: Optional[int] = None,
    log_level: Optional[str] = None,
    limit: int = 100,
    offset: int = 0
):
    """List transaction logs with filtering"""
    try:
        query = """
            SELECT
                tl.*,
                i.name as integration_name
            FROM transaction_logs tl
            LEFT JOIN workflow_executions we ON tl.execution_id = we.execution_id
            LEFT JOIN integrations i ON we.integration_id = i.integration_id
            WHERE (:integration_id IS NULL OR we.integration_id = :integration_id)
            AND (:execution_id IS NULL OR tl.execution_id = :execution_id)
            AND (:log_level IS NULL OR tl.log_level = :log_level)
            ORDER BY tl.created_at DESC
            OFFSET :offset ROWS FETCH NEXT :limit ROWS ONLY
        """

        logs = await execute_query(
            query,
            {
                "integration_id": integration_id,
                "execution_id": execution_id,
                "log_level": log_level,
                "limit": limit,
                "offset": offset
            }
        )

        return {
            "logs": logs,
            "total": len(logs),
            "limit": limit,
            "offset": offset
        }
    except Exception as e:
        logger.error(f"Failed to list logs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{log_id}")
async def get_log(log_id: int):
    """Get log by ID"""
    try:
        query = """
            SELECT
                tl.*,
                we.integration_id,
                i.name as integration_name
            FROM transaction_logs tl
            LEFT JOIN workflow_executions we ON tl.execution_id = we.execution_id
            LEFT JOIN integrations i ON we.integration_id = i.integration_id
            WHERE tl.log_id = :log_id
        """

        results = await execute_query(query, {"log_id": log_id})

        if not results:
            raise HTTPException(status_code=404, detail="Log not found")

        return results[0]
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get log: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/statistics/by-level")
async def get_log_statistics():
    """Get log statistics by level"""
    try:
        query = """
            SELECT
                log_level,
                COUNT(*) as count
            FROM transaction_logs
            WHERE created_at >= SYSTIMESTAMP - INTERVAL '7' DAY
            GROUP BY log_level
            ORDER BY count DESC
        """

        results = await execute_query(query)

        return {"statistics": results}
    except Exception as e:
        logger.error(f"Failed to get log statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/statistics/errors")
async def get_error_statistics():
    """Get error statistics"""
    try:
        query = """
            SELECT
                i.name as integration_name,
                COUNT(*) as error_count,
                MAX(tl.created_at) as last_error
            FROM transaction_logs tl
            JOIN workflow_executions we ON tl.execution_id = we.execution_id
            JOIN integrations i ON we.integration_id = i.integration_id
            WHERE tl.log_level = 'ERROR'
            AND tl.created_at >= SYSTIMESTAMP - INTERVAL '7' DAY
            GROUP BY i.integration_id, i.name
            ORDER BY error_count DESC
            FETCH FIRST 10 ROWS ONLY
        """

        results = await execute_query(query)

        return {"errors": results}
    except Exception as e:
        logger.error(f"Failed to get error statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

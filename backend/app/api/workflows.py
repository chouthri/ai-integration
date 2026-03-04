"""Workflow execution API endpoints"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict
from datetime import datetime
import logging

from app.database import execute_query, execute_update, get_db_cursor

logger = logging.getLogger(__name__)
router = APIRouter()


class WorkflowExecute(BaseModel):
    integration_id: int
    parameters: Optional[Dict] = None


@router.get("")
async def list_executions(
    integration_id: Optional[int] = None,
    status: Optional[str] = None,
    limit: int = 100,
    offset: int = 0
):
    """List workflow executions"""
    try:
        query = """
            SELECT
                we.*,
                i.name as integration_name
            FROM workflow_executions we
            LEFT JOIN integrations i ON we.integration_id = i.integration_id
            WHERE (:integration_id IS NULL OR we.integration_id = :integration_id)
            AND (:status IS NULL OR we.status = :status)
            ORDER BY we.started_at DESC
            OFFSET :offset ROWS FETCH NEXT :limit ROWS ONLY
        """

        executions = await execute_query(
            query,
            {
                "integration_id": integration_id,
                "status": status,
                "limit": limit,
                "offset": offset
            }
        )

        return {
            "executions": executions,
            "total": len(executions),
            "limit": limit,
            "offset": offset
        }
    except Exception as e:
        logger.error(f"Failed to list executions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{execution_id}")
async def get_execution(execution_id: int):
    """Get execution details"""
    try:
        query = """
            SELECT
                we.*,
                i.name as integration_name,
                i.source_connector_id,
                i.target_connector_id
            FROM workflow_executions we
            LEFT JOIN integrations i ON we.integration_id = i.integration_id
            WHERE we.execution_id = :execution_id
        """

        results = await execute_query(query, {"execution_id": execution_id})

        if not results:
            raise HTTPException(status_code=404, detail="Execution not found")

        return results[0]
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get execution: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/execute")
async def execute_workflow(workflow: WorkflowExecute):
    """Execute a workflow"""
    try:
        # Verify integration exists
        integration_query = "SELECT * FROM integrations WHERE integration_id = :id"
        integration = await execute_query(
            integration_query,
            {"id": workflow.integration_id}
        )

        if not integration:
            raise HTTPException(status_code=404, detail="Integration not found")

        # Import Celery task
        from app.workers.workflow_executor import execute_workflow as execute_task

        # Create execution record
        insert_query = """
            INSERT INTO workflow_executions (
                integration_id, status, started_at, parameters
            ) VALUES (
                :integration_id, 'pending', SYSTIMESTAMP, :parameters
            ) RETURNING execution_id INTO :execution_id
        """

        execution_id = None
        with get_db_cursor() as cursor:
            out_var = cursor.var(int)
            cursor.execute(insert_query, {
                "integration_id": workflow.integration_id,
                "parameters": str(workflow.parameters) if workflow.parameters else None,
                "execution_id": out_var
            })
            execution_id = out_var.getvalue()[0]

        # Start Celery task
        task = execute_task.delay(execution_id, workflow.parameters or {})

        # Update with task ID
        update_query = """
            UPDATE workflow_executions
            SET celery_task_id = :task_id
            WHERE execution_id = :execution_id
        """
        await execute_update(update_query, {
            "task_id": task.id,
            "execution_id": execution_id
        })

        return {
            "execution_id": execution_id,
            "task_id": task.id,
            "status": "pending",
            "message": "Workflow execution started"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to execute workflow: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{execution_id}/cancel")
async def cancel_execution(execution_id: int):
    """Cancel a running execution"""
    try:
        # Get execution details
        execution = await get_execution(execution_id)

        if execution["STATUS"] not in ["pending", "running"]:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot cancel execution with status: {execution['STATUS']}"
            )

        # Cancel Celery task
        if execution.get("CELERY_TASK_ID"):
            from app.workers.celery_app import celery_app
            celery_app.control.revoke(execution["CELERY_TASK_ID"], terminate=True)

        # Update status
        query = """
            UPDATE workflow_executions
            SET status = 'cancelled',
                completed_at = SYSTIMESTAMP,
                error_message = 'Cancelled by user'
            WHERE execution_id = :execution_id
        """
        await execute_update(query, {"execution_id": execution_id})

        return {
            "message": "Execution cancelled",
            "execution_id": execution_id
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to cancel execution: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{execution_id}/logs")
async def get_execution_logs(
    execution_id: int,
    limit: int = 100,
    offset: int = 0
):
    """Get logs for an execution"""
    try:
        query = """
            SELECT *
            FROM transaction_logs
            WHERE execution_id = :execution_id
            ORDER BY created_at DESC
            OFFSET :offset ROWS FETCH NEXT :limit ROWS ONLY
        """

        logs = await execute_query(
            query,
            {"execution_id": execution_id, "limit": limit, "offset": offset}
        )

        return {
            "logs": logs,
            "execution_id": execution_id
        }
    except Exception as e:
        logger.error(f"Failed to get execution logs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{execution_id}/retry")
async def retry_execution(execution_id: int):
    """Retry a failed execution"""
    try:
        # Get execution details
        execution = await get_execution(execution_id)

        if execution["STATUS"] not in ["failed", "cancelled"]:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot retry execution with status: {execution['STATUS']}"
            )

        # Create new execution with same parameters
        import json
        parameters = json.loads(execution["PARAMETERS"]) if execution.get("PARAMETERS") else {}

        result = await execute_workflow(
            WorkflowExecute(
                integration_id=execution["INTEGRATION_ID"],
                parameters=parameters
            )
        )

        return {
            "message": "Execution retried",
            "original_execution_id": execution_id,
            "new_execution_id": result["execution_id"],
            "task_id": result["task_id"]
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to retry execution: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/statistics/summary")
async def get_execution_statistics():
    """Get overall execution statistics"""
    try:
        query = """
            SELECT
                COUNT(*) as total_executions,
                SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) as successful,
                SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed,
                SUM(CASE WHEN status = 'running' THEN 1 ELSE 0 END) as running,
                SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) as pending,
                SUM(records_processed) as total_records_processed,
                AVG(execution_time_ms) as avg_execution_time,
                MAX(started_at) as last_execution_time
            FROM workflow_executions
            WHERE started_at >= SYSTIMESTAMP - INTERVAL '30' DAY
        """

        results = await execute_query(query)

        return results[0] if results else {}
    except Exception as e:
        logger.error(f"Failed to get statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

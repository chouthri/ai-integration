"""Schedule management API endpoints"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import logging

from app.database import execute_query, execute_update, get_db_cursor

logger = logging.getLogger(__name__)
router = APIRouter()


class ScheduleCreate(BaseModel):
    integration_id: int
    schedule_type: str  # cron, interval
    cron_expression: Optional[str] = None
    interval_seconds: Optional[int] = None
    enabled: bool = True


class ScheduleUpdate(BaseModel):
    schedule_type: Optional[str] = None
    cron_expression: Optional[str] = None
    interval_seconds: Optional[int] = None
    enabled: Optional[bool] = None


@router.get("")
async def list_schedules(
    integration_id: Optional[int] = None,
    enabled: Optional[bool] = None
):
    """List all schedules"""
    try:
        query = """
            SELECT
                s.*,
                i.name as integration_name,
                i.status as integration_status
            FROM schedules s
            LEFT JOIN integrations i ON s.integration_id = i.integration_id
            WHERE (:integration_id IS NULL OR s.integration_id = :integration_id)
            AND (:enabled IS NULL OR s.enabled = :enabled)
            ORDER BY s.created_at DESC
        """

        schedules = await execute_query(
            query,
            {"integration_id": integration_id, "enabled": 1 if enabled else 0 if enabled is False else None}
        )

        return {"schedules": schedules}
    except Exception as e:
        logger.error(f"Failed to list schedules: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{schedule_id}")
async def get_schedule(schedule_id: int):
    """Get schedule by ID"""
    try:
        query = """
            SELECT
                s.*,
                i.name as integration_name,
                i.status as integration_status
            FROM schedules s
            LEFT JOIN integrations i ON s.integration_id = i.integration_id
            WHERE s.schedule_id = :schedule_id
        """

        results = await execute_query(query, {"schedule_id": schedule_id})

        if not results:
            raise HTTPException(status_code=404, detail="Schedule not found")

        return results[0]
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get schedule: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("")
async def create_schedule(schedule: ScheduleCreate):
    """Create a new schedule"""
    try:
        # Validate schedule type
        if schedule.schedule_type not in ["cron", "interval"]:
            raise HTTPException(
                status_code=400,
                detail="Invalid schedule_type. Must be 'cron' or 'interval'"
            )

        # Validate required fields based on type
        if schedule.schedule_type == "cron" and not schedule.cron_expression:
            raise HTTPException(
                status_code=400,
                detail="cron_expression is required for cron schedules"
            )

        if schedule.schedule_type == "interval" and not schedule.interval_seconds:
            raise HTTPException(
                status_code=400,
                detail="interval_seconds is required for interval schedules"
            )

        # Verify integration exists
        integration_query = "SELECT * FROM integrations WHERE integration_id = :id"
        integration = await execute_query(
            integration_query,
            {"id": schedule.integration_id}
        )

        if not integration:
            raise HTTPException(status_code=404, detail="Integration not found")

        query = """
            INSERT INTO schedules (
                integration_id, schedule_type, cron_expression,
                interval_seconds, enabled
            ) VALUES (
                :integration_id, :schedule_type, :cron_expression,
                :interval_seconds, :enabled
            ) RETURNING schedule_id INTO :schedule_id
        """

        schedule_id = None
        with get_db_cursor() as cursor:
            out_var = cursor.var(int)
            cursor.execute(query, {
                "integration_id": schedule.integration_id,
                "schedule_type": schedule.schedule_type,
                "cron_expression": schedule.cron_expression,
                "interval_seconds": schedule.interval_seconds,
                "enabled": 1 if schedule.enabled else 0,
                "schedule_id": out_var
            })
            schedule_id = out_var.getvalue()[0]

        # Register with Celery Beat
        if schedule.enabled:
            from app.services.scheduler import register_schedule
            await register_schedule(schedule_id)

        return await get_schedule(schedule_id)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create schedule: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{schedule_id}")
async def update_schedule(schedule_id: int, schedule: ScheduleUpdate):
    """Update an existing schedule"""
    try:
        update_fields = []
        params = {"schedule_id": schedule_id}

        if schedule.schedule_type is not None:
            update_fields.append("schedule_type = :schedule_type")
            params["schedule_type"] = schedule.schedule_type

        if schedule.cron_expression is not None:
            update_fields.append("cron_expression = :cron_expression")
            params["cron_expression"] = schedule.cron_expression

        if schedule.interval_seconds is not None:
            update_fields.append("interval_seconds = :interval_seconds")
            params["interval_seconds"] = schedule.interval_seconds

        if schedule.enabled is not None:
            update_fields.append("enabled = :enabled")
            params["enabled"] = 1 if schedule.enabled else 0

        if not update_fields:
            raise HTTPException(status_code=400, detail="No fields to update")

        update_fields.append("updated_at = SYSTIMESTAMP")

        query = f"""
            UPDATE schedules
            SET {', '.join(update_fields)}
            WHERE schedule_id = :schedule_id
        """

        rows = await execute_update(query, params)

        if rows == 0:
            raise HTTPException(status_code=404, detail="Schedule not found")

        # Update Celery Beat schedule
        from app.services.scheduler import register_schedule, unregister_schedule

        schedule_data = await get_schedule(schedule_id)
        if schedule_data["ENABLED"] == 1:
            await register_schedule(schedule_id)
        else:
            await unregister_schedule(schedule_id)

        return schedule_data
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update schedule: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{schedule_id}")
async def delete_schedule(schedule_id: int):
    """Delete a schedule"""
    try:
        # Unregister from Celery Beat
        from app.services.scheduler import unregister_schedule
        await unregister_schedule(schedule_id)

        query = "DELETE FROM schedules WHERE schedule_id = :schedule_id"
        rows = await execute_update(query, {"schedule_id": schedule_id})

        if rows == 0:
            raise HTTPException(status_code=404, detail="Schedule not found")

        return {"message": "Schedule deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete schedule: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{schedule_id}/toggle")
async def toggle_schedule(schedule_id: int):
    """Toggle schedule enabled status"""
    try:
        schedule = await get_schedule(schedule_id)
        new_enabled = 0 if schedule["ENABLED"] == 1 else 1

        query = """
            UPDATE schedules
            SET enabled = :enabled, updated_at = SYSTIMESTAMP
            WHERE schedule_id = :schedule_id
        """

        await execute_update(query, {
            "enabled": new_enabled,
            "schedule_id": schedule_id
        })

        # Update Celery Beat
        from app.services.scheduler import register_schedule, unregister_schedule

        if new_enabled == 1:
            await register_schedule(schedule_id)
        else:
            await unregister_schedule(schedule_id)

        return await get_schedule(schedule_id)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to toggle schedule: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{schedule_id}/run-now")
async def run_schedule_now(schedule_id: int):
    """Manually trigger a scheduled integration"""
    try:
        schedule = await get_schedule(schedule_id)

        from app.api.workflows import execute_workflow, WorkflowExecute

        result = await execute_workflow(
            WorkflowExecute(integration_id=schedule["INTEGRATION_ID"])
        )

        return {
            "message": "Schedule triggered manually",
            "execution_id": result["execution_id"],
            "task_id": result["task_id"]
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to run schedule: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{schedule_id}/history")
async def get_schedule_history(
    schedule_id: int,
    limit: int = 50,
    offset: int = 0
):
    """Get execution history for a schedule"""
    try:
        schedule = await get_schedule(schedule_id)

        query = """
            SELECT *
            FROM workflow_executions
            WHERE integration_id = :integration_id
            ORDER BY started_at DESC
            OFFSET :offset ROWS FETCH NEXT :limit ROWS ONLY
        """

        executions = await execute_query(
            query,
            {
                "integration_id": schedule["INTEGRATION_ID"],
                "limit": limit,
                "offset": offset
            }
        )

        return {
            "schedule_id": schedule_id,
            "executions": executions
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get schedule history: {e}")
        raise HTTPException(status_code=500, detail=str(e))

"""Integration management API endpoints"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import logging

from app.database import execute_query, execute_update, get_db_cursor

logger = logging.getLogger(__name__)
router = APIRouter()


class IntegrationCreate(BaseModel):
    name: str
    description: Optional[str] = None
    source_connector_id: int
    target_connector_id: int
    mapping_config: Optional[dict] = None
    transformation_code: Optional[str] = None


class IntegrationUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    mapping_config: Optional[dict] = None
    transformation_code: Optional[str] = None
    status: Optional[str] = None


@router.get("")
async def list_integrations(
    status: Optional[str] = None,
    limit: int = 100,
    offset: int = 0
):
    """List all integrations with optional filtering"""
    try:
        query = """
            SELECT
                i.integration_id,
                i.name,
                i.description,
                i.source_connector_id,
                i.target_connector_id,
                i.status,
                i.created_at,
                i.updated_at,
                sc.name as source_connector_name,
                tc.name as target_connector_name
            FROM integrations i
            LEFT JOIN connectors sc ON i.source_connector_id = sc.connector_id
            LEFT JOIN connectors tc ON i.target_connector_id = tc.connector_id
            WHERE (:status IS NULL OR i.status = :status)
            ORDER BY i.created_at DESC
            OFFSET :offset ROWS FETCH NEXT :limit ROWS ONLY
        """

        integrations = await execute_query(
            query,
            {"status": status, "limit": limit, "offset": offset}
        )

        return {
            "integrations": integrations,
            "total": len(integrations),
            "limit": limit,
            "offset": offset
        }
    except Exception as e:
        logger.error(f"Failed to list integrations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{integration_id}")
async def get_integration(integration_id: int):
    """Get integration by ID"""
    try:
        query = """
            SELECT
                i.*,
                sc.name as source_connector_name,
                sc.system_type as source_system_type,
                tc.name as target_connector_name,
                tc.system_type as target_system_type
            FROM integrations i
            LEFT JOIN connectors sc ON i.source_connector_id = sc.connector_id
            LEFT JOIN connectors tc ON i.target_connector_id = tc.connector_id
            WHERE i.integration_id = :integration_id
        """

        results = await execute_query(query, {"integration_id": integration_id})

        if not results:
            raise HTTPException(status_code=404, detail="Integration not found")

        return results[0]
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get integration: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("")
async def create_integration(integration: IntegrationCreate):
    """Create a new integration"""
    try:
        query = """
            INSERT INTO integrations (
                name, description, source_connector_id,
                target_connector_id, mapping_config, transformation_code, status
            ) VALUES (
                :name, :description, :source_connector_id,
                :target_connector_id, :mapping_config, :transformation_code, 'draft'
            ) RETURNING integration_id INTO :integration_id
        """

        integration_id = None
        with get_db_cursor() as cursor:
            out_var = cursor.var(int)
            cursor.execute(query, {
                "name": integration.name,
                "description": integration.description,
                "source_connector_id": integration.source_connector_id,
                "target_connector_id": integration.target_connector_id,
                "mapping_config": str(integration.mapping_config) if integration.mapping_config else None,
                "transformation_code": integration.transformation_code,
                "integration_id": out_var
            })
            integration_id = out_var.getvalue()[0]

        return await get_integration(integration_id)
    except Exception as e:
        logger.error(f"Failed to create integration: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{integration_id}")
async def update_integration(integration_id: int, integration: IntegrationUpdate):
    """Update an existing integration"""
    try:
        # Build dynamic update query
        update_fields = []
        params = {"integration_id": integration_id}

        if integration.name is not None:
            update_fields.append("name = :name")
            params["name"] = integration.name

        if integration.description is not None:
            update_fields.append("description = :description")
            params["description"] = integration.description

        if integration.mapping_config is not None:
            update_fields.append("mapping_config = :mapping_config")
            params["mapping_config"] = str(integration.mapping_config)

        if integration.transformation_code is not None:
            update_fields.append("transformation_code = :transformation_code")
            params["transformation_code"] = integration.transformation_code

        if integration.status is not None:
            update_fields.append("status = :status")
            params["status"] = integration.status

        if not update_fields:
            raise HTTPException(status_code=400, detail="No fields to update")

        update_fields.append("updated_at = SYSTIMESTAMP")

        query = f"""
            UPDATE integrations
            SET {', '.join(update_fields)}
            WHERE integration_id = :integration_id
        """

        rows = await execute_update(query, params)

        if rows == 0:
            raise HTTPException(status_code=404, detail="Integration not found")

        return await get_integration(integration_id)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update integration: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{integration_id}")
async def delete_integration(integration_id: int):
    """Delete an integration"""
    try:
        query = "DELETE FROM integrations WHERE integration_id = :integration_id"
        rows = await execute_update(query, {"integration_id": integration_id})

        if rows == 0:
            raise HTTPException(status_code=404, detail="Integration not found")

        return {"message": "Integration deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete integration: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{integration_id}/test")
async def test_integration(integration_id: int):
    """Test an integration with sample data"""
    try:
        integration = await get_integration(integration_id)

        # Import here to avoid circular dependency
        from app.workers.workflow_executor import execute_workflow

        # Create a test execution
        result = execute_workflow.delay(integration_id, test_mode=True)

        return {
            "message": "Integration test started",
            "task_id": result.id,
            "integration_id": integration_id
        }
    except Exception as e:
        logger.error(f"Failed to test integration: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{integration_id}/statistics")
async def get_integration_statistics(integration_id: int):
    """Get execution statistics for an integration"""
    try:
        query = """
            SELECT
                COUNT(*) as total_executions,
                SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) as successful,
                SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed,
                SUM(CASE WHEN status IN ('running', 'pending') THEN 1 ELSE 0 END) as in_progress,
                AVG(records_processed) as avg_records_processed,
                MAX(execution_time_ms) as max_execution_time,
                MIN(execution_time_ms) as min_execution_time,
                AVG(execution_time_ms) as avg_execution_time
            FROM workflow_executions
            WHERE integration_id = :integration_id
        """

        results = await execute_query(query, {"integration_id": integration_id})

        return results[0] if results else {}
    except Exception as e:
        logger.error(f"Failed to get integration statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

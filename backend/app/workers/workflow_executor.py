"""Workflow execution Celery tasks"""

import logging
from typing import Dict, Any
from datetime import datetime
from celery import Task
from app.workers.celery_app import celery_app
from app.database import get_db_cursor, execute_query, execute_update
from app.services.connector_manager import get_connector_instance
from app.services.transaction_logger import log_info, log_error, log_warning
import asyncio

logger = logging.getLogger(__name__)


class CallbackTask(Task):
    """Custom task class with callbacks"""

    def on_success(self, retval, task_id, args, kwargs):
        """Called when task succeeds"""
        logger.info(f"Task {task_id} succeeded")

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Called when task fails"""
        logger.error(f"Task {task_id} failed: {exc}")


@celery_app.task(bind=True, base=CallbackTask, name="app.workers.workflow_executor.execute_workflow")
def execute_workflow(self, execution_id: int, parameters: Dict[str, Any] = None):
    """Execute workflow integration"""
    start_time = datetime.now()
    records_processed = 0

    try:
        # Get execution details
        query = """
            SELECT
                we.*,
                i.source_connector_id,
                i.target_connector_id,
                i.transformation_code,
                i.mapping_config
            FROM workflow_executions we
            JOIN integrations i ON we.integration_id = i.integration_id
            WHERE we.execution_id = :execution_id
        """

        result = asyncio.run(execute_query(query, {"execution_id": execution_id}))

        if not result:
            raise ValueError(f"Execution {execution_id} not found")

        execution = result[0]

        # Update status to running
        asyncio.run(execute_update(
            "UPDATE workflow_executions SET status = 'running', started_at = SYSTIMESTAMP WHERE execution_id = :id",
            {"id": execution_id}
        ))

        asyncio.run(log_info(execution_id, "Workflow execution started"))

        # Get source connector
        source_query = "SELECT * FROM connectors WHERE connector_id = :id"
        source_connector_data = asyncio.run(
            execute_query(source_query, {"id": execution["SOURCE_CONNECTOR_ID"]})
        )[0]

        # Get target connector
        target_query = "SELECT * FROM connectors WHERE connector_id = :id"
        target_connector_data = asyncio.run(
            execute_query(target_query, {"id": execution["TARGET_CONNECTOR_ID"]})
        )[0]

        asyncio.run(log_info(execution_id, "Connectors loaded"))

        # Read data from source
        asyncio.run(log_info(execution_id, "Reading data from source"))

        async def read_source_data():
            source_connector = get_connector_instance(source_connector_data)
            async with source_connector:
                # Extract object name and filters from parameters
                object_name = parameters.get("source_object", "Project")
                filters = parameters.get("filters", {})
                return await source_connector.read_data(object_name, filters=filters)

        source_data = asyncio.run(read_source_data())
        asyncio.run(log_info(execution_id, f"Read {len(source_data)} records from source"))

        # Transform data
        if execution["TRANSFORMATION_CODE"]:
            asyncio.run(log_info(execution_id, "Transforming data"))
            transformed_data = transform_data_with_code(
                source_data,
                execution["TRANSFORMATION_CODE"]
            )
        else:
            asyncio.run(log_info(execution_id, "No transformation code, using direct mapping"))
            transformed_data = source_data

        asyncio.run(log_info(execution_id, f"Transformed {len(transformed_data)} records"))

        # Write data to target
        asyncio.run(log_info(execution_id, "Writing data to target"))

        async def write_target_data():
            target_connector = get_connector_instance(target_connector_data)
            async with target_connector:
                object_name = parameters.get("target_object", "Project")
                operation = parameters.get("operation", "insert")
                return await target_connector.write_data(
                    object_name,
                    transformed_data,
                    operation=operation
                )

        write_result = asyncio.run(write_target_data())

        records_processed = write_result.get("success", 0)
        failed_records = write_result.get("failed", 0)

        asyncio.run(log_info(
            execution_id,
            f"Write completed: {records_processed} success, {failed_records} failed"
        ))

        # Calculate execution time
        execution_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)

        # Update execution status
        asyncio.run(execute_update(
            """
            UPDATE workflow_executions
            SET status = 'success',
                completed_at = SYSTIMESTAMP,
                records_processed = :records,
                execution_time_ms = :time_ms
            WHERE execution_id = :id
            """,
            {
                "records": records_processed,
                "time_ms": execution_time_ms,
                "id": execution_id
            }
        ))

        asyncio.run(log_info(execution_id, "Workflow execution completed successfully"))

        return {
            "status": "success",
            "records_processed": records_processed,
            "execution_time_ms": execution_time_ms
        }

    except Exception as e:
        logger.error(f"Workflow execution failed: {e}", exc_info=True)

        # Calculate execution time
        execution_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)

        # Update execution status
        asyncio.run(execute_update(
            """
            UPDATE workflow_executions
            SET status = 'failed',
                completed_at = SYSTIMESTAMP,
                error_message = :error,
                records_processed = :records,
                execution_time_ms = :time_ms
            WHERE execution_id = :id
            """,
            {
                "error": str(e)[:4000],
                "records": records_processed,
                "time_ms": execution_time_ms,
                "id": execution_id
            }
        ))

        asyncio.run(log_error(execution_id, f"Workflow execution failed: {str(e)}"))

        raise


@celery_app.task(name="app.workers.workflow_executor.execute_scheduled_workflow")
def execute_scheduled_workflow(integration_id: int):
    """Execute workflow from schedule"""
    try:
        logger.info(f"Executing scheduled workflow for integration {integration_id}")

        # Create execution record
        query = """
            INSERT INTO workflow_executions (
                integration_id, status, started_at, parameters
            ) VALUES (
                :integration_id, 'pending', SYSTIMESTAMP, 'scheduled=true'
            ) RETURNING execution_id INTO :execution_id
        """

        execution_id = None
        with get_db_cursor() as cursor:
            out_var = cursor.var(int)
            cursor.execute(query, {
                "integration_id": integration_id,
                "execution_id": out_var
            })
            execution_id = out_var.getvalue()[0]

        # Execute workflow
        return execute_workflow(execution_id, {"scheduled": True})

    except Exception as e:
        logger.error(f"Scheduled workflow execution failed: {e}")
        raise


def transform_data_with_code(
    source_data: list,
    transformation_code: str
) -> list:
    """Execute transformation code on source data"""
    try:
        # Create a safe execution environment
        namespace = {
            "source_records": source_data,
            "__builtins__": {
                "len": len,
                "str": str,
                "int": int,
                "float": float,
                "bool": bool,
                "list": list,
                "dict": dict,
                "range": range,
                "enumerate": enumerate,
                "zip": zip,
                "map": map,
                "filter": filter,
            }
        }

        # Execute transformation code
        exec(transformation_code, namespace)

        # Get the transform_data function
        if "transform_data" not in namespace:
            raise ValueError("Transformation code must define a 'transform_data' function")

        transform_func = namespace["transform_data"]

        # Execute transformation
        transformed_data = transform_func(source_data)

        logger.info(f"Transformed {len(source_data)} records to {len(transformed_data)} records")

        return transformed_data

    except Exception as e:
        logger.error(f"Transformation failed: {e}")
        raise ValueError(f"Transformation error: {str(e)}")

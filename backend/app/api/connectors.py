"""Connector management API endpoints"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from typing import Optional, List, Dict
import logging
import json
import os
import uuid

from app.database import execute_query, execute_update, get_db_cursor
from app.connectors.registry import AVAILABLE_CONNECTORS
from app.services.encryption import encrypt_credentials, decrypt_credentials
from app.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter()
settings = get_settings()


class ConnectorCreate(BaseModel):
    name: str
    system_type: str
    base_url: Optional[str] = None
    auth_type: str
    username: Optional[str] = None
    password: Optional[str] = None
    secret_key: Optional[str] = None
    description: Optional[str] = None
    api_doc_url: Optional[str] = None


class ConnectorUpdate(BaseModel):
    name: Optional[str] = None
    system_type: Optional[str] = None
    base_url: Optional[str] = None
    auth_type: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    secret_key: Optional[str] = None
    description: Optional[str] = None
    api_doc_url: Optional[str] = None
    status: Optional[str] = None


async def _ingest_url_as_doc(connector_id: int, url: str, title: str = None):
    """Insert a URL document record and queue it for vector embedding."""
    query = """
        INSERT INTO ip_documents (
            connector_id, title, source_url, content_type, processing_status
        ) VALUES (
            :connector_id, :title, :source_url, 'text/html', 'pending'
        ) RETURNING document_id INTO :document_id
    """
    document_id = None
    with get_db_cursor() as cursor:
        out_var = cursor.var(int)
        cursor.execute(query, {
            "connector_id": connector_id,
            "title": title or url,
            "source_url": url,
            "document_id": out_var,
        })
        document_id = out_var.getvalue()[0]

    from app.workers.document_processor import process_document
    task = process_document.delay(document_id)

    update_query = "UPDATE ip_documents SET celery_task_id = :task_id WHERE document_id = :document_id"
    await execute_update(update_query, {"task_id": task.id, "document_id": document_id})
    return document_id


def _build_credentials(username, password, secret_key) -> Optional[str]:
    """Build encrypted credentials JSON from individual fields."""
    creds = {}
    if username:
        creds["username"] = username
    if password:
        creds["password"] = password
    if secret_key:
        creds["secret_key"] = secret_key
    return encrypt_credentials(creds) if creds else None


@router.get("")
async def list_connectors(
    system_type: Optional[str] = None,
    status: Optional[str] = None
):
    """List all connectors with API doc count."""
    try:
        query = """
            SELECT
                c.connector_id,
                c.app_name,
                c.system_type,
                c.base_url,
                c.auth_type,
                c.api_doc_url,
                c.status,
                c.created_at,
                c.updated_at,
                c.description,
                COUNT(d.document_id) as doc_count
            FROM ip_connectors c
            LEFT JOIN ip_documents d ON c.connector_id = d.connector_id
            WHERE (:system_type IS NULL OR c.system_type = :system_type)
            AND (:status IS NULL OR c.status = :status)
            GROUP BY
                c.connector_id, c.app_name, c.system_type, c.base_url,
                c.auth_type, c.api_doc_url, c.status,
                c.created_at, c.updated_at, c.description
            ORDER BY c.created_at DESC
        """
        connectors = await execute_query(query, {"system_type": system_type, "status": status})
        return {"connectors": connectors}
    except Exception as e:
        logger.error(f"Failed to list connectors: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/available")
async def get_available_connectors():
    """Get list of available connector types."""
    return {
        "connectors": [
            {
                "system_type": key,
                "name": conn["name"],
                "description": conn["description"],
                "auth_types": conn["auth_types"],
            }
            for key, conn in AVAILABLE_CONNECTORS.items()
        ]
    }


@router.get("/{connector_id}")
async def get_connector(connector_id: int, include_credentials: bool = False):
    """Get connector by ID."""
    try:
        query = """
            SELECT
                c.connector_id,
                c.app_name,
                c.system_type,
                c.base_url,
                c.auth_type,
                c.api_doc_url,
                c.description,
                c.status,
                c.created_at,
                c.updated_at,
                COUNT(d.document_id) as doc_count
            FROM ip_connectors c
            LEFT JOIN ip_documents d ON c.connector_id = d.connector_id
            WHERE c.connector_id = :connector_id
            GROUP BY
                c.connector_id, c.app_name, c.system_type, c.base_url,
                c.auth_type, c.api_doc_url,
                c.description, c.status, c.created_at, c.updated_at
        """
        results = await execute_query(query, {"connector_id": connector_id})
        if not results:
            raise HTTPException(status_code=404, detail="Connector not found")

        connector = results[0]
        if include_credentials and connector.get("CREDENTIALS"):
            try:
                connector["credentials_decrypted"] = decrypt_credentials(connector["CREDENTIALS"])
            except Exception as e:
                logger.error(f"Failed to decrypt credentials: {e}")
                connector["credentials_decrypted"] = None

        return connector
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get connector: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("")
async def create_connector(connector: ConnectorCreate):
    """Create a new connector."""
    try:
        query = """
            INSERT INTO ip_connectors (
                app_name, system_type, base_url, auth_type,
                username, password, secret_key, description, api_doc_url, status
            ) VALUES (
                :app_name, :system_type, :base_url, :auth_type,
                :username, :password, :secret_key, :description, :api_doc_url, 'active'
            ) RETURNING connector_id INTO :connector_id
        """
        connector_id = None
        with get_db_cursor() as cursor:
            out_var = cursor.var(int)
            cursor.execute(query, {
                "app_name": connector.name,
                "system_type": connector.system_type,
                "base_url": connector.base_url,
                "auth_type": connector.auth_type,
                "username": connector.username,
                "password": connector.password,
                "secret_key": connector.secret_key,
                "description": connector.description,
                "api_doc_url": connector.api_doc_url,
                "connector_id": out_var,
            })
            connector_id = out_var.getvalue()[0]

        # Auto-ingest API doc URL into vector store
        if connector.api_doc_url:
            try:
                await _ingest_url_as_doc(
                    connector_id, connector.api_doc_url,
                    f"{connector.name} - API Docs"
                )
            except Exception as e:
                logger.warning(f"Failed to ingest api_doc_url for connector {connector_id}: {e}")

        return await get_connector(connector_id)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create connector: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{connector_id}")
async def update_connector(connector_id: int, connector: ConnectorUpdate):
    """Update an existing connector."""
    try:
        update_fields = []
        params = {"connector_id": connector_id}

        if connector.name is not None:
            update_fields.append("name = :name")
            params["name"] = connector.name

        if connector.system_type is not None:
            update_fields.append("system_type = :system_type")
            params["system_type"] = connector.system_type

        if connector.base_url is not None:
            update_fields.append("base_url = :base_url")
            params["base_url"] = connector.base_url

        if connector.auth_type is not None:
            update_fields.append("auth_type = :auth_type")
            params["auth_type"] = connector.auth_type

        if connector.description is not None:
            update_fields.append("description = :description")
            params["description"] = connector.description

        if connector.api_doc_url is not None:
            update_fields.append("api_doc_url = :api_doc_url")
            params["api_doc_url"] = connector.api_doc_url

        if connector.status is not None:
            update_fields.append("status = :status")
            params["status"] = connector.status

        # Rebuild credentials merging new values over existing
        if any(f is not None for f in [connector.username, connector.password, connector.secret_key]):
            existing = await get_connector(connector_id, include_credentials=True)
            existing_creds = existing.get("credentials_decrypted") or {}
            merged = {
                "username": connector.username if connector.username is not None else existing_creds.get("username"),
                "password": connector.password if connector.password is not None else existing_creds.get("password"),
                "secret_key": connector.secret_key if connector.secret_key is not None else existing_creds.get("secret_key"),
            }
            merged = {k: v for k, v in merged.items() if v}
            update_fields.append("credentials = :credentials")
            params["credentials"] = encrypt_credentials(merged) if merged else None

        if not update_fields:
            raise HTTPException(status_code=400, detail="No fields to update")

        update_fields.append("updated_at = SYSTIMESTAMP")
        query = f"UPDATE ip_connectors SET {', '.join(update_fields)} WHERE connector_id = :connector_id"
        rows = await execute_update(query, params)
        if rows == 0:
            raise HTTPException(status_code=404, detail="Connector not found")

        # Auto-ingest new API doc URL if it changed
        if connector.api_doc_url is not None:
            try:
                conn_data = await get_connector(connector_id)
                await _ingest_url_as_doc(
                    connector_id, connector.api_doc_url,
                    f"{conn_data.get('NAME', 'Connector')} - API Docs"
                )
            except Exception as e:
                logger.warning(f"Failed to ingest updated api_doc_url: {e}")

        return await get_connector(connector_id)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update connector: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{connector_id}")
async def delete_connector(connector_id: int):
    """Delete a connector."""
    try:
        query = "DELETE FROM ip_connectors WHERE connector_id = :connector_id"
        rows = await execute_update(query, {"connector_id": connector_id})
        if rows == 0:
            raise HTTPException(status_code=404, detail="Connector not found")
        return {"message": "Connector deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete connector: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{connector_id}/docs/upload")
async def upload_connector_docs(
    connector_id: int,
    files: List[UploadFile] = File(...)
):
    """Upload one or more API doc files and ingest them into the vector store."""
    try:
        await get_connector(connector_id)  # verify exists

        allowed_types = [
            "application/pdf", "text/plain", "application/json",
            "text/csv",
            "application/vnd.ms-excel",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ]
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

        results = []
        for file in files:
            if file.content_type not in allowed_types:
                logger.warning(f"Skipping unsupported file type: {file.content_type} ({file.filename})")
                continue

            file_content = await file.read()
            if len(file_content) > settings.MAX_UPLOAD_SIZE:
                logger.warning(f"Skipping {file.filename}: exceeds max upload size")
                continue

            file_ext = os.path.splitext(file.filename or "doc")[1]
            unique_filename = f"{uuid.uuid4()}{file_ext}"
            file_path = os.path.join(settings.UPLOAD_DIR, unique_filename)
            with open(file_path, "wb") as f:
                f.write(file_content)

            query = """
                INSERT INTO ip_documents (
                    connector_id, title, file_path, content_type,
                    file_size, processing_status
                ) VALUES (
                    :connector_id, :title, :file_path, :content_type,
                    :file_size, 'pending'
                ) RETURNING document_id INTO :document_id
            """
            document_id = None
            with get_db_cursor() as cursor:
                out_var = cursor.var(int)
                cursor.execute(query, {
                    "connector_id": connector_id,
                    "title": file.filename,
                    "file_path": file_path,
                    "content_type": file.content_type,
                    "file_size": len(file_content),
                    "document_id": out_var,
                })
                document_id = out_var.getvalue()[0]

            from app.workers.document_processor import process_document
            task = process_document.delay(document_id)
            await execute_update(
                "UPDATE ip_documents SET celery_task_id = :task_id WHERE document_id = :document_id",
                {"task_id": task.id, "document_id": document_id}
            )
            results.append({"document_id": document_id, "filename": file.filename, "task_id": task.id})

        return {"message": f"Uploaded {len(results)} file(s)", "documents": results}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to upload connector docs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{connector_id}/test")
async def test_connector(connector_id: int):
    """Test connector connection."""
    try:
        connector_data = await get_connector(connector_id, include_credentials=True)
        from app.services.connector_manager import get_connector_instance
        connector = get_connector_instance(connector_data)
        await connector.test_connection()
        return {"status": "success", "message": "Connection test successful"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Connection test failed: {e}")
        raise HTTPException(status_code=400, detail=f"Connection test failed: {str(e)}")


@router.get("/{connector_id}/objects")
async def get_connector_objects(connector_id: int):
    """Get available objects/entities from connector."""
    try:
        connector_data = await get_connector(connector_id, include_credentials=True)
        from app.services.connector_manager import get_connector_instance
        connector = get_connector_instance(connector_data)
        objects = await connector.get_available_objects()
        return {"objects": objects}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get connector objects: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{connector_id}/objects/{object_name}/schema")
async def get_object_schema(connector_id: int, object_name: str):
    """Get schema for a specific object."""
    try:
        connector_data = await get_connector(connector_id, include_credentials=True)
        from app.services.connector_manager import get_connector_instance
        connector = get_connector_instance(connector_data)
        schema = await connector.get_object_schema(object_name)
        return {"object_name": object_name, "schema": schema}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get object schema: {e}")
        raise HTTPException(status_code=500, detail=str(e))

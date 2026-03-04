"""Document management and processing API endpoints"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel, HttpUrl
from typing import Optional, List
import logging
import os
import uuid
from datetime import datetime

from app.database import execute_query, execute_update, get_db_cursor
from app.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter()
settings = get_settings()


class DocumentCreate(BaseModel):
    connector_id: int
    title: str
    source_url: Optional[HttpUrl] = None
    content_type: str


@router.get("")
async def list_documents(
    connector_id: Optional[int] = None,
    limit: int = 100,
    offset: int = 0
):
    """List all documents"""
    try:
        query = """
            SELECT
                d.*,
                c.name as connector_name,
                c.system_type
            FROM documents d
            LEFT JOIN connectors c ON d.connector_id = c.connector_id
            WHERE (:connector_id IS NULL OR d.connector_id = :connector_id)
            ORDER BY d.created_at DESC
            OFFSET :offset ROWS FETCH NEXT :limit ROWS ONLY
        """

        documents = await execute_query(
            query,
            {"connector_id": connector_id, "limit": limit, "offset": offset}
        )

        return {
            "documents": documents,
            "total": len(documents),
            "limit": limit,
            "offset": offset
        }
    except Exception as e:
        logger.error(f"Failed to list documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{document_id}")
async def get_document(document_id: int):
    """Get document by ID"""
    try:
        query = """
            SELECT
                d.*,
                c.name as connector_name,
                c.system_type
            FROM documents d
            LEFT JOIN connectors c ON d.connector_id = c.connector_id
            WHERE d.document_id = :document_id
        """

        results = await execute_query(query, {"document_id": document_id})

        if not results:
            raise HTTPException(status_code=404, detail="Document not found")

        return results[0]
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get document: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    connector_id: int = Form(...),
    title: Optional[str] = Form(None)
):
    """Upload a document file"""
    try:
        # Validate file size
        file_content = await file.read()
        if len(file_content) > settings.MAX_UPLOAD_SIZE:
            raise HTTPException(
                status_code=400,
                detail=f"File size exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE} bytes"
            )

        # Validate file type
        allowed_types = ["application/pdf", "text/plain", "application/json"]
        if file.content_type not in allowed_types:
            raise HTTPException(
                status_code=400,
                detail=f"File type {file.content_type} not allowed. Allowed types: {allowed_types}"
            )

        # Generate unique filename
        file_ext = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_ext}"
        file_path = os.path.join(settings.UPLOAD_DIR, unique_filename)

        # Ensure upload directory exists
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

        # Save file
        with open(file_path, "wb") as f:
            f.write(file_content)

        # Create document record
        query = """
            INSERT INTO documents (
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
                "title": title or file.filename,
                "file_path": file_path,
                "content_type": file.content_type,
                "file_size": len(file_content),
                "document_id": out_var
            })
            document_id = out_var.getvalue()[0]

        # Start processing task
        from app.workers.document_processor import process_document
        task = process_document.delay(document_id)

        # Update with task ID
        update_query = """
            UPDATE documents
            SET celery_task_id = :task_id
            WHERE document_id = :document_id
        """
        await execute_update(update_query, {
            "task_id": task.id,
            "document_id": document_id
        })

        return {
            "document_id": document_id,
            "task_id": task.id,
            "message": "Document uploaded and processing started"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to upload document: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/from-url")
async def create_document_from_url(
    connector_id: int = Form(...),
    url: str = Form(...),
    title: Optional[str] = Form(None)
):
    """Create a document from a URL"""
    try:
        # Create document record
        query = """
            INSERT INTO documents (
                connector_id, title, source_url, content_type,
                processing_status
            ) VALUES (
                :connector_id, :title, :source_url, 'text/html',
                'pending'
            ) RETURNING document_id INTO :document_id
        """

        document_id = None
        with get_db_cursor() as cursor:
            out_var = cursor.var(int)
            cursor.execute(query, {
                "connector_id": connector_id,
                "title": title or url,
                "source_url": url,
                "document_id": out_var
            })
            document_id = out_var.getvalue()[0]

        # Start processing task
        from app.workers.document_processor import process_document
        task = process_document.delay(document_id)

        # Update with task ID
        update_query = """
            UPDATE documents
            SET celery_task_id = :task_id
            WHERE document_id = :document_id
        """
        await execute_update(update_query, {
            "task_id": task.id,
            "document_id": document_id
        })

        return {
            "document_id": document_id,
            "task_id": task.id,
            "message": "Document from URL processing started"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create document from URL: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{document_id}")
async def delete_document(document_id: int):
    """Delete a document"""
    try:
        # Get document to delete file
        document = await get_document(document_id)

        # Delete file if exists
        if document.get("FILE_PATH") and os.path.exists(document["FILE_PATH"]):
            os.remove(document["FILE_PATH"])

        # Delete document record
        query = "DELETE FROM documents WHERE document_id = :document_id"
        rows = await execute_update(query, {"document_id": document_id})

        if rows == 0:
            raise HTTPException(status_code=404, detail="Document not found")

        return {"message": "Document deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete document: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{document_id}/chunks")
async def get_document_chunks(
    document_id: int,
    limit: int = 50,
    offset: int = 0
):
    """Get document chunks"""
    try:
        query = """
            SELECT
                chunk_id,
                chunk_index,
                content,
                metadata,
                created_at
            FROM document_chunks
            WHERE document_id = :document_id
            ORDER BY chunk_index
            OFFSET :offset ROWS FETCH NEXT :limit ROWS ONLY
        """

        chunks = await execute_query(
            query,
            {"document_id": document_id, "limit": limit, "offset": offset}
        )

        return {
            "document_id": document_id,
            "chunks": chunks,
            "total": len(chunks)
        }
    except Exception as e:
        logger.error(f"Failed to get document chunks: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{document_id}/reprocess")
async def reprocess_document(document_id: int):
    """Reprocess a document"""
    try:
        document = await get_document(document_id)

        if document["PROCESSING_STATUS"] == "processing":
            raise HTTPException(
                status_code=400,
                detail="Document is already being processed"
            )

        # Update status
        update_query = """
            UPDATE documents
            SET processing_status = 'pending',
                processed_at = NULL
            WHERE document_id = :document_id
        """
        await execute_update(update_query, {"document_id": document_id})

        # Delete existing chunks
        delete_query = "DELETE FROM document_chunks WHERE document_id = :document_id"
        await execute_update(delete_query, {"document_id": document_id})

        # Start processing task
        from app.workers.document_processor import process_document
        task = process_document.delay(document_id)

        return {
            "message": "Document reprocessing started",
            "document_id": document_id,
            "task_id": task.id
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to reprocess document: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/search")
async def search_documents(
    query: str,
    connector_id: Optional[int] = None,
    limit: int = 10
):
    """Search documents using vector similarity"""
    try:
        from app.services.vector_store import search_similar_chunks

        results = await search_similar_chunks(
            query_text=query,
            connector_id=connector_id,
            limit=limit
        )

        return {
            "query": query,
            "results": results,
            "total": len(results)
        }
    except Exception as e:
        logger.error(f"Failed to search documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))

"""Document processing Celery tasks"""

import logging
from datetime import datetime
from celery import Task
from app.workers.celery_app import celery_app
from app.database import execute_query, execute_update
from app.services.document_processor import process_document_content
from app.services.vector_store import store_chunk_embedding
import asyncio

logger = logging.getLogger(__name__)


class DocumentTask(Task):
    """Custom task class for document processing"""

    def on_success(self, retval, task_id, args, kwargs):
        """Called when task succeeds"""
        logger.info(f"Document task {task_id} succeeded")

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Called when task fails"""
        logger.error(f"Document task {task_id} failed: {exc}")


@celery_app.task(bind=True, base=DocumentTask, name="app.workers.document_processor.process_document")
def process_document(self, document_id: int):
    """Process document and generate embeddings"""
    try:
        logger.info(f"Processing document {document_id}")

        # Get document details
        query = "SELECT * FROM documents WHERE document_id = :document_id"
        result = asyncio.run(execute_query(query, {"document_id": document_id}))

        if not result:
            raise ValueError(f"Document {document_id} not found")

        document = result[0]

        # Update status
        asyncio.run(execute_update(
            "UPDATE documents SET processing_status = 'processing' WHERE document_id = :id",
            {"id": document_id}
        ))

        # Extract file_path or source_url
        file_path = document.get("FILE_PATH")
        source_url = document.get("SOURCE_URL")

        # Process document content
        logger.info(f"Extracting content from document {document_id}")
        chunks = process_document_content(
            file_path=file_path,
            url=source_url,
            chunk_size=1000,
            overlap=200
        )

        logger.info(f"Generated {len(chunks)} chunks for document {document_id}")

        # Store chunks with embeddings
        for chunk in chunks:
            asyncio.run(store_chunk_embedding(
                document_id=document_id,
                chunk_index=chunk["chunk_index"],
                content=chunk["content"],
                metadata={
                    "start_pos": chunk["start_pos"],
                    "end_pos": chunk["end_pos"]
                }
            ))

        # Update document status
        asyncio.run(execute_update(
            """
            UPDATE documents
            SET processing_status = 'completed',
                processed_at = SYSTIMESTAMP,
                chunk_count = :chunk_count
            WHERE document_id = :id
            """,
            {
                "chunk_count": len(chunks),
                "id": document_id
            }
        ))

        logger.info(f"Successfully processed document {document_id}")

        return {
            "status": "success",
            "document_id": document_id,
            "chunks_created": len(chunks)
        }

    except Exception as e:
        logger.error(f"Document processing failed: {e}", exc_info=True)

        # Update document status
        asyncio.run(execute_update(
            """
            UPDATE documents
            SET processing_status = 'failed',
                error_message = :error
            WHERE document_id = :id
            """,
            {
                "error": str(e)[:4000],
                "id": document_id
            }
        ))

        raise


@celery_app.task(name="app.workers.document_processor.reprocess_failed_documents")
def reprocess_failed_documents():
    """Batch task to reprocess failed documents"""
    try:
        logger.info("Checking for failed documents to reprocess")

        # Get failed documents
        query = """
            SELECT document_id
            FROM documents
            WHERE processing_status = 'failed'
            AND created_at >= SYSTIMESTAMP - INTERVAL '7' DAY
            ORDER BY created_at DESC
            FETCH FIRST 10 ROWS ONLY
        """

        documents = asyncio.run(execute_query(query))

        logger.info(f"Found {len(documents)} failed documents to reprocess")

        for doc in documents:
            document_id = doc["DOCUMENT_ID"]
            logger.info(f"Reprocessing document {document_id}")
            process_document.delay(document_id)

        return {
            "status": "success",
            "documents_queued": len(documents)
        }

    except Exception as e:
        logger.error(f"Failed to reprocess documents: {e}")
        raise

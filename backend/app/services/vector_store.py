"""Oracle vector store service"""

import logging
from typing import List, Dict, Any, Optional
import anthropic
from app.database import get_db_cursor, execute_query
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Initialize Anthropic client
client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)


def generate_embedding(text: str) -> List[float]:
    """Generate embedding using Claude's text embedding (placeholder)

    Note: Claude doesn't have native embedding support yet.
    In production, use a dedicated embedding model like:
    - OpenAI text-embedding-ada-002
    - Cohere embed-english-v3.0
    - Sentence Transformers

    For now, we'll use a simple hash-based approach for demonstration.
    """
    # TODO: Replace with actual embedding model
    import hashlib
    import numpy as np

    # Generate a deterministic embedding from text
    hash_obj = hashlib.sha256(text.encode())
    hash_bytes = hash_obj.digest()

    # Convert to float array (384 dimensions for demonstration)
    embedding = []
    for i in range(0, 384):
        byte_val = hash_bytes[i % len(hash_bytes)]
        embedding.append((byte_val / 255.0) - 0.5)

    # Normalize
    norm = np.linalg.norm(embedding)
    if norm > 0:
        embedding = [x / norm for x in embedding]

    return embedding


async def store_chunk_embedding(
    document_id: int,
    chunk_index: int,
    content: str,
    metadata: Optional[Dict[str, Any]] = None
) -> int:
    """Store document chunk with its embedding"""
    try:
        # Generate embedding
        embedding = generate_embedding(content)

        # Convert embedding to Oracle VECTOR format
        vector_str = f"[{','.join(map(str, embedding))}]"

        query = """
            INSERT INTO document_chunks (
                document_id, chunk_index, content,
                embedding, metadata
            ) VALUES (
                :document_id, :chunk_index, :content,
                TO_VECTOR(:embedding, 384, FLOAT32),
                :metadata
            ) RETURNING chunk_id INTO :chunk_id
        """

        chunk_id = None
        with get_db_cursor() as cursor:
            out_var = cursor.var(int)
            cursor.execute(query, {
                "document_id": document_id,
                "chunk_index": chunk_index,
                "content": content,
                "embedding": vector_str,
                "metadata": str(metadata) if metadata else None,
                "chunk_id": out_var
            })
            chunk_id = out_var.getvalue()[0]

        logger.info(f"Stored chunk {chunk_index} for document {document_id}")
        return chunk_id

    except Exception as e:
        logger.error(f"Failed to store chunk embedding: {e}")
        raise


async def search_similar_chunks(
    query_text: str,
    connector_id: Optional[int] = None,
    limit: int = 10
) -> List[Dict[str, Any]]:
    """Search for similar document chunks using vector similarity"""
    try:
        # Generate query embedding
        query_embedding = generate_embedding(query_text)
        vector_str = f"[{','.join(map(str, query_embedding))}]"

        # Build query with optional connector filter
        where_clause = ""
        params = {"query_vector": vector_str, "limit": limit}

        if connector_id:
            where_clause = "AND d.connector_id = :connector_id"
            params["connector_id"] = connector_id

        query = f"""
            SELECT
                dc.chunk_id,
                dc.document_id,
                dc.chunk_index,
                dc.content,
                dc.metadata,
                d.title as document_title,
                d.connector_id,
                c.name as connector_name,
                VECTOR_DISTANCE(dc.embedding, TO_VECTOR(:query_vector, 384, FLOAT32), COSINE) as distance
            FROM document_chunks dc
            JOIN documents d ON dc.document_id = d.document_id
            JOIN connectors c ON d.connector_id = c.connector_id
            WHERE d.processing_status = 'completed'
            {where_clause}
            ORDER BY distance
            FETCH FIRST :limit ROWS ONLY
        """

        results = await execute_query(query, params)

        logger.info(f"Found {len(results)} similar chunks for query: {query_text[:50]}...")
        return results

    except Exception as e:
        logger.error(f"Failed to search similar chunks: {e}")
        raise


async def get_context_for_query(
    query_text: str,
    connector_id: Optional[int] = None,
    max_chunks: int = 5
) -> str:
    """Get relevant context for a query from vector store"""
    try:
        chunks = await search_similar_chunks(
            query_text=query_text,
            connector_id=connector_id,
            limit=max_chunks
        )

        context_parts = []
        for chunk in chunks:
            context_parts.append(
                f"[From: {chunk['DOCUMENT_TITLE']}]\n{chunk['CONTENT']}"
            )

        return "\n\n---\n\n".join(context_parts)

    except Exception as e:
        logger.error(f"Failed to get context: {e}")
        return ""


async def delete_document_embeddings(document_id: int):
    """Delete all embeddings for a document"""
    try:
        query = "DELETE FROM document_chunks WHERE document_id = :document_id"
        with get_db_cursor() as cursor:
            cursor.execute(query, {"document_id": document_id})

        logger.info(f"Deleted embeddings for document {document_id}")

    except Exception as e:
        logger.error(f"Failed to delete embeddings: {e}")
        raise

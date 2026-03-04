"""Document processing service"""

import logging
from typing import List, Dict, Any
import PyPDF2
import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


def extract_text_from_pdf(file_path: str) -> str:
    """Extract text from PDF file"""
    try:
        text_parts = []

        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            num_pages = len(pdf_reader.pages)

            logger.info(f"Extracting text from PDF with {num_pages} pages")

            for page_num in range(num_pages):
                page = pdf_reader.pages[page_num]
                text = page.extract_text()
                if text.strip():
                    text_parts.append(text)

        full_text = "\n\n".join(text_parts)
        logger.info(f"Extracted {len(full_text)} characters from PDF")
        return full_text

    except Exception as e:
        logger.error(f"Failed to extract text from PDF: {e}")
        raise


def extract_text_from_url(url: str) -> str:
    """Extract text from URL"""
    try:
        logger.info(f"Fetching content from URL: {url}")

        response = requests.get(url, timeout=30)
        response.raise_for_status()

        # Parse HTML
        soup = BeautifulSoup(response.text, 'html.parser')

        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()

        # Get text
        text = soup.get_text()

        # Clean up text
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = '\n'.join(chunk for chunk in chunks if chunk)

        logger.info(f"Extracted {len(text)} characters from URL")
        return text

    except Exception as e:
        logger.error(f"Failed to extract text from URL: {e}")
        raise


def chunk_text(
    text: str,
    chunk_size: int = 1000,
    overlap: int = 200
) -> List[Dict[str, Any]]:
    """Split text into overlapping chunks"""
    try:
        chunks = []
        start = 0
        text_length = len(text)

        while start < text_length:
            end = start + chunk_size

            # Try to break at sentence boundary
            if end < text_length:
                # Look for sentence ending within last 100 chars
                chunk_end = text[start:end]
                last_period = chunk_end.rfind('.')
                last_newline = chunk_end.rfind('\n')
                boundary = max(last_period, last_newline)

                if boundary > chunk_size - 200:  # If found reasonable boundary
                    end = start + boundary + 1

            chunk_text = text[start:end].strip()

            if chunk_text:
                chunks.append({
                    "chunk_index": len(chunks),
                    "content": chunk_text,
                    "start_pos": start,
                    "end_pos": end
                })

            start = end - overlap

        logger.info(f"Created {len(chunks)} chunks from text")
        return chunks

    except Exception as e:
        logger.error(f"Failed to chunk text: {e}")
        raise


def process_document_content(
    file_path: str = None,
    url: str = None,
    chunk_size: int = 1000,
    overlap: int = 200
) -> List[Dict[str, Any]]:
    """Process document and return chunks"""
    try:
        # Extract text
        if file_path:
            if file_path.lower().endswith('.pdf'):
                text = extract_text_from_pdf(file_path)
            else:
                # Read as plain text
                with open(file_path, 'r', encoding='utf-8') as f:
                    text = f.read()
        elif url:
            text = extract_text_from_url(url)
        else:
            raise ValueError("Either file_path or url must be provided")

        # Clean and normalize text
        text = text.strip()

        if not text:
            raise ValueError("No text content extracted")

        # Chunk text
        chunks = chunk_text(text, chunk_size=chunk_size, overlap=overlap)

        return chunks

    except Exception as e:
        logger.error(f"Failed to process document: {e}")
        raise

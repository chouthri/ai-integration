"""AI code generation service using Claude with RAG"""

import logging
from typing import Dict, Any, Optional
import anthropic
from app.config import get_settings
from app.services.vector_store import get_context_for_query

logger = logging.getLogger(__name__)
settings = get_settings()

# Initialize Anthropic client
client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)


async def generate_transformation_code(
    source_schema: Dict[str, Any],
    target_schema: Dict[str, Any],
    requirements: str,
    connector_id: Optional[int] = None
) -> Dict[str, Any]:
    """Generate transformation code using Claude with RAG"""
    try:
        # Get relevant context from vector store
        context = ""
        if connector_id:
            context = await get_context_for_query(
                query_text=f"{requirements} {source_schema.get('object_name', '')} {target_schema.get('object_name', '')}",
                connector_id=connector_id,
                max_chunks=5
            )

        # Build prompt
        prompt = f"""You are an expert data integration engineer. Generate Python transformation code to map data from source to target schema.

Source Schema:
{_format_schema(source_schema)}

Target Schema:
{_format_schema(target_schema)}

Requirements:
{requirements}

{f'''Relevant Documentation:
{context}
''' if context else ''}

Generate a Python function called `transform_data` that:
1. Takes a list of source records as input
2. Transforms each record according to the mapping requirements
3. Returns a list of target records
4. Includes proper error handling and validation
5. Adds logging for debugging

The function signature should be:
def transform_data(source_records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    ...

Only return the Python code, no explanations."""

        # Call Claude
        response = client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=settings.ANTHROPIC_MAX_TOKENS,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        # Extract code from response
        generated_code = response.content[0].text

        # Clean up code (remove markdown code blocks if present)
        if "```python" in generated_code:
            generated_code = generated_code.split("```python")[1].split("```")[0].strip()
        elif "```" in generated_code:
            generated_code = generated_code.split("```")[1].split("```")[0].strip()

        logger.info("Successfully generated transformation code")

        return {
            "code": generated_code,
            "model": settings.ANTHROPIC_MODEL,
            "prompt_tokens": response.usage.input_tokens,
            "completion_tokens": response.usage.output_tokens
        }

    except Exception as e:
        logger.error(f"Failed to generate transformation code: {e}")
        raise


async def generate_field_mapping(
    source_fields: list,
    target_fields: list,
    sample_data: Optional[Dict[str, Any]] = None
) -> Dict[str, str]:
    """Generate field mapping suggestions using Claude"""
    try:
        prompt = f"""Analyze these source and target fields and suggest the best field mappings.

Source Fields:
{_format_fields(source_fields)}

Target Fields:
{_format_fields(target_fields)}

{f'''Sample Data:
{sample_data}
''' if sample_data else ''}

Return a JSON object mapping source field names to target field names.
Only include confident mappings. Format:
{{
    "source_field_name": "target_field_name",
    ...
}}"""

        response = client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=2048,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        # Extract JSON from response
        import json
        response_text = response.content[0].text

        # Try to find JSON in response
        if "{" in response_text:
            json_start = response_text.find("{")
            json_end = response_text.rfind("}") + 1
            json_str = response_text[json_start:json_end]
            mapping = json.loads(json_str)
        else:
            mapping = {}

        logger.info(f"Generated field mapping with {len(mapping)} mappings")
        return mapping

    except Exception as e:
        logger.error(f"Failed to generate field mapping: {e}")
        raise


async def explain_transformation(code: str) -> str:
    """Generate explanation for transformation code"""
    try:
        prompt = f"""Explain what this transformation code does in simple terms:

```python
{code}
```

Provide a clear, concise explanation for non-technical users."""

        response = client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=1024,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        explanation = response.content[0].text
        logger.info("Generated code explanation")
        return explanation

    except Exception as e:
        logger.error(f"Failed to explain transformation: {e}")
        raise


async def validate_transformation_code(code: str) -> Dict[str, Any]:
    """Validate transformation code using Claude"""
    try:
        prompt = f"""Review this transformation code for potential issues:

```python
{code}
```

Check for:
1. Syntax errors
2. Security vulnerabilities
3. Performance issues
4. Missing error handling
5. Best practice violations

Return a JSON object with:
{{
    "valid": true/false,
    "issues": ["list of issues found"],
    "suggestions": ["list of improvement suggestions"]
}}"""

        response = client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=2048,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        # Extract JSON from response
        import json
        response_text = response.content[0].text

        if "{" in response_text:
            json_start = response_text.find("{")
            json_end = response_text.rfind("}") + 1
            json_str = response_text[json_start:json_end]
            validation_result = json.loads(json_str)
        else:
            validation_result = {
                "valid": False,
                "issues": ["Failed to parse validation response"],
                "suggestions": []
            }

        logger.info("Validated transformation code")
        return validation_result

    except Exception as e:
        logger.error(f"Failed to validate transformation code: {e}")
        raise


def _format_schema(schema: Dict[str, Any]) -> str:
    """Format schema for prompt"""
    lines = [f"Object: {schema.get('object_name', 'Unknown')}"]
    lines.append("Fields:")
    for field in schema.get("fields", []):
        required = " (required)" if field.get("required") else ""
        lines.append(f"  - {field.get('name')}: {field.get('type')}{required}")
        if field.get("label"):
            lines.append(f"    Label: {field.get('label')}")
    return "\n".join(lines)


def _format_fields(fields: list) -> str:
    """Format fields list for prompt"""
    lines = []
    for field in fields:
        name = field.get("name", "")
        field_type = field.get("type", "")
        label = field.get("label", "")
        lines.append(f"  - {name} ({field_type}){f' - {label}' if label else ''}")
    return "\n".join(lines)


async def chat_with_ai(
    message: str,
    conversation_history: list,
    context: Optional[str] = None
) -> Dict[str, Any]:
    """Chat with AI assistant for integration help"""
    try:
        # Build messages
        messages = []

        # Add conversation history
        for msg in conversation_history:
            messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })

        # Add current message with context
        user_message = message
        if context:
            user_message = f"Context:\n{context}\n\nUser Question:\n{message}"

        messages.append({
            "role": "user",
            "content": user_message
        })

        # Call Claude
        response = client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=settings.ANTHROPIC_MAX_TOKENS,
            system="You are an expert integration engineer assistant. Help users build data integrations, write transformation code, and troubleshoot issues.",
            messages=messages
        )

        assistant_message = response.content[0].text

        logger.info("Generated AI chat response")

        return {
            "message": assistant_message,
            "model": settings.ANTHROPIC_MODEL,
            "prompt_tokens": response.usage.input_tokens,
            "completion_tokens": response.usage.output_tokens
        }

    except Exception as e:
        logger.error(f"Failed to chat with AI: {e}")
        raise

"""Connector manager service"""

from typing import Dict, Any
import logging
from app.connectors.registry import get_connector_class
from app.connectors.base import BaseConnector

logger = logging.getLogger(__name__)


def get_connector_instance(connector_data: Dict[str, Any]) -> BaseConnector:
    """Create connector instance from connector data"""
    try:
        system_type = connector_data.get("SYSTEM_TYPE") or connector_data.get("system_type")
        base_url = connector_data.get("BASE_URL") or connector_data.get("base_url")
        auth_type = connector_data.get("AUTH_TYPE") or connector_data.get("auth_type")
        credentials = connector_data.get("CREDENTIALS") or connector_data.get("credentials")

        if not all([system_type, base_url, auth_type]):
            raise ValueError("Missing required connector configuration")

        # Get connector class
        connector_class = get_connector_class(system_type)

        # Create instance
        connector = connector_class(
            base_url=base_url,
            auth_type=auth_type,
            credentials=credentials
        )

        return connector

    except Exception as e:
        logger.error(f"Failed to create connector instance: {e}")
        raise

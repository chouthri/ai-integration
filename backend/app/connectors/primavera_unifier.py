"""Primavera Unifier connector implementation"""

from typing import Dict, List, Any, Optional
import logging
from app.connectors.base import BaseConnector

logger = logging.getLogger(__name__)


class PrimaveraUnifierConnector(BaseConnector):
    """Connector for Oracle Primavera Unifier"""

    def __init__(self, base_url: str, auth_type: str, credentials: Dict[str, Any], **kwargs):
        super().__init__(base_url, auth_type, credentials, **kwargs)
        self.api_version = kwargs.get("api_version", "v1")

    async def authenticate(self):
        """Authenticate with Unifier"""
        if self.auth_type == "session":
            try:
                response = await self.client.post(
                    f"/ws/rest/{self.api_version}/authentication/login",
                    json={
                        "username": self.credentials.get("username"),
                        "password": self.credentials.get("password"),
                        "company": self.credentials.get("company", "")
                    }
                )
                data = response.json()
                self.session_token = data.get("token")
                logger.info("Successfully authenticated with Primavera Unifier")
            except Exception as e:
                logger.error(f"Authentication failed: {e}")
                raise

    async def test_connection(self) -> bool:
        """Test connection to Unifier"""
        try:
            response = await self.make_request(
                "GET",
                f"/ws/rest/{self.api_version}/user/me"
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False

    async def get_available_objects(self) -> List[Dict[str, Any]]:
        """Get available business processes and objects"""
        try:
            response = await self.make_request(
                "GET",
                f"/ws/rest/{self.api_version}/metadata/businessprocesses"
            )
            data = response.json()

            objects = []
            for bp in data.get("businessProcesses", []):
                objects.append({
                    "name": bp.get("bpName"),
                    "type": "BusinessProcess",
                    "id": bp.get("bpId"),
                    "description": bp.get("description", "")
                })

            return objects
        except Exception as e:
            logger.error(f"Failed to get available objects: {e}")
            return []

    async def get_object_schema(self, object_name: str) -> Dict[str, Any]:
        """Get schema for a business process"""
        try:
            response = await self.make_request(
                "GET",
                f"/ws/rest/{self.api_version}/metadata/businessprocesses/{object_name}/fields"
            )
            data = response.json()

            schema = {
                "object_name": object_name,
                "fields": []
            }

            for field in data.get("fields", []):
                schema["fields"].append({
                    "name": field.get("fieldName"),
                    "type": field.get("fieldType"),
                    "label": field.get("label"),
                    "required": field.get("required", False),
                    "picklist_values": field.get("picklistValues", [])
                })

            return schema
        except Exception as e:
            logger.error(f"Failed to get object schema: {e}")
            raise

    async def read_data(
        self,
        object_name: str,
        filters: Optional[Dict[str, Any]] = None,
        fields: Optional[List[str]] = None,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Read records from a business process"""
        try:
            params = {}
            if fields:
                params["fields"] = ",".join(fields)
            if limit:
                params["limit"] = limit

            # Build filter query
            if filters:
                filter_parts = []
                for key, value in filters.items():
                    filter_parts.append(f"{key}={value}")
                params["filter"] = " AND ".join(filter_parts)

            response = await self.make_request(
                "GET",
                f"/ws/rest/{self.api_version}/businessprocesses/{object_name}/records",
                params=params
            )

            data = response.json()
            return data.get("records", [])

        except Exception as e:
            logger.error(f"Failed to read data: {e}")
            raise

    async def write_data(
        self,
        object_name: str,
        records: List[Dict[str, Any]],
        operation: str = "insert"
    ) -> Dict[str, Any]:
        """Write records to a business process"""
        try:
            results = {
                "success": 0,
                "failed": 0,
                "errors": []
            }

            for record in records:
                try:
                    if operation == "insert":
                        response = await self.make_request(
                            "POST",
                            f"/ws/rest/{self.api_version}/businessprocesses/{object_name}/records",
                            json=record
                        )
                    elif operation == "update":
                        record_id = record.pop("record_id", None)
                        if not record_id:
                            raise ValueError("record_id required for update operation")

                        response = await self.make_request(
                            "PUT",
                            f"/ws/rest/{self.api_version}/businessprocesses/{object_name}/records/{record_id}",
                            json=record
                        )
                    else:
                        raise ValueError(f"Unsupported operation: {operation}")

                    results["success"] += 1

                except Exception as e:
                    results["failed"] += 1
                    results["errors"].append({
                        "record": record,
                        "error": str(e)
                    })

            return results

        except Exception as e:
            logger.error(f"Failed to write data: {e}")
            raise

    async def get_record_by_id(self, object_name: str, record_id: str) -> Dict[str, Any]:
        """Get a specific record by ID"""
        try:
            response = await self.make_request(
                "GET",
                f"/ws/rest/{self.api_version}/businessprocesses/{object_name}/records/{record_id}"
            )
            return response.json()
        except Exception as e:
            logger.error(f"Failed to get record: {e}")
            raise

    async def execute_workflow(
        self,
        object_name: str,
        record_id: str,
        workflow_action: str
    ) -> Dict[str, Any]:
        """Execute a workflow action on a record"""
        try:
            response = await self.make_request(
                "POST",
                f"/ws/rest/{self.api_version}/businessprocesses/{object_name}/records/{record_id}/workflow",
                json={"action": workflow_action}
            )
            return response.json()
        except Exception as e:
            logger.error(f"Failed to execute workflow: {e}")
            raise

    async def upload_document(
        self,
        object_name: str,
        record_id: str,
        file_path: str,
        document_type: str
    ) -> Dict[str, Any]:
        """Upload a document to a record"""
        try:
            with open(file_path, "rb") as f:
                files = {"file": f}
                response = await self.make_request(
                    "POST",
                    f"/ws/rest/{self.api_version}/businessprocesses/{object_name}/records/{record_id}/documents",
                    files=files,
                    data={"documentType": document_type}
                )
            return response.json()
        except Exception as e:
            logger.error(f"Failed to upload document: {e}")
            raise

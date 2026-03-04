"""Primavera P6 connector implementation"""

from typing import Dict, List, Any, Optional
import logging
from app.connectors.base import BaseConnector

logger = logging.getLogger(__name__)


class PrimaveraP6Connector(BaseConnector):
    """Connector for Oracle Primavera P6 EPPM"""

    def __init__(self, base_url: str, auth_type: str, credentials: Dict[str, Any], **kwargs):
        super().__init__(base_url, auth_type, credentials, **kwargs)
        self.api_version = kwargs.get("api_version", "v1")

    async def authenticate(self):
        """Authenticate with P6"""
        if self.auth_type == "basic":
            # Basic auth is handled in headers
            logger.info("Using basic authentication for P6")
        elif self.auth_type == "bearer":
            # Token is provided in credentials
            logger.info("Using bearer token authentication for P6")

    async def test_connection(self) -> bool:
        """Test connection to P6"""
        try:
            response = await self.make_request(
                "GET",
                f"/api/{self.api_version}/User"
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False

    async def get_available_objects(self) -> List[Dict[str, Any]]:
        """Get available P6 objects"""
        # P6 REST API objects
        objects = [
            {"name": "Project", "type": "Entity", "description": "Project information"},
            {"name": "Activity", "type": "Entity", "description": "Project activities"},
            {"name": "Resource", "type": "Entity", "description": "Resources"},
            {"name": "ResourceAssignment", "type": "Entity", "description": "Resource assignments"},
            {"name": "WBS", "type": "Entity", "description": "Work breakdown structure"},
            {"name": "ActivityCode", "type": "Entity", "description": "Activity codes"},
            {"name": "BaselineProject", "type": "Entity", "description": "Project baselines"},
            {"name": "Risk", "type": "Entity", "description": "Project risks"},
            {"name": "Calendar", "type": "Entity", "description": "Calendars"},
            {"name": "Role", "type": "Entity", "description": "Resource roles"},
            {"name": "User", "type": "Entity", "description": "Users"},
            {"name": "ProjectCode", "type": "Entity", "description": "Project codes"},
        ]
        return objects

    async def get_object_schema(self, object_name: str) -> Dict[str, Any]:
        """Get schema for a P6 object"""
        # Schema definitions for common P6 objects
        schemas = {
            "Project": {
                "fields": [
                    {"name": "Id", "type": "string", "label": "Project ID", "required": False},
                    {"name": "Name", "type": "string", "label": "Project Name", "required": True},
                    {"name": "StartDate", "type": "date", "label": "Start Date", "required": False},
                    {"name": "FinishDate", "type": "date", "label": "Finish Date", "required": False},
                    {"name": "Status", "type": "string", "label": "Status", "required": False},
                    {"name": "PlannedStartDate", "type": "date", "label": "Planned Start", "required": False},
                    {"name": "PlannedFinishDate", "type": "date", "label": "Planned Finish", "required": False},
                    {"name": "PercentComplete", "type": "number", "label": "% Complete", "required": False},
                ]
            },
            "Activity": {
                "fields": [
                    {"name": "Id", "type": "string", "label": "Activity ID", "required": False},
                    {"name": "Name", "type": "string", "label": "Activity Name", "required": True},
                    {"name": "StartDate", "type": "date", "label": "Start Date", "required": False},
                    {"name": "FinishDate", "type": "date", "label": "Finish Date", "required": False},
                    {"name": "Duration", "type": "number", "label": "Duration", "required": False},
                    {"name": "PercentComplete", "type": "number", "label": "% Complete", "required": False},
                    {"name": "Status", "type": "string", "label": "Status", "required": False},
                    {"name": "ProjectId", "type": "string", "label": "Project ID", "required": True},
                ]
            },
            "Resource": {
                "fields": [
                    {"name": "Id", "type": "string", "label": "Resource ID", "required": False},
                    {"name": "Name", "type": "string", "label": "Resource Name", "required": True},
                    {"name": "ResourceType", "type": "string", "label": "Resource Type", "required": False},
                    {"name": "EmailAddress", "type": "string", "label": "Email", "required": False},
                    {"name": "ResourceNotes", "type": "string", "label": "Notes", "required": False},
                ]
            }
        }

        return {
            "object_name": object_name,
            "fields": schemas.get(object_name, {}).get("fields", [])
        }

    async def read_data(
        self,
        object_name: str,
        filters: Optional[Dict[str, Any]] = None,
        fields: Optional[List[str]] = None,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Read data from P6 object"""
        try:
            params = {}

            # Build OData filter
            if filters:
                filter_parts = []
                for key, value in filters.items():
                    if isinstance(value, str):
                        filter_parts.append(f"{key} eq '{value}'")
                    else:
                        filter_parts.append(f"{key} eq {value}")
                params["$filter"] = " and ".join(filter_parts)

            # Select specific fields
            if fields:
                params["$select"] = ",".join(fields)

            # Limit results
            if limit:
                params["$top"] = limit

            response = await self.make_request(
                "GET",
                f"/api/{self.api_version}/{object_name}",
                params=params
            )

            data = response.json()
            return data.get("value", [])

        except Exception as e:
            logger.error(f"Failed to read data: {e}")
            raise

    async def write_data(
        self,
        object_name: str,
        records: List[Dict[str, Any]],
        operation: str = "insert"
    ) -> Dict[str, Any]:
        """Write data to P6 object"""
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
                            f"/api/{self.api_version}/{object_name}",
                            json=record
                        )
                    elif operation == "update":
                        record_id = record.pop("Id", None)
                        if not record_id:
                            raise ValueError("Id required for update operation")

                        response = await self.make_request(
                            "PATCH",
                            f"/api/{self.api_version}/{object_name}/{record_id}",
                            json=record
                        )
                    elif operation == "upsert":
                        # Try update first, then insert
                        record_id = record.get("Id")
                        if record_id:
                            try:
                                response = await self.make_request(
                                    "PATCH",
                                    f"/api/{self.api_version}/{object_name}/{record_id}",
                                    json=record
                                )
                            except:
                                response = await self.make_request(
                                    "POST",
                                    f"/api/{self.api_version}/{object_name}",
                                    json=record
                                )
                        else:
                            response = await self.make_request(
                                "POST",
                                f"/api/{self.api_version}/{object_name}",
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
                    logger.error(f"Failed to write record: {e}")

            return results

        except Exception as e:
            logger.error(f"Failed to write data: {e}")
            raise

    async def get_projects(self, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Get all projects"""
        return await self.read_data("Project", filters=filters)

    async def get_activities(
        self,
        project_id: str,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Get activities for a project"""
        filters = filters or {}
        filters["ProjectId"] = project_id
        return await self.read_data("Activity", filters=filters)

    async def get_resources(self) -> List[Dict[str, Any]]:
        """Get all resources"""
        return await self.read_data("Resource")

    async def update_activity_progress(
        self,
        activity_id: str,
        percent_complete: float
    ) -> Dict[str, Any]:
        """Update activity progress"""
        return await self.write_data(
            "Activity",
            [{"Id": activity_id, "PercentComplete": percent_complete}],
            operation="update"
        )

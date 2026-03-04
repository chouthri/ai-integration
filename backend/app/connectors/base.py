"""Base connector abstract class"""

from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional
import httpx
import logging

logger = logging.getLogger(__name__)


class BaseConnector(ABC):
    """Abstract base class for all connectors"""

    def __init__(
        self,
        base_url: str,
        auth_type: str,
        credentials: Dict[str, Any],
        **kwargs
    ):
        self.base_url = base_url.rstrip("/")
        self.auth_type = auth_type
        self.credentials = credentials
        self.client: Optional[httpx.AsyncClient] = None
        self.session_token: Optional[str] = None

    async def __aenter__(self):
        """Async context manager entry"""
        await self.setup()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.cleanup()

    async def setup(self):
        """Setup connector (authentication, session, etc.)"""
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=30.0,
            verify=True
        )
        await self.authenticate()

    async def cleanup(self):
        """Cleanup connector resources"""
        if self.client:
            await self.client.aclose()

    @abstractmethod
    async def authenticate(self):
        """Authenticate with the system"""
        pass

    @abstractmethod
    async def test_connection(self) -> bool:
        """Test the connection to the system"""
        pass

    @abstractmethod
    async def get_available_objects(self) -> List[Dict[str, Any]]:
        """Get list of available objects/entities"""
        pass

    @abstractmethod
    async def get_object_schema(self, object_name: str) -> Dict[str, Any]:
        """Get schema for a specific object"""
        pass

    @abstractmethod
    async def read_data(
        self,
        object_name: str,
        filters: Optional[Dict[str, Any]] = None,
        fields: Optional[List[str]] = None,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Read data from an object"""
        pass

    @abstractmethod
    async def write_data(
        self,
        object_name: str,
        records: List[Dict[str, Any]],
        operation: str = "insert"  # insert, update, upsert
    ) -> Dict[str, Any]:
        """Write data to an object"""
        pass

    async def make_request(
        self,
        method: str,
        endpoint: str,
        **kwargs
    ) -> httpx.Response:
        """Make HTTP request with authentication"""
        if not self.client:
            raise RuntimeError("Connector not initialized. Use async with context manager.")

        # Add authentication headers
        headers = kwargs.get("headers", {})
        headers.update(self._get_auth_headers())
        kwargs["headers"] = headers

        # Make request
        try:
            response = await self.client.request(method, endpoint, **kwargs)
            response.raise_for_status()
            return response
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error {e.response.status_code}: {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"Request failed: {e}")
            raise

    def _get_auth_headers(self) -> Dict[str, str]:
        """Get authentication headers based on auth type"""
        if self.auth_type == "basic":
            import base64
            username = self.credentials.get("username", "")
            password = self.credentials.get("password", "")
            credentials = f"{username}:{password}"
            encoded = base64.b64encode(credentials.encode()).decode()
            return {"Authorization": f"Basic {encoded}"}

        elif self.auth_type == "bearer":
            token = self.credentials.get("token", "")
            return {"Authorization": f"Bearer {token}"}

        elif self.auth_type == "session":
            if self.session_token:
                return {"Authorization": f"Bearer {self.session_token}"}

        elif self.auth_type == "api_key":
            api_key = self.credentials.get("api_key", "")
            header_name = self.credentials.get("header_name", "X-API-Key")
            return {header_name: api_key}

        return {}

    async def paginate(
        self,
        method: str,
        endpoint: str,
        page_param: str = "page",
        page_size: int = 100,
        max_pages: Optional[int] = None,
        **kwargs
    ) -> List[Dict[str, Any]]:
        """Helper method for paginated requests"""
        all_results = []
        page = 1

        while True:
            if max_pages and page > max_pages:
                break

            params = kwargs.get("params", {})
            params[page_param] = page
            params["limit"] = page_size
            kwargs["params"] = params

            response = await self.make_request(method, endpoint, **kwargs)
            data = response.json()

            # Extract results (adjust based on API response structure)
            results = data if isinstance(data, list) else data.get("results", data.get("data", []))

            if not results:
                break

            all_results.extend(results)

            # Check if there are more pages
            if len(results) < page_size:
                break

            page += 1

        return all_results

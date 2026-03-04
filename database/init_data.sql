-- Initial sample data for AI Integration Platform

-- Insert sample connectors
INSERT INTO connectors (name, system_type, base_url, auth_type, credentials, description, status)
VALUES (
    'Primavera Unifier Production',
    'primavera_unifier',
    'https://unifier.example.com',
    'session',
    '{"username": "admin", "password": "encrypted", "company": "ACME"}',
    'Production Unifier instance for project management',
    'active'
);

INSERT INTO connectors (name, system_type, base_url, auth_type, credentials, description, status)
VALUES (
    'Primavera P6 EPPM',
    'primavera_p6',
    'https://p6.example.com',
    'basic',
    '{"username": "admin", "password": "encrypted"}',
    'P6 EPPM instance for project scheduling',
    'active'
);

INSERT INTO connectors (name, system_type, base_url, auth_type, credentials, description, status)
VALUES (
    'Salesforce CRM',
    'salesforce',
    'https://example.salesforce.com',
    'oauth2',
    '{"client_id": "xxx", "client_secret": "yyy", "refresh_token": "zzz"}',
    'Salesforce CRM for customer management',
    'active'
);

INSERT INTO connectors (name, system_type, base_url, auth_type, credentials, description, status)
VALUES (
    'ServiceNow ITSM',
    'servicenow',
    'https://example.service-now.com',
    'basic',
    '{"username": "admin", "password": "encrypted"}',
    'ServiceNow for IT service management',
    'active'
);

-- Insert sample integration
INSERT INTO integrations (name, description, source_connector_id, target_connector_id, status)
VALUES (
    'Unifier to P6 Project Sync',
    'Synchronize projects from Unifier to P6',
    1,
    2,
    'active'
);

-- Insert sample transformation code for the integration
UPDATE integrations
SET transformation_code = 'from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

def transform_data(source_records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Transform Unifier projects to P6 format"""
    transformed = []

    for record in source_records:
        try:
            # Map fields from Unifier to P6
            p6_project = {
                "Name": record.get("project_name"),
                "Id": record.get("project_number"),
                "StartDate": record.get("start_date"),
                "FinishDate": record.get("finish_date"),
                "Status": map_status(record.get("status")),
                "PlannedStartDate": record.get("planned_start"),
                "PlannedFinishDate": record.get("planned_finish"),
            }

            transformed.append(p6_project)

        except Exception as e:
            logger.error(f"Failed to transform record: {e}")
            continue

    return transformed

def map_status(unifier_status: str) -> str:
    """Map Unifier status to P6 status"""
    status_map = {
        "Active": "Active",
        "Planning": "Planned",
        "Closed": "Complete",
        "On Hold": "Hold"
    }
    return status_map.get(unifier_status, "Active")
'
WHERE integration_id = 1;

-- Insert sample schedule
INSERT INTO schedules (integration_id, schedule_type, cron_expression, enabled)
VALUES (
    1,
    'cron',
    '0 2 * * *',  -- Daily at 2 AM
    1
);

-- Insert sample documents (for documentation/API reference)
INSERT INTO documents (connector_id, title, source_url, content_type, processing_status)
VALUES (
    1,
    'Primavera Unifier API Documentation',
    'https://docs.oracle.com/en/industries/construction-engineering/primavera-unifier/',
    'text/html',
    'pending'
);

INSERT INTO documents (connector_id, title, source_url, content_type, processing_status)
VALUES (
    2,
    'Primavera P6 REST API Guide',
    'https://docs.oracle.com/en/industries/construction-engineering/primavera-p6-eppm/',
    'text/html',
    'pending'
);

COMMIT;

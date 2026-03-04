"""Connector registry with available connector types"""

AVAILABLE_CONNECTORS = {
    "primavera_unifier": {
        "name": "Oracle Primavera Unifier",
        "description": "Oracle's capital planning and project portfolio management solution",
        "class": "app.connectors.primavera_unifier.PrimaveraUnifierConnector",
        "auth_types": ["basic", "session"],
        "default_objects": [
            "Projects",
            "Companies",
            "Shells",
            "CostSheets",
            "Users",
            "Workflows",
            "Documents"
        ]
    },
    "primavera_p6": {
        "name": "Oracle Primavera P6",
        "description": "Enterprise project portfolio management solution for project-intensive industries",
        "class": "app.connectors.primavera_p6.PrimaveraP6Connector",
        "auth_types": ["basic", "bearer"],
        "default_objects": [
            "Project",
            "Activity",
            "Resource",
            "ResourceAssignment",
            "ActivityCode",
            "WBS",
            "BaselineProject",
            "Risk"
        ]
    },
    "salesforce": {
        "name": "Salesforce",
        "description": "Cloud-based CRM platform",
        "class": "app.connectors.salesforce.SalesforceConnector",
        "auth_types": ["oauth2", "api_key"],
        "default_objects": [
            "Account",
            "Contact",
            "Opportunity",
            "Lead",
            "Case",
            "Task",
            "Event"
        ]
    },
    "servicenow": {
        "name": "ServiceNow",
        "description": "Cloud computing platform for IT service management",
        "class": "app.connectors.servicenow.ServiceNowConnector",
        "auth_types": ["basic", "oauth2"],
        "default_objects": [
            "incident",
            "problem",
            "change_request",
            "cmdb_ci",
            "sys_user",
            "task"
        ]
    },
    "jira": {
        "name": "Atlassian Jira",
        "description": "Issue and project tracking software",
        "class": "app.connectors.jira.JiraConnector",
        "auth_types": ["basic", "bearer", "api_key"],
        "default_objects": [
            "issue",
            "project",
            "user",
            "comment",
            "worklog",
            "sprint"
        ]
    },
    "rest_api": {
        "name": "Generic REST API",
        "description": "Generic REST API connector with configurable endpoints",
        "class": "app.connectors.rest_api.RestAPIConnector",
        "auth_types": ["basic", "bearer", "api_key", "oauth2"],
        "default_objects": []
    },
    "rest_services": {
        "name": "REST Services",
        "description": "Connect to any REST API endpoint",
        "class": None,
        "auth_types": ["basic", "oauth"],
        "default_objects": []
    },
    "oracle_db": {
        "name": "Oracle DB",
        "description": "Oracle Database connection",
        "class": None,
        "auth_types": ["basic"],
        "default_objects": []
    },
    "ms_sql_server": {
        "name": "MS SQL Server",
        "description": "Microsoft SQL Server database connection",
        "class": None,
        "auth_types": ["basic"],
        "default_objects": []
    },
    "csv_file": {
        "name": "CSV File",
        "description": "Comma-separated values file source",
        "class": None,
        "auth_types": ["basic"],
        "default_objects": []
    },
    "excel_file": {
        "name": "Excel File",
        "description": "Microsoft Excel spreadsheet source",
        "class": None,
        "auth_types": ["basic"],
        "default_objects": []
    },
    "flat_file": {
        "name": "Flat File",
        "description": "Fixed-width or delimited flat file source",
        "class": None,
        "auth_types": ["basic"],
        "default_objects": []
    },
    "upload_documents": {
        "name": "Upload Documents",
        "description": "Upload documents for RAG and AI context",
        "class": None,
        "auth_types": ["basic"],
        "default_objects": []
    },
    "sftp": {
        "name": "SFTP",
        "description": "Secure File Transfer Protocol server",
        "class": None,
        "auth_types": ["basic"],
        "default_objects": []
    },
    "object_storage": {
        "name": "Object Storage",
        "description": "Oracle Cloud Object Storage or compatible",
        "class": None,
        "auth_types": ["basic", "oauth"],
        "default_objects": []
    },
    "aws_s3": {
        "name": "AWS S3",
        "description": "Amazon Simple Storage Service",
        "class": None,
        "auth_types": ["basic"],
        "default_objects": []
    }
}


def get_connector_class(system_type: str):
    """Get connector class by system type"""
    if system_type not in AVAILABLE_CONNECTORS:
        raise ValueError(f"Unknown connector type: {system_type}")

    connector_info = AVAILABLE_CONNECTORS[system_type]
    module_path, class_name = connector_info["class"].rsplit(".", 1)

    # Dynamic import
    import importlib
    module = importlib.import_module(module_path)
    connector_class = getattr(module, class_name)

    return connector_class

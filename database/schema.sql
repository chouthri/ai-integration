-- AI Integration Platform Database Schema
-- Oracle Database 23c with Vector Support

-- ============================================
-- Connectors Table
-- ============================================
CREATE TABLE ip_connectors (
    connector_id NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    app_name VARCHAR2(255) NOT NULL,
    description VARCHAR2(2000),
    system_type VARCHAR2(100) NOT NULL,
    auth_type VARCHAR2(50),
    username VARCHAR2(100),
    password VARCHAR2(100),
    secret_key VARCHAR2(100),
    base_url VARCHAR2(500),
    api_doc_url VARCHAR2(1000),
    status VARCHAR2(50) DEFAULT 'active',
    created_at TIMESTAMP DEFAULT SYSTIMESTAMP,
    updated_at TIMESTAMP DEFAULT SYSTIMESTAMP,
    created_by VARCHAR2(100),
    updated_by VARCHAR2(100),
    CONSTRAINT chk_auth_type CHECK (auth_type IN ('basic', 'bearer', 'oauth2', 'api_key', 'session', 'oauth')),
    CONSTRAINT chk_status CHECK (status IN ('active', 'inactive', 'error'))
);

CREATE INDEX idx_connectors_type ON ip_connectors(system_type);
CREATE INDEX idx_connectors_status ON ip_connectors(status);

-- ============================================
-- Integrations Table
-- ============================================
CREATE TABLE ip_integrations (
    integration_id NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR2(255) NOT NULL,
    description VARCHAR2(1000),
    source_connector_id NUMBER NOT NULL,
    target_connector_id NUMBER NOT NULL,
    mapping_config CLOB,
    transformation_code CLOB,
    status VARCHAR2(50) DEFAULT 'draft',
    created_at TIMESTAMP DEFAULT SYSTIMESTAMP,
    updated_at TIMESTAMP DEFAULT SYSTIMESTAMP,
    created_by VARCHAR2(100),
    updated_by VARCHAR2(100),
    CONSTRAINT fk_source_connector FOREIGN KEY (source_connector_id) REFERENCES ip_connectors(connector_id) ON DELETE CASCADE,
    CONSTRAINT fk_target_connector FOREIGN KEY (target_connector_id) REFERENCES ip_connectors(connector_id) ON DELETE CASCADE,
    CONSTRAINT chk_integration_status CHECK (status IN ('draft', 'active', 'inactive', 'error'))
);

CREATE INDEX idx_integrations_source ON ip_integrations(source_connector_id);
CREATE INDEX idx_integrations_target ON ip_integrations(target_connector_id);
CREATE INDEX idx_integrations_status ON ip_integrations(status);

-- ============================================
-- Workflow Executions Table
-- ============================================
CREATE TABLE ip_workflow_executions (
    execution_id NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    integration_id NUMBER NOT NULL,
    status VARCHAR2(50) DEFAULT 'pending',
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    records_processed NUMBER DEFAULT 0,
    execution_time_ms NUMBER,
    error_message VARCHAR2(4000),
    parameters CLOB,
    celery_task_id VARCHAR2(255),
    created_by VARCHAR2(100),
    updated_by VARCHAR2(100),
    CONSTRAINT fk_execution_integration FOREIGN KEY (integration_id) REFERENCES ip_integrations(integration_id) ON DELETE CASCADE,
    CONSTRAINT chk_execution_status CHECK (status IN ('pending', 'running', 'success', 'failed', 'cancelled'))
);

CREATE INDEX idx_executions_integration ON ip_workflow_executions(integration_id);
CREATE INDEX idx_executions_status ON ip_workflow_executions(status);
CREATE INDEX idx_executions_started ON ip_workflow_executions(started_at);

-- ============================================
-- Schedules Table
-- ============================================
CREATE TABLE ip_schedules (
    schedule_id NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    integration_id NUMBER NOT NULL,
    schedule_type VARCHAR2(50) NOT NULL,
    cron_expression VARCHAR2(100),
    interval_seconds NUMBER,
    enabled NUMBER(1) DEFAULT 1,
    last_run_at TIMESTAMP,
    next_run_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT SYSTIMESTAMP,
    updated_at TIMESTAMP DEFAULT SYSTIMESTAMP,
    created_by VARCHAR2(100),
    updated_by VARCHAR2(100),
    CONSTRAINT fk_schedule_integration FOREIGN KEY (integration_id) REFERENCES ip_integrations(integration_id) ON DELETE CASCADE,
    CONSTRAINT chk_schedule_type CHECK (schedule_type IN ('cron', 'interval')),
    CONSTRAINT chk_enabled CHECK (enabled IN (0, 1))
);

CREATE INDEX idx_schedules_integration ON ip_schedules(integration_id);
CREATE INDEX idx_schedules_enabled ON ip_schedules(enabled);
CREATE INDEX idx_schedules_next_run ON ip_schedules(next_run_at);

-- ============================================
-- Documents Table
-- ============================================
CREATE TABLE ip_documents (
    document_id NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    connector_id NUMBER NOT NULL,
    title VARCHAR2(500) NOT NULL,
    file_path VARCHAR2(1000),
    source_url VARCHAR2(1000),
    content_type VARCHAR2(100),
    file_size NUMBER,
    processing_status VARCHAR2(50) DEFAULT 'pending',
    processed_at TIMESTAMP,
    chunk_count NUMBER DEFAULT 0,
    error_message VARCHAR2(4000),
    celery_task_id VARCHAR2(255),
    created_at TIMESTAMP DEFAULT SYSTIMESTAMP,
    updated_at TIMESTAMP DEFAULT SYSTIMESTAMP,
    created_by VARCHAR2(100),
    updated_by VARCHAR2(100),
    CONSTRAINT fk_document_connector FOREIGN KEY (connector_id) REFERENCES ip_connectors(connector_id) ON DELETE CASCADE,
    CONSTRAINT chk_processing_status CHECK (processing_status IN ('pending', 'processing', 'completed', 'failed'))
);

CREATE INDEX idx_documents_connector ON ip_documents(connector_id);
CREATE INDEX idx_documents_status ON ip_documents(processing_status);
CREATE INDEX idx_documents_created ON ip_documents(created_at);

-- ============================================
-- Document Chunks Table with Vector Embeddings
-- ============================================
CREATE TABLE ip_document_chunks (
    chunk_id NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id NUMBER NOT NULL,
    chunk_index NUMBER NOT NULL,
    content CLOB NOT NULL,
    embedding VECTOR(384, FLOAT32),
    metadata VARCHAR2(4000),
    created_at TIMESTAMP DEFAULT SYSTIMESTAMP,
    created_by VARCHAR2(100),
    updated_by VARCHAR2(100),
    CONSTRAINT fk_chunk_document FOREIGN KEY (document_id) REFERENCES ip_documents(document_id) ON DELETE CASCADE,
    CONSTRAINT uq_document_chunk UNIQUE (document_id, chunk_index)
);

CREATE INDEX idx_chunks_document ON ip_document_chunks(document_id);

-- Create vector index for similarity search
CREATE VECTOR INDEX idx_chunks_embedding ON ip_document_chunks(embedding)
ORGANIZATION NEIGHBOR PARTITIONS
WITH DISTANCE COSINE
WITH TARGET ACCURACY 95;

-- ============================================
-- Transaction Logs Table
-- ============================================
CREATE TABLE ip_transaction_logs (
    log_id NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    execution_id NUMBER,
    log_level VARCHAR2(20) NOT NULL,
    message VARCHAR2(4000) NOT NULL,
    details CLOB,
    created_at TIMESTAMP DEFAULT SYSTIMESTAMP,
    created_by VARCHAR2(100),
    updated_by VARCHAR2(100),
    CONSTRAINT fk_log_execution FOREIGN KEY (execution_id) REFERENCES ip_workflow_executions(execution_id) ON DELETE CASCADE,
    CONSTRAINT chk_log_level CHECK (log_level IN ('DEBUG', 'INFO', 'WARNING', 'ERROR'))
);

CREATE INDEX idx_logs_execution ON ip_transaction_logs(execution_id);
CREATE INDEX idx_logs_level ON ip_transaction_logs(log_level);
CREATE INDEX idx_logs_created ON ip_transaction_logs(created_at);

-- ============================================
-- Celery Task Metadata (for Celery Beat with Oracle backend)
-- ============================================
CREATE TABLE ip_celery_taskmeta (
    id NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    task_id VARCHAR2(255) UNIQUE NOT NULL,
    status VARCHAR2(50),
    result CLOB,
    date_done TIMESTAMP,
    traceback CLOB,
    name VARCHAR2(255),
    args CLOB,
    kwargs CLOB,
    worker VARCHAR2(255),
    retries NUMBER DEFAULT 0,
    queue VARCHAR2(255),
    created_by VARCHAR2(100),
    updated_by VARCHAR2(100)
);

CREATE INDEX idx_celery_task_id ON ip_celery_taskmeta(task_id);
CREATE INDEX idx_celery_status ON ip_celery_taskmeta(status);

-- ============================================
-- Celery Task Set Metadata
-- ============================================
CREATE TABLE ip_celery_tasksetmeta (
    id NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    taskset_id VARCHAR2(255) UNIQUE NOT NULL,
    result CLOB,
    date_done TIMESTAMP,
    created_by VARCHAR2(100),
    updated_by VARCHAR2(100)
);

CREATE INDEX idx_celery_taskset_id ON ip_celery_tasksetmeta(taskset_id);

-- ============================================
-- Update Triggers
-- ============================================

-- Trigger to update updated_at timestamp for ip_connectors
CREATE OR REPLACE TRIGGER trg_connectors_updated
BEFORE UPDATE ON ip_connectors
FOR EACH ROW
BEGIN
    :NEW.updated_at := SYSTIMESTAMP;
END;
/

-- Trigger to update updated_at timestamp for ip_integrations
CREATE OR REPLACE TRIGGER trg_integrations_updated
BEFORE UPDATE ON ip_integrations
FOR EACH ROW
BEGIN
    :NEW.updated_at := SYSTIMESTAMP;
END;
/

-- Trigger to update updated_at timestamp for ip_schedules
CREATE OR REPLACE TRIGGER trg_schedules_updated
BEFORE UPDATE ON ip_schedules
FOR EACH ROW
BEGIN
    :NEW.updated_at := SYSTIMESTAMP;
END;
/

-- ============================================
-- Utility Views
-- ============================================

-- View for integration execution statistics
CREATE OR REPLACE VIEW v_integration_stats AS
SELECT
    i.integration_id,
    i.name,
    i.status,
    COUNT(we.execution_id) as total_executions,
    SUM(CASE WHEN we.status = 'success' THEN 1 ELSE 0 END) as successful_executions,
    SUM(CASE WHEN we.status = 'failed' THEN 1 ELSE 0 END) as failed_executions,
    SUM(we.records_processed) as total_records_processed,
    AVG(we.execution_time_ms) as avg_execution_time_ms,
    MAX(we.started_at) as last_execution_time
FROM ip_integrations i
LEFT JOIN ip_workflow_executions we ON i.integration_id = we.integration_id
GROUP BY i.integration_id, i.name, i.status;

-- View for connector usage
CREATE OR REPLACE VIEW v_connector_usage AS
SELECT
    c.connector_id,
    c.app_name,
    c.system_type,
    COUNT(DISTINCT i.integration_id) as integration_count,
    COUNT(we.execution_id) as total_executions,
    MAX(we.started_at) as last_used
FROM ip_connectors c
LEFT JOIN ip_integrations i ON c.connector_id = i.source_connector_id
    OR c.connector_id = i.target_connector_id
LEFT JOIN ip_workflow_executions we ON i.integration_id = we.integration_id
GROUP BY c.connector_id, c.app_name, c.system_type;

-- View for document processing status
CREATE OR REPLACE VIEW v_document_stats AS
SELECT
    c.connector_id,
    c.app_name as connector_name,
    COUNT(d.document_id) as total_documents,
    SUM(CASE WHEN d.processing_status = 'completed' THEN 1 ELSE 0 END) as completed,
    SUM(CASE WHEN d.processing_status = 'pending' THEN 1 ELSE 0 END) as pending,
    SUM(CASE WHEN d.processing_status = 'processing' THEN 1 ELSE 0 END) as processing,
    SUM(CASE WHEN d.processing_status = 'failed' THEN 1 ELSE 0 END) as failed,
    SUM(d.chunk_count) as total_chunks
FROM ip_connectors c
LEFT JOIN ip_documents d ON c.connector_id = d.connector_id
GROUP BY c.connector_id, c.app_name;

-- ============================================
-- Sample Procedures
-- ============================================

-- Procedure to clean old execution logs
CREATE OR REPLACE PROCEDURE cleanup_old_logs(days_to_keep IN NUMBER DEFAULT 30) AS
BEGIN
    DELETE FROM ip_transaction_logs
    WHERE created_at < SYSTIMESTAMP - days_to_keep;

    DELETE FROM ip_workflow_executions
    WHERE completed_at < SYSTIMESTAMP - days_to_keep
    AND status IN ('success', 'failed', 'cancelled');

    COMMIT;
END;
/

-- Procedure to archive completed executions
CREATE OR REPLACE PROCEDURE archive_executions(days_old IN NUMBER DEFAULT 90) AS
BEGIN
    -- In production, move to archive table
    DELETE FROM ip_workflow_executions
    WHERE completed_at < SYSTIMESTAMP - days_old
    AND status = 'success';

    COMMIT;
END;
/

COMMIT;

-- ============================================
-- MIGRATION: Rename tables to ip_ prefix
-- Run against existing databases only.
-- Fresh installs: CREATE TABLE statements above
-- already use the ip_ prefix — skip this section.
-- ============================================

-- RENAME TABLE connectors           TO ip_connectors;
-- RENAME TABLE integrations         TO ip_integrations;
-- RENAME TABLE workflow_executions  TO ip_workflow_executions;
-- RENAME TABLE schedules            TO ip_schedules;
-- RENAME TABLE documents            TO ip_documents;
-- RENAME TABLE document_chunks      TO ip_document_chunks;
-- RENAME TABLE transaction_logs     TO ip_transaction_logs;
-- RENAME TABLE celery_taskmeta      TO ip_celery_taskmeta;
-- RENAME TABLE celery_tasksetmeta   TO ip_celery_tasksetmeta;

-- ============================================
-- MIGRATION: Connector Expansion
-- Run against existing databases only.
-- ============================================

ALTER TABLE ip_connectors ADD (api_doc_url VARCHAR2(1000));

-- ============================================
-- MIGRATION: Audit Columns (created_by / updated_by)
-- Run against existing databases only.
-- ============================================

ALTER TABLE ip_connectors ADD (created_by VARCHAR2(100), updated_by VARCHAR2(100));
ALTER TABLE ip_integrations ADD (created_by VARCHAR2(100), updated_by VARCHAR2(100));
ALTER TABLE ip_workflow_executions ADD (created_by VARCHAR2(100), updated_by VARCHAR2(100));
ALTER TABLE ip_schedules ADD (created_by VARCHAR2(100), updated_by VARCHAR2(100));
ALTER TABLE ip_documents ADD (updated_at TIMESTAMP DEFAULT SYSTIMESTAMP, created_by VARCHAR2(100), updated_by VARCHAR2(100));
ALTER TABLE ip_document_chunks ADD (created_by VARCHAR2(100), updated_by VARCHAR2(100));
ALTER TABLE ip_transaction_logs ADD (created_by VARCHAR2(100), updated_by VARCHAR2(100));
ALTER TABLE ip_celery_taskmeta ADD (created_by VARCHAR2(100), updated_by VARCHAR2(100));
ALTER TABLE ip_celery_tasksetmeta ADD (created_by VARCHAR2(100), updated_by VARCHAR2(100));

COMMIT;

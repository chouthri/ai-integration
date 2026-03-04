// Type definitions for AI Integration Platform

export interface Connector {
  connector_id: number;
  name: string;
  system_type: string;
  base_url?: string;
  auth_type: string;
  api_doc_url?: string;
  description?: string;
  status: 'active' | 'inactive' | 'error';
  doc_count?: number;
  created_at: string;
  updated_at: string;
}

export interface Integration {
  integration_id: number;
  name: string;
  description?: string;
  source_connector_id: number;
  target_connector_id: number;
  source_connector_name?: string;
  target_connector_name?: string;
  mapping_config?: any;
  transformation_code?: string;
  status: 'draft' | 'active' | 'inactive' | 'error';
  created_at: string;
  updated_at: string;
}

export interface WorkflowExecution {
  execution_id: number;
  integration_id: number;
  integration_name?: string;
  status: 'pending' | 'running' | 'success' | 'failed' | 'cancelled';
  started_at?: string;
  completed_at?: string;
  records_processed: number;
  execution_time_ms?: number;
  error_message?: string;
  parameters?: any;
  celery_task_id?: string;
}

export interface Schedule {
  schedule_id: number;
  integration_id: number;
  integration_name?: string;
  schedule_type: 'cron' | 'interval';
  cron_expression?: string;
  interval_seconds?: number;
  enabled: boolean;
  last_run_at?: string;
  next_run_at?: string;
  created_at: string;
  updated_at: string;
}

export interface Document {
  document_id: number;
  connector_id: number;
  connector_name?: string;
  title: string;
  file_path?: string;
  source_url?: string;
  content_type: string;
  file_size?: number;
  processing_status: 'pending' | 'processing' | 'completed' | 'failed';
  processed_at?: string;
  chunk_count: number;
  error_message?: string;
  created_at: string;
}

export interface TransactionLog {
  log_id: number;
  execution_id: number;
  integration_name?: string;
  log_level: 'DEBUG' | 'INFO' | 'WARNING' | 'ERROR';
  message: string;
  details?: string;
  created_at: string;
}

export interface ConnectorObject {
  name: string;
  type: string;
  id?: string;
  description?: string;
}

export interface ObjectSchema {
  object_name: string;
  fields: SchemaField[];
}

export interface SchemaField {
  name: string;
  type: string;
  label?: string;
  required?: boolean;
  picklist_values?: string[];
}

export interface AvailableConnector {
  system_type: string;
  name: string;
  description: string;
  auth_types: string[];
}

// API service layer
import axios from 'axios';
import type {
  Connector,
  Integration,
  WorkflowExecution,
  Schedule,
  Document,
  TransactionLog,
  AvailableConnector,
  ConnectorObject,
  ObjectSchema
} from '../types';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Connectors API
export const connectorService = {
  list: (params?: { system_type?: string; status?: string }) =>
    api.get<{ connectors: Connector[] }>('/connectors', { params }),

  get: (id: number, includeCredentials = false) =>
    api.get<Connector>(`/connectors/${id}`, { params: { include_credentials: includeCredentials } }),

  create: (data: Partial<Connector>) =>
    api.post<Connector>('/connectors', data),

  update: (id: number, data: Partial<Connector>) =>
    api.put<Connector>(`/connectors/${id}`, data),

  delete: (id: number) =>
    api.delete(`/connectors/${id}`),

  test: (id: number) =>
    api.post<{ status: string; message: string }>(`/connectors/${id}/test`),

  getObjects: (id: number) =>
    api.get<{ objects: ConnectorObject[] }>(`/connectors/${id}/objects`),

  getObjectSchema: (id: number, objectName: string) =>
    api.get<ObjectSchema>(`/connectors/${id}/objects/${objectName}/schema`),

  getAvailable: () =>
    api.get<{ connectors: AvailableConnector[] }>('/connectors/available'),

  uploadDocs: (id: number, files: File[]) => {
    const formData = new FormData();
    files.forEach(f => formData.append('files', f));
    return api.post<{ message: string; documents: any[] }>(
      `/connectors/${id}/docs/upload`,
      formData,
      { headers: { 'Content-Type': 'multipart/form-data' } }
    );
  },
};

// Integrations API
export const integrationService = {
  list: (params?: { status?: string; limit?: number; offset?: number }) =>
    api.get<{ integrations: Integration[]; total: number }>('/integrations', { params }),

  get: (id: number) =>
    api.get<Integration>(`/integrations/${id}`),

  create: (data: Partial<Integration>) =>
    api.post<Integration>('/integrations', data),

  update: (id: number, data: Partial<Integration>) =>
    api.put<Integration>(`/integrations/${id}`, data),

  delete: (id: number) =>
    api.delete(`/integrations/${id}`),

  test: (id: number) =>
    api.post<{ message: string; task_id: string }>(`/integrations/${id}/test`),

  getStatistics: (id: number) =>
    api.get<any>(`/integrations/${id}/statistics`),
};

// Workflows API
export const workflowService = {
  list: (params?: { integration_id?: number; status?: string; limit?: number; offset?: number }) =>
    api.get<{ executions: WorkflowExecution[]; total: number }>('/workflows', { params }),

  get: (id: number) =>
    api.get<WorkflowExecution>(`/workflows/${id}`),

  execute: (data: { integration_id: number; parameters?: any }) =>
    api.post<{ execution_id: number; task_id: string; status: string }>('/workflows/execute', data),

  cancel: (id: number) =>
    api.post<{ message: string }>(`/workflows/${id}/cancel`),

  retry: (id: number) =>
    api.post<{ message: string; new_execution_id: number }>(`/workflows/${id}/retry`),

  getLogs: (id: number, params?: { limit?: number; offset?: number }) =>
    api.get<{ logs: TransactionLog[] }>(`/workflows/${id}/logs`, { params }),

  getStatistics: () =>
    api.get<any>('/workflows/statistics/summary'),
};

// Schedules API
export const scheduleService = {
  list: (params?: { integration_id?: number; enabled?: boolean }) =>
    api.get<{ schedules: Schedule[] }>('/schedules', { params }),

  get: (id: number) =>
    api.get<Schedule>(`/schedules/${id}`),

  create: (data: Partial<Schedule>) =>
    api.post<Schedule>('/schedules', data),

  update: (id: number, data: Partial<Schedule>) =>
    api.put<Schedule>(`/schedules/${id}`, data),

  delete: (id: number) =>
    api.delete(`/schedules/${id}`),

  toggle: (id: number) =>
    api.post<Schedule>(`/schedules/${id}/toggle`),

  runNow: (id: number) =>
    api.post<{ message: string; execution_id: number }>(`/schedules/${id}/run-now`),

  getHistory: (id: number, params?: { limit?: number; offset?: number }) =>
    api.get<{ schedule_id: number; executions: WorkflowExecution[] }>(`/schedules/${id}/history`, { params }),
};

// Documents API
export const documentService = {
  list: (params?: { connector_id?: number; limit?: number; offset?: number }) =>
    api.get<{ documents: Document[]; total: number }>('/documents', { params }),

  get: (id: number) =>
    api.get<Document>(`/documents/${id}`),

  upload: (file: File, connectorId: number, title?: string) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('connector_id', connectorId.toString());
    if (title) formData.append('title', title);

    return api.post<{ document_id: number; task_id: string; message: string }>(
      '/documents/upload',
      formData,
      {
        headers: { 'Content-Type': 'multipart/form-data' },
      }
    );
  },

  createFromUrl: (connectorId: number, url: string, title?: string) => {
    const formData = new FormData();
    formData.append('connector_id', connectorId.toString());
    formData.append('url', url);
    if (title) formData.append('title', title);

    return api.post<{ document_id: number; task_id: string; message: string }>(
      '/documents/from-url',
      formData
    );
  },

  delete: (id: number) =>
    api.delete(`/documents/${id}`),

  getChunks: (id: number, params?: { limit?: number; offset?: number }) =>
    api.get<{ document_id: number; chunks: any[]; total: number }>(`/documents/${id}/chunks`, { params }),

  reprocess: (id: number) =>
    api.post<{ message: string; document_id: number; task_id: string }>(`/documents/${id}/reprocess`),

  search: (query: string, params?: { connector_id?: number; limit?: number }) =>
    api.post<{ query: string; results: any[]; total: number }>('/documents/search', { query, ...params }),
};

// Logs API
export const logService = {
  list: (params?: {
    integration_id?: number;
    execution_id?: number;
    log_level?: string;
    limit?: number;
    offset?: number;
  }) =>
    api.get<{ logs: TransactionLog[]; total: number }>('/logs', { params }),

  get: (id: number) =>
    api.get<TransactionLog>(`/logs/${id}`),

  getStatistics: () =>
    api.get<{ statistics: any[] }>('/logs/statistics/by-level'),

  getErrors: () =>
    api.get<{ errors: any[] }>('/logs/statistics/errors'),
};

export default api;

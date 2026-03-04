import { useState, useEffect, useRef } from 'react';
import { Plus, Pencil, Trash2, TestTube, FileText, X, Eye, EyeOff, Upload } from 'lucide-react';
import { connectorService } from '../services/api';
import type { Connector, AvailableConnector } from '../types';

const API_TYPES = [
  { value: 'rest_services', label: 'REST Services' },
  { value: 'oracle_db', label: 'Oracle DB' },
  { value: 'ms_sql_server', label: 'MS SQL Server' },
  { value: 'csv_file', label: 'CSV File' },
  { value: 'excel_file', label: 'Excel File' },
  { value: 'flat_file', label: 'Flat File' },
  { value: 'upload_documents', label: 'Upload Documents' },
  { value: 'sftp', label: 'SFTP' },
  { value: 'object_storage', label: 'Object Storage' },
  { value: 'aws_s3', label: 'AWS S3' },
];

const AUTH_TYPES = [
  { value: 'basic', label: 'Basic' },
  { value: 'oauth', label: 'OAuth' },
];

const STATUS_COLORS: Record<string, string> = {
  active: 'bg-green-100 text-green-800',
  inactive: 'bg-gray-100 text-gray-600',
  error: 'bg-red-100 text-red-800',
};

interface FormState {
  name: string;
  description: string;
  system_type: string;
  username: string;
  password: string;
  auth_type: string;
  secret_key: string;
  base_url: string;
  api_doc_url: string;
}

const emptyForm: FormState = {
  name: '',
  description: '',
  system_type: 'rest_services',
  username: '',
  password: '',
  auth_type: 'basic',
  secret_key: '',
  base_url: '',
  api_doc_url: '',
};

export default function ConnectorManager() {
  const [connectors, setConnectors] = useState<Connector[]>([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [form, setForm] = useState<FormState>(emptyForm);
  const [docFiles, setDocFiles] = useState<File[]>([]);
  const [showPassword, setShowPassword] = useState(false);
  const [showSecretKey, setShowSecretKey] = useState(false);
  const [saving, setSaving] = useState(false);
  const [testStatus, setTestStatus] = useState<Record<number, string>>({});
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    loadConnectors();
  }, []);

  const loadConnectors = async () => {
    try {
      const res = await connectorService.list();
      setConnectors(res.data.connectors);
    } catch (e) {
      console.error('Failed to load connectors:', e);
    } finally {
      setLoading(false);
    }
  };

  const openCreate = () => {
    setForm(emptyForm);
    setDocFiles([]);
    setEditingId(null);
    setShowModal(true);
  };

  const openEdit = (c: Connector) => {
    setForm({
      name: c.name || '',
      description: c.description || '',
      system_type: c.system_type || 'rest_services',
      username: '',
      password: '',
      auth_type: c.auth_type || 'basic',
      secret_key: '',
      base_url: c.base_url || '',
      api_doc_url: c.api_doc_url || '',
    });
    setDocFiles([]);
    setEditingId(c.connector_id);
    setShowModal(true);
  };

  const closeModal = () => {
    setShowModal(false);
    setEditingId(null);
    setDocFiles([]);
  };

  const handleSave = async () => {
    if (!form.name || !form.system_type || !form.auth_type) return;
    setSaving(true);
    try {
      let connectorId: number;
      if (editingId) {
        const res = await connectorService.update(editingId, form as any);
        connectorId = (res.data as any).CONNECTOR_ID ?? editingId;
      } else {
        const res = await connectorService.create(form as any);
        connectorId = (res.data as any).CONNECTOR_ID;
      }

      // Upload API doc files if any were selected
      if (docFiles.length > 0) {
        await connectorService.uploadDocs(connectorId, docFiles);
      }

      closeModal();
      loadConnectors();
    } catch (e) {
      console.error('Failed to save connector:', e);
      alert('Failed to save connector. Check console for details.');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm('Delete this connector? All associated documents will also be removed.')) return;
    try {
      await connectorService.delete(id);
      loadConnectors();
    } catch (e) {
      console.error('Failed to delete connector:', e);
    }
  };

  const handleTest = async (id: number) => {
    setTestStatus(prev => ({ ...prev, [id]: 'testing' }));
    try {
      await connectorService.test(id);
      setTestStatus(prev => ({ ...prev, [id]: 'success' }));
    } catch (e) {
      setTestStatus(prev => ({ ...prev, [id]: 'failed' }));
    }
    setTimeout(() => setTestStatus(prev => { const n = { ...prev }; delete n[id]; return n; }), 4000);
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      setDocFiles(prev => [...prev, ...Array.from(e.target.files!)]);
    }
  };

  const removeFile = (index: number) => {
    setDocFiles(prev => prev.filter((_, i) => i !== index));
  };

  const apiTypeLabel = (value: string) =>
    API_TYPES.find(t => t.value === value)?.label ?? value;

  return (
    <div>
      {/* Header */}
      <div className="flex justify-between items-center mb-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Connectors</h1>
          <p className="mt-1 text-sm text-gray-500">
            Manage application connectors and their API documentation
          </p>
        </div>
        <button
          onClick={openCreate}
          className="inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-md text-sm font-medium hover:bg-blue-700 transition-colors"
        >
          <Plus className="h-4 w-4 mr-2" />
          Add Connector
        </button>
      </div>

      {/* Connector Cards */}
      {loading ? (
        <div className="text-center py-16 text-gray-400">Loading…</div>
      ) : connectors.length === 0 ? (
        <div className="text-center py-16 text-gray-400">
          No connectors yet. Click "Add Connector" to get started.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {connectors.map(c => (
            <div key={c.connector_id} className="bg-white rounded-lg border shadow-sm p-5 flex flex-col">
              <div className="flex items-start justify-between mb-3">
                <div>
                  <h3 className="font-semibold text-gray-900 text-base">{c.name}</h3>
                  <span className="text-xs text-gray-500">{apiTypeLabel(c.system_type)}</span>
                </div>
                <span className={`px-2 py-0.5 rounded text-xs font-medium ${STATUS_COLORS[c.status] ?? STATUS_COLORS.inactive}`}>
                  {c.status}
                </span>
              </div>

              {c.description && (
                <p className="text-sm text-gray-600 mb-3 line-clamp-2">{c.description}</p>
              )}

              <div className="text-xs text-gray-400 space-y-0.5 mb-4">
                {c.base_url && <div>URL: <span className="text-gray-600 truncate">{c.base_url}</span></div>}
                <div>Auth: {c.auth_type}</div>
                {(c as any).doc_count > 0 && (
                  <div className="flex items-center text-blue-600">
                    <FileText className="h-3 w-3 mr-1" />
                    {(c as any).doc_count} API doc{(c as any).doc_count !== 1 ? 's' : ''}
                  </div>
                )}
              </div>

              <div className="flex items-center gap-2 mt-auto pt-3 border-t">
                <button
                  onClick={() => handleTest(c.connector_id)}
                  className={`flex items-center text-xs px-2.5 py-1.5 rounded border transition-colors ${
                    testStatus[c.connector_id] === 'success'
                      ? 'border-green-400 text-green-700 bg-green-50'
                      : testStatus[c.connector_id] === 'failed'
                      ? 'border-red-400 text-red-700 bg-red-50'
                      : 'border-gray-200 text-gray-600 hover:bg-gray-50'
                  }`}
                >
                  <TestTube className="h-3 w-3 mr-1" />
                  {testStatus[c.connector_id] === 'testing' ? 'Testing…'
                    : testStatus[c.connector_id] === 'success' ? 'Connected'
                    : testStatus[c.connector_id] === 'failed' ? 'Failed'
                    : 'Test'}
                </button>
                <button
                  onClick={() => openEdit(c)}
                  className="flex items-center text-xs px-2.5 py-1.5 rounded border border-gray-200 text-gray-600 hover:bg-gray-50"
                >
                  <Pencil className="h-3 w-3 mr-1" /> Edit
                </button>
                <button
                  onClick={() => handleDelete(c.connector_id)}
                  className="flex items-center text-xs px-2.5 py-1.5 rounded border border-gray-200 text-red-600 hover:bg-red-50 ml-auto"
                >
                  <Trash2 className="h-3 w-3" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Modal */}
      {showModal && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-lg shadow-xl w-full max-w-2xl max-h-[90vh] overflow-y-auto">
            {/* Modal Header */}
            <div className="flex items-center justify-between px-6 py-4 border-b sticky top-0 bg-white">
              <h2 className="text-lg font-semibold text-gray-900">
                {editingId ? 'Edit Connector' : 'Add Connector'}
              </h2>
              <button onClick={closeModal} className="text-gray-400 hover:text-gray-600">
                <X className="h-5 w-5" />
              </button>
            </div>

            {/* Modal Body */}
            <div className="px-6 py-5 space-y-5">
              {/* App Name */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  App Name <span className="text-red-500">*</span>
                </label>
                <input
                  type="text"
                  value={form.name}
                  onChange={e => setForm(f => ({ ...f, name: e.target.value }))}
                  placeholder="e.g. Salesforce CRM"
                  className="w-full border rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              {/* App Description */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">App Description</label>
                <textarea
                  value={form.description}
                  onChange={e => setForm(f => ({ ...f, description: e.target.value }))}
                  rows={2}
                  placeholder="Brief description of this application"
                  className="w-full border rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 resize-none"
                />
              </div>

              {/* API Type + Auth Type (2-column) */}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    API Type <span className="text-red-500">*</span>
                  </label>
                  <select
                    value={form.system_type}
                    onChange={e => setForm(f => ({ ...f, system_type: e.target.value }))}
                    className="w-full border rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                  >
                    {API_TYPES.map(t => (
                      <option key={t.value} value={t.value}>{t.label}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Auth Type <span className="text-red-500">*</span>
                  </label>
                  <select
                    value={form.auth_type}
                    onChange={e => setForm(f => ({ ...f, auth_type: e.target.value }))}
                    className="w-full border rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                  >
                    {AUTH_TYPES.map(t => (
                      <option key={t.value} value={t.value}>{t.label}</option>
                    ))}
                  </select>
                </div>
              </div>

              {/* Username + Password (2-column) */}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Username</label>
                  <input
                    type="text"
                    value={form.username}
                    onChange={e => setForm(f => ({ ...f, username: e.target.value }))}
                    autoComplete="off"
                    className="w-full border rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Password <span className="text-xs text-gray-400">(encrypted)</span>
                  </label>
                  <div className="relative">
                    <input
                      type={showPassword ? 'text' : 'password'}
                      value={form.password}
                      onChange={e => setForm(f => ({ ...f, password: e.target.value }))}
                      autoComplete="new-password"
                      placeholder={editingId ? '(unchanged)' : ''}
                      className="w-full border rounded-md px-3 py-2 pr-9 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword(v => !v)}
                      className="absolute right-2 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                    >
                      {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </button>
                  </div>
                </div>
              </div>

              {/* Secret Key */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Secret Key <span className="text-xs text-gray-400">(encrypted)</span>
                </label>
                <div className="relative">
                  <input
                    type={showSecretKey ? 'text' : 'password'}
                    value={form.secret_key}
                    onChange={e => setForm(f => ({ ...f, secret_key: e.target.value }))}
                    autoComplete="new-password"
                    placeholder={editingId ? '(unchanged)' : ''}
                    className="w-full border rounded-md px-3 py-2 pr-9 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                  <button
                    type="button"
                    onClick={() => setShowSecretKey(v => !v)}
                    className="absolute right-2 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                  >
                    {showSecretKey ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              {/* URL */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">URL</label>
                <input
                  type="url"
                  value={form.base_url}
                  onChange={e => setForm(f => ({ ...f, base_url: e.target.value }))}
                  placeholder="https://api.example.com"
                  className="w-full border rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              {/* API Doc URL */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  API Doc URL
                  <span className="ml-1 text-xs text-blue-600">→ auto-ingested into vector store</span>
                </label>
                <input
                  type="url"
                  value={form.api_doc_url}
                  onChange={e => setForm(f => ({ ...f, api_doc_url: e.target.value }))}
                  placeholder="https://docs.example.com/api"
                  className="w-full border rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              {/* API Doc Files */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Upload API Docs
                  <span className="ml-1 text-xs text-blue-600">→ auto-ingested into vector store</span>
                </label>
                <div
                  className="border-2 border-dashed border-gray-200 rounded-md px-4 py-6 text-center cursor-pointer hover:border-blue-400 transition-colors"
                  onClick={() => fileInputRef.current?.click()}
                >
                  <Upload className="h-6 w-6 text-gray-300 mx-auto mb-1" />
                  <p className="text-sm text-gray-500">
                    Click to upload or drag &amp; drop
                  </p>
                  <p className="text-xs text-gray-400 mt-0.5">PDF, TXT, JSON, CSV (multiple allowed)</p>
                  <input
                    ref={fileInputRef}
                    type="file"
                    multiple
                    accept=".pdf,.txt,.json,.csv"
                    onChange={handleFileChange}
                    className="hidden"
                  />
                </div>
                {docFiles.length > 0 && (
                  <ul className="mt-2 space-y-1">
                    {docFiles.map((file, i) => (
                      <li key={i} className="flex items-center justify-between text-sm bg-gray-50 rounded px-3 py-1.5">
                        <span className="text-gray-700 truncate">{file.name}</span>
                        <button
                          type="button"
                          onClick={() => removeFile(i)}
                          className="text-gray-400 hover:text-red-500 ml-2 flex-shrink-0"
                        >
                          <X className="h-3.5 w-3.5" />
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>

            {/* Modal Footer */}
            <div className="flex justify-end gap-3 px-6 py-4 border-t sticky bottom-0 bg-white">
              <button
                onClick={closeModal}
                className="px-4 py-2 text-sm font-medium text-gray-700 border rounded-md hover:bg-gray-50"
              >
                Cancel
              </button>
              <button
                onClick={handleSave}
                disabled={saving || !form.name}
                className="px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-md hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {saving ? 'Saving…' : editingId ? 'Update Connector' : 'Add Connector'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

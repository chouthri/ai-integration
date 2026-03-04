import { useState, useEffect } from 'react';
import { Upload, Link as LinkIcon, RefreshCw, Trash2 } from 'lucide-react';
import { documentService, connectorService } from '../services/api';
import type { Document, Connector } from '../types';
import DocumentUpload from '../components/DocumentUpload';

export default function DocumentManager() {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [connectors, setConnectors] = useState<Connector[]>([]);
  const [showUpload, setShowUpload] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadDocuments();
    loadConnectors();
  }, []);

  const loadDocuments = async () => {
    try {
      const response = await documentService.list();
      setDocuments(response.data.documents);
      setLoading(false);
    } catch (error) {
      console.error('Failed to load documents:', error);
      setLoading(false);
    }
  };

  const loadConnectors = async () => {
    try {
      const response = await connectorService.list();
      setConnectors(response.data.connectors);
    } catch (error) {
      console.error('Failed to load connectors:', error);
    }
  };

  const handleDelete = async (documentId: number) => {
    if (!confirm('Are you sure you want to delete this document?')) return;
    try {
      await documentService.delete(documentId);
      loadDocuments();
    } catch (error) {
      console.error('Failed to delete document:', error);
    }
  };

  const getStatusColor = (status: string) => {
    const colors = {
      completed: 'bg-green-100 text-green-800',
      processing: 'bg-blue-100 text-blue-800',
      pending: 'bg-yellow-100 text-yellow-800',
      failed: 'bg-red-100 text-red-800',
    };
    return colors[status as keyof typeof colors] || colors.pending;
  };

  return (
    <div>
      <div className="mb-8">
        <div className="flex justify-between items-center">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Document Manager</h1>
            <p className="mt-2 text-sm text-gray-600">
              Upload and manage documentation for RAG
            </p>
          </div>
          <button
            onClick={() => setShowUpload(true)}
            className="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-primary-600 hover:bg-primary-700"
          >
            <Upload className="h-4 w-4 mr-2" />
            Upload Document
          </button>
        </div>
      </div>

      {showUpload && (
        <DocumentUpload
          connectors={connectors}
          onClose={() => {
            setShowUpload(false);
            loadDocuments();
          }}
        />
      )}

      <div className="bg-white rounded-lg shadow-sm border overflow-hidden">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                Title
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                Connector
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                Type
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                Status
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                Chunks
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                Actions
              </th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {documents.map((doc) => (
              <tr key={doc.document_id}>
                <td className="px-6 py-4">
                  <div className="flex items-center">
                    {doc.source_url ? (
                      <LinkIcon className="h-4 w-4 text-gray-400 mr-2" />
                    ) : (
                      <Upload className="h-4 w-4 text-gray-400 mr-2" />
                    )}
                    <div className="text-sm font-medium text-gray-900">{doc.title}</div>
                  </div>
                </td>
                <td className="px-6 py-4 text-sm text-gray-500">{doc.connector_name}</td>
                <td className="px-6 py-4 text-sm text-gray-500">{doc.content_type}</td>
                <td className="px-6 py-4">
                  <span
                    className={`px-2 py-1 text-xs font-medium rounded ${getStatusColor(
                      doc.processing_status
                    )}`}
                  >
                    {doc.processing_status}
                  </span>
                </td>
                <td className="px-6 py-4 text-sm text-gray-500">{doc.chunk_count}</td>
                <td className="px-6 py-4 text-sm font-medium">
                  <button
                    onClick={() => handleDelete(doc.document_id)}
                    className="text-red-600 hover:text-red-900"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {documents.length === 0 && (
          <div className="text-center py-12 text-gray-500">
            No documents uploaded yet
          </div>
        )}
      </div>
    </div>
  );
}

import { useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, Link as LinkIcon, X } from 'lucide-react';
import { documentService } from '../services/api';
import type { Connector } from '../types';

interface DocumentUploadProps {
  connectors: Connector[];
  onClose: () => void;
}

export default function DocumentUpload({ connectors, onClose }: DocumentUploadProps) {
  const [connectorId, setConnectorId] = useState<number>(0);
  const [uploadType, setUploadType] = useState<'file' | 'url'>('file');
  const [url, setUrl] = useState('');
  const [title, setTitle] = useState('');
  const [uploading, setUploading] = useState(false);

  const { getRootProps, getInputProps, acceptedFiles } = useDropzone({
    accept: {
      'application/pdf': ['.pdf'],
      'text/plain': ['.txt'],
    },
    maxFiles: 1,
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!connectorId) {
      alert('Please select a connector');
      return;
    }

    setUploading(true);
    try {
      if (uploadType === 'file' && acceptedFiles[0]) {
        await documentService.upload(acceptedFiles[0], connectorId, title);
      } else if (uploadType === 'url' && url) {
        await documentService.createFromUrl(connectorId, url, title);
      }
      alert('Document uploaded successfully!');
      onClose();
    } catch (error) {
      console.error('Upload failed:', error);
      alert('Failed to upload document');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg p-6 max-w-2xl w-full mx-4">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-xl font-bold text-gray-900">Upload Document</h2>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600">
            <X className="h-6 w-6" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Connector
            </label>
            <select
              value={connectorId}
              onChange={(e) => setConnectorId(parseInt(e.target.value))}
              className="w-full px-3 py-2 border border-gray-300 rounded-md"
              required
            >
              <option value="">Select connector</option>
              {connectors.map((conn) => (
                <option key={conn.connector_id} value={conn.connector_id}>
                  {conn.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Upload Type
            </label>
            <div className="flex space-x-4">
              <button
                type="button"
                onClick={() => setUploadType('file')}
                className={`flex-1 py-2 px-4 rounded-md ${
                  uploadType === 'file'
                    ? 'bg-primary-600 text-white'
                    : 'bg-gray-100 text-gray-700'
                }`}
              >
                <Upload className="h-4 w-4 inline mr-2" />
                File Upload
              </button>
              <button
                type="button"
                onClick={() => setUploadType('url')}
                className={`flex-1 py-2 px-4 rounded-md ${
                  uploadType === 'url'
                    ? 'bg-primary-600 text-white'
                    : 'bg-gray-100 text-gray-700'
                }`}
              >
                <LinkIcon className="h-4 w-4 inline mr-2" />
                From URL
              </button>
            </div>
          </div>

          {uploadType === 'file' ? (
            <div
              {...getRootProps()}
              className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center cursor-pointer hover:border-primary-500"
            >
              <input {...getInputProps()} />
              <Upload className="h-12 w-12 mx-auto text-gray-400 mb-4" />
              <p className="text-sm text-gray-600">
                {acceptedFiles[0]
                  ? acceptedFiles[0].name
                  : 'Drag and drop a file, or click to select'}
              </p>
              <p className="text-xs text-gray-400 mt-2">PDF or TXT files only</p>
            </div>
          ) : (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                URL
              </label>
              <input
                type="url"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://example.com/documentation"
                className="w-full px-3 py-2 border border-gray-300 rounded-md"
                required
              />
            </div>
          )}

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Title (optional)
            </label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Document title"
              className="w-full px-3 py-2 border border-gray-300 rounded-md"
            />
          </div>

          <div className="flex justify-end space-x-4">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 border border-gray-300 rounded-md text-gray-700 hover:bg-gray-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={uploading}
              className="px-4 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700 disabled:opacity-50"
            >
              {uploading ? 'Uploading...' : 'Upload'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

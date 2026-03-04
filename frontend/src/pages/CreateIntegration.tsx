import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, Save } from 'lucide-react';
import { integrationService, connectorService } from '../services/api';
import type { Connector } from '../types';
import ConnectorGrid from '../components/ConnectorGrid';

export default function CreateIntegration() {
  const navigate = useNavigate();
  const [step, setStep] = useState(1);
  const [connectors, setConnectors] = useState<Connector[]>([]);
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    source_connector_id: 0,
    target_connector_id: 0,
  });

  useEffect(() => {
    loadConnectors();
  }, []);

  const loadConnectors = async () => {
    try {
      const response = await connectorService.list({ status: 'active' });
      setConnectors(response.data.connectors);
    } catch (error) {
      console.error('Failed to load connectors:', error);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const response = await integrationService.create(formData);
      navigate(`/integrations/${response.data.integration_id}/configure`);
    } catch (error) {
      console.error('Failed to create integration:', error);
      alert('Failed to create integration');
    }
  };

  return (
    <div>
      <button
        onClick={() => navigate('/')}
        className="inline-flex items-center text-sm text-gray-600 hover:text-gray-900 mb-6"
      >
        <ArrowLeft className="h-4 w-4 mr-1" />
        Back to Integrations
      </button>

      <div className="bg-white rounded-lg shadow-sm border p-8">
        <h1 className="text-2xl font-bold text-gray-900 mb-6">Create New Integration</h1>

        <form onSubmit={handleSubmit} className="space-y-6">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Integration Name
            </label>
            <input
              type="text"
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
              required
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Description
            </label>
            <textarea
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              rows={3}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
            />
          </div>

          <div className="grid md:grid-cols-2 gap-6">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Source Connector
              </label>
              <select
                value={formData.source_connector_id}
                onChange={(e) =>
                  setFormData({ ...formData, source_connector_id: parseInt(e.target.value) })
                }
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                required
              >
                <option value="">Select source connector</option>
                {connectors.map((conn) => (
                  <option key={conn.connector_id} value={conn.connector_id}>
                    {conn.name} ({conn.system_type})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Target Connector
              </label>
              <select
                value={formData.target_connector_id}
                onChange={(e) =>
                  setFormData({ ...formData, target_connector_id: parseInt(e.target.value) })
                }
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                required
              >
                <option value="">Select target connector</option>
                {connectors.map((conn) => (
                  <option key={conn.connector_id} value={conn.connector_id}>
                    {conn.name} ({conn.system_type})
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="flex justify-end space-x-4">
            <button
              type="button"
              onClick={() => navigate('/')}
              className="px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 hover:bg-gray-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-primary-600 hover:bg-primary-700"
            >
              <Save className="h-4 w-4 mr-2" />
              Create & Configure
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

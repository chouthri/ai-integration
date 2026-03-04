import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Plus, Play, Settings, Trash2, RefreshCw } from 'lucide-react';
import { integrationService, workflowService } from '../services/api';
import type { Integration } from '../types';

export default function IntegrationsList() {
  const navigate = useNavigate();
  const [integrations, setIntegrations] = useState<Integration[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<string>('all');

  useEffect(() => {
    loadIntegrations();
  }, [filter]);

  const loadIntegrations = async () => {
    try {
      setLoading(true);
      const params = filter !== 'all' ? { status: filter } : {};
      const response = await integrationService.list(params);
      setIntegrations(response.data.integrations);
    } catch (error) {
      console.error('Failed to load integrations:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleExecute = async (integrationId: number) => {
    try {
      await workflowService.execute({ integration_id: integrationId });
      alert('Integration execution started!');
      navigate('/executions');
    } catch (error) {
      console.error('Failed to execute integration:', error);
      alert('Failed to execute integration');
    }
  };

  const handleDelete = async (integrationId: number) => {
    if (!confirm('Are you sure you want to delete this integration?')) return;

    try {
      await integrationService.delete(integrationId);
      loadIntegrations();
    } catch (error) {
      console.error('Failed to delete integration:', error);
      alert('Failed to delete integration');
    }
  };

  const getStatusColor = (status: string) => {
    const colors = {
      active: 'bg-green-100 text-green-800',
      draft: 'bg-gray-100 text-gray-800',
      inactive: 'bg-yellow-100 text-yellow-800',
      error: 'bg-red-100 text-red-800',
    };
    return colors[status as keyof typeof colors] || colors.draft;
  };

  return (
    <div>
      {/* Header */}
      <div className="mb-8">
        <div className="flex justify-between items-center">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Integrations</h1>
            <p className="mt-2 text-sm text-gray-600">
              Manage your data integration workflows
            </p>
          </div>
          <button
            onClick={() => navigate('/integrations/create')}
            className="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-primary-600 hover:bg-primary-700"
          >
            <Plus className="h-4 w-4 mr-2" />
            Create Integration
          </button>
        </div>

        {/* Filters */}
        <div className="mt-4 flex space-x-2">
          {['all', 'active', 'draft', 'inactive'].map((status) => (
            <button
              key={status}
              onClick={() => setFilter(status)}
              className={`px-3 py-1 rounded-md text-sm font-medium ${
                filter === status
                  ? 'bg-primary-100 text-primary-700'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              {status.charAt(0).toUpperCase() + status.slice(1)}
            </button>
          ))}
          <button
            onClick={loadIntegrations}
            className="ml-auto inline-flex items-center px-3 py-1 rounded-md text-sm font-medium bg-gray-100 text-gray-700 hover:bg-gray-200"
          >
            <RefreshCw className="h-4 w-4 mr-1" />
            Refresh
          </button>
        </div>
      </div>

      {/* Integrations List */}
      {loading ? (
        <div className="text-center py-12">
          <RefreshCw className="h-8 w-8 animate-spin mx-auto text-gray-400" />
          <p className="mt-2 text-sm text-gray-500">Loading integrations...</p>
        </div>
      ) : integrations.length === 0 ? (
        <div className="text-center py-12 bg-white rounded-lg border-2 border-dashed border-gray-300">
          <Plus className="h-12 w-12 mx-auto text-gray-400" />
          <h3 className="mt-2 text-sm font-medium text-gray-900">No integrations</h3>
          <p className="mt-1 text-sm text-gray-500">Get started by creating a new integration</p>
          <button
            onClick={() => navigate('/integrations/create')}
            className="mt-4 inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-primary-600 hover:bg-primary-700"
          >
            <Plus className="h-4 w-4 mr-2" />
            Create Integration
          </button>
        </div>
      ) : (
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {integrations.map((integration) => (
            <div
              key={integration.integration_id}
              className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 hover:shadow-md transition-shadow"
            >
              <div className="flex justify-between items-start mb-4">
                <h3 className="text-lg font-semibold text-gray-900">
                  {integration.name}
                </h3>
                <span
                  className={`px-2 py-1 text-xs font-medium rounded ${getStatusColor(
                    integration.status
                  )}`}
                >
                  {integration.status}
                </span>
              </div>

              {integration.description && (
                <p className="text-sm text-gray-600 mb-4">
                  {integration.description}
                </p>
              )}

              <div className="text-sm text-gray-500 mb-4">
                <div className="flex items-center justify-between mb-2">
                  <span className="font-medium">Source:</span>
                  <span>{integration.source_connector_name || 'N/A'}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="font-medium">Target:</span>
                  <span>{integration.target_connector_name || 'N/A'}</span>
                </div>
              </div>

              <div className="flex space-x-2">
                <button
                  onClick={() => handleExecute(integration.integration_id)}
                  className="flex-1 inline-flex justify-center items-center px-3 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-primary-600 hover:bg-primary-700"
                >
                  <Play className="h-4 w-4 mr-1" />
                  Run
                </button>
                <button
                  onClick={() =>
                    navigate(`/integrations/${integration.integration_id}/configure`)
                  }
                  className="flex-1 inline-flex justify-center items-center px-3 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50"
                >
                  <Settings className="h-4 w-4 mr-1" />
                  Configure
                </button>
                <button
                  onClick={() => handleDelete(integration.integration_id)}
                  className="inline-flex items-center px-3 py-2 border border-gray-300 text-sm font-medium rounded-md text-red-700 bg-white hover:bg-red-50"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

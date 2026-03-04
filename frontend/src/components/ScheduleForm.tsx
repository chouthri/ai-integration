import { useState, useEffect } from 'react';
import { X } from 'lucide-react';
import { scheduleService, integrationService } from '../services/api';
import type { Integration } from '../types';

interface ScheduleFormProps {
  onClose: () => void;
}

export default function ScheduleForm({ onClose }: ScheduleFormProps) {
  const [integrations, setIntegrations] = useState<Integration[]>([]);
  const [formData, setFormData] = useState({
    integration_id: 0,
    schedule_type: 'cron' as 'cron' | 'interval',
    cron_expression: '0 0 * * *',
    interval_seconds: 3600,
  });

  useEffect(() => {
    loadIntegrations();
  }, []);

  const loadIntegrations = async () => {
    try {
      const response = await integrationService.list({ status: 'active' });
      setIntegrations(response.data.integrations);
    } catch (error) {
      console.error('Failed to load integrations:', error);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await scheduleService.create(formData);
      alert('Schedule created successfully!');
      onClose();
    } catch (error) {
      console.error('Failed to create schedule:', error);
      alert('Failed to create schedule');
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg p-6 max-w-lg w-full mx-4">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-xl font-bold text-gray-900">Create Schedule</h2>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600">
            <X className="h-6 w-6" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Integration
            </label>
            <select
              value={formData.integration_id}
              onChange={(e) =>
                setFormData({ ...formData, integration_id: parseInt(e.target.value) })
              }
              className="w-full px-3 py-2 border border-gray-300 rounded-md"
              required
            >
              <option value="">Select integration</option>
              {integrations.map((int) => (
                <option key={int.integration_id} value={int.integration_id}>
                  {int.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Schedule Type
            </label>
            <div className="flex space-x-4">
              <button
                type="button"
                onClick={() => setFormData({ ...formData, schedule_type: 'cron' })}
                className={`flex-1 py-2 px-4 rounded-md ${
                  formData.schedule_type === 'cron'
                    ? 'bg-primary-600 text-white'
                    : 'bg-gray-100 text-gray-700'
                }`}
              >
                Cron
              </button>
              <button
                type="button"
                onClick={() => setFormData({ ...formData, schedule_type: 'interval' })}
                className={`flex-1 py-2 px-4 rounded-md ${
                  formData.schedule_type === 'interval'
                    ? 'bg-primary-600 text-white'
                    : 'bg-gray-100 text-gray-700'
                }`}
              >
                Interval
              </button>
            </div>
          </div>

          {formData.schedule_type === 'cron' ? (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Cron Expression
              </label>
              <input
                type="text"
                value={formData.cron_expression}
                onChange={(e) =>
                  setFormData({ ...formData, cron_expression: e.target.value })
                }
                placeholder="0 0 * * *"
                className="w-full px-3 py-2 border border-gray-300 rounded-md font-mono"
                required
              />
              <p className="text-xs text-gray-500 mt-1">
                Format: minute hour day month weekday
              </p>
            </div>
          ) : (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Interval (seconds)
              </label>
              <input
                type="number"
                value={formData.interval_seconds}
                onChange={(e) =>
                  setFormData({ ...formData, interval_seconds: parseInt(e.target.value) })
                }
                min="60"
                className="w-full px-3 py-2 border border-gray-300 rounded-md"
                required
              />
            </div>
          )}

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
              className="px-4 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700"
            >
              Create Schedule
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

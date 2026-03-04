import { useState, useEffect } from 'react';
import { Plus, Play, ToggleLeft, ToggleRight, Trash2 } from 'lucide-react';
import { scheduleService } from '../services/api';
import type { Schedule } from '../types';
import ScheduleForm from '../components/ScheduleForm';

export default function ScheduleManager() {
  const [schedules, setSchedules] = useState<Schedule[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadSchedules();
  }, []);

  const loadSchedules = async () => {
    try {
      const response = await scheduleService.list();
      setSchedules(response.data.schedules);
      setLoading(false);
    } catch (error) {
      console.error('Failed to load schedules:', error);
      setLoading(false);
    }
  };

  const handleToggle = async (scheduleId: number) => {
    try {
      await scheduleService.toggle(scheduleId);
      loadSchedules();
    } catch (error) {
      console.error('Failed to toggle schedule:', error);
    }
  };

  const handleRunNow = async (scheduleId: number) => {
    try {
      await scheduleService.runNow(scheduleId);
      alert('Schedule triggered successfully!');
    } catch (error) {
      console.error('Failed to run schedule:', error);
    }
  };

  const handleDelete = async (scheduleId: number) => {
    if (!confirm('Are you sure you want to delete this schedule?')) return;
    try {
      await scheduleService.delete(scheduleId);
      loadSchedules();
    } catch (error) {
      console.error('Failed to delete schedule:', error);
    }
  };

  return (
    <div>
      <div className="mb-8">
        <div className="flex justify-between items-center">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Schedule Manager</h1>
            <p className="mt-2 text-sm text-gray-600">
              Manage automated workflow schedules
            </p>
          </div>
          <button
            onClick={() => setShowForm(true)}
            className="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-primary-600 hover:bg-primary-700"
          >
            <Plus className="h-4 w-4 mr-2" />
            Create Schedule
          </button>
        </div>
      </div>

      {showForm && (
        <ScheduleForm
          onClose={() => {
            setShowForm(false);
            loadSchedules();
          }}
        />
      )}

      <div className="bg-white rounded-lg shadow-sm border overflow-hidden">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                Integration
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                Schedule
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                Status
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                Actions
              </th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {schedules.map((schedule) => (
              <tr key={schedule.schedule_id}>
                <td className="px-6 py-4">
                  <div className="text-sm font-medium text-gray-900">
                    {schedule.integration_name}
                  </div>
                </td>
                <td className="px-6 py-4 text-sm text-gray-500">
                  {schedule.schedule_type === 'cron' ? (
                    <code className="bg-gray-100 px-2 py-1 rounded">
                      {schedule.cron_expression}
                    </code>
                  ) : (
                    `Every ${schedule.interval_seconds}s`
                  )}
                </td>
                <td className="px-6 py-4">
                  <button
                    onClick={() => handleToggle(schedule.schedule_id)}
                    className="inline-flex items-center"
                  >
                    {schedule.enabled ? (
                      <ToggleRight className="h-6 w-6 text-green-500" />
                    ) : (
                      <ToggleLeft className="h-6 w-6 text-gray-400" />
                    )}
                    <span className="ml-2 text-sm text-gray-700">
                      {schedule.enabled ? 'Enabled' : 'Disabled'}
                    </span>
                  </button>
                </td>
                <td className="px-6 py-4 text-sm font-medium space-x-2">
                  <button
                    onClick={() => handleRunNow(schedule.schedule_id)}
                    className="text-primary-600 hover:text-primary-900"
                  >
                    <Play className="h-4 w-4" />
                  </button>
                  <button
                    onClick={() => handleDelete(schedule.schedule_id)}
                    className="text-red-600 hover:text-red-900"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

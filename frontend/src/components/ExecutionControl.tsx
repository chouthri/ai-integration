import { Play, Square, RefreshCw } from 'lucide-react';

interface ExecutionControlProps {
  onExecute: () => void;
  onCancel?: () => void;
  onRetry?: () => void;
  status?: 'idle' | 'running' | 'success' | 'failed';
  disabled?: boolean;
}

export default function ExecutionControl({
  onExecute,
  onCancel,
  onRetry,
  status = 'idle',
  disabled = false,
}: ExecutionControlProps) {
  return (
    <div className="flex space-x-2">
      {status === 'running' ? (
        <button
          onClick={onCancel}
          disabled={disabled}
          className="inline-flex items-center px-4 py-2 border border-red-300 rounded-md text-sm font-medium text-red-700 bg-white hover:bg-red-50 disabled:opacity-50"
        >
          <Square className="h-4 w-4 mr-2" />
          Cancel
        </button>
      ) : status === 'failed' ? (
        <button
          onClick={onRetry}
          disabled={disabled}
          className="inline-flex items-center px-4 py-2 border border-yellow-300 rounded-md text-sm font-medium text-yellow-700 bg-white hover:bg-yellow-50 disabled:opacity-50"
        >
          <RefreshCw className="h-4 w-4 mr-2" />
          Retry
        </button>
      ) : (
        <button
          onClick={onExecute}
          disabled={disabled}
          className="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-primary-600 hover:bg-primary-700 disabled:opacity-50"
        >
          <Play className="h-4 w-4 mr-2" />
          Execute
        </button>
      )}
    </div>
  );
}

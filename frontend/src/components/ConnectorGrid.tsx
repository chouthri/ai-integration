import type { Connector } from '../types';

interface ConnectorGridProps {
  connectors: Connector[];
  onSelect: (connector: Connector) => void;
  selected?: number;
}

export default function ConnectorGrid({ connectors, onSelect, selected }: ConnectorGridProps) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      {connectors.map((connector) => (
        <button
          key={connector.connector_id}
          onClick={() => onSelect(connector)}
          className={`p-4 text-left rounded-lg border-2 transition-all ${
            selected === connector.connector_id
              ? 'border-primary-500 bg-primary-50'
              : 'border-gray-200 hover:border-gray-300 bg-white'
          }`}
        >
          <h3 className="font-semibold text-gray-900">{connector.name}</h3>
          <p className="text-sm text-gray-500 mt-1">{connector.system_type}</p>
          {connector.description && (
            <p className="text-xs text-gray-400 mt-2">{connector.description}</p>
          )}
        </button>
      ))}
    </div>
  );
}

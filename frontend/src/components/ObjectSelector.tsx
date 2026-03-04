import type { ConnectorObject } from '../types';

interface ObjectSelectorProps {
  objects: ConnectorObject[];
  selected?: string;
  onSelect: (objectName: string) => void;
}

export default function ObjectSelector({ objects, selected, onSelect }: ObjectSelectorProps) {
  return (
    <div className="space-y-2">
      {objects.map((obj) => (
        <button
          key={obj.name}
          onClick={() => onSelect(obj.name)}
          className={`w-full p-3 text-left rounded-lg border transition-all ${
            selected === obj.name
              ? 'border-primary-500 bg-primary-50'
              : 'border-gray-200 hover:border-gray-300 bg-white'
          }`}
        >
          <div className="font-medium text-gray-900">{obj.name}</div>
          {obj.description && (
            <div className="text-sm text-gray-500 mt-1">{obj.description}</div>
          )}
        </button>
      ))}
    </div>
  );
}

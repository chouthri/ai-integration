import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Save, Wand2 } from 'lucide-react';
import { integrationService, connectorService } from '../services/api';
import CodeEditor from '../components/CodeEditor';
import AIChatInterface from '../components/AIChatInterface';

export default function ConfigureWorkflow() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [integration, setIntegration] = useState<any>(null);
  const [transformationCode, setTransformationCode] = useState('');
  const [showAIChat, setShowAIChat] = useState(false);

  useEffect(() => {
    if (id) loadIntegration();
  }, [id]);

  const loadIntegration = async () => {
    try {
      const response = await integrationService.get(parseInt(id!));
      setIntegration(response.data);
      setTransformationCode(response.data.transformation_code || getDefaultCode());
    } catch (error) {
      console.error('Failed to load integration:', error);
    }
  };

  const getDefaultCode = () => `from typing import List, Dict, Any

def transform_data(source_records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Transform source records to target format"""
    transformed = []

    for record in source_records:
        # Add your transformation logic here
        transformed_record = {
            # Map your fields
        }
        transformed.append(transformed_record)

    return transformed
`;

  const handleSave = async () => {
    try {
      await integrationService.update(parseInt(id!), {
        transformation_code: transformationCode,
      });
      alert('Transformation code saved successfully!');
      navigate('/');
    } catch (error) {
      console.error('Failed to save:', error);
      alert('Failed to save transformation code');
    }
  };

  if (!integration) {
    return <div>Loading...</div>;
  }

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
        <div className="flex justify-between items-start mb-6">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">{integration.name}</h1>
            <p className="text-sm text-gray-600 mt-1">
              Configure transformation logic
            </p>
          </div>
          <button
            onClick={() => setShowAIChat(!showAIChat)}
            className="inline-flex items-center px-4 py-2 border border-primary-300 rounded-md text-sm font-medium text-primary-700 bg-primary-50 hover:bg-primary-100"
          >
            <Wand2 className="h-4 w-4 mr-2" />
            AI Assistant
          </button>
        </div>

        <div className="grid lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2">
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Transformation Code
            </label>
            <CodeEditor
              value={transformationCode}
              onChange={setTransformationCode}
              height="600px"
            />
          </div>

          {showAIChat && (
            <div className="lg:col-span-1">
              <AIChatInterface
                integrationId={parseInt(id!)}
                onCodeGenerated={setTransformationCode}
              />
            </div>
          )}
        </div>

        <div className="mt-6 flex justify-end space-x-4">
          <button
            onClick={() => navigate('/')}
            className="px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 hover:bg-gray-50"
          >
            Cancel
          </button>
          <button
            onClick={handleSave}
            className="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-primary-600 hover:bg-primary-700"
          >
            <Save className="h-4 w-4 mr-2" />
            Save Transformation
          </button>
        </div>
      </div>
    </div>
  );
}

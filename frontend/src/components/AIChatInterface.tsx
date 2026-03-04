import { useState } from 'react';
import { Send, Bot } from 'lucide-react';

interface AIChatInterfaceProps {
  integrationId: number;
  onCodeGenerated: (code: string) => void;
}

export default function AIChatInterface({ integrationId, onCodeGenerated }: AIChatInterfaceProps) {
  const [messages, setMessages] = useState<Array<{ role: string; content: string }>>([
    {
      role: 'assistant',
      content: 'Hello! I can help you generate transformation code. Describe what you need.',
    },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSend = async () => {
    if (!input.trim()) return;

    const userMessage = { role: 'user', content: input };
    setMessages([...messages, userMessage]);
    setInput('');
    setLoading(true);

    try {
      // In a real implementation, this would call the AI code generation API
      const mockResponse = `# Generated transformation code based on your requirements
from typing import List, Dict, Any

def transform_data(source_records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """${input}"""
    transformed = []

    for record in source_records:
        # Your transformation logic here
        transformed_record = {
            # Mapped fields
        }
        transformed.append(transformed_record)

    return transformed
`;

      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: 'Here is the generated code. Would you like me to apply it?' },
      ]);

      onCodeGenerated(mockResponse);
    } catch (error) {
      console.error('Failed to generate code:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-full bg-white rounded-lg border">
      <div className="p-4 border-b bg-primary-50">
        <div className="flex items-center">
          <Bot className="h-5 w-5 text-primary-600 mr-2" />
          <h3 className="font-semibold text-gray-900">AI Assistant</h3>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.map((msg, idx) => (
          <div
            key={idx}
            className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div
              className={`max-w-[80%] rounded-lg px-4 py-2 ${
                msg.role === 'user'
                  ? 'bg-primary-600 text-white'
                  : 'bg-gray-100 text-gray-900'
              }`}
            >
              <p className="text-sm">{msg.content}</p>
            </div>
          </div>
        ))}
      </div>

      <div className="p-4 border-t">
        <div className="flex space-x-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && handleSend()}
            placeholder="Describe transformation needs..."
            className="flex-1 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
            disabled={loading}
          />
          <button
            onClick={handleSend}
            disabled={loading}
            className="px-4 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700 disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );
}

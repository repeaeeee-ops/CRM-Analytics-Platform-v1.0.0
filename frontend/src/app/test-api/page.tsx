'use client';

import { useState, useEffect } from 'react';

export default function TestAPIPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string>('');

  useEffect(() => {
    testAPI();
  }, []);

  const testAPI = async () => {
    setLoading(true);
    setError('');
    try {
      console.log('Testing API: http://localhost:8000/amo-events?limit=5');
      const response = await fetch('http://localhost:8000/amo-events?limit=5');
      
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }
      
      const result = await response.json();
      console.log('✅ API Response:', result);
      setData(result);
    } catch (err: any) {
      console.error('❌ API Error:', err);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="p-8 bg-gray-50 min-h-screen">
      <h1 className="text-3xl font-bold mb-6">API Connection Test</h1>
      
      <button
        onClick={testAPI}
        className="bg-blue-500 text-white px-6 py-3 rounded mb-4 hover:bg-blue-600"
      >
        🔄 Test API Connection
      </button>

      {loading && (
        <div className="bg-yellow-100 border border-yellow-400 text-yellow-700 px-4 py-3 rounded mb-4">
          ⏳ Testing API connection...
        </div>
      )}

      {error && (
        <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded mb-4">
          ❌ Error: {error}
        </div>
      )}

      {data && (
        <div className="bg-green-100 border border-green-400 text-green-700 px-4 py-3 rounded mb-4">
          ✅ API Connection Successful!
          <div className="mt-2 text-sm">
            <div>Total events: {data.total}</div>
            <div>Events returned: {data.events?.length || 0}</div>
            {data.events && data.events.length > 0 && (
              <div className="mt-2">
                <div>First event ID: {data.events[0].id}</div>
                <div>First lead ID: {data.events[0].lead_id}</div>
                <div>First lead name: {data.events[0].lead_name}</div>
              </div>
            )}
          </div>
        </div>
      )}

      {data && (
        <div className="mt-4">
          <h2 className="text-xl font-bold mb-2">Raw Response:</h2>
          <pre className="bg-gray-800 text-green-400 p-4 rounded overflow-auto text-xs">
            {JSON.stringify(data, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}


'use client';

import React, { useState, useEffect } from 'react';

export default function TestSimplePage() {
  const [events, setEvents] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string>('');

  useEffect(() => {
    fetchEvents();
  }, []);

  const fetchEvents = async () => {
    try {
      console.log('🔍 Fetching data from http://localhost:3000/amo-events?limit=10');
      const response = await fetch('http://localhost:3000/amo-events?limit=10');
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const data = await response.json();
      console.log('✅ Data received:', data);
      console.log('✅ Events count:', data.events?.length);
      console.log('✅ First event:', data.events?.[0]);
      
      setEvents(data.events || []);
    } catch (err: any) {
      console.error('❌ Error:', err);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="p-8">
        <div className="text-xl font-bold">⏳ Loading data...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-8">
        <div className="bg-red-500 text-white p-4 rounded mb-4">
          ❌ Error: {error}
        </div>
        <button 
          onClick={() => { setLoading(true); setError(''); fetchEvents(); }}
          className="bg-blue-500 text-white px-4 py-2 rounded"
        >
          🔄 Try Again
        </button>
      </div>
    );
  }

  return (
    <div className="p-8 bg-gray-50 min-h-screen">
      <div className="bg-white rounded-lg shadow-lg p-6">
        <h1 className="text-3xl font-bold mb-2 text-blue-600">🧪 TEST PAGE - Simple Data Display</h1>
        <p className="text-lg mb-6 text-gray-600">
          ✅ Events loaded: <span className="font-bold text-green-600">{events.length}</span>
        </p>
        
        {events.length === 0 ? (
          <div className="bg-red-100 border border-red-400 text-red-700 p-4 rounded">
            ⚠️ No events found in database!
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full border-collapse border border-gray-300">
                <thead>
                  <tr className="bg-gray-800 text-white">
                    <th className="border border-gray-300 p-3 text-left">Lead ID</th>
                    <th className="border border-gray-300 p-3 text-left">Lead Name</th>
                    <th className="border border-gray-300 p-3 text-left">Status</th>
                    <th className="border border-gray-300 p-3 text-left">Responsible</th>
                    <th className="border border-gray-300 p-3 text-left">Event Type</th>
                    <th className="border border-gray-300 p-3 text-left">Created At</th>
                  </tr>
                </thead>
                <tbody>
                  {events.map((event, idx) => (
                    <tr key={idx} className={idx % 2 === 0 ? 'bg-white' : 'bg-gray-50'}>
                      <td className="border border-gray-300 p-3">
                        {event.leadId ? (
                          <a 
                            href={event.leadUrl || '#'} 
                            target="_blank" 
                            rel="noopener noreferrer"
                            className="text-blue-600 hover:underline font-semibold"
                          >
                            {event.leadId}
                          </a>
                        ) : (
                          <span className="text-gray-400">N/A</span>
                        )}
                      </td>
                      <td className="border border-gray-300 p-3">{event.leadName || <span className="text-gray-400">N/A</span>}</td>
                      <td className="border border-gray-300 p-3">{event.leadStatusName || <span className="text-gray-400">N/A</span>}</td>
                      <td className="border border-gray-300 p-3">{event.leadResponsibleUserName || <span className="text-gray-400">N/A</span>}</td>
                      <td className="border border-gray-300 p-3">
                        <span className="bg-blue-100 text-blue-800 px-2 py-1 rounded text-sm">
                          {event.eventType || 'N/A'}
                        </span>
                      </td>
                      <td className="border border-gray-300 p-3">
                        {event.leadCreatedAt ? (
                          new Date(event.leadCreatedAt * 1000).toLocaleString('ru-RU')
                        ) : (
                          <span className="text-gray-400">N/A</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            
            <div className="mt-8 bg-gray-100 border border-gray-300 rounded p-4">
              <h2 className="font-bold text-lg mb-3 text-gray-800">🐛 Debug - First Event Data:</h2>
              <pre className="text-xs overflow-x-auto bg-white p-4 rounded border border-gray-300">
                {JSON.stringify(events[0], null, 2)}
              </pre>
            </div>
          </>
        )}
      </div>
    </div>
  );
}


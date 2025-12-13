'use client';

import React, { useState, useEffect } from 'react';

export default function TestJsonPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('http://localhost:8000/amo-events?limit=3')
      .then(res => res.json())
      .then(result => {
        console.log('✅ RAW DATA:', result);
        setData(result);
        setLoading(false);
      })
      .catch(err => {
        console.error('❌ ERROR:', err);
        setLoading(false);
      });
  }, []);

  if (loading) {
    return (
      <div className="p-8 bg-black text-white min-h-screen">
        <h1 className="text-3xl mb-4">⏳ Loading...</h1>
      </div>
    );
  }

  return (
    <div className="p-8 bg-black text-green-400 min-h-screen font-mono">
      <h1 className="text-3xl mb-6 text-white">🔍 RAW JSON DATA TEST</h1>
      
      <div className="mb-6 p-4 bg-gray-900 rounded border border-green-600">
        <p className="text-xl text-yellow-400">Total Events: {data?.total || 0}</p>
        <p className="text-xl text-yellow-400">Loaded Events: {data?.events?.length || 0}</p>
      </div>

      <div className="mb-6">
        <h2 className="text-2xl mb-4 text-white">📋 FIRST EVENT - FULL JSON:</h2>
        <pre className="bg-gray-900 p-4 rounded border border-green-600 text-xs overflow-x-auto whitespace-pre-wrap">
          {JSON.stringify(data?.events?.[0], null, 2)}
        </pre>
      </div>

      <div className="mb-6">
        <h2 className="text-2xl mb-4 text-white">🔎 KEY FIELDS CHECK:</h2>
        <div className="bg-gray-900 p-4 rounded border border-green-600 space-y-2">
          {data?.events?.[0] && (
            <>
              <p><span className="text-yellow-400">eventId:</span> <span className="text-white">{String(data.events[0].eventId || 'NULL')}</span></p>
              <p><span className="text-yellow-400">eventType:</span> <span className="text-white">{String(data.events[0].eventType || 'NULL')}</span></p>
              <p><span className="text-yellow-400">leadId:</span> <span className="text-white">{String(data.events[0].leadId || 'NULL')}</span></p>
              <p><span className="text-yellow-400">leadName:</span> <span className="text-white">{String(data.events[0].leadName || 'NULL')}</span></p>
              <p><span className="text-yellow-400">leadStatusName:</span> <span className="text-white">{String(data.events[0].leadStatusName || 'NULL')}</span></p>
              <p><span className="text-yellow-400">leadResponsibleUserName:</span> <span className="text-white">{String(data.events[0].leadResponsibleUserName || 'NULL')}</span></p>
              <p><span className="text-yellow-400">leadMarketRequest:</span> <span className="text-white">{String(data.events[0].leadMarketRequest || 'NULL')}</span></p>
              <p><span className="text-yellow-400">leadPropertyType:</span> <span className="text-white">{String(data.events[0].leadPropertyType || 'NULL')}</span></p>
              <p><span className="text-yellow-400">leadLanguage:</span> <span className="text-white">{String(data.events[0].leadLanguage || 'NULL')}</span></p>
            </>
          )}
        </div>
      </div>

      <div>
        <h2 className="text-2xl mb-4 text-white">📊 ALL 3 EVENTS - SHORT VIEW:</h2>
        {data?.events?.map((e: any, idx: number) => (
          <div key={idx} className="mb-4 p-4 bg-gray-900 rounded border border-green-600">
            <p className="text-white text-lg mb-2">Event #{idx + 1}:</p>
            <p><span className="text-yellow-400">ID:</span> <span className="text-white">{e.id}</span></p>
            <p><span className="text-yellow-400">Event Type:</span> <span className="text-white">{e.eventType}</span></p>
            <p><span className="text-yellow-400">Lead ID:</span> <span className="text-white">{e.leadId}</span></p>
            <p><span className="text-yellow-400">Lead Name:</span> <span className="text-white">{e.leadName}</span></p>
            <p><span className="text-yellow-400">Status:</span> <span className="text-white">{e.leadStatusName}</span></p>
          </div>
        ))}
      </div>
    </div>
  );
}


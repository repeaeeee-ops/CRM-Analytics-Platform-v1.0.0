'use client';
import { useState, useEffect } from 'react';
import { fetchEventsAnalytics, fetchEvents } from '@/lib/api';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, PieChart, Pie, Cell, LineChart, Line } from 'recharts';
import Link from 'next/link';

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#14b8a6', '#f97316'];

interface EventsData {
  period: { start: Date; end: Date };
  eventsByType: { type: string; count: number }[];
  declineReasons: { reason: string; count: number }[];
  funnel: {
    total_leads: number;
    qualified: number;
    meeting: number;
    deposit: number;
  };
  markets: { market: string; count: number }[];
  propertyTypes: { type: string; count: number }[];
}

export default function EventsAnalyticsPage() {
  const [dateRange, setDateRange] = useState({
    startDate: '',
    endDate: ''
  });
  const [data, setData] = useState<EventsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);

  // Initialize dates - используем ноябрь-декабрь 2025 где есть реальные данные
  useEffect(() => {
    setDateRange({
      startDate: '2025-11-01', // Начало ноября - когда есть данные в AmoCRM
      endDate: '2025-12-31'     // Конец декабря
    });
  }, []);

  // Load data when dates change
  useEffect(() => {
    if (!dateRange.startDate || !dateRange.endDate) return;

    async function loadData() {
      setLoading(true);
      try {
        const analytics = await fetchEventsAnalytics({
          startDate: dateRange.startDate,
          endDate: dateRange.endDate
        });
        setData(analytics);
      } catch (error) {
        console.error('Failed to load events analytics:', error);
      } finally {
        setLoading(false);
      }
    }

    loadData();
  }, [dateRange]);

  const handleDateChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value } = e.target;
    setDateRange(prev => ({ ...prev, [name]: value }));
  };

  const handleSync = async () => {
    setSyncing(true);
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:3000'}/amo-events/sync/quick`, {
        method: 'POST'
      });
      if (response.ok) {
        alert('✅ Sync completed successfully! Reloading data...');
        window.location.reload();
      } else {
        alert('❌ Sync failed. Check console for details.');
      }
    } catch (error) {
      console.error('Sync error:', error);
      alert('❌ Sync error. Check console.');
    } finally {
      setSyncing(false);
    }
  };

  if (loading && !data) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background text-foreground">
        <div className="animate-pulse flex flex-col items-center">
          <div className="h-12 w-12 border-4 border-primary border-t-transparent rounded-full animate-spin mb-4"></div>
          <p className="text-lg font-medium text-muted-foreground">Loading Event Analytics...</p>
        </div>
      </div>
    );
  }

  const funnelData = data ? [
    { name: 'Total Leads', value: data.funnel.total_leads, fill: '#3b82f6' },
    { name: 'Qualified', value: data.funnel.qualified, fill: '#10b981' },
    { name: 'Meeting', value: data.funnel.meeting, fill: '#f59e0b' },
    { name: 'Deposit', value: data.funnel.deposit, fill: '#ef4444' }
  ] : [];

  return (
    <div className="min-h-screen bg-background text-foreground">
      {/* Header */}
      <header className="sticky top-0 z-30 w-full border-b border-border bg-background/80 backdrop-blur">
        <div className="container mx-auto px-4 h-16 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Link href="/" className="flex items-center gap-2">
              <div className="h-8 w-8 bg-primary rounded-lg flex items-center justify-center">
                <svg className="w-5 h-5 text-primary-foreground" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
                </svg>
              </div>
              <span className="font-bold text-xl">Nexus<span className="text-primary">Analytics</span></span>
            </Link>
            <span className="text-muted-foreground">|</span>
            <h1 className="text-xl font-semibold">Event Analytics</h1>
          </div>

          {/* Date Range Picker */}
          <div className="flex items-center gap-2 bg-secondary/50 p-1 rounded-md border border-border">
            <input
              type="date"
              name="startDate"
              value={dateRange.startDate}
              onChange={handleDateChange}
              className="bg-transparent border-none text-sm focus:ring-0 px-2 py-1"
            />
            <span className="text-muted-foreground">-</span>
            <input
              type="date"
              name="endDate"
              value={dateRange.endDate}
              onChange={handleDateChange}
              className="bg-transparent border-none text-sm focus:ring-0 px-2 py-1"
            />
          </div>
        </div>
      </header>

      <main className="container mx-auto px-4 py-8 space-y-8">
        {/* Action Bar */}
        <div className="flex justify-between items-center">
          <div>
            <h2 className="text-2xl font-bold">AmoCRM Event Analytics</h2>
            <p className="text-muted-foreground mt-1">
              Comprehensive event tracking and analysis from AmoCRM
            </p>
          </div>
          <button
            onClick={handleSync}
            disabled={syncing}
            className="px-4 py-2 bg-primary text-primary-foreground rounded-lg text-sm font-medium hover:bg-primary/90 disabled:opacity-50 flex items-center gap-2"
          >
            {syncing ? (
              <>
                <div className="h-4 w-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                Syncing...
              </>
            ) : (
              <>
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                </svg>
                Sync Now
              </>
            )}
          </button>
        </div>

        {/* Overview Cards */}
        {data && (
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="bg-card border border-border rounded-lg p-6">
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm text-muted-foreground">Total Leads</span>
                <svg className="w-5 h-5 text-blue-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197M13 7a4 4 0 11-8 0 4 4 0 018 0z" />
                </svg>
              </div>
              <div className="text-3xl font-bold">{data.funnel.total_leads}</div>
            </div>

            <div className="bg-card border border-border rounded-lg p-6">
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm text-muted-foreground">Qualified</span>
                <svg className="w-5 h-5 text-green-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </div>
              <div className="text-3xl font-bold">{data.funnel.qualified}</div>
              <div className="text-xs text-muted-foreground mt-1">
                {data.funnel.total_leads > 0 ? ((data.funnel.qualified / data.funnel.total_leads) * 100).toFixed(1) : 0}% conversion
              </div>
            </div>

            <div className="bg-card border border-border rounded-lg p-6">
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm text-muted-foreground">Meetings</span>
                <svg className="w-5 h-5 text-yellow-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
                </svg>
              </div>
              <div className="text-3xl font-bold">{data.funnel.meeting}</div>
              <div className="text-xs text-muted-foreground mt-1">
                {data.funnel.qualified > 0 ? ((data.funnel.meeting / data.funnel.qualified) * 100).toFixed(1) : 0}% of qualified
              </div>
            </div>

            <div className="bg-card border border-border rounded-lg p-6">
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm text-muted-foreground">Deposits</span>
                <svg className="w-5 h-5 text-red-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </div>
              <div className="text-3xl font-bold">{data.funnel.deposit}</div>
              <div className="text-xs text-muted-foreground mt-1">
                {data.funnel.meeting > 0 ? ((data.funnel.deposit / data.funnel.meeting) * 100).toFixed(1) : 0}% of meetings
              </div>
            </div>
          </div>
        )}

        {/* Charts */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Events by Type */}
          {data && data.eventsByType && data.eventsByType.length > 0 && (
            <div className="bg-card border border-border rounded-lg p-6">
              <h3 className="text-lg font-semibold mb-4">Events Distribution</h3>
              <ResponsiveContainer width="100%" height={300}>
                <PieChart>
                  <Pie
                    data={data.eventsByType}
                    cx="50%"
                    cy="50%"
                    labelLine={false}
                    label={({ type, percent }) => `${type}: ${(percent * 100).toFixed(0)}%`}
                    outerRadius={100}
                    fill="#8884d8"
                    dataKey="count"
                  >
                    {data.eventsByType.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}

          {/* Funnel */}
          {data && (
            <div className="bg-card border border-border rounded-lg p-6">
              <h3 className="text-lg font-semibold mb-4">Conversion Funnel</h3>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={funnelData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="name" />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="value" fill="#3b82f6" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        {/* Markets and Property Types */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Markets */}
          {data && data.markets && data.markets.length > 0 && (
            <div className="bg-card border border-border rounded-lg p-6">
              <h3 className="text-lg font-semibold mb-4">Top Markets</h3>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={data.markets.slice(0, 10)} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis type="number" />
                  <YAxis dataKey="market" type="category" width={100} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#10b981" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}

          {/* Property Types */}
          {data && data.propertyTypes && data.propertyTypes.length > 0 && (
            <div className="bg-card border border-border rounded-lg p-6">
              <h3 className="text-lg font-semibold mb-4">Property Types</h3>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={data.propertyTypes.slice(0, 10)} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis type="number" />
                  <YAxis dataKey="type" type="category" width={100} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#f59e0b" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        {/* Decline Reasons */}
        {data && data.declineReasons && data.declineReasons.length > 0 && (
          <div className="bg-card border border-border rounded-lg p-6">
            <h3 className="text-lg font-semibold mb-4">Top Decline Reasons</h3>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-3 px-4 font-medium text-muted-foreground">Reason</th>
                    <th className="text-right py-3 px-4 font-medium text-muted-foreground">Count</th>
                    <th className="text-right py-3 px-4 font-medium text-muted-foreground">Percentage</th>
                  </tr>
                </thead>
                <tbody>
                  {data.declineReasons.slice(0, 10).map((reason, idx) => {
                    const total = data.declineReasons.reduce((sum, r) => sum + r.count, 0);
                    const percentage = ((reason.count / total) * 100).toFixed(1);
                    return (
                      <tr key={idx} className="border-b border-border hover:bg-secondary/50">
                        <td className="py-3 px-4">{reason.reason || 'Unknown'}</td>
                        <td className="text-right py-3 px-4">{reason.count}</td>
                        <td className="text-right py-3 px-4">{percentage}%</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}


'use client';
import React, { useState } from 'react';
import {
    BarChart,
    Bar,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    Legend,
    ResponsiveContainer,
    PieChart,
    Pie,
    Cell,
    LineChart,
    Line
} from 'recharts';

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#14b8a6', '#f97316'];

interface EventsDashboardProps {
    data: any;
    loading: boolean;
}

export const EventsDashboard: React.FC<EventsDashboardProps> = ({ data, loading }) => {
    const [activeTab, setActiveTab] = useState('markets');

    if (!data) return null;

    const { summary, funnel, customFields, timeline } = data;

    // Overview Cards
    const renderOverviewCards = () => (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
            <div className="bg-card border border-border rounded-lg p-6">
                <div className="flex items-center justify-between mb-2">
                    <span className="text-sm text-muted-foreground">Total Events</span>
                    <svg className="w-5 h-5 text-blue-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                </div>
                <div className="text-3xl font-bold">{summary?.totalEvents || 0}</div>
            </div>

            <div className="bg-card border border-border rounded-lg p-6">
                <div className="flex items-center justify-between mb-2">
                    <span className="text-sm text-muted-foreground">Unique Leads</span>
                    <svg className="w-5 h-5 text-green-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
                    </svg>
                </div>
                <div className="text-3xl font-bold">{summary?.uniqueLeads || 0}</div>
            </div>

            <div className="bg-card border border-border rounded-lg p-6">
                <div className="flex items-center justify-between mb-2">
                    <span className="text-sm text-muted-foreground">Qualified Leads</span>
                    <svg className="w-5 h-5 text-yellow-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                </div>
                <div className="text-3xl font-bold text-green-600">
                    {funnel?.qualityColors?.reduce((acc: number, item: any) => 
                        acc + (item.qualificationRate > 0 ? item.leadCount : 0), 0) || 0}
                </div>
            </div>

            <div className="bg-card border border-border rounded-lg p-6">
                <div className="flex items-center justify-between mb-2">
                    <span className="text-sm text-muted-foreground">Decline Reasons</span>
                    <svg className="w-5 h-5 text-red-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                </div>
                <div className="text-3xl font-bold text-red-600">
                    {funnel?.declineReasons?.length || 0}
                </div>
            </div>
        </div>
    );

    // Event Timeline
    const renderTimeline = () => (
        <div className="bg-card border border-border rounded-lg p-6 mb-6">
            <h3 className="text-lg font-semibold mb-4">Activity Timeline</h3>
            {timeline && timeline.length > 0 ? (
                <ResponsiveContainer width="100%" height={300}>
                    <LineChart data={timeline}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="date" />
                        <YAxis />
                        <Tooltip />
                        <Legend />
                        <Line type="monotone" dataKey="events" stroke="#3b82f6" name="Events" />
                        <Line type="monotone" dataKey="leads" stroke="#10b981" name="New Leads" />
                        <Line type="monotone" dataKey="qualified" stroke="#f59e0b" name="Qualified" />
                    </LineChart>
                </ResponsiveContainer>
            ) : (
                <div className="text-center py-12 text-muted-foreground">No timeline data available</div>
            )}
        </div>
    );

    // Event Types Distribution
    const renderEventTypes = () => (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
            <div className="bg-card border border-border rounded-lg p-6">
                <h3 className="text-lg font-semibold mb-4">Events Distribution</h3>
                {summary?.eventsByType && summary.eventsByType.length > 0 ? (
                    <ResponsiveContainer width="100%" height={300}>
                        <PieChart>
                            <Pie
                                data={summary.eventsByType}
                                cx="50%"
                                cy="50%"
                                labelLine={false}
                                label={({ type, percent }: any) => `${type} (${(percent * 100).toFixed(0)}%)`}
                                outerRadius={80}
                                fill="#8884d8"
                                dataKey="count"
                                nameKey="type"
                            >
                                {summary.eventsByType.map((entry: any, index: number) => (
                                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                                ))}
                            </Pie>
                            <Tooltip />
                        </PieChart>
                    </ResponsiveContainer>
                ) : (
                    <div className="text-center py-12 text-muted-foreground">No event data available</div>
                )}
            </div>

            <div className="bg-card border border-border rounded-lg p-6">
                <h3 className="text-lg font-semibold mb-4">Event Types Table</h3>
                {summary?.eventsByType && summary.eventsByType.length > 0 ? (
                    <div className="overflow-x-auto">
                        <table className="w-full">
                            <thead>
                                <tr className="border-b border-border">
                                    <th className="text-left py-2 px-2 text-sm font-medium text-muted-foreground">Type</th>
                                    <th className="text-right py-2 px-2 text-sm font-medium text-muted-foreground">Count</th>
                                    <th className="text-right py-2 px-2 text-sm font-medium text-muted-foreground">Share</th>
                                </tr>
                            </thead>
                            <tbody>
                                {summary.eventsByType.slice(0, 5).map((event: any, idx: number) => {
                                    const share = ((event.count / summary.totalEvents) * 100).toFixed(1);
                                    return (
                                        <tr key={idx} className="border-b border-border">
                                            <td className="py-2 px-2 text-sm">{event.type}</td>
                                            <td className="text-right py-2 px-2 text-sm">{event.count}</td>
                                            <td className="text-right py-2 px-2 text-sm">{share}%</td>
                                        </tr>
                                    );
                                })}
                            </tbody>
                        </table>
                    </div>
                ) : (
                    <div className="text-center py-12 text-muted-foreground">No data</div>
                )}
            </div>
        </div>
    );

    // Detailed Analysis Tabs
    const renderDetailedAnalysis = () => (
        <div className="bg-card border border-border rounded-lg p-6">
            <h3 className="text-lg font-semibold mb-4">Detailed Analytics</h3>
            
            {/* Tab Headers */}
            <div className="flex gap-2 border-b border-border mb-6">
                <button
                    onClick={() => setActiveTab('markets')}
                    className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                        activeTab === 'markets' 
                            ? 'border-primary text-primary' 
                            : 'border-transparent text-muted-foreground hover:text-foreground'
                    }`}
                >
                    🌍 Markets & Locations
                </button>
                <button
                    onClick={() => setActiveTab('property')}
                    className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                        activeTab === 'property' 
                            ? 'border-primary text-primary' 
                            : 'border-transparent text-muted-foreground hover:text-foreground'
                    }`}
                >
                    🏠 Property & Deals
                </button>
                <button
                    onClick={() => setActiveTab('declines')}
                    className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                        activeTab === 'declines' 
                            ? 'border-primary text-primary' 
                            : 'border-transparent text-muted-foreground hover:text-foreground'
                    }`}
                >
                    🚫 Decline Reasons
                </button>
                <button
                    onClick={() => setActiveTab('sources')}
                    className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                        activeTab === 'sources' 
                            ? 'border-primary text-primary' 
                            : 'border-transparent text-muted-foreground hover:text-foreground'
                    }`}
                >
                    👥 Sources & Languages
                </button>
            </div>

            {/* Tab Content */}
            <div className="min-h-[300px]">
                {activeTab === 'markets' && customFields && (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        <div>
                            <h4 className="font-semibold mb-3">Markets</h4>
                            {customFields.market && customFields.market.length > 0 ? (
                                <div className="space-y-2">
                                    {customFields.market.slice(0, 10).map((item: any, idx: number) => (
                                        <div key={idx} className="flex justify-between items-center py-2 px-3 bg-secondary/50 rounded">
                                            <span className="text-sm">{item.market}</span>
                                            <span className="text-sm font-medium">{item.count} leads ({item.conversionRate?.toFixed(1)}%)</span>
                                        </div>
                                    ))}
                                </div>
                            ) : (
                                <p className="text-muted-foreground text-sm">No market data</p>
                            )}
                        </div>
                        <div>
                            <h4 className="font-semibold mb-3">Request Locations</h4>
                            {customFields.requestLocation && customFields.requestLocation.length > 0 ? (
                                <div className="space-y-2">
                                    {customFields.requestLocation.slice(0, 10).map((item: any, idx: number) => (
                                        <div key={idx} className="flex justify-between items-center py-2 px-3 bg-secondary/50 rounded">
                                            <span className="text-sm">{item.location}</span>
                                            <span className="text-sm font-medium">{item.count} leads</span>
                                        </div>
                                    ))}
                                </div>
                            ) : (
                                <p className="text-muted-foreground text-sm">No location data</p>
                            )}
                        </div>
                    </div>
                )}

                {activeTab === 'property' && customFields && (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        <div>
                            <h4 className="font-semibold mb-3">Property Types</h4>
                            {customFields.propertyType && customFields.propertyType.length > 0 ? (
                                <ResponsiveContainer width="100%" height={300}>
                                    <BarChart data={customFields.propertyType} layout="vertical">
                                        <CartesianGrid strokeDasharray="3 3" />
                                        <XAxis type="number" />
                                        <YAxis dataKey="type" type="category" width={100} />
                                        <Tooltip />
                                        <Bar dataKey="count" fill="#10b981" name="Count" />
                                    </BarChart>
                                </ResponsiveContainer>
                            ) : (
                                <p className="text-muted-foreground text-sm">No property type data</p>
                            )}
                        </div>
                        <div>
                            <h4 className="font-semibold mb-3">Deal Types</h4>
                            {customFields.dealType && customFields.dealType.length > 0 ? (
                                <div className="space-y-2">
                                    {customFields.dealType.map((item: any, idx: number) => (
                                        <div key={idx} className="flex justify-between items-center py-2 px-3 bg-secondary/50 rounded">
                                            <span className="text-sm">{item.type}</span>
                                            <span className="text-sm font-medium">{item.count}</span>
                                        </div>
                                    ))}
                                </div>
                            ) : (
                                <p className="text-muted-foreground text-sm">No deal type data</p>
                            )}
                        </div>
                    </div>
                )}

                {activeTab === 'declines' && funnel && (
                    <div className="overflow-x-auto">
                        <table className="w-full">
                            <thead>
                                <tr className="border-b border-border">
                                    <th className="text-left py-3 px-4 font-medium text-muted-foreground">Reason</th>
                                    <th className="text-right py-3 px-4 font-medium text-muted-foreground">Count</th>
                                    <th className="text-right py-3 px-4 font-medium text-muted-foreground">Impact</th>
                                </tr>
                            </thead>
                            <tbody>
                                {funnel.declineReasons && funnel.declineReasons.length > 0 ? (
                                    funnel.declineReasons.map((item: any, idx: number) => (
                                        <tr key={idx} className="border-b border-border hover:bg-secondary/50">
                                            <td className="py-3 px-4">{item.reason}</td>
                                            <td className="text-right py-3 px-4">{item.count}</td>
                                            <td className="text-right py-3 px-4">
                                                <span className="px-2 py-1 bg-red-100 text-red-800 rounded text-sm">
                                                    {item.count}
                                                </span>
                                            </td>
                                        </tr>
                                    ))
                                ) : (
                                    <tr>
                                        <td colSpan={3} className="text-center py-6 text-muted-foreground">
                                            No decline reasons data
                                        </td>
                                    </tr>
                                )}
                            </tbody>
                        </table>
                    </div>
                )}

                {activeTab === 'sources' && customFields && (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        <div>
                            <h4 className="font-semibold mb-3">Top Sources</h4>
                            {customFields.leadSource && customFields.leadSource.length > 0 ? (
                                <div className="space-y-2">
                                    {customFields.leadSource.slice(0, 10).map((item: any, idx: number) => (
                                        <div key={idx} className="flex justify-between items-center py-2 px-3 bg-secondary/50 rounded">
                                            <span className="text-sm">{item.source}</span>
                                            <span className="text-sm font-medium">{item.count}</span>
                                        </div>
                                    ))}
                                </div>
                            ) : (
                                <p className="text-muted-foreground text-sm">No source data</p>
                            )}
                        </div>
                        <div>
                            <h4 className="font-semibold mb-3">Languages</h4>
                            {customFields.language && customFields.language.length > 0 ? (
                                <ResponsiveContainer width="100%" height={300}>
                                    <PieChart>
                                        <Pie
                                            data={customFields.language}
                                            cx="50%"
                                            cy="50%"
                                            innerRadius={60}
                                            outerRadius={80}
                                            fill="#8884d8"
                                            dataKey="count"
                                            nameKey="language"
                                        >
                                            {customFields.language.map((entry: any, index: number) => (
                                                <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                                            ))}
                                        </Pie>
                                        <Tooltip />
                                        <Legend />
                                    </PieChart>
                                </ResponsiveContainer>
                            ) : (
                                <p className="text-muted-foreground text-sm">No language data</p>
                            )}
                        </div>
                    </div>
                )}
            </div>
        </div>
    );

    return (
        <div className="events-dashboard space-y-6">
            {loading && (
                <div className="fixed inset-0 bg-background/50 backdrop-blur-sm z-50 flex items-center justify-center">
                    <div className="bg-card p-4 rounded-lg shadow-lg flex items-center gap-3">
                        <div className="h-6 w-6 border-2 border-primary border-t-transparent rounded-full animate-spin"></div>
                        <span className="font-medium">Loading events...</span>
                    </div>
                </div>
            )}
            {renderOverviewCards()}
            {renderTimeline()}
            {renderEventTypes()}
            {renderDetailedAnalysis()}
        </div>
    );
};

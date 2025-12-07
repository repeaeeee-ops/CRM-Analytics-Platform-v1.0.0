import React from 'react';
import { ExtendedSummary } from '@/types';

interface SourcesTableProps {
    sources: ExtendedSummary['leadSources'];
}

export function SourcesTable({ sources }: SourcesTableProps) {
    return (
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
            <div className="px-6 py-4 border-b border-gray-100">
                <h3 className="text-lg font-semibold text-gray-800">Lead Sources</h3>
            </div>
            <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                    <thead className="bg-gray-50 text-gray-500 font-medium">
                        <tr>
                            <th className="px-6 py-3">Source</th>
                            <th className="px-6 py-3 text-right">Leads</th>
                            <th className="px-6 py-3 text-right">Conversion</th>
                        </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                        {sources.map((source) => (
                            <tr key={source.source} className="hover:bg-gray-50 transition-colors">
                                <td className="px-6 py-4 font-medium text-gray-900">{source.source}</td>
                                <td className="px-6 py-4 text-right text-gray-600">{source.count}</td>
                                <td className="px-6 py-4 text-right text-gray-600">{source.conversion}%</td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
        </div>
    );
}

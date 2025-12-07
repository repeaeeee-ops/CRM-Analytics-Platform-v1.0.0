import React from 'react';
import { TopManager } from '@/types';

interface ManagersTableProps {
    managers: TopManager[];
}

export function ManagersTable({ managers }: ManagersTableProps) {
    return (
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
            <div className="px-6 py-4 border-b border-gray-100">
                <h3 className="text-lg font-semibold text-gray-800">Top Managers</h3>
            </div>
            <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                    <thead className="bg-gray-50 text-gray-500 font-medium">
                        <tr>
                            <th className="px-6 py-3">Manager</th>
                            <th className="px-6 py-3 text-right">Revenue</th>
                            <th className="px-6 py-3 text-right">Deals</th>
                        </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                        {managers.map((manager) => (
                            <tr key={manager.id} className="hover:bg-gray-50 transition-colors">
                                <td className="px-6 py-4 flex items-center gap-3">
                                    <div className="w-8 h-8 rounded-full bg-indigo-100 text-indigo-600 flex items-center justify-center text-xs font-bold">
                                        {manager.avatar}
                                    </div>
                                    <span className="font-medium text-gray-900">{manager.name}</span>
                                </td>
                                <td className="px-6 py-4 text-right text-gray-600">${manager.revenue.toLocaleString()}</td>
                                <td className="px-6 py-4 text-right text-gray-600">{manager.deals}</td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
        </div>
    );
}

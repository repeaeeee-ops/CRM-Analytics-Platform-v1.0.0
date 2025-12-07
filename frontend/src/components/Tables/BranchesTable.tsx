import React from 'react';
import { Branch } from '@/types';

interface BranchesTableProps {
    branches: Branch[];
}

export function BranchesTable({ branches }: BranchesTableProps) {
    return (
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
            <div className="px-6 py-4 border-b border-gray-100">
                <h3 className="text-lg font-semibold text-gray-800">Branches Performance</h3>
            </div>
            <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                    <thead className="bg-gray-50 text-gray-500 font-medium">
                        <tr>
                            <th className="px-6 py-3">Branch Name</th>
                            <th className="px-6 py-3 text-right">Revenue</th>
                            <th className="px-6 py-3 text-right">Deals</th>
                        </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                        {branches.map((branch) => (
                            <tr key={branch.id} className="hover:bg-gray-50 transition-colors">
                                <td className="px-6 py-4 font-medium text-gray-900">{branch.name}</td>
                                <td className="px-6 py-4 text-right text-gray-600">${branch.revenue.toLocaleString()}</td>
                                <td className="px-6 py-4 text-right text-gray-600">{branch.dealsCount}</td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
        </div>
    );
}

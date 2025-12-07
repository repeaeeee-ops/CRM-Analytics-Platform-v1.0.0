import React from 'react';
import { Calendar, Filter, User, Building2, Briefcase } from 'lucide-react';
import { cn } from '@/lib/utils';

interface FilterBarProps {
    className?: string;
}

export function FilterBar({ className }: FilterBarProps) {
    return (
        <div className={cn("bg-white p-4 rounded-xl shadow-sm border border-gray-100 flex flex-wrap gap-4 items-center justify-between", className)}>
            <div className="flex items-center gap-2 text-gray-800 font-semibold text-lg">
                <Filter className="w-5 h-5 text-primary" />
                <span>Filters</span>
            </div>

            <div className="flex flex-wrap gap-3 items-center">
                {/* Period Filter */}
                <div className="relative group">
                    <div className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400">
                        <Calendar className="w-4 h-4" />
                    </div>
                    <select className="pl-9 pr-4 py-2 bg-gray-50 border border-gray-200 rounded-lg text-sm font-medium text-gray-700 focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all appearance-none cursor-pointer hover:bg-gray-100">
                        <option>This Month</option>
                        <option>Last Month</option>
                        <option>This Quarter</option>
                        <option>This Year</option>
                    </select>
                </div>

                {/* Branch Filter */}
                <div className="relative group">
                    <div className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400">
                        <Building2 className="w-4 h-4" />
                    </div>
                    <select className="pl-9 pr-4 py-2 bg-gray-50 border border-gray-200 rounded-lg text-sm font-medium text-gray-700 focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all appearance-none cursor-pointer hover:bg-gray-100">
                        <option>All Branches</option>
                        <option>Downtown</option>
                        <option>West Side</option>
                        <option>North Hills</option>
                    </select>
                </div>

                {/* Manager Filter */}
                <div className="relative group">
                    <div className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400">
                        <User className="w-4 h-4" />
                    </div>
                    <select className="pl-9 pr-4 py-2 bg-gray-50 border border-gray-200 rounded-lg text-sm font-medium text-gray-700 focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all appearance-none cursor-pointer hover:bg-gray-100">
                        <option>All Managers</option>
                        <option>Sarah Wilson</option>
                        <option>Mike Brown</option>
                        <option>Jessica Davis</option>
                        <option>Alex Johnson</option>
                    </select>
                </div>

                {/* Deal Type Filter */}
                <div className="relative group">
                    <div className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400">
                        <Briefcase className="w-4 h-4" />
                    </div>
                    <select className="pl-9 pr-4 py-2 bg-gray-50 border border-gray-200 rounded-lg text-sm font-medium text-gray-700 focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all appearance-none cursor-pointer hover:bg-gray-100">
                        <option>All Deal Types</option>
                        <option>Sale</option>
                        <option>Rent</option>
                        <option>Lease</option>
                    </select>
                </div>
            </div>
        </div>
    );
}

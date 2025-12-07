import React from 'react';
import { FunnelStage } from '@/types';

interface FunnelChartProps {
    data: FunnelStage[];
}

export function FunnelChart({ data }: FunnelChartProps) {
    const maxValue = Math.max(...data.map(d => d.value));

    return (
        <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 h-full">
            <h3 className="text-lg font-semibold text-gray-800 mb-6">Sales Funnel</h3>
            <div className="flex flex-col gap-4 justify-center h-[300px]">
                {data.map((stage, index) => {
                    const widthPercentage = (stage.value / maxValue) * 100;

                    return (
                        <div key={stage.name} className="relative group">
                            <div className="flex items-center justify-between text-sm mb-1">
                                <span className="font-medium text-gray-700">{stage.name}</span>
                                <span className="font-bold text-gray-900">{stage.value.toLocaleString()}</span>
                            </div>
                            <div className="w-full bg-gray-100 rounded-full h-3 overflow-hidden">
                                <div
                                    className="h-full rounded-full transition-all duration-500 ease-out"
                                    style={{
                                        width: `${widthPercentage}%`,
                                        backgroundColor: stage.fill
                                    }}
                                />
                            </div>
                            {/* Optional: Show conversion rate to next step? */}
                            {index < data.length - 1 && (
                                <div className="absolute right-0 -bottom-3 text-[10px] text-gray-400 hidden group-hover:block">
                                    {Math.round((data[index + 1].value / stage.value) * 100)}% conversion
                                </div>
                            )}
                        </div>
                    );
                })}
            </div>
        </div>
    );
}

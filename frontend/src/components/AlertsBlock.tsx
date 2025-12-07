import React from 'react';
import { AlertTriangle, AlertCircle, Info, Bell } from 'lucide-react';
import { Alert } from '@/types';
import { cn } from '@/lib/utils';

interface AlertsBlockProps {
    alerts: Alert[];
}

export function AlertsBlock({ alerts }: AlertsBlockProps) {
    const getIcon = (type: Alert['type']) => {
        switch (type) {
            case 'danger': return AlertCircle;
            case 'warning': return AlertTriangle;
            case 'info': return Info;
            default: return Info;
        }
    };

    const getStyles = (type: Alert['type']) => {
        switch (type) {
            case 'danger': return 'bg-red-50 text-red-700 border-red-100';
            case 'warning': return 'bg-amber-50 text-amber-700 border-amber-100';
            case 'info': return 'bg-blue-50 text-blue-700 border-blue-100';
            default: return 'bg-gray-50 text-gray-700 border-gray-100';
        }
    };

    return (
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden h-full">
            <div className="px-6 py-4 border-b border-gray-100 flex items-center gap-2">
                <Bell className="w-5 h-5 text-gray-500" />
                <h3 className="text-lg font-semibold text-gray-800">Alerts & Notifications</h3>
            </div>
            <div className="p-4 space-y-3">
                {alerts.map((alert) => {
                    const Icon = getIcon(alert.type);
                    return (
                        <div key={alert.id} className={cn("p-4 rounded-lg border flex items-start gap-3", getStyles(alert.type))}>
                            <Icon className="w-5 h-5 shrink-0 mt-0.5" />
                            <div>
                                <p className="text-sm font-medium">{alert.message}</p>
                                <p className="text-xs opacity-80 mt-1">{alert.timestamp}</p>
                            </div>
                        </div>
                    );
                })}
                {alerts.length === 0 && (
                    <div className="text-center py-8 text-gray-400">
                        No active alerts
                    </div>
                )}
            </div>
        </div>
    );
}

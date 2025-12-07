import React from 'react';
import {
    TrendingUp,
    TrendingDown,
    Minus,
    DollarSign,
    Users,
    Briefcase,
    Percent,
    Activity,
    Clock,
    Target
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { KPI } from '@/types';

interface KPICardProps {
    kpi: KPI;
    className?: string;
    index?: number;
}

const getIconForLabel = (label: string) => {
    const l = label.toLowerCase();
    if (l.includes('revenue') || l.includes('profit') || l.includes('check') || l.includes('cost')) return DollarSign;
    if (l.includes('deal') || l.includes('lead')) return Briefcase;
    if (l.includes('conversion')) return Target;
    if (l.includes('time')) return Clock;
    if (l.includes('user') || l.includes('manager')) return Users;
    if (l.includes('rate') || l.includes('percent')) return Percent;
    return Activity;
};

const getColorTheme = (label: string) => {
    const l = label.toLowerCase();
    if (l.includes('revenue')) return 'from-indigo-500/10 to-indigo-500/5 text-indigo-600 border-indigo-100';
    if (l.includes('profit')) return 'from-emerald-500/10 to-emerald-500/5 text-emerald-600 border-emerald-100';
    if (l.includes('deal')) return 'from-blue-500/10 to-blue-500/5 text-blue-600 border-blue-100';
    if (l.includes('conversion')) return 'from-violet-500/10 to-violet-500/5 text-violet-600 border-violet-100';
    if (l.includes('time')) return 'from-amber-500/10 to-amber-500/5 text-amber-600 border-amber-100';
    return 'from-slate-500/10 to-slate-500/5 text-slate-600 border-slate-100';
};

export function KPICard({ kpi, className, index = 0 }: KPICardProps) {
    // Determine trend direction and sentiment
    const isTimeMetric = kpi.label.toLowerCase().includes('time');
    // For time, negative change is usually good (faster)
    const isPositiveSentiment = isTimeMetric ? kpi.change <= 0 : kpi.change >= 0;

    const TrendIcon = kpi.change > 0 ? TrendingUp : (kpi.change < 0 ? TrendingDown : Minus);
    const Icon = getIconForLabel(kpi.label);
    const themeClass = getColorTheme(kpi.label);

    const trendColor = isPositiveSentiment
        ? 'text-emerald-600 bg-emerald-50 border-emerald-100'
        : 'text-rose-600 bg-rose-50 border-rose-100';

    return (
        <div
            className={cn(
                "group relative overflow-hidden bg-white p-6 rounded-2xl border border-slate-100",
                "hover:shadow-lg hover:border-slate-200 transition-all duration-300 ease-out",
                "flex flex-col justify-between",
                className
            )}
            style={{ animationDelay: `${index * 50}ms` }}
        >
            {/* Background Gradient Effect */}
            <div className={cn(
                "absolute top-0 right-0 w-32 h-32 bg-gradient-to-br rounded-full blur-3xl opacity-0 group-hover:opacity-100 transition-opacity duration-500 -mr-10 -mt-10",
                themeClass.split(' ')[0] // Extract gradient from theme
            )} />

            <div className="flex justify-between items-start relative z-10">
                <div className={cn("p-2.5 rounded-xl bg-slate-50 group-hover:bg-white group-hover:shadow-sm transition-all duration-300", themeClass)}>
                    <Icon className="w-5 h-5" />
                </div>

                <div className={cn(
                    "flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold border",
                    trendColor
                )}>
                    <TrendIcon className="w-3.5 h-3.5" />
                    <span>{Math.abs(kpi.change)}%</span>
                </div>
            </div>

            <div className="mt-5 relative z-10">
                <h3 className="text-sm font-medium text-slate-500 mb-1">{kpi.label}</h3>
                <div className="flex items-baseline gap-1">
                    <span className="text-2xl font-bold text-slate-900 tracking-tight">
                        {kpi.prefix}{typeof kpi.value === 'number' ? kpi.value.toLocaleString() : kpi.value}{kpi.suffix}
                    </span>
                </div>
                <p className="text-xs text-slate-400 mt-2 flex items-center gap-1">
                    <span className="w-1 h-1 rounded-full bg-slate-300" />
                    vs last period
                </p>
            </div>
        </div>
    );
}

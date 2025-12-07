export interface Branch {
    id: string | number;
    name: string;
    revenue: number;
    dealsCount: number;
    conversionRate?: number;
}

export interface KPI {
    label: string;
    value: string | number;
    change: number; // percentage
    trend: 'up' | 'down' | 'neutral';
    prefix?: string;
    suffix?: string;
}

export interface ChartData {
    name: string;
    value: number;
    [key: string]: any;
}

export interface FunnelStage {
    name: string;
    value: number;
    fill: string;
}

export interface Alert {
    id: string;
    type: 'warning' | 'danger' | 'info';
    message: string;
    timestamp: string;
}

export interface LeadSource {
    name: string;
    value: number;
    color: string;
}

export interface TopManager {
    id: string;
    name: string;
    revenue: number;
    deals: number;
    avatar: string;
}

export interface SummaryResponse {
    period?: {
        start: string;
        end: string;
    };
    totalRevenue: number;
    expectedProfit: number;
    totalDeals: number;
    conversionRate: number;
    avgCheck: number;
    avgTimeToCloseDays: number;
    branches: Branch[];
    funnel: FunnelStage[];
    topManagers: TopManager[];
    leadSources: LeadSource[];
    alerts: any[]; // Backend returns generic objects, mapped to Alert on frontend
    revenueHistory: MonthlyRevenueItem[];
}

export interface ExtendedSummary extends Omit<SummaryResponse, 'leadSources' | 'alerts' | 'revenueHistory'> {
    kpis: KPI[];
    revenueHistory: ChartData[];
    dealsHistory: ChartData[];
    conversionHistory: ChartData[];
    alerts: Alert[]; // Typed alerts
    leadSources: {
        source: string;
        count: number;
        conversion: number;
    }[];
}

export interface MonthlyRevenueItem {
    month: string;
    totalRevenue: number;
    expectedProfit: number;
    dealsCount: number;
}

export interface EventsAnalytics {
    period: {
        start: string;
        end: string;
    };
    eventsByType: {
        type: string;
        count: number;
    }[];
    declineReasons: {
        reason: string;
        count: number;
    }[];
    funnel: {
        total_leads: number;
        qualified: number;
        meeting: number;
        deposit: number;
    };
    markets: {
        market: string;
        count: number;
    }[];
    propertyTypes: {
        type: string;
        count: number;
    }[];
}

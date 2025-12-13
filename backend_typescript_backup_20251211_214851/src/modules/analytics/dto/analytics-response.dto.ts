export class AnalyticsResponseDto {
    totalRevenue: number;
    expectedProfit: number;
    totalDeals: number;
    conversionRate: number;
    avgCheck: number;
    avgTimeToCloseDays: number;
    branches: BranchDto[];
    funnel: FunnelStageDto[];
    topManagers: ManagerDto[];
    leadSources: LeadSourceDto[];
    alerts: AlertDto[];
    revenueHistory: RevenueHistoryDto[];
}

export class BranchDto {
    id: number;
    name: string;
    revenue: number;
    dealsCount: number;
    conversionRate: number;
}

export class FunnelStageDto {
    name: string;
    value: number;
    fill: string;
}

export class ManagerDto {
    id: string;
    name: string;
    revenue: number;
    deals: number;
    avatar: string;
}

export class LeadSourceDto {
    name: string;
    value: number;
    color: string;
}

export class AlertDto {
    id: number;
    type: 'info' | 'warning' | 'success' | 'error';
    message: string;
    description: string;
}

export class RevenueHistoryDto {
    month: string;
    totalRevenue: number;
    expectedProfit: number;
    dealsCount: number;
}
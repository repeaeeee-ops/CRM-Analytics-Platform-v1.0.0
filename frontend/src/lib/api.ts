import { SummaryResponse, MonthlyRevenueItem } from '../types';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:3000';

export interface SummaryParams {
    startDate?: string;
    endDate?: string;
}

// Existing functions
export async function fetchSummary(params?: SummaryParams): Promise<SummaryResponse> {
    const query = new URLSearchParams();
    if (params?.startDate) query.append('startDate', params.startDate);
    if (params?.endDate) query.append('endDate', params.endDate);

    const res = await fetch(`${API_URL}/analytics/summary?${query.toString()}`);
    if (!res.ok) throw new Error('Failed to fetch summary');
    return res.json();
}

export async function fetchMonthlyRevenue(params?: SummaryParams): Promise<MonthlyRevenueItem[]> {
    const query = new URLSearchParams();
    if (params?.startDate) query.append('startDate', params.startDate);
    if (params?.endDate) query.append('endDate', params.endDate);

    const res = await fetch(`${API_URL}/analytics/revenue/monthly?${query.toString()}`);
    if (!res.ok) throw new Error('Failed to fetch monthly revenue');
    return res.json();
}

export function getReportUrl(params?: SummaryParams): string {
    const query = new URLSearchParams();
    if (params?.startDate) query.append('startDate', params.startDate);
    if (params?.endDate) query.append('endDate', params.endDate);

    return `${API_URL}/reports/summary?${query.toString()}`;
}

// ========== NEW FUNCTIONS FOR EVENTS ANALYTICS ==========

export interface EventsParams extends SummaryParams {
    eventType?: string;
    leadId?: number;
    responsible?: string;
    market?: string;
    source?: string;
    limit?: number;
    offset?: number;
}

/**
 * Get events from AmoEvents
 */
export async function fetchEvents(params?: EventsParams): Promise<any> {
    const query = new URLSearchParams();

    if (params?.startDate) query.append('startDate', params.startDate);
    if (params?.endDate) query.append('endDate', params.endDate);
    if (params?.eventType) query.append('eventType', params.eventType);
    if (params?.leadId) query.append('leadId', params.leadId.toString());
    if (params?.responsible) query.append('responsible', params.responsible);
    if (params?.market) query.append('market', params.market);
    if (params?.source) query.append('source', params.source);
    if (params?.limit) query.append('limit', params.limit.toString());
    if (params?.offset) query.append('offset', params.offset.toString());

    const res = await fetch(`${API_URL}/amo-events?${query.toString()}`);
    if (!res.ok) throw new Error('Failed to fetch events');
    return res.json();
}

/**
 * Get lead timeline
 */
export async function fetchLeadTimeline(leadId: number): Promise<any> {
    const res = await fetch(`${API_URL}/amo-events/lead/${leadId}`);
    if (!res.ok) throw new Error('Failed to fetch lead timeline');
    return res.json();
}

/**
 * Get company analytics
 */
export async function fetchCompanyAnalytics(params?: SummaryParams): Promise<any> {
    const query = new URLSearchParams();
    if (params?.startDate) query.append('startDate', params.startDate);
    if (params?.endDate) query.append('endDate', params.endDate);

    const res = await fetch(`${API_URL}/company-analytics/overview?${query.toString()}`);
    if (!res.ok) throw new Error('Failed to fetch company analytics');
    return res.json();
}

/**
 * Get sources analytics
 */
export async function fetchSourcesAnalytics(params?: SummaryParams): Promise<any> {
    const query = new URLSearchParams();
    if (params?.startDate) query.append('startDate', params.startDate);
    if (params?.endDate) query.append('endDate', params.endDate);

    const res = await fetch(`${API_URL}/company-analytics/sources?${query.toString()}`);
    if (!res.ok) throw new Error('Failed to fetch sources analytics');
    return res.json();
}

/**
 * Get managers analytics
 */
export async function fetchManagersAnalytics(params?: SummaryParams): Promise<any> {
    const query = new URLSearchParams();
    if (params?.startDate) query.append('startDate', params.startDate);
    if (params?.endDate) query.append('endDate', params.endDate);

    const res = await fetch(`${API_URL}/company-analytics/managers?${query.toString()}`);
    if (!res.ok) throw new Error('Failed to fetch managers analytics');
    return res.json();
}

/**
 * Get events analytics (NEW)
 */
export async function fetchEventsAnalytics(params?: SummaryParams): Promise<any> {
    const query = new URLSearchParams();
    if (params?.startDate) query.append('startDate', params.startDate);
    if (params?.endDate) query.append('endDate', params.endDate);

    const res = await fetch(`${API_URL}/amo-events/analytics?${query.toString()}`);
    if (!res.ok) throw new Error('Failed to fetch events analytics');
    return res.json();
}

/**
 * Sync recent events
 */
export async function syncRecentEvents(): Promise<any> {
    const res = await fetch(`${API_URL}/amo-events/sync/recent`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
    });
    if (!res.ok) throw new Error('Failed to sync events');
    return res.json();
}

/**
 * Sync events for period
 */
export async function syncEventsForPeriod(startDate: string, endDate: string): Promise<any> {
    const res = await fetch(`${API_URL}/amo-events/sync`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ startDate, endDate }),
    });
    if (!res.ok) throw new Error('Failed to sync events');
    return res.json();
}

// Default export for generic API calls
const api = {
    get: async (url: string, config?: { params?: Record<string, string> }) => {
        const query = new URLSearchParams(config?.params);
        const fullUrl = `${API_URL}${url}${query.toString() ? `?${query.toString()}` : ''}`;

        const res = await fetch(fullUrl);
        if (!res.ok) {
            throw new Error(`API call failed: ${res.statusText}`);
        }
        const data = await res.json();
        return { data };
    }
};

export default api;
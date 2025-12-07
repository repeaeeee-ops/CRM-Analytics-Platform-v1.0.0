import { Injectable, Logger } from '@nestjs/common';
import { PrismaService } from '../../shared/prisma/prisma.service';

@Injectable()
export class CompanyAnalyticsService {
    private readonly logger = new Logger(CompanyAnalyticsService.name);

    constructor(private readonly prisma: PrismaService) { }

    /**
     * Get company overview from events
     */
    async getCompanyOverview(startDate: Date, endDate: Date) {
        try {
            const events = await this.prisma.amoEvent.findMany({
                where: {
                    dateCreated: {
                        gte: startDate,
                        lte: endDate,
                    },
                },
            });

            const leadIds = [...new Set(events.map(e => e.leadId).filter(Boolean) as number[])];
            const newLeads = events.filter(e => e.leadNewLead).length;
            const qualifiedLeads = events.filter(e => e.leadQualified && e.leadQualified > 0).length;
            const meetings = events.filter(e => e.leadMeetingIsScheduled && e.leadMeetingIsScheduled > 0).length;
            const deposits = events.filter(e => e.leadDeposit && e.leadDeposit > 0).length;
            const totalCommission = events.reduce((sum, e) => sum + (e.commission ? Number(e.commission) : 0), 0);

            // Calculate averages
            const totalLeads = leadIds.length;
            const revenuePerLead = totalLeads > 0 ? totalCommission / totalLeads : 0;
            const revenuePerQualified = qualifiedLeads > 0 ? totalCommission / qualifiedLeads : 0;
            const revenuePerDeposit = deposits > 0 ? totalCommission / deposits : 0;

            // Calculate speed averages
            const eventsWithSpeed = events.filter(e => e.leadFirstCallSpeed || e.leadFirstMessageSpeed);
            const totalSpeed = eventsWithSpeed.reduce((sum, e) => sum + (e.leadFirstCallSpeed || e.leadFirstMessageSpeed || 0), 0);
            const avgSpeedSeconds = eventsWithSpeed.length > 0 ? totalSpeed / eventsWithSpeed.length : 0;

            return {
                period: { startDate, endDate },
                totals: {
                    leads: totalLeads,
                    newLeads,
                    qualifiedLeads,
                    meetingsScheduled: meetings,
                    deposits,
                    revenue: totalCommission,
                },
                averages: {
                    revenuePerLead,
                    revenuePerQualified,
                    revenuePerDeposit,
                    firstCallSpeed: avgSpeedSeconds,
                    firstMessageSpeed: avgSpeedSeconds,
                },
                conversions: {
                    leadToQualified: totalLeads > 0 ? (qualifiedLeads / totalLeads) * 100 : 0,
                    qualifiedToMeeting: qualifiedLeads > 0 ? (meetings / qualifiedLeads) * 100 : 0,
                    meetingToDeposit: meetings > 0 ? (deposits / meetings) * 100 : 0,
                    depositToPayment: 0,
                },
            };
        } catch (error) {
            this.logger.error('Error getting company overview:', error);
            throw error;
        }
    }

    /**
     * Get sources analytics
     */
    async getSourcesAnalytics(startDate: Date, endDate: Date) {
        try {
            const events = await this.prisma.amoEvent.findMany({
                where: {
                    dateCreated: {
                        gte: startDate,
                        lte: endDate,
                    },
                    leadLeadSource: {
                        not: null,
                    },
                },
                select: {
                    leadLeadSource: true,
                    leadId: true,
                    commission: true,
                    leadQualified: true,
                    leadUtmSource: true,
                    leadUtmMedium: true,
                    leadUtmCampaign: true,
                    leadUtmTerm: true,
                    leadUtmContent: true,
                },
            });

            const sourcesMap = new Map<string, { count: number; commission: number }>();
            const utmMap = {
                utm_source: new Map<string, { count: number; commission: number; qualified: number }>(),
                utm_medium: new Map<string, { count: number; commission: number; qualified: number }>(),
                utm_campaign: new Map<string, { count: number; commission: number; qualified: number }>(),
                utm_term: new Map<string, { count: number; commission: number; qualified: number }>(),
                utm_content: new Map<string, { count: number; commission: number; qualified: number }>(),
            };

            events.forEach(event => {
                // Sources
                const source = event.leadLeadSource || 'Unknown';
                const current = sourcesMap.get(source) || { count: 0, commission: 0 };
                current.count++;
                if (event.commission) {
                    current.commission += Number(event.commission);
                }
                sourcesMap.set(source, current);

                // UTMs
                const utmFields = ['leadUtmSource', 'leadUtmMedium', 'leadUtmCampaign', 'leadUtmTerm', 'leadUtmContent'] as const;

                utmFields.forEach(field => {
                    const key = field.replace('lead_', '') as keyof typeof utmMap;
                    const value = event[field];
                    if (value) {
                        const currentUtm = utmMap[key].get(value) || { count: 0, commission: 0, qualified: 0 };
                        currentUtm.count++;
                        if (event.commission) currentUtm.commission += Number(event.commission);
                        if (event.leadQualified) currentUtm.qualified++;
                        utmMap[key].set(value, currentUtm);
                    }
                });
            });

            const utmAnalytics: any = {};
            Object.entries(utmMap).forEach(([key, map]) => {
                utmAnalytics[key] = Array.from(map.entries()).map(([value, data]) => ({
                    value,
                    leadCount: data.count,
                    commission: data.commission,
                    conversionRate: data.count > 0 ? (data.qualified / data.count) * 100 : 0,
                })).sort((a, b) => b.leadCount - a.leadCount);
            });

            return {
                period: { startDate, endDate },
                sources: Array.from(sourcesMap.entries()).map(([source, data]) => ({
                    source,
                    leadCount: data.count,
                    commission: data.commission,
                    conversionRate: 0, // Calculated in frontend or need to add qualified count here too
                })),
                utmAnalytics,
            };
        } catch (error) {
            this.logger.error('Error getting sources analytics:', error);
            throw error;
        }
    }

    /**
     * Get managers analytics
     */
    async getManagersAnalytics(startDate: Date, endDate: Date) {
        try {
            const events = await this.prisma.amoEvent.findMany({
                where: {
                    dateCreated: {
                        gte: startDate,
                        lte: endDate,
                    },
                    leadResponsibleUserName: {
                        not: null,
                    },
                },
                select: {
                    leadResponsibleUserName: true,
                    leadId: true,
                    commission: true,
                },
            });

            const managersMap = new Map<string, { count: number; commission: number }>();

            events.forEach(event => {
                const manager = event.leadResponsibleUserName || 'Unknown';
                const current = managersMap.get(manager) || { count: 0, commission: 0 };
                current.count++;
                if (event.commission) {
                    current.commission += Number(event.commission);
                }
                managersMap.set(manager, current);
            });

            return {
                period: { startDate, endDate },
                managers: Array.from(managersMap.entries()).map(([manager, data]) => ({
                    manager,
                    metrics: {
                        leadCount: data.count,
                        commission: data.commission,
                    },
                })),
            };
        } catch (error) {
            this.logger.error('Error getting managers analytics:', error);
            throw error;
        }
    }

    /**
     * Get markets analytics
     */
    async getMarketsAnalytics(startDate: Date, endDate: Date) {
        try {
            const events = await this.prisma.amoEvent.findMany({
                where: {
                    dateCreated: {
                        gte: startDate,
                        lte: endDate,
                    },
                    leadMarketRequest: {
                        not: null,
                    },
                },
                select: {
                    leadMarketRequest: true,
                    leadPropertyType: true,
                    leadId: true,
                    commission: true,
                    leadQualified: true,
                },
            });

            // Group by market
            const marketsMap = new Map<string, { count: number; commission: number; qualified: number }>();
            const propertyTypesMap = new Map<string, { count: number; commission: number }>();

            events.forEach(event => {
                // Market stats
                const market = event.leadMarketRequest || 'Unknown';
                const currentMarket = marketsMap.get(market) || { count: 0, commission: 0, qualified: 0 };
                currentMarket.count++;
                if (event.commission) currentMarket.commission += Number(event.commission);
                if (event.leadQualified) currentMarket.qualified++;
                marketsMap.set(market, currentMarket);

                // Property type stats
                if (event.leadPropertyType) {
                    const type = event.leadPropertyType;
                    const currentType = propertyTypesMap.get(type) || { count: 0, commission: 0 };
                    currentType.count++;
                    if (event.commission) currentType.commission += Number(event.commission);
                    propertyTypesMap.set(type, currentType);
                }
            });

            return {
                period: { startDate, endDate },
                markets: Array.from(marketsMap.entries()).map(([market, data]) => ({
                    market,
                    leadCount: data.count,
                    commission: data.commission,
                    conversionRate: data.count > 0 ? (data.qualified / data.count) * 100 : 0,
                })),
                propertyTypes: Array.from(propertyTypesMap.entries()).map(([type, data]) => ({
                    propertyType: type,
                    leadCount: data.count,
                    commission: data.commission,
                })),
            };
        } catch (error) {
            this.logger.error('Error getting markets analytics:', error);
            throw error;
        }
    }

    /**
     * Get funnel analytics
     */
    async getFunnelAnalytics(startDate: Date, endDate: Date) {
        try {
            const events = await this.prisma.amoEvent.findMany({
                where: {
                    dateCreated: {
                        gte: startDate,
                        lte: endDate,
                    },
                },
                select: {
                    leadDeclineReason: true,
                    leadQualityControl: true,
                    leadFirstCallSpeed: true,
                    leadFirstMessageSpeed: true,
                    leadQualified: true,
                    leadDeposit: true,
                    commission: true,
                    leadId: true,
                },
            });

            // Decline reasons
            const declineReasonsMap = new Map<string, Set<number>>();
            events.forEach(e => {
                if (e.leadDeclineReason) {
                    if (!declineReasonsMap.has(e.leadDeclineReason)) {
                        declineReasonsMap.set(e.leadDeclineReason, new Set());
                    }
                    if (e.leadId) declineReasonsMap.get(e.leadDeclineReason)!.add(e.leadId);
                }
            });

            // Quality colors
            const qualityMap = new Map<string, { count: number; qualified: number; deposit: number }>();
            events.forEach(e => {
                const color = e.leadQualityControl || 'Unknown';
                const current = qualityMap.get(color) || { count: 0, qualified: 0, deposit: 0 };
                current.count++;
                if (e.leadQualified) current.qualified++;
                if (e.leadDeposit) current.deposit++;
                qualityMap.set(color, current);
            });

            // Response speed impact
            const speedGroups = {
                fast: { count: 0, qualified: 0, deposit: 0, revenue: 0 }, // < 15 min
                medium: { count: 0, qualified: 0, deposit: 0, revenue: 0 }, // 15-60 min
                slow: { count: 0, qualified: 0, deposit: 0, revenue: 0 }, // > 60 min
            };

            events.forEach(e => {
                const speed = e.leadFirstCallSpeed || e.leadFirstMessageSpeed;
                if (speed) {
                    let group: keyof typeof speedGroups = 'slow';
                    if (speed <= 900) group = 'fast';
                    else if (speed <= 3600) group = 'medium';

                    speedGroups[group].count++;
                    if (e.leadQualified) speedGroups[group].qualified++;
                    if (e.leadDeposit) speedGroups[group].deposit++;
                    if (e.commission) speedGroups[group].revenue += Number(e.commission);
                }
            });

            return {
                declineReasons: Array.from(declineReasonsMap.entries()).map(([reason, leads]) => ({
                    reason,
                    count: leads.size,
                    uniqueLeads: leads.size,
                    uniqueLeadsCount: leads.size,
                })).sort((a, b) => b.count - a.count),
                qualityAnalysis: Array.from(qualityMap.entries()).map(([color, data]) => ({
                    color,
                    leadCount: data.count,
                    qualificationRate: data.count > 0 ? (data.qualified / data.count) * 100 : 0,
                    depositRate: data.count > 0 ? (data.deposit / data.count) * 100 : 0,
                })),
                responseSpeedImpact: Object.entries(speedGroups).map(([group, data]) => ({
                    group,
                    count: data.count,
                    qualificationRate: data.count > 0 ? (data.qualified / data.count) * 100 : 0,
                    depositRate: data.count > 0 ? (data.deposit / data.count) * 100 : 0,
                    avgRevenue: data.count > 0 ? data.revenue / data.count : 0,
                })),
            };
        } catch (error) {
            this.logger.error('Error getting funnel analytics:', error);
            throw error;
        }
    }

    /**
     * Get events analytics from AmoEvent table
     */
    async getEventsAnalytics(startDate: Date, endDate: Date) {
        try {
            const events = await this.prisma.amoEvent.findMany({
                where: {
                    dateCreated: {
                        gte: startDate,
                        lte: endDate,
                    },
                },
            });

            // Summary statistics
            const uniqueLeads = new Set(events.map(e => e.leadId).filter(Boolean)).size;
            const eventTypeMap = new Map<string, number>();
            events.forEach(e => {
                const type = e.eventType || 'unknown';
                eventTypeMap.set(type, (eventTypeMap.get(type) || 0) + 1);
            });

            // Custom fields analytics
            const requestLocationMap = new Map<string, { count: number; qualified: number }>();
            const customerCategoryMap = new Map<string, number>();
            const leadSourceMap = new Map<string, { count: number; revenue: number }>();
            const marketMap = new Map<string, { count: number; qualified: number }>();
            const propertyTypeMap = new Map<string, number>();
            const languageMap = new Map<string, number>();
            const meetingTypeMap = new Map<string, number>();
            const dealTypeMap = new Map<string, number>();

            events.forEach(e => {
                if (e.leadRequestLocation) {
                    const current = requestLocationMap.get(e.leadRequestLocation) || { count: 0, qualified: 0 };
                    current.count++;
                    if (e.leadQualified) current.qualified++;
                    requestLocationMap.set(e.leadRequestLocation, current);
                }

                if (e.leadCustomerCategory) {
                    customerCategoryMap.set(e.leadCustomerCategory, (customerCategoryMap.get(e.leadCustomerCategory) || 0) + 1);
                }

                if (e.leadLeadSource) {
                    const current = leadSourceMap.get(e.leadLeadSource) || { count: 0, revenue: 0 };
                    current.count++;
                    if (e.commission) current.revenue += Number(e.commission);
                    leadSourceMap.set(e.leadLeadSource, current);
                }

                if (e.leadMarketRequest) {
                    const current = marketMap.get(e.leadMarketRequest) || { count: 0, qualified: 0 };
                    current.count++;
                    if (e.leadQualified) current.qualified++;
                    marketMap.set(e.leadMarketRequest, current);
                }

                if (e.leadPropertyType) {
                    propertyTypeMap.set(e.leadPropertyType, (propertyTypeMap.get(e.leadPropertyType) || 0) + 1);
                }

                if (e.leadLanguage) {
                    languageMap.set(e.leadLanguage, (languageMap.get(e.leadLanguage) || 0) + 1);
                }

                if (e.leadMeeting) {
                    meetingTypeMap.set(e.leadMeeting, (meetingTypeMap.get(e.leadMeeting) || 0) + 1);
                }

                if (e.leadDealType) {
                    dealTypeMap.set(e.leadDealType, (dealTypeMap.get(e.leadDealType) || 0) + 1);
                }
            });

            // Funnel analytics
            const declineReasonsMap = new Map<string, Set<number>>();
            const qualityColorsMap = new Map<string, { count: number; qualified: number; deposit: number }>();

            events.forEach(e => {
                if (e.leadDeclineReason && e.leadId) {
                    if (!declineReasonsMap.has(e.leadDeclineReason)) {
                        declineReasonsMap.set(e.leadDeclineReason, new Set());
                    }
                    declineReasonsMap.get(e.leadDeclineReason)!.add(e.leadId);
                }

                if (e.leadQualityControl) {
                    const current = qualityColorsMap.get(e.leadQualityControl) || { count: 0, qualified: 0, deposit: 0 };
                    current.count++;
                    if (e.leadQualified) current.qualified++;
                    if (e.leadDeposit) current.deposit++;
                    qualityColorsMap.set(e.leadQualityControl, current);
                }
            });

            // Timeline data
            const timelineMap = new Map<string, { events: number; leads: Set<number>; qualified: number; deposits: number }>();
            events.forEach(e => {
                const date = e.dateCreated.toISOString().split('T')[0];
                const current = timelineMap.get(date) || { events: 0, leads: new Set(), qualified: 0, deposits: 0 };
                current.events++;
                if (e.leadId) current.leads.add(e.leadId);
                if (e.leadQualified) current.qualified++;
                if (e.leadDeposit) current.deposits++;
                timelineMap.set(date, current);
            });

            return {
                summary: {
                    totalEvents: events.length,
                    uniqueLeads,
                    eventsByType: Array.from(eventTypeMap.entries())
                        .map(([type, count]) => ({ type, count }))
                        .sort((a, b) => b.count - a.count),
                },
                customFields: {
                    requestLocation: Array.from(requestLocationMap.entries())
                        .map(([location, data]) => ({
                            location,
                            count: data.count,
                            conversionRate: data.count > 0 ? (data.qualified / data.count) * 100 : 0,
                        }))
                        .sort((a, b) => b.count - a.count),
                    customerCategory: Array.from(customerCategoryMap.entries())
                        .map(([category, count]) => ({ category, count }))
                        .sort((a, b) => b.count - a.count),
                    leadSource: Array.from(leadSourceMap.entries())
                        .map(([source, data]) => ({
                            source,
                            count: data.count,
                            revenue: data.revenue,
                        }))
                        .sort((a, b) => b.revenue - a.revenue),
                    market: Array.from(marketMap.entries())
                        .map(([market, data]) => ({
                            market,
                            count: data.count,
                            conversionRate: data.count > 0 ? (data.qualified / data.count) * 100 : 0,
                        }))
                        .sort((a, b) => b.count - a.count),
                    propertyType: Array.from(propertyTypeMap.entries())
                        .map(([type, count]) => ({ type, count }))
                        .sort((a, b) => b.count - a.count),
                    language: Array.from(languageMap.entries())
                        .map(([language, count]) => ({ language, count }))
                        .sort((a, b) => b.count - a.count),
                    meetingType: Array.from(meetingTypeMap.entries())
                        .map(([type, count]) => ({ type, count }))
                        .sort((a, b) => b.count - a.count),
                    dealType: Array.from(dealTypeMap.entries())
                        .map(([type, count]) => ({ type, count }))
                        .sort((a, b) => b.count - a.count),
                },
                funnel: {
                    declineReasons: Array.from(declineReasonsMap.entries())
                        .map(([reason, leads]) => ({
                            reason,
                            count: leads.size,
                            uniqueLeads: leads.size,
                        }))
                        .sort((a, b) => b.count - a.count)
                        .slice(0, 10),
                    qualityColors: Array.from(qualityColorsMap.entries())
                        .map(([color, data]) => ({
                            color,
                            leadCount: data.count,
                            qualificationRate: data.count > 0 ? (data.qualified / data.count) * 100 : 0,
                            depositRate: data.count > 0 ? (data.deposit / data.count) * 100 : 0,
                        }))
                        .sort((a, b) => b.leadCount - a.leadCount),
                },
                timeline: Array.from(timelineMap.entries())
                    .map(([date, data]) => ({
                        date,
                        events: data.events,
                        leads: data.leads.size,
                        qualified: data.qualified,
                        deposits: data.deposits,
                    }))
                    .sort((a, b) => a.date.localeCompare(b.date)),
            };
        } catch (error) {
            this.logger.error('Error getting events analytics:', error);
            throw error;
        }
    }


    /**
     * Get full dashboard data
     */
    async getDashboardData(startDate: Date, endDate: Date) {
        const [overview, sources, managers, markets, funnel, events] = await Promise.all([
            this.getCompanyOverview(startDate, endDate),
            this.getSourcesAnalytics(startDate, endDate),
            this.getManagersAnalytics(startDate, endDate),
            this.getMarketsAnalytics(startDate, endDate),
            this.getFunnelAnalytics(startDate, endDate),
            this.getEventsAnalytics(startDate, endDate),
        ]);

        return {
            overview,
            sources,
            managers,
            markets,
            funnel,
            events,
            lastUpdated: new Date(),
        };
    }
}
import { Controller, Get, Query } from '@nestjs/common';
import { CompanyAnalyticsService } from './company-analytics.service';

@Controller('company-analytics')
export class CompanyAnalyticsController {
    constructor(private readonly companyAnalyticsService: CompanyAnalyticsService) { }

    @Get('overview')
    async getCompanyOverview(
        @Query('startDate') startDate: string,
        @Query('endDate') endDate: string
    ) {
        return this.companyAnalyticsService.getCompanyOverview(
            new Date(startDate),
            new Date(endDate)
        );
    }

    @Get('sources')
    async getSourcesAnalytics(
        @Query('startDate') startDate: string,
        @Query('endDate') endDate: string
    ) {
        return this.companyAnalyticsService.getSourcesAnalytics(
            new Date(startDate),
            new Date(endDate)
        );
    }

    @Get('managers')
    async getManagersAnalytics(
        @Query('startDate') startDate: string,
        @Query('endDate') endDate: string
    ) {
        return this.companyAnalyticsService.getManagersAnalytics(
            new Date(startDate),
            new Date(endDate)
        );
    }

    @Get('events')
    async getEventsAnalytics(
        @Query('startDate') startDate: string,
        @Query('endDate') endDate: string
    ) {
        return this.companyAnalyticsService.getEventsAnalytics(
            new Date(startDate),
            new Date(endDate)
        );
    }

    @Get('dashboard')
    async getDashboardData(
        @Query('startDate') startDate: string,
        @Query('endDate') endDate: string
    ) {
        return this.companyAnalyticsService.getDashboardData(
            new Date(startDate),
            new Date(endDate)
        );
    }
}
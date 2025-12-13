import { Controller, Get, Query, Res, BadRequestException } from '@nestjs/common';
import type { Response } from 'express';
import { AnalyticsService } from './analytics.service';

@Controller('reports')
export class ReportsController {
    constructor(private readonly analyticsService: AnalyticsService) { }

    private parseDate(dateString?: string): Date {
        if (!dateString) return new Date(Date.now() - 30 * 24 * 60 * 60 * 1000);

        const date = new Date(dateString);
        if (isNaN(date.getTime())) {
            throw new BadRequestException(`Invalid date format: ${dateString}`);
        }
        return date;
    }

    @Get('summary')
    async getSummaryReport(
        @Query('startDate') startDate: string,
        @Query('endDate') endDate: string,
        @Res() res: Response,
    ) {
        const start = this.parseDate(startDate);
        const end = this.parseDate(endDate);

        if (start > end) {
            throw new BadRequestException('Start date cannot be after end date');
        }

        const {
            totalRevenue,
            expectedProfit,
            totalDeals,
            conversionRate,
            avgCheck,
            avgTimeToCloseDays,
            branches,
        } = await this.analyticsService.getAnalyticsMetrics(start, end);

        // Build CSV
        const header = 'Metric,Value\n';
        const rows = [
            `Period Start,${start.toISOString()}`,
            `Period End,${end.toISOString()}`,
            `Total Revenue,${totalRevenue}`,
            `Expected Profit,${expectedProfit}`,
            `Total Deals,${totalDeals}`,
            `Conversion Rate,${conversionRate.toFixed(2)}%`,
            `Avg Check,${avgCheck.toFixed(2)}`,
            `Avg Time To Close (Days),${avgTimeToCloseDays.toFixed(1)}`,
            '',
            'Branches Breakdown',
            'ID,Name,Revenue,Deals Count,Conversion Rate',
            ...branches.map(
                (b: any) =>
                    `${b.id},${b.name},${b.revenue},${b.dealsCount},${b.conversionRate.toFixed(2)}%`,
            ),
        ].join('\n');

        const csvContent = header + rows;

        res.set({
            'Content-Type': 'text/csv',
            'Content-Disposition': 'attachment; filename="analytics_report.csv"',
        });

        res.send(csvContent);
    }
}
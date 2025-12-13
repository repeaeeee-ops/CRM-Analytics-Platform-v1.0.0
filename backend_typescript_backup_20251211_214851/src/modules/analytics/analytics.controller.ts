import { Controller, Get, Query, BadRequestException } from '@nestjs/common';
import { AnalyticsService } from './analytics.service';

@Controller('analytics')
export class AnalyticsController {
  constructor(private readonly analyticsService: AnalyticsService) { }

  private parseDate(dateString?: string): Date {
    if (!dateString) return new Date(Date.now() - 30 * 24 * 60 * 60 * 1000);

    const date = new Date(dateString);
    if (isNaN(date.getTime())) {
      throw new BadRequestException(`Invalid date format: ${dateString}`);
    }
    return date;
  }

  @Get('dashboard')
  async getDashboardData(
    @Query('startDate') startDate?: string,
    @Query('endDate') endDate?: string,
  ) {
    try {
      const start = this.parseDate(startDate);
      const end = endDate ? this.parseDate(endDate) : new Date();

      if (start > end) {
        throw new BadRequestException('Start date cannot be after end date');
      }

      // Use enhanced analytics to include events data
      const summary = await this.analyticsService.getEnhancedAnalytics(start, end);
      return summary;
    } catch (error) {
      throw new BadRequestException(error.message);
    }
  }

  @Get('monthly-revenue')
  async getMonthlyRevenue(
    @Query('startDate') startDate?: string,
    @Query('endDate') endDate?: string,
  ) {
    try {
      const start = this.parseDate(startDate);
      const end = endDate ? this.parseDate(endDate) : new Date();

      if (start > end) {
        throw new BadRequestException('Start date cannot be after end date');
      }

      return this.analyticsService.getMonthlyRevenue(start, end);
    } catch (error) {
      throw new BadRequestException(error.message);
    }
  }

  @Get('summary')
  async getAnalyticsSummary(
    @Query('startDate') startDate?: string,
    @Query('endDate') endDate?: string,
  ) {
    try {
      const start = this.parseDate(startDate);
      const end = endDate ? this.parseDate(endDate) : new Date();

      if (start > end) {
        throw new BadRequestException('Start date cannot be after end date');
      }

      return this.analyticsService.getAnalyticsMetrics(start, end);
    } catch (error) {
      throw new BadRequestException(error.message);
    }
  }
}
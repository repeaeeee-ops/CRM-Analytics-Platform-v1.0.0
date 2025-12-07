import { Module } from '@nestjs/common';
import { CompanyAnalyticsService } from './company-analytics.service';
import { CompanyAnalyticsController } from './company-analytics.controller';
import { PrismaService } from '../../shared/prisma/prisma.service';

@Module({
    controllers: [CompanyAnalyticsController],
    providers: [CompanyAnalyticsService, PrismaService],
    exports: [CompanyAnalyticsService],
})
export class CompanyAnalyticsModule { }
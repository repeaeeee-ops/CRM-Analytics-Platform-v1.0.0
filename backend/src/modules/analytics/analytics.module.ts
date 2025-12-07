import { Module } from '@nestjs/common';
import { AnalyticsService } from './analytics.service';
import { AnalyticsController } from './analytics.controller';
import { ReportsController } from './reports.controller';
import { AmoModule } from './amo/amo.module';
import { PrismaService } from '../../shared/prisma/prisma.service';

@Module({
  imports: [AmoModule],
  controllers: [AnalyticsController, ReportsController],
  providers: [AnalyticsService, PrismaService],
  exports: [AnalyticsService],
})
export class AnalyticsModule { }
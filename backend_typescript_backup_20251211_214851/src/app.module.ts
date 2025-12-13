import { Module } from '@nestjs/common';
import { ConfigModule } from '@nestjs/config';
import { ScheduleModule } from '@nestjs/schedule';
import { AmoEventsModule } from './modules/amo-events/amo-events.module';
import { AnalyticsModule } from './modules/analytics/analytics.module';
import { AmoModule } from './modules/analytics/amo/amo.module';
import { CompanyAnalyticsModule } from './modules/company-analytics/company-analytics.module';
import { PrismaModule } from './shared/prisma/prisma.module';

@Module({
  imports: [
    ConfigModule.forRoot({
      isGlobal: true,
      envFilePath: '.env',
    }),
    ScheduleModule.forRoot(),
    PrismaModule,
    AmoModule,
    AnalyticsModule,
    AmoEventsModule,
    CompanyAnalyticsModule, // ✅ FIXED: Added CompanyAnalyticsModule
  ],
  controllers: [],
  providers: [],
})
export class AppModule { }
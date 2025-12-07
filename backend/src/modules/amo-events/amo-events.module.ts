import { Module } from '@nestjs/common';
import { AmoEventsService } from './amo-events.service';
import { AmoEventsController } from './amo-events.controller';
import { PrismaService } from '../../shared/prisma/prisma.service';
import { AmoService } from '../analytics/amo/amo.service';
import { AmoAuthService } from '../analytics/amo/amo-auth.service';
import { HttpModule } from '@nestjs/axios';
import { ScheduleModule } from '@nestjs/schedule';

@Module({
    imports: [
        HttpModule,
        ScheduleModule.forRoot(),
    ],
    controllers: [AmoEventsController],
    providers: [
        PrismaService,
        AmoService,
        AmoAuthService,
        AmoEventsService,
    ],
    exports: [AmoEventsService],
})
export class AmoEventsModule { }
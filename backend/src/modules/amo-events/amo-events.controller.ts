import { Controller, Get, Post, Query, Param, Logger } from '@nestjs/common';
import { AmoEventsService } from './amo-events.service';

@Controller('amo-events')
export class AmoEventsController {
    private readonly logger = new Logger(AmoEventsController.name);

    constructor(private readonly amoEventsService: AmoEventsService) { }

    /**
     * Ручная синхронизация
     */
    @Post('sync/manual')
    async manualSync(@Query('days') days: string) {
        const daysNum = parseInt(days) || 7;
        this.logger.log(`Manual sync requested for ${daysNum} days`);

        return this.amoEventsService.manualSync(daysNum);
    }

    /**
     * Быстрая синхронизация (24 часа)
     */
    @Post('sync/quick')
    async quickSync() {
        this.logger.log('Quick sync requested');
        return this.amoEventsService.quickSync();
    }

    /**
     * Проверить статус синхронизации
     */
    @Get('sync/status')
    async syncStatus() {
        return this.amoEventsService.getEventsStats();
    }

    /**
     * Проверить подключение
     */
    @Get('health')
    async healthCheck() {
        return this.amoEventsService.checkConnection();
    }

    /**
     * Получить аналитику по событиям
     */
    @Get('analytics')
    async getAnalytics(
        @Query('startDate') startDate?: string,
        @Query('endDate') endDate?: string,
        @Query('managerId') managerId?: string,
    ) {
        return this.amoEventsService.getAnalytics({
            startDate: startDate ? new Date(startDate) : undefined,
            endDate: endDate ? new Date(endDate) : undefined,
            managerId: managerId ? parseInt(managerId) : undefined,
        });
    }

    /**
     * Получить события
     */
    @Get()
    async getEvents(
        @Query('startDate') startDate?: string,
        @Query('endDate') endDate?: string,
        @Query('eventType') eventType?: string,
        @Query('leadId') leadId?: string,
        @Query('limit') limit?: string,
        @Query('offset') offset?: string,
    ) {
        return this.amoEventsService.getEvents({
            startDate: startDate ? new Date(startDate) : undefined,
            endDate: endDate ? new Date(endDate) : undefined,
            eventType,
            leadId: leadId ? parseInt(leadId) : undefined,
            limit: limit ? parseInt(limit) : 500,
            offset: offset ? parseInt(offset) : 0,
        });
    }

    /**
     * Получить таймлайн сделки
     */
    @Get('lead/:leadId/timeline')
    async getLeadTimeline(@Param('leadId') leadId: string) {
        return this.amoEventsService.getLeadTimeline(parseInt(leadId));
    }

    /**
     * Получить статистику
     */
    @Get('stats')
    async getStats() {
        return this.amoEventsService.getEventsStats();
    }

    /**
     * Тестовая синхронизация одной сделки
     */
    @Post('test-sync/:leadId')
    async testSync(@Param('leadId') leadId: string) {
        return this.amoEventsService.testSyncSingleLead(parseInt(leadId));
    }

    /**
     * ✅ НОВЫЙ: Расширенный поиск с фильтрами по всем полям
     */
    @Get('advanced-search')
    async advancedSearch(
        @Query('startDate') startDate?: string,
        @Query('endDate') endDate?: string,
        @Query('leadId') leadId?: string,
        @Query('eventType') eventType?: string,
        @Query('responsibleUserId') responsibleUserId?: string,
        @Query('pipelineId') pipelineId?: string,
        @Query('statusId') statusId?: string,
        @Query('leadSource') leadSource?: string,
        @Query('requestLocation') requestLocation?: string,
        @Query('customerCategory') customerCategory?: string,
        @Query('language') language?: string,
        @Query('marketRequest') marketRequest?: string,
        @Query('propertyType') propertyType?: string,
        @Query('isTest') isTest?: string,
        @Query('isDuplicate') isDuplicate?: string,
        @Query('isQualified') isQualified?: string,
        @Query('hasDeposit') hasDeposit?: string,
        @Query('limit') limit?: string,
        @Query('offset') offset?: string,
    ) {
        this.logger.log('Advanced search requested');
        
        return this.amoEventsService.advancedSearch({
            startDate: startDate ? new Date(startDate) : undefined,
            endDate: endDate ? new Date(endDate) : undefined,
            leadId: leadId ? parseInt(leadId) : undefined,
            eventType,
            responsibleUserId: responsibleUserId ? parseInt(responsibleUserId) : undefined,
            pipelineId: pipelineId ? parseInt(pipelineId) : undefined,
            statusId: statusId ? parseInt(statusId) : undefined,
            leadSource,
            requestLocation,
            customerCategory,
            language,
            marketRequest,
            propertyType,
            isTest: isTest === 'true',
            isDuplicate: isDuplicate === 'true',
            isQualified: isQualified === 'true',
            hasDeposit: hasDeposit === 'true',
            limit: limit ? parseInt(limit) : 100,
            offset: offset ? parseInt(offset) : 0,
        });
    }

    /**
     * ✅ НОВЫЙ: Массовая синхронизация за период
     */
    @Post('sync/bulk')
    async bulkSync(
        @Query('months') months?: string,
        @Query('startDate') startDate?: string,
        @Query('endDate') endDate?: string,
        @Query('limit') limit?: string,
    ) {
        const monthsNum = months ? parseInt(months) : 6;
        const limitNum = limit ? parseInt(limit) : undefined;
        
        this.logger.log(`Bulk sync requested: ${monthsNum} months, limit: ${limitNum || 'unlimited'}`);
        
        let start: Date;
        let end: Date;
        
        if (startDate && endDate) {
            start = new Date(startDate);
            end = new Date(endDate);
        } else {
            end = new Date();
            start = new Date();
            start.setMonth(start.getMonth() - monthsNum);
        }
        
        return this.amoEventsService.bulkSync(start, end, limitNum);
    }

    /**
     * 🚀 ПОЛНАЯ СИНХРОНИЗАЦИЯ ВСЕХ ДАННЫХ (ALL TIME)
     */
    @Post('sync/full')
    async fullSync(@Query('limit') limit?: string) {
        const limitNum = limit ? parseInt(limit) : undefined;
        
        this.logger.log(`🚀🚀🚀 FULL SYNC STARTED! Limit: ${limitNum || 'UNLIMITED'}`);
        
        return this.amoEventsService.fullSync(limitNum);
    }

    /**
     * ✅ НОВЫЙ: Экспорт данных в JSON/CSV формат
     */
    @Get('export')
    async exportData(
        @Query('startDate') startDate?: string,
        @Query('endDate') endDate?: string,
        @Query('format') format?: string,
    ) {
        this.logger.log(`Export requested: format=${format || 'json'}`);
        
        return this.amoEventsService.exportData({
            startDate: startDate ? new Date(startDate) : undefined,
            endDate: endDate ? new Date(endDate) : undefined,
            format: format || 'json',
        });
    }
}
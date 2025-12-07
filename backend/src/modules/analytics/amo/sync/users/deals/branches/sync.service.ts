import { Injectable, Logger } from '@nestjs/common';
import { Cron, CronExpression } from '@nestjs/schedule';
import { AmoService } from '../../../../amo.service';
import { PrismaService } from '../../../../../../../shared/prisma/prisma.service';

@Injectable()
export class SyncService {
  private readonly logger = new Logger(SyncService.name);

  constructor(
    private readonly amoService: AmoService,
    private readonly prisma: PrismaService,
  ) {}

  @Cron(CronExpression.EVERY_HOUR)
  async syncDeals() {
    this.logger.log('Starting deals synchronization');

    try {
      let page = 1;
      let hasMore = true;

      while (hasMore) {
        const dealsData = await this.amoService.getDeals(page);
        const deals = dealsData._embedded?.leads || [];

        for (const deal of deals) {
          await this.prisma.deal.upsert({
            where: { externalId: deal.id },
            update: {
              name: deal.name,
              status: deal.status_id,
              pipelineId: deal.pipeline_id,
              amount: deal.price ? parseFloat(deal.price) : null,
              updatedAt: new Date(),
            },
            create: {
              externalId: deal.id,
              name: deal.name,
              status: deal.status_id.toString(),
              pipelineId: deal.pipeline_id,
              amount: deal.price ? parseFloat(deal.price) : null,
              // TODO: нормальная маппинга филиала/юзера/источника
              branchId: 1,
              userId: 1,
            },
          });

          // Синхроним события по сделке
          await this.syncDealEvents(deal.id);
        }

        hasMore = deals.length > 0;
        page++;
      }

      this.logger.log('Deals synchronization completed');
    } catch (error) {
      this.logger.error('Deals synchronization failed', error);
    }
  }

  private async syncDealEvents(dealId: number) {
    try {
      const eventsData = await this.amoService.getDealEvents(dealId);
      const events = eventsData._embedded?.notes || [];

      for (const event of events) {
        await this.prisma.dealEvent.upsert({
          where: {
            // ВАЖНО: используем составной уникальный ключ
            dealId_externalId: {
              dealId: dealId,
              externalId: event.id,
            },
          },
          update: {
            type: event.note_type,
            value: event.params ? JSON.stringify(event.params) : null,
            metadata: event,
            eventDate: new Date(event.created_at * 1000),
          },
          create: {
            dealId: dealId,
            externalId: event.id,
            type: event.note_type,
            value: event.params ? JSON.stringify(event.params) : null,
            metadata: event,
            eventDate: new Date(event.created_at * 1000),
          },
        });
      }
    } catch (error) {
      this.logger.error(`Failed to sync events for deal ${dealId}`, error);
    }
  }
}

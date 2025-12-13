import { Injectable, Logger } from '@nestjs/common';
import { AmoService } from './amo/amo.service';
import { PrismaService } from '../../shared/prisma/prisma.service';

export interface AnalyticsSummaryDto {
  totalRevenue: number;
  expectedProfit: number;
  totalDeals: number;
  conversionRate: number;
  avgCheck: number;
  avgTimeToCloseDays: number;
  branches: any[];
  funnel: any[];
  topManagers: any[];
  leadSources: any[];
  alerts: any[];
  revenueHistory: any[];
  currency: string;
  dataQuality?: DataQualityMetrics;
}

export interface DataQualityMetrics {
  totalLeads: number;
  leadsWithPrice: number;
  dataCompleteness: number;
  estimatedAccuracy: number;
  wonDealsCount: number;
  wonDealsWithPriceCount: number;
}

@Injectable()
export class AnalyticsService {
  private readonly logger = new Logger(AnalyticsService.name);
  private readonly PROFIT_MARGIN = 0.03;

  constructor(
    private readonly amoService: AmoService,
    private readonly prisma: PrismaService,
  ) { }

  async getDashboardSummary(start: Date, end: Date) {
    const summary = await this.getSummary(start, end);
    return {
      totalRevenue: summary.totalRevenue,
      expectedProfit: summary.expectedProfit,
      totalDeals: summary.totalDeals,
      conversionRate: summary.conversionRate,
      avgCheck: summary.avgCheck,
      avgTimeToCloseDays: summary.avgTimeToCloseDays,
      branches: summary.branches,
      funnel: summary.funnel,
      topManagers: summary.topManagers,
      leadSources: summary.leadSources,
      alerts: summary.alerts,
      revenueHistory: summary.revenueHistory,
      currency: summary.currency,
      dataQuality: summary.dataQuality
    };
  }

  async getAnalyticsMetrics(start: Date, end: Date) {
    const summary = await this.getSummary(start, end);
    return {
      totalRevenue: summary.totalRevenue,
      expectedProfit: summary.expectedProfit,
      totalDeals: summary.totalDeals,
      conversionRate: summary.conversionRate,
      avgCheck: summary.avgCheck,
      avgTimeToCloseDays: summary.avgTimeToCloseDays,
      branches: summary.branches,
      currency: summary.currency,
      dataQuality: summary.dataQuality
    };
  }

  async getMonthlyRevenue(start: Date, end: Date): Promise<any[]> {
    const summary = await this.getSummary(start, end);
    return summary.revenueHistory.map(item => ({
      ...item,
      currency: summary.currency
    }));
  }

  async calculateRevenue(start: Date, end: Date): Promise<number> {
    const summary = await this.getSummary(start, end);
    return summary.totalRevenue;
  }

  async calculateExpectedProfit(start: Date, end: Date): Promise<number> {
    const summary = await this.getSummary(start, end);
    return summary.expectedProfit;
  }

  async getDealsCount(start: Date, end: Date): Promise<number> {
    const summary = await this.getSummary(start, end);
    return summary.totalDeals;
  }

  async calculateConversionRate(start: Date, end: Date): Promise<number> {
    const summary = await this.getSummary(start, end);
    return summary.conversionRate;
  }

  async calculateAvgCheck(start: Date, end: Date): Promise<number> {
    const summary = await this.getSummary(start, end);
    return summary.avgCheck;
  }

  async calculateAvgTimeToClose(start: Date, end: Date): Promise<number> {
    const summary = await this.getSummary(start, end);
    return summary.avgTimeToCloseDays;
  }

  async getBranchesSummary(start: Date, end: Date): Promise<any[]> {
    const summary = await this.getSummary(start, end);
    return summary.branches.map(branch => ({
      ...branch,
      currency: summary.currency
    }));
  }

  private async getWonStatusIds(pipelines: any[]): Promise<number[]> {
    if (!pipelines || pipelines.length === 0) {
      const fallbackStatuses = [142, 62521866, 77175022, 77653070];
      this.logger.warn(`🎯 No pipelines data, using fallback Won Status IDs: ${fallbackStatuses.join(', ')}`);
      return fallbackStatuses;
    }

    const wonStatuses: number[] = [];

    pipelines.forEach(pipeline => {
      const statuses = pipeline._embedded?.statuses || [];
      statuses.forEach((status: any) => {
        const isWonByColor = status.color === '#00ff00' || status.color === '#00ce2a' || status.color === '#6fcb6f';
        const isWonByName = status.name.toLowerCase().includes('выигран') ||
          status.name.toLowerCase().includes('won') ||
          status.name.toLowerCase().includes('успеш') ||
          status.name.toLowerCase().includes('success') ||
          status.name.toLowerCase().includes('закрыт') ||
          status.name.toLowerCase().includes('completed');
        const isKnownWonId = [142, 62521866, 77175022, 77653070].includes(status.id);

        if (isWonByColor || isWonByName || isKnownWonId) {
          wonStatuses.push(status.id);
          this.logger.debug(`🎯 Detected won status: ${status.name} (ID: ${status.id}, Color: ${status.color})`);
        }
      });
    });

    if (wonStatuses.length === 0) {
      const fallbackStatuses = [142, 62521866, 77175022, 77653070];
      this.logger.warn(`🎯 No won statuses detected, using fallback: ${fallbackStatuses.join(', ')}`);
      return fallbackStatuses;
    }

    this.logger.log(`🎯 Using detected Won Status IDs: ${wonStatuses.join(', ')}`);
    return wonStatuses;
  }

  private parsePrice(lead: any): number {
    if (lead.price !== undefined && lead.price !== null && lead.price !== 0) {
      const mainPrice = this.parsePriceValue(lead.price);
      if (mainPrice > 0) {
        this.logger.debug(`💰 Using main price for deal ${lead.id}: ${mainPrice}`);
        return mainPrice;
      }
    }

    if (lead.custom_fields_values) {
      const priceFields = lead.custom_fields_values.filter((field: any) => {
        if (!field.field_name || !field.values || !field.values[0]) return false;

        const fieldName = field.field_name.toLowerCase();
        const isPriceField =
          fieldName.includes('price') ||
          fieldName.includes('стоимость') ||
          fieldName.includes('budget') ||
          fieldName.includes('cost') ||
          fieldName.includes('сумма') ||
          fieldName.includes('amount') ||
          fieldName.includes('цен') ||
          fieldName.includes('размер') ||
          fieldName.includes('объем') ||
          fieldName.includes('бюджет');

        return isPriceField;
      });

      priceFields.sort((a: any, b: any) => {
        const aName = a.field_name.toLowerCase();
        const bName = b.field_name.toLowerCase();

        if (aName.includes('budget') || aName.includes('стоимость')) return -1;
        if (bName.includes('budget') || bName.includes('стоимость')) return 1;
        return 0;
      });

      for (const field of priceFields) {
        const customPrice = this.parsePriceValue(field.values[0].value);
        if (customPrice > 0) {
          this.logger.debug(`💰 Found price in custom field for deal ${lead.id}: ${field.field_name} = ${customPrice}`);
          return customPrice;
        }
      }
    }

    if (lead.name) {
      const priceInName = this.extractPriceFromText(lead.name, lead.id);
      if (priceInName > 0) {
        this.logger.debug(`💰 Extracted price from deal name ${lead.id}: ${priceInName}`);
        return priceInName;
      }
    }

    this.logger.debug(`❌ No valid price found for deal ${lead.id}`);
    return 0;
  }

  private extractPriceFromText(text: string, dealId: number): number {
    let cleanText = text.replace(new RegExp(dealId.toString(), 'gi'), '');

    const priceWithCurrencyRegex = /(\d{1,3}(?:[ ,]\d{3})*(?:\.\d+)?)\s*(?:฿|THB|₽|RUB|\$|USD|€|EUR|₴|UAH|руб|ден|ден\.|бат)/gi;
    const currencyMatches = cleanText.match(priceWithCurrencyRegex);

    if (currencyMatches && currencyMatches[0]) {
      const price = this.parsePriceValue(currencyMatches[0]);
      if (this.isRealisticPrice(price)) {
        this.logger.debug(`🎯 Found price with currency symbol: ${price}`);
        return price;
      }
    }

    const formattedPriceRegex = /\b(\d{1,3}(?:[ ,]\d{3})+(?:\.\d+)?)\b/g;
    const formattedMatches = cleanText.match(formattedPriceRegex);

    if (formattedMatches) {
      const prices = formattedMatches.map(match => this.parsePriceValue(match));
      const validPrices = prices.filter(price => this.isRealisticPrice(price));
      if (validPrices.length > 0) {
        const maxPrice = Math.max(...validPrices);
        this.logger.debug(`🎯 Found formatted price: ${maxPrice}`);
        return maxPrice;
      }
    }

    const priceKeywords = [
      'цена', 'стоимость', 'price', 'cost', 'budget', 'бюджет',
      'сумма', 'amount', '₽', '$', '€', '฿', 'руб', 'usd', 'thb'
    ];

    for (const keyword of priceKeywords) {
      const keywordRegex = new RegExp(`${keyword}[^\\d]*(\\d{1,3}(?:[ ,]\\d{3})*(?:\\.\\d+)?)`, 'gi');
      const matches = cleanText.match(keywordRegex);
      if (matches) {
        const prices = matches.map(match => {
          const priceMatch = match.match(/(\d{1,3}(?:[ ,]\d{3})*(?:\.\d+)?)/);
          return priceMatch ? this.parsePriceValue(priceMatch[0]) : 0;
        });
        const validPrices = prices.filter(price => this.isRealisticPrice(price));
        if (validPrices.length > 0) {
          const maxPrice = Math.max(...validPrices);
          this.logger.debug(`🎯 Found price near keyword "${keyword}": ${maxPrice}`);
          return maxPrice;
        }
      }
    }

    const simpleNumberRegex = /\b(\d{4,7})\b/g;
    const simpleMatches = cleanText.match(simpleNumberRegex);

    if (simpleMatches) {
      const numbers = simpleMatches.map(match => this.parsePriceValue(match));
      const validNumbers = numbers.filter(num =>
        this.isRealisticPrice(num) && !this.isLikelyId(num)
      );

      if (validNumbers.length > 0) {
        const maxNumber = Math.max(...validNumbers);
        this.logger.debug(`🎯 Found valid price number: ${maxNumber}`);
        return maxNumber;
      }
    }

    return 0;
  }

  private isRealisticPrice(price: number): boolean {
    if (!price || price <= 0) return false;

    const isTooSmall = price < 1000;
    const isTooLarge = price > 50000000;
    const hasRealisticPattern = price >= 5000 && price <= 20000000;

    return !isTooSmall && !isTooLarge && hasRealisticPattern;
  }

  private isLikelyId(number: number): boolean {
    const numStr = number.toString();

    const idPatterns = [
      /^404\d{4,5}$/, /^405\d{4,5}$/, /^406\d{4,5}$/, /^407\d{4,5}$/,
      /^408\d{4,5}$/, /^409\d{4,5}$/, /^4\d{5,6}$/
    ];

    return idPatterns.some(pattern => pattern.test(numStr));
  }

  private parsePriceValue(price: any): number {
    if (!price) return 0;
    if (typeof price === 'number') return Math.max(0, price);

    if (typeof price === 'string') {
      let clean = price.replace(/[^\d.,-]/g, '');
      clean = clean.replace(/,/g, '.');

      const parts = clean.split('.');
      if (parts.length > 2) {
        clean = parts.slice(0, -1).join('') + '.' + parts[parts.length - 1];
      }

      const num = parseFloat(clean);
      return isNaN(num) ? 0 : Math.max(0, num);
    }

    return 0;
  }

  public clearCache() {
    this.amoService.clearCache();
  }

  async getSummary(start: Date, end: Date): Promise<AnalyticsSummaryDto> {
    this.validateDateRange(start, end);
    this.logger.log(`📊 Getting summary for range: ${start.toISOString()} - ${end.toISOString()}`);

    const leads = await this.amoService.getDealsInDateRange(start, end) || [];
    this.logger.log(`📥 Loaded ${leads.length} leads for analysis.`);

    let pipelines: any[] = [];
    let usersMap = new Map<number, string>();

    try {
      const pipelinesResponse = await this.amoService.getPipelines();
      pipelines = pipelinesResponse?._embedded?.pipelines || [];
      this.logger.log(`🎯 Loaded ${pipelines.length} pipelines`);
    } catch (e) {
      this.logger.warn('Failed to fetch pipelines', e);
    }

    try {
      const usersResponse = await this.amoService.getUsers();
      const users = usersResponse?._embedded?.users || [];
      users.forEach((u: any) => usersMap.set(u.id, u.name));
      this.logger.log(`👥 Loaded ${usersMap.size} users`);
    } catch (e) {
      this.logger.warn('Failed to fetch users', e);
    }

    const wonStatusIds = await this.getWonStatusIds(pipelines);
    const wonLeads = leads.filter((lead: any) => wonStatusIds.includes(Number(lead.status_id)));
    const wonLeadsWithPrice = wonLeads.filter(lead => this.parsePrice(lead) > 0);

    this.logDetailedAnalysis(wonLeadsWithPrice);

    const totalRevenue = this.calculateRevenueFromLeads(wonLeadsWithPrice);
    const expectedProfit = this.calculateExpectedProfitFromLeads(leads, wonStatusIds);
    const totalDeals = leads.length;

    const conversionRate = wonLeads.length > 0 ?
      (wonLeads.length / leads.length) * 100 : 0;

    const avgCheck = wonLeadsWithPrice.length > 0 ?
      totalRevenue / wonLeadsWithPrice.length : 0;

    const avgTimeToCloseDays = this.calculateAvgTimeToCloseFromLeads(wonLeadsWithPrice);

    const dataQuality = this.calculateDataQualityMetrics(leads, wonLeads, wonLeadsWithPrice);

    this.logger.log(`🎯 Won deals: ${wonLeads.length}/${leads.length} (${conversionRate.toFixed(1)}%)`);
    this.logger.log(`💰 Won deals with price: ${wonLeadsWithPrice.length}`);
    this.logger.log(`💰 Total Revenue: ${totalRevenue.toLocaleString()} THB`);
    this.logDataAccuracy(wonLeadsWithPrice, totalRevenue);

    const branches = this.getBranchesSummaryFromLeads(leads, usersMap, wonStatusIds);
    const funnel = this.getFunnelFromLeads(leads, pipelines);
    const leadSources = this.getLeadSourcesFromLeads(leads);
    const alerts = this.getAlertsFromData(totalRevenue, conversionRate, dataQuality);
    const revenueHistory = this.calculateMonthlyRevenueFromLeads(wonLeadsWithPrice);

    const topManagers = branches
      .sort((a: any, b: any) => b.revenue - a.revenue)
      .slice(0, 5)
      .map((b: any) => ({
        id: String(b.id),
        name: b.name,
        revenue: b.revenue,
        deals: b.dealsCount,
        avatar: b.name.split(' ').map((n: string) => n[0]).join('').toUpperCase().slice(0, 2)
      }));

    return {
      totalRevenue,
      expectedProfit,
      totalDeals,
      conversionRate,
      avgCheck,
      avgTimeToCloseDays,
      branches,
      funnel,
      topManagers,
      leadSources,
      alerts,
      revenueHistory,
      currency: 'THB',
      dataQuality
    };
  }

  private validateDateRange(start: Date, end: Date): void {
    if (!(start instanceof Date) || !(end instanceof Date)) {
      throw new Error('Invalid date parameters: start and end must be Date objects');
    }
    if (start > end) {
      throw new Error(`Start date cannot be after end date. Start: ${start.toISOString()}, End: ${end.toISOString()}`);
    }

    const now = new Date();
    if (end > now) {
      this.logger.warn(`End date is in future: ${end.toISOString()}. Using current date: ${now.toISOString()}`);
    }
  }

  private calculateRevenueFromLeads(wonLeads: any[]): number {
    return wonLeads.reduce((sum: number, lead: any) => {
      const parsedPrice = this.parsePrice(lead);
      return sum + parsedPrice;
    }, 0);
  }

  private calculateExpectedProfitFromLeads(leads: any[], wonStatusIds: number[]): number {
    const activeLeads = leads.filter((lead: any) =>
      !wonStatusIds.includes(Number(lead.status_id)) && Number(lead.status_id) !== 143
    );

    const totalPotentialValue = activeLeads.reduce((sum: number, lead: any) => {
      const parsedPrice = this.parsePrice(lead);
      return sum + parsedPrice;
    }, 0);

    return totalPotentialValue * this.PROFIT_MARGIN;
  }

  private calculateAvgTimeToCloseFromLeads(wonLeads: any[]): number {
    if (wonLeads.length === 0) return 0;

    const totalDurationSeconds = wonLeads.reduce((sum: number, lead: any) => {
      const created = lead.created_at;
      const closed = lead.closed_at || lead.updated_at || created;
      const duration = Math.max(0, closed - created);
      return sum + duration;
    }, 0);

    return (totalDurationSeconds / wonLeads.length) / (60 * 60 * 24);
  }

  private getBranchesSummaryFromLeads(leads: any[], usersMap: Map<number, string>, wonStatusIds: number[]): any[] {
    const leadsByUser = new Map<number, any[]>();

    leads.forEach((lead: any) => {
      const userId = lead.responsible_user_id;
      if (!leadsByUser.has(userId)) {
        leadsByUser.set(userId, []);
      }
      leadsByUser.get(userId)!.push(lead);
    });

    return Array.from(leadsByUser.entries()).map(([userId, userLeads]) => {
      const userWon = userLeads.filter((l: any) => wonStatusIds.includes(Number(l.status_id)));
      const userWonWithPrice = userWon.filter(l => this.parsePrice(l) > 0);

      const revenue = userWonWithPrice.reduce((sum: number, l: any) => {
        return sum + this.parsePrice(l);
      }, 0);

      const count = userLeads.length;
      const conv = count > 0 ? (userWon.length / count) * 100 : 0;

      return {
        id: userId,
        name: usersMap.get(userId) || `User ${userId}`,
        revenue,
        dealsCount: count,
        conversionRate: conv,
        wonDeals: userWon.length,
        wonDealsWithPrice: userWonWithPrice.length
      };
    });
  }

  private getFunnelFromLeads(leads: any[], pipelines: any[]): any[] {
    if (!pipelines || pipelines.length === 0) return [];

    const mainPipeline = pipelines[0];
    if (!mainPipeline) return [];

    const statusCounts = new Map<number, number>();
    leads.forEach((lead: any) => {
      const statusId = lead.status_id;
      statusCounts.set(statusId, (statusCounts.get(statusId) || 0) + 1);
    });

    const statuses = mainPipeline._embedded.statuses;
    return statuses.map((status: any) => ({
      name: status.name,
      value: statusCounts.get(status.id) || 0,
      fill: status.color || '#4f46e5'
    })).filter((s: any) => s.value > 0);
  }

  private getLeadSourcesFromLeads(leads: any[]): any[] {
    return [
      { name: 'Direct Traffic', value: leads.length, color: '#4f46e5' }
    ];
  }

  private getAlertsFromData(revenue: number, conversionRate: number, dataQuality: DataQualityMetrics): any[] {
    const alerts: any[] = [];

    if (dataQuality.dataCompleteness < 50) {
      alerts.push({
        id: 1,
        type: 'warning',
        message: 'Low Data Quality',
        description: `Only ${dataQuality.dataCompleteness.toFixed(1)}% of deals have price information. Results may be inaccurate.`
      });
    }

    if (conversionRate < 5 && conversionRate > 0) {
      alerts.push({
        id: 2,
        type: 'warning',
        message: 'Low conversion rate',
        description: 'Consider reviewing lead qualification process.'
      });
    }

    if (revenue > 10000000) {
      alerts.push({
        id: 3,
        type: 'success',
        message: 'High Revenue',
        description: 'Great results!'
      });
    }

    if (alerts.length === 0) {
      alerts.push({
        id: 4,
        type: 'info',
        message: 'All metrics normal',
        description: 'System is working correctly.'
      });
    }

    return alerts;
  }

  private calculateMonthlyRevenueFromLeads(wonLeads: any[]): any[] {
    const monthlyData = new Map<string, { revenue: number; dealsCount: number }>();

    wonLeads.forEach((lead: any) => {
      const timestamp = lead.closed_at || lead.updated_at || lead.created_at;
      const date = new Date(timestamp * 1000);
      const month = date.toISOString().slice(0, 7);

      const current = monthlyData.get(month) || { revenue: 0, dealsCount: 0 };
      const price = this.parsePrice(lead);
      current.revenue += price;
      current.dealsCount += 1;
      monthlyData.set(month, current);
    });

    const sortedMonths = Array.from(monthlyData.keys()).sort();

    return sortedMonths.map(month => {
      const data = monthlyData.get(month) || { revenue: 0, dealsCount: 0 };
      return {
        month,
        totalRevenue: data.revenue,
        expectedProfit: data.revenue * this.PROFIT_MARGIN,
        dealsCount: data.dealsCount
      };
    });
  }

  private calculateDataQualityMetrics(leads: any[], wonLeads: any[], wonLeadsWithPrice: any[]): DataQualityMetrics {
    const leadsWithPrice = leads.filter(lead => this.parsePrice(lead) > 0);
    const completeness = leads.length > 0 ? (leadsWithPrice.length / leads.length) * 100 : 0;

    return {
      totalLeads: leads.length,
      leadsWithPrice: leadsWithPrice.length,
      dataCompleteness: completeness,
      estimatedAccuracy: Math.min(100, completeness * 1.5),
      wonDealsCount: wonLeads.length,
      wonDealsWithPriceCount: wonLeadsWithPrice.length
    };
  }

  private logDataAccuracy(wonLeads: any[], totalRevenue: number) {
    if (wonLeads.length === 0) return;

    const prices = wonLeads.map(lead => this.parsePrice(lead)).filter(p => p > 0);
    if (prices.length === 0) return;

    const avgPrice = prices.reduce((a, b) => a + b) / prices.length;
    const maxPrice = Math.max(...prices);
    const minPrice = Math.min(...prices);
    const priceVariance = maxPrice / avgPrice;

    this.logger.log('🔍 DATA ACCURACY ANALYSIS:');
    this.logger.log(`- Price range: ${minPrice.toLocaleString()} - ${maxPrice.toLocaleString()} THB`);
    this.logger.log(`- Average deal: ${avgPrice.toLocaleString()} THB`);
    this.logger.log(`- Price variance: ${priceVariance.toFixed(1)}x`);
    this.logger.log(`- Total Revenue: ${totalRevenue.toLocaleString()} THB`);

    if (priceVariance > 100) {
      this.logger.warn('⚠️  Large price variance detected - possible parsing issues');
    }
  }

  private logDetailedAnalysis(wonLeads: any[]) {
    console.log('🔍 ДЕТАЛЬНЫЙ АНАЛИЗ ВЫИГРАННЫХ СДЕЛОК:');
    console.log('=====================================');

    if (wonLeads.length === 0) {
      console.log('Нет выигранных сделок с ценой');
      return;
    }

    wonLeads.forEach((lead, index) => {
      const price = lead.price;
      const parsed = this.parsePrice(lead);

      console.log(`📊 Сделка ${index + 1}:`);
      console.log(`   ID: ${lead.id}`);
      console.log(`   Название: ${lead.name}`);
      console.log(`   Статус: ${lead.status_id}`);
      console.log(`   Цена в AmoCRM: "${price}"`);
      console.log(`   Распарсенная цена: ${parsed.toLocaleString()} THB`);
      console.log(`   Менеджер: ${lead.responsible_user_id}`);
      console.log(`   Дата создания: ${new Date(lead.created_at * 1000).toISOString()}`);
      if (lead.closed_at) {
        console.log(`   Дата закрытия: ${new Date(lead.closed_at * 1000).toISOString()}`);
      }
      console.log('---');
    });

    const total = wonLeads.reduce((sum, lead) => sum + this.parsePrice(lead), 0);
    console.log(`💰 ОБЩАЯ СУММА: ${total.toLocaleString()} THB`);
    console.log(`📈 КОЛИЧЕСТВО СДЕЛОК: ${wonLeads.length}`);
    console.log('=====================================\n');
  }

  async debugDealPrice(dealId: number): Promise<any> {
    try {
      const startDate = new Date('2024-01-01');
      const endDate = new Date();
      const deals = await this.amoService.getDealsInDateRange(startDate, endDate) || [];

      const deal = deals.find((d: any) => d.id === dealId);
      if (!deal) {
        return {
          error: `Deal ${dealId} not found in ${deals.length} deals`,
          availableDeals: deals.length
        };
      }

      const parsedPrice = this.parsePrice(deal);

      return {
        dealId: deal.id,
        name: deal.name,
        status_id: deal.status_id,
        mainPrice: deal.price,
        parsedPrice: parsedPrice,
        currency: 'THB',
        customFields: deal.custom_fields_values?.map((f: any) => ({
          name: f.field_name,
          value: f.values?.[0]?.value,
          parsedValue: this.parsePriceValue(f.values?.[0]?.value)
        })) || []
      };
    } catch (error) {
      this.logger.error(`Error in debugDealPrice: ${error.message}`);
      return { error: error.message };
    }
  }

  async getEnhancedAnalytics(start: Date, end: Date) {
    const basicAnalytics = await this.getSummary(start, end);

    try {
      // Сначала проверяем, есть ли вообще данные о событиях
      const totalEvents = await this.prisma.amoEvent.count({
        where: {
          dateCreated: {
            gte: start,
            lte: end,
          },
        },
      });

      if (totalEvents === 0) {
        // Нет данных о событиях - возвращаем заглушки
        return this.getEnhancedAnalyticsWithFallback(basicAnalytics, start, end);
      }

      // Есть данные - получаем полную аналитику
      const eventsInsights = await this.getEventsInsights(start, end);
      const eventsQuality = await this.calculateEventsDataQuality(start, end);
      const eventsFunnel = await this.getEventsFunnel(start, end);

      return {
        ...basicAnalytics,
        eventsInsights,
        eventsQuality,
        eventsFunnel,
        enhanced: true,
        enhancedTimestamp: new Date().toISOString(),
        hasEventsData: true,
      };
    } catch (error) {
      // Ошибка при получении данных о событиях
      this.logger.warn(`Error getting enhanced analytics: ${error.message}`);
      return this.getEnhancedAnalyticsWithFallback(basicAnalytics, start, end);
    }
  }

  private getEnhancedAnalyticsWithFallback(basicAnalytics: AnalyticsSummaryDto, start: Date, end: Date) {
    return {
      ...basicAnalytics,
      eventsInsights: {
        totalEvents: 0,
        uniqueLeadsCount: 0,
        eventsByType: [],
        avgEventsPerLead: 0,
        message: 'No events data available. Please run synchronization first.',
        hasData: false,
      },
      eventsQuality: {
        totalEvents: 0,
        eventsWithSource: 0,
        eventsWithUtm: 0,
        eventsWithResponsible: 0,
        sourceCoverage: 0,
        utmCoverage: 0,
        responsibleCoverage: 0,
        overallDataQuality: 0,
        message: 'No events data available. Run /api/analytics/sync/events to collect data.',
        hasData: false,
      },
      eventsFunnel: {
        period: { startDate: start, endDate: end },
        totalLeads: 0,
        stageCounts: {
          new_lead: 0,
          taken_into: 0,
          qualified: 0,
          meeting_scheduled: 0,
          meeting_completed: 0,
          deposit: 0,
          payment: 0,
        },
        conversionRates: {
          newToTaken: 0,
          takenToQualified: 0,
          qualifiedToMeeting: 0,
          meetingToCompleted: 0,
          completedToDeposit: 0,
          depositToPayment: 0,
          overallConversion: 0,
        },
        dropOffPoints: [],
        message: 'No events data available. Events funnel will be available after synchronization.',
        hasData: false,
      },
      enhanced: false,
      enhancedTimestamp: new Date().toISOString(),
      hasEventsData: false,
      warning: 'Events data not available. Run synchronization to collect events data from AmoCRM.',
      recommendation: {
        endpoint: 'POST /api/analytics/sync/events',
        description: 'Run manual synchronization to collect events data',
        parameters: '?days=7 (optional, default: 7 days)',
      },
    };
  }

  private async getEventsInsights(start: Date, end: Date) {
    try {
      const totalEvents = await this.prisma.amoEvent.count({
        where: {
          dateCreated: {
            gte: start,
            lte: end,
          },
        },
      });

      if (totalEvents === 0) {
        return {
          totalEvents: 0,
          uniqueLeadsCount: 0,
          eventsByType: [],
          avgEventsPerLead: 0,
          hasData: false,
          message: 'No events data available',
        };
      }

      const uniqueLeads = await this.prisma.amoEvent.findMany({
        where: {
          dateCreated: {
            gte: start,
            lte: end,
          },
        },
        distinct: ['leadId'],
        select: { leadId: true },
      });

      const eventsByType = await this.prisma.amoEvent.groupBy({
        by: ['eventType'],
        where: {
          dateCreated: {
            gte: start,
            lte: end,
          },
        },
        _count: { id: true },
        orderBy: { _count: { id: 'desc' } },
      });

      return {
        totalEvents,
        uniqueLeadsCount: uniqueLeads.length,
        eventsByType: eventsByType.map(item => ({
          type: item.eventType || 'unknown',
          count: item._count?.id || 0,
          percentage: totalEvents > 0 ? ((item._count?.id || 0) / totalEvents) * 100 : 0,
        })),
        avgEventsPerLead: uniqueLeads.length > 0 ? totalEvents / uniqueLeads.length : 0,
        hasData: true,
      };
    } catch (error) {
      this.logger.error('Error getting events insights:', error);
      return {
        totalEvents: 0,
        uniqueLeadsCount: 0,
        eventsByType: [],
        avgEventsPerLead: 0,
        hasData: false,
        error: error.message,
      };
    }
  }

  private async calculateEventsDataQuality(start: Date, end: Date) {
    try {
      const totalEvents = await this.prisma.amoEvent.count({
        where: {
          dateCreated: {
            gte: start,
            lte: end,
          },
        },
      });

      if (totalEvents === 0) {
        return {
          totalEvents: 0,
          eventsWithSource: 0,
          eventsWithUtm: 0,
          eventsWithResponsible: 0,
          sourceCoverage: 0,
          utmCoverage: 0,
          responsibleCoverage: 0,
          overallDataQuality: 0,
          hasData: false,
          message: 'No events data available',
        };
      }

      const eventsWithSource = await this.prisma.amoEvent.count({
        where: {
          dateCreated: {
            gte: start,
            lte: end,
          },
          leadLeadSource: { not: null },
        },
      });

      const eventsWithUtm = await this.prisma.amoEvent.count({
        where: {
          dateCreated: {
            gte: start,
            lte: end,
          },
          OR: [
            { leadUtmSource: { not: null } },
            { leadUtmMedium: { not: null } },
            { leadUtmCampaign: { not: null } },
          ],
        },
      });

      const eventsWithResponsible = await this.prisma.amoEvent.count({
        where: {
          dateCreated: {
            gte: start,
            lte: end,
          },
          leadResponsibleUserName: { not: null },
        },
      });

      return {
        totalEvents,
        eventsWithSource,
        eventsWithUtm,
        eventsWithResponsible,
        sourceCoverage: totalEvents > 0 ? (eventsWithSource / totalEvents) * 100 : 0,
        utmCoverage: totalEvents > 0 ? (eventsWithUtm / totalEvents) * 100 : 0,
        responsibleCoverage: totalEvents > 0 ? (eventsWithResponsible / totalEvents) * 100 : 0,
        overallDataQuality: totalEvents > 0 ?
          ((eventsWithSource + eventsWithUtm + eventsWithResponsible) / (totalEvents * 3)) * 100 : 0,
        hasData: true,
      };
    } catch (error) {
      this.logger.error('Error calculating events data quality:', error);
      return {
        totalEvents: 0,
        eventsWithSource: 0,
        eventsWithUtm: 0,
        eventsWithResponsible: 0,
        sourceCoverage: 0,
        utmCoverage: 0,
        responsibleCoverage: 0,
        overallDataQuality: 0,
        hasData: false,
        error: error.message,
      };
    }
  }

  async getEventsFunnel(startDate: Date, endDate: Date) {
    try {
      const totalEvents = await this.prisma.amoEvent.count({
        where: {
          dateCreated: {
            gte: startDate,
            lte: endDate,
          },
        },
      });

      if (totalEvents === 0) {
        return {
          period: { startDate, endDate },
          totalLeads: 0,
          stageCounts: {
            new_lead: 0,
            taken_into: 0,
            qualified: 0,
            meeting_scheduled: 0,
            meeting_completed: 0,
            deposit: 0,
            payment: 0,
          },
          conversionRates: {
            newToTaken: 0,
            takenToQualified: 0,
            qualifiedToMeeting: 0,
            meetingToCompleted: 0,
            completedToDeposit: 0,
            depositToPayment: 0,
            overallConversion: 0,
          },
          dropOffPoints: [],
          hasData: false,
          message: 'No events data available',
        };
      }

      const events = await this.prisma.amoEvent.findMany({
        where: {
          dateCreated: {
            gte: startDate,
            lte: endDate,
          },
        },
        select: {
          leadId: true,
          leadNewLead: true,
          leadTakenIntoWork: true,
          leadQualified: true,
          leadMeetingIsScheduled: true,
          leadMeetingTookPlace: true,
          leadDeposit: true,
          leadTheFirstPaymentHasBeenMade: true,
        },
        orderBy: { dateCreated: 'asc' },
      });

      const leadStages = new Map<number, string>();

      events.forEach(event => {
        const leadId = event.leadId;
        if (!leadId) return;

        let currentStage = leadStages.get(leadId) || 'new_lead';

        if (event.leadTheFirstPaymentHasBeenMade) currentStage = 'payment';
        else if (event.leadDeposit) currentStage = 'deposit';
        else if (event.leadMeetingTookPlace) currentStage = 'meeting_completed';
        else if (event.leadMeetingIsScheduled) currentStage = 'meeting_scheduled';
        else if (event.leadQualified) currentStage = 'qualified';
        else if (event.leadTakenIntoWork) currentStage = 'taken_into';
        else if (event.leadNewLead) currentStage = 'new_lead';

        leadStages.set(leadId, currentStage);
      });

      const stageCounts = {
        new_lead: 0,
        taken_into: 0,
        qualified: 0,
        meeting_scheduled: 0,
        meeting_completed: 0,
        deposit: 0,
        payment: 0,
      };

      leadStages.forEach(stage => {
        if (stageCounts[stage] !== undefined) {
          stageCounts[stage]++;
        }
      });

      const conversionRates = this.calculateFunnelConversionRates(stageCounts);

      return {
        period: { startDate, endDate },
        totalLeads: leadStages.size,
        stageCounts,
        conversionRates,
        dropOffPoints: this.calculateFunnelDropOffPoints(stageCounts),
        hasData: true,
      };
    } catch (error) {
      this.logger.error('Error getting events funnel:', error);
      return {
        period: { startDate, endDate },
        totalLeads: 0,
        stageCounts: {
          new_lead: 0,
          taken_into: 0,
          qualified: 0,
          meeting_scheduled: 0,
          meeting_completed: 0,
          deposit: 0,
          payment: 0,
        },
        conversionRates: {
          newToTaken: 0,
          takenToQualified: 0,
          qualifiedToMeeting: 0,
          meetingToCompleted: 0,
          completedToDeposit: 0,
          depositToPayment: 0,
          overallConversion: 0,
        },
        dropOffPoints: [],
        hasData: false,
        error: error.message,
      };
    }
  }

  private calculateFunnelConversionRates(stageCounts: any) {
    return {
      newToTaken: stageCounts.new_lead > 0 ?
        (stageCounts.taken_into / stageCounts.new_lead) * 100 : 0,
      takenToQualified: stageCounts.taken_into > 0 ?
        (stageCounts.qualified / stageCounts.taken_into) * 100 : 0,
      qualifiedToMeeting: stageCounts.qualified > 0 ?
        (stageCounts.meeting_scheduled / stageCounts.qualified) * 100 : 0,
      meetingToCompleted: stageCounts.meeting_scheduled > 0 ?
        (stageCounts.meeting_completed / stageCounts.meeting_scheduled) * 100 : 0,
      completedToDeposit: stageCounts.meeting_completed > 0 ?
        (stageCounts.deposit / stageCounts.meeting_completed) * 100 : 0,
      depositToPayment: stageCounts.deposit > 0 ?
        (stageCounts.payment / stageCounts.deposit) * 100 : 0,
      overallConversion: stageCounts.new_lead > 0 ?
        (stageCounts.payment / stageCounts.new_lead) * 100 : 0,
    };
  }

  private calculateFunnelDropOffPoints(stageCounts: any) {
    const stages = [
      'new_lead',
      'taken_into',
      'qualified',
      'meeting_scheduled',
      'meeting_completed',
      'deposit',
      'payment',
    ];

    const dropOffs: any[] = [];

    for (let i = 0; i < stages.length - 1; i++) {
      const currentStage = stages[i];
      const nextStage = stages[i + 1];
      const currentCount = stageCounts[currentStage];
      const nextCount = stageCounts[nextStage];

      if (currentCount > 0) {
        const dropOff = currentCount - nextCount;
        const dropOffRate = (dropOff / currentCount) * 100;
        const conversionRate = 100 - dropOffRate;

        dropOffs.push({
          from: currentStage.replace('_', ' '),
          to: nextStage.replace('_', ' '),
          dropOffCount: dropOff,
          dropOffRate: dropOffRate,
          conversionRate: conversionRate,
        });
      }
    }

    return dropOffs;
  }

  async getEventsSourcesAnalytics(startDate: Date, endDate: Date) {
    try {
      const totalEvents = await this.prisma.amoEvent.count({
        where: {
          dateCreated: {
            gte: startDate,
            lte: endDate,
          },
        },
      });

      if (totalEvents === 0) {
        return {
          period: { startDate, endDate },
          sources: [],
          hasData: false,
          message: 'No events data available',
        };
      }

      const sourcesData = await this.prisma.amoEvent.groupBy({
        by: ['leadLeadSource'],
        where: {
          dateCreated: {
            gte: startDate,
            lte: endDate,
          },
          leadLeadSource: { not: null },
        },
        _count: {
          leadId: true,
        },
        _sum: {
          leadQualified: true,
          leadDeposit: true,
          commission: true,
        },
        orderBy: { _count: { leadId: 'desc' } },
      });

      const sources = sourcesData.map(source => ({
        source: source.leadLeadSource,
        metrics: {
          totalLeads: source._count?.leadId || 0,
          qualifiedLeads: source._sum?.leadQualified || 0,
          deposits: source._sum?.leadDeposit || 0,
          commission: this.convertToNumber(source._sum?.commission) || 0,
        },
        conversionRates: {
          toQualified: (source._count?.leadId || 0) > 0 ?
            ((source._sum?.leadQualified || 0) / (source._count?.leadId || 0)) * 100 : 0,
          toDeposit: (source._count?.leadId || 0) > 0 ?
            ((source._sum?.leadDeposit || 0) / (source._count?.leadId || 0)) * 100 : 0,
        },
      }));

      return {
        period: { startDate, endDate },
        sources,
        hasData: sources.length > 0,
        totalSources: sources.length,
      };
    } catch (error) {
      this.logger.error('Error getting events sources analytics:', error);
      return {
        period: { startDate, endDate },
        sources: [],
        hasData: false,
        error: error.message,
      };
    }
  }

  async getEventsManagersAnalytics(startDate: Date, endDate: Date) {
    try {
      const totalEvents = await this.prisma.amoEvent.count({
        where: {
          dateCreated: {
            gte: startDate,
            lte: endDate,
          },
        },
      });

      if (totalEvents === 0) {
        return {
          period: { startDate, endDate },
          managers: [],
          hasData: false,
          message: 'No events data available',
        };
      }

      const managersData = await this.prisma.amoEvent.groupBy({
        by: ['leadResponsibleUserName'],
        where: {
          dateCreated: {
            gte: startDate,
            lte: endDate,
          },
          leadResponsibleUserName: { not: null },
        },
        _count: {
          leadId: true,
        },
        _sum: {
          leadQualified: true,
          leadMeetingIsScheduled: true,
          leadMeetingTookPlace: true,
          leadDeposit: true,
          commission: true,
        },
        orderBy: { _sum: { commission: 'desc' } },
      });

      const managers = managersData.map(manager => ({
        manager: manager.leadResponsibleUserName,
        metrics: {
          totalLeads: manager._count?.leadId || 0,
          qualifiedLeads: manager._sum?.leadQualified || 0,
          meetingsScheduled: manager._sum?.leadMeetingIsScheduled || 0,
          meetingsCompleted: manager._sum?.leadMeetingTookPlace || 0,
          deposits: manager._sum?.leadDeposit || 0,
          commission: this.convertToNumber(manager._sum?.commission) || 0,
        },
        conversionRates: {
          toQualified: (manager._count?.leadId || 0) > 0 ?
            ((manager._sum?.leadQualified || 0) / (manager._count?.leadId || 0)) * 100 : 0,
          toMeeting: (manager._sum?.leadQualified || 0) > 0 ?
            ((manager._sum?.leadMeetingIsScheduled || 0) / (manager._sum?.leadQualified || 1)) * 100 : 0,
          toDeposit: (manager._sum?.leadMeetingTookPlace || 0) > 0 ?
            ((manager._sum?.leadDeposit || 0) / (manager._sum?.leadMeetingTookPlace || 1)) * 100 : 0,
        },
        avgCommissionPerLead: (manager._count?.leadId || 0) > 0 ?
          (this.convertToNumber(manager._sum?.commission) || 0) / (manager._count?.leadId || 0) : 0,
      }));

      return {
        period: { startDate, endDate },
        managers,
        hasData: managers.length > 0,
        totalManagers: managers.length,
      };
    } catch (error) {
      this.logger.error('Error getting events managers analytics:', error);
      return {
        period: { startDate, endDate },
        managers: [],
        hasData: false,
        error: error.message,
      };
    }
  }

  // Вспомогательный метод для конвертации Decimal в число
  private convertToNumber(value: any): number {
    if (value === null || value === undefined) return 0;
    if (typeof value === 'number') return value;
    if (typeof value === 'object' && value !== null) {
      // Для Prisma Decimal типа
      if (typeof value.toNumber === 'function') {
        return value.toNumber();
      }
      // Если есть свойство toString
      const num = parseFloat(value.toString());
      return isNaN(num) ? 0 : num;
    }
    const num = parseFloat(value);
    return isNaN(num) ? 0 : num;
  }

  async getLeadJourney(leadId: number) {
    try {
      const events = await this.prisma.amoEvent.findMany({
        where: { leadId: leadId },
        orderBy: { eventCreatedAt: 'asc' },
      });

      const dealEvents = await this.prisma.dealEvent.findMany({
        where: { deal: { externalId: leadId } },
        orderBy: { eventDate: 'asc' },
      });

      const leadData = await this.amoService.getLeadDetails(leadId);

      return {
        leadId,
        leadName: leadData?.name || 'Unknown',
        leadData: {
          status: leadData?.status?.name,
          pipeline: leadData?.pipeline?.name,
          responsible: leadData?.responsible_user?.name,
          dateCreated: leadData?.created_at ? new Date(leadData.created_at * 1000) : null,
        },
        events: events.map(event => ({
          id: event.id,
          eventId: event.eventId,
          type: event.eventType,
          dateCreated: event.dateCreated,
          timestamp: event.eventCreatedAt,
          responsible: event.eventCreatedById,
          status: event.leadStatusName,
          oldStatus: event.eventOldStatusId,
          metadata: {
            source: event.leadLeadSource,
            market: event.leadMarketRequest,
            qualified: event.leadQualified,
            meeting: event.leadMeetingIsScheduled,
          },
        })),
        dealEvents,
        totalEvents: events.length + dealEvents.length,
        eventTypes: [...new Set(events.map(e => e.eventType).filter(Boolean))],
      };
    } catch (error) {
      this.logger.error(`Error getting lead journey for ${leadId}:`, error);
      return {
        leadId,
        error: error.message,
        events: [],
        dealEvents: [],
        totalEvents: 0,
      };
    }
  }

  async getResponseSpeedAnalytics(startDate: Date, endDate: Date) {
    try {
      const totalEvents = await this.prisma.amoEvent.count({
        where: {
          dateCreated: {
            gte: startDate,
            lte: endDate,
          },
        },
      });

      if (totalEvents === 0) {
        return {
          period: { startDate, endDate },
          totalEvents: 0,
          speedAnalysis: [],
          recommendations: ['No events data available. Run synchronization first.'],
          hasData: false,
        };
      }

      const events = await this.prisma.amoEvent.findMany({
        where: {
          dateCreated: {
            gte: startDate,
            lte: endDate,
          },
          OR: [
            { leadFirstCallSpeed: { not: null } },
            { leadFirstMessageSpeed: { not: null } },
          ],
        },
        select: {
          leadFirstCallSpeed: true,
          leadFirstMessageSpeed: true,
          leadQualified: true,
          leadDeposit: true,
          commission: true,
        },
      });

      if (events.length === 0) {
        return {
          period: { startDate, endDate },
          totalEvents: 0,
          speedAnalysis: [],
          recommendations: ['No response speed data available in events.'],
          hasData: false,
        };
      }

      const speedGroups: any = {
        veryFast: { count: 0, qualified: 0, deposits: 0, revenue: 0 },
        fast: { count: 0, qualified: 0, deposits: 0, revenue: 0 },
        medium: { count: 0, qualified: 0, deposits: 0, revenue: 0 },
        slow: { count: 0, qualified: 0, deposits: 0, revenue: 0 },
        verySlow: { count: 0, qualified: 0, deposits: 0, revenue: 0 },
      };

      events.forEach(event => {
        const callSpeed = event.leadFirstCallSpeed || event.leadFirstMessageSpeed || 0;
        let group = 'verySlow';

        if (callSpeed > 0) {
          if (callSpeed <= 300) group = 'veryFast';
          else if (callSpeed <= 900) group = 'fast';
          else if (callSpeed <= 3600) group = 'medium';
          else if (callSpeed <= 14400) group = 'slow';
        }

        speedGroups[group].count++;
        if (event.leadQualified) speedGroups[group].qualified++;
        if (event.leadDeposit) speedGroups[group].deposits++;
        if (event.commission) speedGroups[group].revenue += this.convertToNumber(event.commission);
      });

      const formatSpeedGroup = (groupName: string, groupData: any) => ({
        group: this.formatSpeedGroupName(groupName),
        count: groupData.count,
        qualified: groupData.qualified,
        deposits: groupData.deposits,
        revenue: groupData.revenue,
        qualificationRate: groupData.count > 0 ? (groupData.qualified / groupData.count) * 100 : 0,
        depositRate: groupData.count > 0 ? (groupData.deposits / groupData.count) * 100 : 0,
        avgRevenue: groupData.count > 0 ? groupData.revenue / groupData.count : 0,
      });

      const recommendations: string[] = [];

      const verySlowPercentage = speedGroups.verySlow.count /
        (speedGroups.veryFast.count + speedGroups.fast.count + speedGroups.medium.count +
          speedGroups.slow.count + speedGroups.verySlow.count) * 100;

      if (verySlowPercentage > 30) {
        recommendations.push('Более 30% лидов обрабатываются очень медленно. Рекомендуется внедрить систему оповещений о новых лидах.');
      }

      if (speedGroups.veryFast.qualificationRate > speedGroups.verySlow.qualificationRate * 2) {
        recommendations.push('Быстрый ответ увеличивает конверсию в квалификацию более чем в 2 раза. Ускорьте время реакции менеджеров.');
      }

      if (recommendations.length === 0) {
        recommendations.push('Response times are within acceptable ranges.');
      }

      return {
        period: { startDate, endDate },
        totalEvents: events.length,
        speedAnalysis: [
          formatSpeedGroup('veryFast', speedGroups.veryFast),
          formatSpeedGroup('fast', speedGroups.fast),
          formatSpeedGroup('medium', speedGroups.medium),
          formatSpeedGroup('slow', speedGroups.slow),
          formatSpeedGroup('verySlow', speedGroups.verySlow),
        ],
        recommendations,
        hasData: true,
      };
    } catch (error) {
      this.logger.error('Error getting response speed analytics:', error);
      return {
        period: { startDate, endDate },
        totalEvents: 0,
        speedAnalysis: [],
        recommendations: ['Error processing response speed data.'],
        hasData: false,
        error: error.message,
      };
    }
  }

  private formatSpeedGroupName(group: string): string {
    const labels: Record<string, string> = {
      veryFast: 'Очень быстро (до 5 мин)',
      fast: 'Быстро (5-15 мин)',
      medium: 'Средне (15-60 мин)',
      slow: 'Медленно (1-4 ч)',
      verySlow: 'Очень медленно (4+ ч)',
    };
    return labels[group] || group;
  }

  async syncEvents(startDate?: Date, endDate?: Date) {
    const syncStart = startDate || new Date(Date.now() - 7 * 24 * 60 * 60 * 1000);
    const syncEnd = endDate || new Date();

    // Проверяем, есть ли уже данные
    const existingEvents = await this.prisma.amoEvent.count({
      where: {
        dateCreated: {
          gte: syncStart,
          lte: syncEnd,
        },
      },
    });

    return {
      message: existingEvents > 0
        ? `Already have ${existingEvents} events in this period. Run through AmoEventsService for resync.`
        : 'No events data available. Run synchronization through AmoEventsService.',
      endpoints: [
        'POST /amo-events/sync - sync events for custom period',
        'POST /amo-events/sync/recent - sync last 7 days',
      ],
      existingEvents,
      recommendedPeriod: {
        startDate: syncStart.toISOString(),
        endDate: syncEnd.toISOString(),
      },
      instructions: 'Use AmoEventsService for event synchronization. Analytics will update automatically after sync.',
    };
  }

  // Новый метод для проверки состояния данных о событиях
  async checkEventsDataStatus() {
    const totalEvents = await this.prisma.amoEvent.count();
    const lastEvent = await this.prisma.amoEvent.findFirst({
      orderBy: { dateCreated: 'desc' },
      select: { dateCreated: true, eventType: true, leadId: true },
    });

    const eventsByType = await this.prisma.amoEvent.groupBy({
      by: ['eventType'],
      _count: { id: true },
      orderBy: { _count: { id: 'desc' } },
    });

    return {
      hasData: totalEvents > 0,
      totalEvents,
      lastEvent: lastEvent ? {
        date: lastEvent.dateCreated,
        type: lastEvent.eventType,
        leadId: lastEvent.leadId,
      } : null,
      eventTypes: eventsByType.map(item => ({
        type: item.eventType || 'unknown',
        count: item._count?.id || 0,
      })),
      recommendations: totalEvents === 0 ? [
        'Run synchronization: POST /api/amo-events/sync',
        'Check AmoCRM connection and credentials',
        'Verify custom field mappings in AmoEventsService',
      ] : [
        'Data is available and ready for analysis',
        `Last sync: ${lastEvent?.dateCreated}`,
        'Use enhanced analytics endpoints for detailed insights',
      ],
    };
  }
}
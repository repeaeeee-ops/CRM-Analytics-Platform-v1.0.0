import { Injectable, Logger } from '@nestjs/common';
import { HttpService } from '@nestjs/axios';
import { firstValueFrom, throwError, TimeoutError } from 'rxjs';
import { catchError, timeout } from 'rxjs/operators';
import { AmoAuthService } from './amo-auth.service';

@Injectable()
export class AmoService {
  private readonly logger = new Logger(AmoService.name);
  private readonly baseUrl = 'https://ibgpropertyhkt.amocrm.ru/api/v4';

  // Simple in-memory cache
  private cache = new Map<string, { data: any; expiresAt: number }>();
  private readonly CACHE_TTL = 5 * 60 * 1000; // 5 minutes

  // In-flight requests deduplication
  private inflightRequests = new Map<string, Promise<any>>();
  private rangeInflightRequests = new Map<string, Promise<any[]>>();

  // Safety limits
  private readonly MAX_PAGES = 40;
  private readonly MAX_LEADS = 10000;
  private readonly REQUEST_TIMEOUT = 60000; // 60 seconds timeout (увеличено для медленного AmoCRM API)

  constructor(
    private readonly httpService: HttpService,
    private readonly amoAuthService: AmoAuthService,
  ) { }

  public clearCache() {
    this.cache.clear();
    this.inflightRequests.clear();
    this.rangeInflightRequests.clear();
    this.logger.log('AmoCRM cache cleared');
  }

  private async sleep(ms: number) {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }

  private async makeAuthenticatedRequest(url: string, params: any = {}, useCache = false, retryCount = 0): Promise<any> {
    // Ensure params are sorted to create a consistent cache key
    const sortedParams = Object.keys(params).sort().reduce((acc, key) => {
      acc[key] = params[key];
      return acc;
    }, {});
    const cacheKey = `${url}?${JSON.stringify(sortedParams)}`;

    if (useCache) {
      const cached = this.cache.get(cacheKey);
      if (cached && Date.now() < cached.expiresAt) {
        this.logger.debug(`Returning cached response for ${url} with params ${JSON.stringify(sortedParams)}`);
        return cached.data;
      }
    }

    // Check for in-flight request
    if (this.inflightRequests.has(cacheKey)) {
      this.logger.debug(`Joining in-flight request for: ${url}`);
      return this.inflightRequests.get(cacheKey);
    }

    const maxRetries = 5;

    const requestPromise = (async () => {
      try {
        const token = await this.amoAuthService.getAccessToken();
        const startTime = Date.now();
        this.logger.debug(`Making request to ${url} with params: ${JSON.stringify(params)}`);

        const response = await firstValueFrom(
          this.httpService.get(url, {
            headers: {
              'Authorization': `Bearer ${token}`,
            },
            params,
          }).pipe(
            timeout(this.REQUEST_TIMEOUT),
            catchError(err => {
              if (err instanceof TimeoutError) {
                this.logger.error(`Request to ${url} timed out after ${this.REQUEST_TIMEOUT}ms`);
              }
              return throwError(() => err);
            })
          ),
        );

        const duration = Date.now() - startTime;
        this.logger.debug(`Request to ${url} completed in ${duration}ms.`);

        if (useCache) {
          this.cache.set(cacheKey, {
            data: response.data,
            expiresAt: Date.now() + this.CACHE_TTL,
          });
        }

        return response.data;
      } catch (error) {
        this.logger.error(`Request failed for ${url}: ${error.message}`);

        // Handle Timeout - Retry
        if (error instanceof TimeoutError && retryCount < maxRetries) {
          const waitTimeMs = 2000 * (retryCount + 1); // 2s, 4s, 6s
          this.logger.warn(`Request timed out, retrying in ${waitTimeMs}ms (Attempt ${retryCount + 1}/${maxRetries})`);
          await this.sleep(waitTimeMs);
          this.inflightRequests.delete(cacheKey);
          return this.makeAuthenticatedRequest(url, params, useCache, retryCount + 1);
        }

        // Handle 401 Unauthorized - Refresh Token
        if (error.response?.status === 401 && retryCount < maxRetries) {
          this.logger.warn(`Received 401, attempting to refresh token (Attempt ${retryCount + 1}/${maxRetries})`);
          await this.amoAuthService.refreshTokens();

          // Remove the lock before retrying to avoid deadlock
          this.inflightRequests.delete(cacheKey);
          return this.makeAuthenticatedRequest(url, params, useCache, retryCount + 1);
        }

        // Handle 429 Too Many Requests
        if (error.response?.status === 429 && retryCount < maxRetries) {
          const retryAfterHeader = error.response.headers['retry-after'];
          let waitTimeMs = 1000 * Math.pow(2, retryCount);

          if (retryAfterHeader) {
            const retryAfterSeconds = parseInt(retryAfterHeader, 10);
            if (!isNaN(retryAfterSeconds)) {
              waitTimeMs = (retryAfterSeconds + 1) * 1000;
            }
          }

          this.logger.warn(`AmoCRM rate limited (429). Will retry in ${waitTimeMs}ms (Attempt ${retryCount + 1}/${maxRetries})`);
          await this.sleep(waitTimeMs);

          this.inflightRequests.delete(cacheKey);
          return this.makeAuthenticatedRequest(url, params, useCache, retryCount + 1);
        }

        // Handle Timeout
        if (error instanceof TimeoutError && retryCount < 2) {
          this.logger.warn(`Request timed out, retrying... (Attempt ${retryCount + 1}/2)`);
          this.inflightRequests.delete(cacheKey);
          return this.makeAuthenticatedRequest(url, params, useCache, retryCount + 1);
        }

        if (retryCount >= maxRetries) {
          this.logger.error(`Max retries reached for ${url}. Last error: ${error.message}`);
        }

        throw error;
      }
    })();

    this.inflightRequests.set(cacheKey, requestPromise);

    try {
      return await requestPromise;
    } finally {
      if (this.inflightRequests.get(cacheKey) === requestPromise) {
        this.inflightRequests.delete(cacheKey);
      }
    }
  }

  /**
   * Get detailed information about a specific lead/deal
   */
  async getLeadDetails(leadId: number): Promise<any> {
    const url = `${this.baseUrl}/leads/${leadId}`;
    return this.makeAuthenticatedRequest(url, {
      with: 'contacts,companies',
    }, true);
  }

  /**
   * Get lead notes
   */
  async getLeadNotes(leadId: number, page: number = 1, limit: number = 250): Promise<any> {
    const url = `${this.baseUrl}/leads/${leadId}/notes`;
    return this.makeAuthenticatedRequest(url, {
      page,
      limit,
    }, false);
  }

  /**
   * Get lead calls (if using AmoCRM calls)
   */
  async getLeadCalls(leadId: number, page: number = 1): Promise<any> {
    const url = `${this.baseUrl}/calls`;
    return this.makeAuthenticatedRequest(url, {
      page,
      filter: {
        entity_id: leadId,
        entity_type: 'leads',
      },
    }, false);
  }

  /**
   * Get lead timeline events
   */
  async getLeadEvents(leadId: number, page: number = 1): Promise<any> {
    const url = `${this.baseUrl}/events`;
    return this.makeAuthenticatedRequest(url, {
      page,
      filter: {
        entity_id: leadId,
        entity_type: 'lead',
      },
    }, false);
  }

  async getDeals(page: number = 1, limit: number = 250) {
    const url = `${this.baseUrl}/leads`;
    return this.makeAuthenticatedRequest(url, {
      page,
      limit,
      with: 'contacts,companies',
    }, true);
  }

  private validateDates(start: Date, end: Date): void {
    if (start > end) {
      throw new Error(`Start date cannot be after end date. Start: ${start.toISOString()}, End: ${end.toISOString()}`);
    }

    const now = new Date();
    if (start > now) {
      throw new Error(`Start date cannot be in the future. Start: ${start.toISOString()}, Now: ${now.toISOString()}`);
    }
    if (end > now) {
      throw new Error(`End date cannot be in the future. End: ${end.toISOString()}, Now: ${now.toISOString()}`);
    }
  }

  async getLeadsInRange(from: number, to: number): Promise<any[]> {
    const url = `${this.baseUrl}/leads`;
    const allLeads: any[] = [];
    let page = 1;
    const limit = 250;
    let hasMore = true;

    this.logger.log(`🚀 Fetching leads for date range: ${new Date(from * 1000).toISOString()} - ${new Date(to * 1000).toISOString()}`);
    this.logger.log(`🚀 Using timestamps: ${from} - ${to}`);

    try {
      while (hasMore) {
        if (page > this.MAX_PAGES) {
          this.logger.warn(`Safety limit reached: MAX_PAGES (${this.MAX_PAGES}) exceeded. Stopping fetch.`);
          break;
        }
        if (allLeads.length >= this.MAX_LEADS) {
          this.logger.warn(`Safety limit reached: MAX_LEADS (${this.MAX_LEADS}) exceeded. Stopping fetch.`);
          break;
        }

        const params = {
          page,
          limit,
          with: 'contacts,companies',
          filter: {
            created_at: {
              from,
              to
            }
          }
        };

        this.logger.debug(`Fetching page ${page}...`);
        const response = await this.makeAuthenticatedRequest(url, params, false);

        const leads = response?._embedded?.leads || [];
        allLeads.push(...leads);

        this.logger.log(`Page ${page} fetched: ${leads.length} leads. Total: ${allLeads.length}`);

        // Проверяем наличие следующей страницы
        if (!response?._links?.next || leads.length < limit) {
          hasMore = false;
        } else {
          page++;
        }

        // Небольшая задержка между запросами чтобы не превысить лимиты
        if (hasMore) {
          await this.sleep(100);
        }
      }

      this.logger.log(`✅ Finished fetching leads. Total leads: ${allLeads.length}`);
      return allLeads;

    } catch (error) {
      this.logger.error(`Error in getLeadsInRange: ${error.message}`);
      throw new Error(`AmoCRM Fetch Error: ${error.message}`);
    }
  }

  async getDealsInDateRange(startDate: Date, endDate: Date) {
    this.validateDates(startDate, endDate);

    // Используем переданные даты без изменений
    const fromTimestamp = Math.floor(startDate.getTime() / 1000);
    const toTimestamp = Math.floor(endDate.getTime() / 1000);

    // Детальное логирование для отладки
    this.logger.log('📅 ========== DATE RANGE DEBUG ==========');
    this.logger.log(`📅 Input startDate: ${startDate.toISOString()}`);
    this.logger.log(`📅 Input endDate: ${endDate.toISOString()}`);
    this.logger.log(`📅 Calculated fromTimestamp: ${fromTimestamp}`);
    this.logger.log(`📅 Calculated toTimestamp: ${toTimestamp}`);
    this.logger.log('📅 ======================================');

    const requestKey = `range-${fromTimestamp}-${toTimestamp}`;

    // Для запросов по диапазонам отключаем кеш чтобы всегда получать актуальные данные
    if (this.rangeInflightRequests.has(requestKey)) {
      this.logger.debug(`Reusing in-flight request for deals range: ${requestKey}`);
      return this.rangeInflightRequests.get(requestKey);
    }

    const fetchPromise = (async () => {
      try {
        return await this.getLeadsInRange(fromTimestamp, toTimestamp);
      } finally {
        this.rangeInflightRequests.delete(requestKey);
      }
    })();

    this.rangeInflightRequests.set(requestKey, fetchPromise);
    return fetchPromise;
  }

  async getDealEvents(dealId: number, page: number = 1) {
    const url = `${this.baseUrl}/leads/${dealId}/notes`;
    return this.makeAuthenticatedRequest(url, { page });
  }

  async getUsers() {
    const url = `${this.baseUrl}/users`;
    return this.makeAuthenticatedRequest(url, undefined, true);
  }

  async getPipelines() {
    const url = `${this.baseUrl}/leads/pipelines`;
    return this.makeAuthenticatedRequest(url, undefined, true);
  }

  async getPipelineStatuses(pipelineId?: number): Promise<any[]> {
    const pipelines = await this.getPipelines();
    const allPipelines = pipelines?._embedded?.pipelines || [];

    if (pipelineId) {
      const pipeline = allPipelines.find((p: any) => p.id === pipelineId);
      return pipeline?._embedded?.statuses || [];
    }

    return allPipelines[0]?._embedded?.statuses || [];
  }
}
import { Injectable, Logger, OnModuleInit } from '@nestjs/common';
import { PrismaService } from '../../shared/prisma/prisma.service';
import { AmoService } from '../analytics/amo/amo.service';
import { CreateAmoEventDto } from '../analytics/amo/entities/amo-event.entity';
import { Cron, CronExpression } from '@nestjs/schedule';

@Injectable()
export class AmoEventsService implements OnModuleInit {
    private readonly logger = new Logger(AmoEventsService.name);

    // Кеш для маппинга ID → Имена
    private usersCache: Map<number, string> = new Map();
    private statusesCache: Map<number, { name: string; pipelineName: string }> = new Map();
    private pipelinesCache: Map<number, string> = new Map();

    // РЕАЛЬНЫЕ ID полей из твоего AmoCRM
    // ✅ ПОЛНЫЙ МАППИНГ ВСЕХ КАСТОМНЫХ ПОЛЕЙ из AmoCRM (100 полей)
    private readonly customFieldMapping = {
        // UTM & Tracking (19 полей)
        utm_source: 640833,
        utm_medium: 640835,
        utm_campaign: 640837,
        utm_term: 640839,
        utm_content: 640841,
        utm_referrer: 640843,
        _ym_uid: 640845,
        referrer: 640851,
        gclientid: 640863,
        gclid: 640865,
        cookies: 732029,
        
        // Lead Info (13 полей)
        request_location: 730965,
        partner_id: 715701,
        comment_for_a_partner: 715711,
        language: 722601,
        purpose_of_purchase: 722811,
        lead_source: 722813,
        market: 722819,
        preferred_areas: 722821,
        number_of_bedrooms: 722911,
        customer_category: 725587,
        property_type: 726475,
        source_details: 730861,
        лидоруб: 732139,
        агент: 732141,
        check_user: 733353,
        
        // Deal Info (5 полей)
        meeting_type: 730881,
        deal_type: 730883,
        decline_reason: 731123,
        date_of_start: 731135,
        deposit_date: 733087,
        
        // Forms & IDs (9 полей)
        checkbox: 731125,
        tranid: 731127,
        formname: 731451,
        formid: 731453,
        referer: 731455,
        lead_exchange: 731121,
        куда_отправить_презентацию: 733001,
        куда_отправить_каталог: 731571,
        meeting_time: 733317,
        orderid: 733003,
        paymentid: 733005,
        products: 733007,
        price: 733009,
        
        // Call Center (3 поля)
        confirmed_zoom_by_cc: 731295,
        qualified_by_cc: 731409,
        cc_responsible_user: 731411,
        lead_exchange_iteration: 733351,
        
        // Status Flags (14 полей) - чекбоксы
        new_lead: 731543,
        taken_into_work: 731545,
        no_answer: 731547,
        client_responded: 731549,
        qualified: 731551,
        meeting_is_scheduled: 731553,
        meeting_took_place: 731555,
        meeting_w_developer_done: 731557,
        deposit: 731559,
        the_first_payment_has_been_made: 731561,
        client_goal_met: 731563,
        aftersales_service: 731565,
        closed_reason_assigned: 731567,
        status_active: 731569,
        is_test: 733315,
        is_duplicate: 733319,
        
        // Additional (3 поля)
        quality_control: 731659,
        
        // Speed & Dates (5 полей)
        first_message_speed: 733103,
        first_call_speed: 733107,
        chat_resp_speed: 733113,
        
        // Agent & Quality (2 поля)
        initial_agent: 733303,
        
        // Financial (4 поля)
        commission: 733325,
        cpl: 733327,
        cpl_snapshot: 733329,
        call_success: 733331,
    };

    // ID статусов сделок (нужно будет настроить под твои статусы)
    private readonly statusIds = {
        new_lead: 62521806, // "Неразобранное" (First stage in your pipeline usually) or Lead Source stage
        in_progress: 62914178, // "Взяли в работу" / "Qualification" stage
        qualified: 62521842, // "Qualified" (Qualified by CC)
        meeting_scheduled: 62521850, // "Meeting is scheduled" (Meeting Time field exists for this)
        meeting_done: 62521858, // "Meeting took place"
        deposit: 62521866, // "Deposit" / "Deal Type" / "Date of deposit" context
        won: 142, // Success (Standard AmoCRM Success ID)
        lost: 143, // Closed/Lost (Standard AmoCRM Lost ID)
    };

    constructor(
        private readonly prisma: PrismaService,
        private readonly amoService: AmoService,
    ) {
        this.logger.log('AmoEventsService initialized with real field IDs');
    }

    /**
     * Вызывается при инициализации модуля (ПОСЛЕ конструктора)
     */
    async onModuleInit() {
        await this.loadReferenceDictionaries();
    }

    /**
     * Загрузить справочники (пользователи, статусы, воронки)
     */
    private async loadReferenceDictionaries() {
        try {
            this.logger.log('📚 Loading reference dictionaries from AmoCRM...');

            // Загружаем пользователей
            const usersResponse = await this.amoService.getUsers();
            const users = usersResponse._embedded?.users || [];
            users.forEach((user: any) => {
                this.usersCache.set(user.id, user.name);
            });
            this.logger.log(`✅ Loaded ${this.usersCache.size} users`);

            // Загружаем pipelines и статусы
            const pipelinesResponse = await this.amoService.getPipelines();
            const pipelines = pipelinesResponse._embedded?.pipelines || [];
            pipelines.forEach((pipeline: any) => {
                this.pipelinesCache.set(pipeline.id, pipeline.name);
                const statuses = pipeline._embedded?.statuses || [];
                statuses.forEach((status: any) => {
                    this.statusesCache.set(status.id, {
                        name: status.name,
                        pipelineName: pipeline.name,
                    });
                });
            });
            this.logger.log(`✅ Loaded ${this.pipelinesCache.size} pipelines and ${this.statusesCache.size} statuses`);
        } catch (error) {
            this.logger.error('❌ Failed to load reference dictionaries:', error.message);
        }
    }

    /**
     * Получить значение кастомного поля из сделки
     */
    private getCustomFieldValue(
        lead: any,
        fieldKey: keyof typeof this.customFieldMapping,
        fieldType: 'text' | 'numeric' | 'date' | 'boolean' = 'text'
    ): any {
        try {
            if (!lead?.custom_fields_values) {
                return null;
            }

            const fieldId = this.customFieldMapping[fieldKey];
            if (!fieldId) {
                return null;
            }

            const field = lead.custom_fields_values.find((f: any) => f.field_id === fieldId);

            if (!field?.values?.[0]) {
                return null;
            }

            const value = field.values[0].value;

            switch (fieldType) {
                case 'numeric':
                    const num = parseFloat(value);
                    return isNaN(num) ? null : num;
                case 'date':
                    const timestamp = parseInt(value);
                    return isNaN(timestamp) ? null : timestamp;
                case 'boolean':
                    return value === '1' || value === 'true' || value === true;
                default:
                    // Конвертируем Boolean в String для текстовых полей
                    if (typeof value === 'boolean') {
                        return value ? 'true' : 'false';
                    }
                    return value ? String(value) : null;
            }
        } catch (error) {
            return null;
        }
    }

    /**
     * Определить, является ли сделка квалифицированной
     */
    private isLeadQualified(lead: any): boolean {
        if (!lead.status_id) return false;

        const depositDate = this.getCustomFieldValue(lead, 'deposit_date', 'date');
        if (depositDate) return true;

        const qualifiedStatusIds = [
            this.statusIds.qualified,
            this.statusIds.meeting_scheduled,
            this.statusIds.won
        ];

        return qualifiedStatusIds.includes(Number(lead.status_id));
    }

    /**
     * Определить, была ли встреча
     */
    private hasMeeting(lead: any): boolean {
        if (!lead.status_id) return false;

        const meetingType = this.getCustomFieldValue(lead, 'meeting_type');
        if (meetingType && meetingType !== 'none' && meetingType !== '') {
            return true;
        }

        const meetingStatusIds = [
            this.statusIds.meeting_scheduled,
            50648525,
        ];

        return meetingStatusIds.includes(Number(lead.status_id));
    }

    /**
     * Извлечь UTM параметры из текста
     */
    private extractUtmFromText(text: string): any {
        const result: any = {};
        if (!text) return result;

        try {
            const utmRegex = /utm_(\w+)=([^&\s]+)/g;
            let match;
            while ((match = utmRegex.exec(text)) !== null) {
                const key = match[1].toLowerCase();
                const value = decodeURIComponent(match[2]);
                result[key] = value;
            }
        } catch (error) {
            // ignore
        }

        return result;
    }

    /**
     * Получить UTM параметры из заметок сделки
     */
    private async getUtmFromLead(leadId: number): Promise<any> {
        try {
            const events = await this.amoService.getDealEvents(leadId);

            if (!events || !events._embedded || !events._embedded.notes) {
                return {};
            }

            for (const event of events._embedded.notes) {
                if (event.note_type === 'common' && event.params?.text) {
                    const utmData = this.extractUtmFromText(event.params.text);
                    if (Object.keys(utmData).length > 0) {
                        return utmData;
                    }
                }
            }

            return {};
        } catch (error) {
            return {};
        }
    }

    /**
     * Получить телефон из контактов
     */
    private getContactPhone(contacts: any[]): string | undefined {
        if (!contacts || contacts.length === 0) return undefined;

        for (const contact of contacts) {
            if (contact.custom_fields_values) {
                const phoneField = contact.custom_fields_values.find((f: any) =>
                    f.field_code === 'PHONE' ||
                    f.field_name?.toLowerCase().includes('phone') ||
                    f.field_name?.toLowerCase().includes('телефон')
                );

                if (phoneField?.values?.[0]?.value) {
                    return phoneField.values[0].value;
                }
            }
        }

        return undefined;
    }

    /**
     * Получить ВСЕ телефоны из контактов (через запятую)
     */
    private getAllContactPhones(contacts: any[]): string | undefined {
        if (!contacts || contacts.length === 0) return undefined;

        const phones: string[] = [];
        for (const contact of contacts) {
            if (contact.custom_fields_values) {
                const phoneField = contact.custom_fields_values.find((f: any) =>
                    f.field_code === 'PHONE'
                );
                if (phoneField?.values) {
                    phones.push(...phoneField.values.map((v: any) => v.value));
                }
            }
        }
        return phones.length > 0 ? phones.join(', ') : undefined;
    }

    /**
     * Получить значение чекбокса (0 или 1)
     */
    private getCheckboxValue(lead: any, fieldKey: string): number {
        const value = this.getCustomFieldValue(lead, fieldKey as any);
        // Чекбоксы в AmoCRM возвращают true/false или 1/0
        if (value === true || value === 1 || value === '1') return 1;
        return 0;
    }

    /**
     * Извлечь дополнительные данные из заметок
     */
    private extractFromNotes(notes: any[], fieldName: string): string | undefined {
        if (!notes) return undefined;

        for (const note of notes) {
            if (note.params?.text) {
                const regex = new RegExp(`${fieldName}[=:]\\s*([^&\\s,;]+)`, 'i');
                const match = note.params.text.match(regex);
                if (match) return match[1];
            }
        }
        return undefined;
    }

    /**
     * Преобразовать данные AmoCRM в событие
     */
    async transformAmoDataToEvent(lead: any, event: any): Promise<CreateAmoEventDto> {
        try {
            // Получаем UTM данные
            const utmData = await this.getUtmFromLead(lead.id);

            // Определяем тип события
            let eventType = 'lead_updated';
            let isNewLead = false;

            if (event.note_type === 'call_in') eventType = 'call_in';
            if (event.note_type === 'call_out') eventType = 'call_out';
            if (event.note_type === 'common') eventType = 'note_added';
            if (event.note_type === 'lead_created') {
                eventType = 'lead_added';
                isNewLead = true;
            }

            // Получаем контакты
            const contacts = lead._embedded?.contacts || [];
            const contactPhone = this.getContactPhone(contacts);
            const allPhones = this.getAllContactPhones(contacts);

            // Получаем заметки для дополнительных данных
            const events = await this.amoService.getDealEvents(lead.id);
            const notes = events?._embedded?.notes || [];

            // Определяем статусы
            const isQualified = this.isLeadQualified(lead);
            const hasMeeting = this.hasMeeting(lead);
            const depositDate = this.getCustomFieldValue(lead, 'deposit_date', 'date');
            const hasDeposit = !!depositDate;
            const dateOfStart = this.getCustomFieldValue(lead, 'date_of_start', 'date');

            // Получаем комиссию и финансовые данные
            const commission = this.getCustomFieldValue(lead, 'commission', 'numeric');
            const cpl = this.getCustomFieldValue(lead, 'cpl', 'numeric');
            const cplSnapshot = this.getCustomFieldValue(lead, 'cpl_snapshot', 'numeric');
            const price = this.getCustomFieldValue(lead, 'price', 'numeric');

            // Формируем DTO
            const eventDto: CreateAmoEventDto = {
                eventId: `lead_${lead.id}_${event.id || Date.now()}_${eventType}`,

                // Core metadata
                dateCreated: new Date(),
                eventCreatedAt: event.created_at || Math.floor(Date.now() / 1000),
                eventType: eventType,
                eventCreatedById: event.responsible_user_id || lead.responsible_user_id,
                eventCreatedByName: this.usersCache.get(event.responsible_user_id || lead.responsible_user_id) || undefined,

                // Lead context
                leadId: lead.id,
                leadUrl: `https://${process.env.AMOCRM_BASE_DOMAIN || 'ibgpropertyhkt.amocrm.ru'}/leads/detail/${lead.id}`,
                leadCreatedAt: lead.created_at,
                leadUpdatedAt: lead.updated_at,
                leadResponsibleUserName: this.usersCache.get(lead.responsible_user_id) || `User ${lead.responsible_user_id}`,
                leadPipelineName: this.pipelinesCache.get(lead.pipeline_id) || 'Default',
                leadStatusName: this.statusesCache.get(lead.status_id)?.name || `Status ${lead.status_id}`,

                // ========================================
                // LEAD BASIC INFO
                // ========================================
                leadName: lead.name,
                leadStatusActive: !lead.is_deleted,
                leadResponsibleUserId: lead.responsible_user_id,
                leadPipelineId: lead.pipeline_id,
                leadStatusId: lead.status_id,
                eventOldStatusId: event.value_before?.status_id,

                // ========================================
                // LEAD CUSTOM FIELDS (основные)
                // ========================================
                leadRequestLocation: this.getCustomFieldValue(lead, 'request_location'),
                leadCustomerCategory: this.getCustomFieldValue(lead, 'customer_category'),
                leadLeadSource: this.getCustomFieldValue(lead, 'lead_source'),
                leadSourceDetails: this.getCustomFieldValue(lead, 'source_details'),
                leadLanguage: this.getCustomFieldValue(lead, 'language'),
                leadMeeting: this.getCustomFieldValue(lead, 'meeting_type'),
                leadDealType: this.getCustomFieldValue(lead, 'deal_type'),
                leadDeclineReason: this.getCustomFieldValue(lead, 'decline_reason'),
                leadDateOfDeposit: depositDate,
                leadDateOfStart: dateOfStart,
                leadPartnerId: this.getCustomFieldValue(lead, 'partner_id'),

                // ========================================
                // PROPERTY INFO
                // ========================================
                leadMarketRequest: this.getCustomFieldValue(lead, 'market'),
                leadPropertyType: this.getCustomFieldValue(lead, 'property_type'),
                leadPurposeOfPurchase: this.getCustomFieldValue(lead, 'purpose_of_purchase'),
                leadNumberOfBedrooms: this.getCustomFieldValue(lead, 'number_of_bedrooms'),
                leadPreferredAreas: this.getCustomFieldValue(lead, 'preferred_areas'),
                leadPrice: price,

                // ========================================
                // ADDITIONAL INFO (русские поля)
                // ========================================
                leadЛидоруб: this.getCustomFieldValue(lead, 'лидоруб'),
                leadАгент: this.getCustomFieldValue(lead, 'агент'),
                leadCheckUser: this.getCustomFieldValue(lead, 'check_user'),
                leadCommentForAPartner: this.getCustomFieldValue(lead, 'comment_for_a_partner'),
                leadQualityControl: this.getCustomFieldValue(lead, 'quality_control'),

                // ========================================
                // SPEED METRICS
                // ========================================
                leadFirstCallSpeed: this.getCustomFieldValue(lead, 'first_call_speed', 'numeric'),
                leadFirstMessageSpeed: this.getCustomFieldValue(lead, 'first_message_speed', 'numeric'),
                leadChatRespSpeed: this.getCustomFieldValue(lead, 'chat_resp_speed', 'numeric'),

                // ========================================
                // STATUS FLAGS (чекбоксы из AmoCRM)
                // ========================================
                leadNewLead: this.getCheckboxValue(lead, 'new_lead') === 1 || isNewLead,
                leadTakenIntoWork: this.getCheckboxValue(lead, 'taken_into_work') === 1,
                leadNoAnswer: this.getCheckboxValue(lead, 'no_answer') === 1,
                leadClientResponded: this.getCheckboxValue(lead, 'client_responded') === 1,
                leadQualified: this.getCheckboxValue(lead, 'qualified'),
                leadMeetingIsScheduled: this.getCheckboxValue(lead, 'meeting_is_scheduled'),
                leadMeetingTookPlace: this.getCheckboxValue(lead, 'meeting_took_place'),
                leadMeetingWDeveloperDone: this.getCheckboxValue(lead, 'meeting_w_developer_done'),
                leadDeposit: this.getCheckboxValue(lead, 'deposit'),
                leadTheFirstPaymentHasBeenMade: this.getCheckboxValue(lead, 'the_first_payment_has_been_made'),
                leadClientGoalMet: this.getCheckboxValue(lead, 'client_goal_met') === 1,
                leadAfterSalesService: this.getCheckboxValue(lead, 'aftersales_service') === 1,
                leadClosedReasonAssigned: this.getCheckboxValue(lead, 'closed_reason_assigned') === 1 ? 'Yes' : null,

                // ========================================
                // UTM & TRACKING (расширенные)
                // ========================================
                leadUtmSource: this.getCustomFieldValue(lead, 'utm_source') || utmData.source,
                leadUtmMedium: this.getCustomFieldValue(lead, 'utm_medium') || utmData.medium,
                leadUtmCampaign: this.getCustomFieldValue(lead, 'utm_campaign') || utmData.campaign,
                leadUtmTerm: this.getCustomFieldValue(lead, 'utm_term') || utmData.term,
                leadUtmContent: this.getCustomFieldValue(lead, 'utm_content') || utmData.content,
                leadUtmReferrer: this.getCustomFieldValue(lead, 'utm_referrer') || utmData.referrer,
                leadYmUid: this.getCustomFieldValue(lead, '_ym_uid') || this.extractFromNotes(notes, '_ym_uid'),
                leadCookies: this.getCustomFieldValue(lead, 'cookies'),
                leadReferer: this.getCustomFieldValue(lead, 'referer'),
                leadReferrer: this.getCustomFieldValue(lead, 'referrer'),
                leadGclientid: this.getCustomFieldValue(lead, 'gclientid'),
                leadGclid: this.getCustomFieldValue(lead, 'gclid'),

                // ========================================
                // AGENTS & CALL CENTER
                // ========================================
                leadInitialAgent: this.getCustomFieldValue(lead, 'initial_agent'),
                leadLeadExchange: this.getCustomFieldValue(lead, 'lead_exchange'),
                leadLeadExchangeIteration: this.getCustomFieldValue(lead, 'lead_exchange_iteration'),
                leadQualifiedByCC: this.getCustomFieldValue(lead, 'qualified_by_cc'),
                leadCCResponsibleUser: this.getCustomFieldValue(lead, 'cc_responsible_user'),
                leadConfirmedZoomByCC: this.getCustomFieldValue(lead, 'confirmed_zoom_by_cc'),

                // ========================================
                // FORMS & TRACKING
                // ========================================
                leadCheckbox: this.getCustomFieldValue(lead, 'checkbox'),
                leadTranid: this.getCustomFieldValue(lead, 'tranid'),
                leadMeetingTime: this.getCustomFieldValue(lead, 'meeting_time'),
                leadFormname: this.getCustomFieldValue(lead, 'formname'),
                leadFormid: this.getCustomFieldValue(lead, 'formid'),
                leadКудаОтправитьПрезентацию: this.getCustomFieldValue(lead, 'куда_отправить_презентацию'),
                leadКудаОтправитьКаталог: this.getCustomFieldValue(lead, 'куда_отправить_каталог'),
                leadOrderid: this.getCustomFieldValue(lead, 'orderid'),
                leadPaymentid: this.getCustomFieldValue(lead, 'paymentid'),
                leadProducts: this.getCustomFieldValue(lead, 'products'),

                // ========================================
                // CONTACTS
                // ========================================
                contactsId: contacts[0]?.id,
                contactsPhones: allPhones || contactPhone,

                // ========================================
                // FINANCIAL
                // ========================================
                commission: commission,
                cpl: cpl,
                cplSnapshot: cplSnapshot,
                callSuccess: this.getCustomFieldValue(lead, 'call_success'),

                // ========================================
                // QUALITY & TEST FLAGS
                // ========================================
                leadIsTest: this.getCheckboxValue(lead, 'is_test') === 1,
                leadIsDuplicate: this.getCheckboxValue(lead, 'is_duplicate') === 1,

                // ========================================
                // SYSTEM (для будущей расширяемости)
                // ========================================
                raw: {
                    lead: {
                        id: lead.id,
                        name: lead.name,
                        status_id: lead.status_id,
                        pipeline_id: lead.pipeline_id,
                        responsible_user_id: lead.responsible_user_id,
                    },
                    event: {
                        id: event.id,
                        type: event.note_type,
                        created_at: event.created_at,
                    },
                    custom_fields_count: lead.custom_fields_values?.length || 0,
                },
            };

            return eventDto;
        } catch (error) {
            this.logger.error(`Error transforming lead ${lead.id}:`, error);
            throw error;
        }
    }

    /**
     * Сохранить событие в БД (все 90+ полей)
     */
    private async saveEvent(eventDto: CreateAmoEventDto): Promise<void> {
        try {
            // ✅ Убираем все undefined значения (Prisma их не принимает)
            const cleanData = Object.fromEntries(
                Object.entries(eventDto).filter(([_, v]) => v !== undefined)
            );
            
            const dataToSave: any = {
                ...cleanData,
                // Убеждаемся что обязательные поля есть
                dateCreated: eventDto.dateCreated || new Date(),
                eventCreatedAt: eventDto.eventCreatedAt || Math.floor(Date.now() / 1000),
                eventType: eventDto.eventType || 'unknown',
            };

            await this.prisma.amoEvent.upsert({
                where: { eventId: eventDto.eventId },
                update: dataToSave,
                create: dataToSave,
            });

            this.logger.debug(`✅ Saved event ${eventDto.eventId} for lead ${eventDto.leadId}`);

        } catch (error) {
            this.logger.error(`❌ Error saving event ${eventDto.eventId}:`, error.message);
            // Не прерываем синхронизацию из-за одной ошибки
        }
    }

    /**
     * Синхронизировать события за период
     */
    async syncEventsForPeriod(startDate: Date, endDate: Date): Promise<{ total: number; new: number; updated: number }> {
        this.logger.log(`Starting sync from ${startDate.toISOString()} to ${endDate.toISOString()}`);

        try {
            const leads = await this.amoService.getDealsInDateRange(startDate, endDate);

            if (!leads || leads.length === 0) {
                this.logger.warn('No leads found for the period');
                return { total: 0, new: 0, updated: 0 };
            }

            this.logger.log(`Found ${leads.length} leads to process`);

            let newEvents = 0;

            for (let i = 0; i < leads.length; i++) {
                const lead = leads[i];

                try {
                    let events: any[] = [];
                    try {
                        const eventsResponse = await this.amoService.getDealEvents(lead.id);
                        events = eventsResponse?._embedded?.notes || [];
                    } catch (error) {
                        // ignore
                    }

                    if (events.length === 0) {
                        const baseEvent = {
                            id: lead.id,
                            created_at: lead.updated_at || lead.created_at,
                            note_type: 'lead_created',
                            responsible_user_id: lead.responsible_user_id,
                        };

                        try {
                            const eventDto = await this.transformAmoDataToEvent(lead, baseEvent);
                            await this.saveEvent(eventDto);
                            newEvents++;
                        } catch (error) {
                            this.logger.error(`❌ Error processing lead_created for lead ${lead.id}: ${error.message}`);
                            // Пропускаем проблемный лид и продолжаем
                        }
                    } else {
                        for (const event of events) {
                            try {
                                const eventDto = await this.transformAmoDataToEvent(lead, event);
                                await this.saveEvent(eventDto);
                                newEvents++;
                            } catch (error) {
                                this.logger.error(`Error processing event for lead ${lead.id}:`, error);
                            }
                        }
                    }

                    const leadEvent = {
                        id: lead.id * 1000 + Date.now(),
                        created_at: lead.updated_at || lead.created_at,
                        note_type: 'lead_updated',
                        responsible_user_id: lead.responsible_user_id,
                    };

                    try {
                        const leadEventDto = await this.transformAmoDataToEvent(lead, leadEvent);
                        await this.saveEvent(leadEventDto);
                        newEvents++;
                    } catch (error) {
                        this.logger.error(`❌ Error processing lead_updated for lead ${lead.id}: ${error.message}`);
                        // Пропускаем проблемный лид и продолжаем
                    }

                    if (i < leads.length - 1) {
                        await new Promise(resolve => setTimeout(resolve, 100));
                    }

                } catch (error) {
                    this.logger.error(`Error processing lead ${lead.id}:`, error);
                }
            }

            this.logger.log(`Sync completed. Total events processed: ${newEvents}`);
            return { total: newEvents, new: newEvents, updated: 0 };

        } catch (error) {
            this.logger.error('Error in syncEventsForPeriod:', error);
            throw error;
        }
    }

    /**
     * Ежедневная синхронизация (2 AM)
     */
    @Cron(CronExpression.EVERY_DAY_AT_2AM)
    async dailySync() {
        this.logger.log('Starting daily sync...');
        const endDate = new Date();
        const startDate = new Date();
        startDate.setDate(startDate.getDate() - 1);

        try {
            const result = await this.syncEventsForPeriod(startDate, endDate);
            this.logger.log(`Daily sync completed: ${result.total} events processed`);
        } catch (error) {
            this.logger.error('Daily sync failed:', error);
        }
    }

    /**
     * Ручная синхронизация (для API)
     */
    async manualSync(days: number = 7): Promise<any> {
        this.logger.log(`Starting manual sync for last ${days} days`);
        const endDate = new Date();
        const startDate = new Date();
        startDate.setDate(startDate.getDate() - days);

        try {
            const result = await this.syncEventsForPeriod(startDate, endDate);

            return {
                success: true,
                message: `Sync completed successfully`,
                period: {
                    start: startDate.toISOString(),
                    end: endDate.toISOString(),
                    days: days,
                },
                results: result,
                timestamp: new Date().toISOString(),
            };
        } catch (error) {
            this.logger.error('Manual sync failed:', error);
            return {
                success: false,
                error: error.message,
                timestamp: new Date().toISOString(),
            };
        }
    }

    /**
     * Быстрая синхронизация (последние 24 часа)
     */
    async quickSync(): Promise<any> {
        return this.manualSync(1);
    }

    /**
     * Получить события с фильтрами
     */
    async getEvents(filters: {
        startDate?: Date;
        endDate?: Date;
        eventType?: string;
        leadId?: number;
        responsible?: string;
        market?: string;
        source?: string;
        limit?: number;
        offset?: number;
    }) {
        const where: any = {};

        if (filters.startDate || filters.endDate) {
            where.AND = [];

            if (filters.startDate) {
                where.AND.push({
                    dateCreated: { gte: filters.startDate }
                });
            }

            if (filters.endDate) {
                where.AND.push({
                    dateCreated: { lte: filters.endDate }
                });
            }
        }

        if (filters.eventType) where.eventType = filters.eventType;
        if (filters.leadId) where.leadId = filters.leadId;
        if (filters.responsible) where.leadResponsibleUserName = filters.responsible;
        if (filters.market) where.leadMarketRequest = filters.market;
        if (filters.source) where.leadLeadSource = filters.source;

        const [events, total] = await Promise.all([
            this.prisma.amoEvent.findMany({
                where,
                orderBy: { eventCreatedAt: 'desc' }, // Сортировка по времени события (сначала новые)
                take: filters.limit || 500,
                skip: filters.offset || 0,
            }),
            this.prisma.amoEvent.count({ where }),
        ]);

        return {
            events,
            total,
            limit: filters.limit || 500,
            offset: filters.offset || 0,
            hasMore: (filters.offset || 0) + (filters.limit || 500) < total,
        };
    }

    /**
     * Получить таймлайн сделки
     */
    async getLeadTimeline(leadId: number) {
        return this.prisma.amoEvent.findMany({
            where: { leadId: leadId },
            orderBy: { eventCreatedAt: 'asc' },
        });
    }

    /**
     * Получить статистику по событиям
     */
    async getEventsStats() {
        const totalEvents = await this.prisma.amoEvent.count();
        const lastEvent = await this.prisma.amoEvent.findFirst({
            orderBy: { dateCreated: 'desc' },
            select: { dateCreated: true, eventType: true, leadId: true },
        });

        const eventsByType = await this.prisma.amoEvent.groupBy({
            by: ['eventType'],
            _count: { id: true },
            orderBy: { _count: { id: 'desc' } },
            take: 10,
        });

        return {
            totalEvents,
            lastSync: lastEvent?.dateCreated,
            eventsByType: eventsByType.map(item => ({
                type: item.eventType || 'unknown',
                count: item._count?.id || 0,
            })),
            hasData: totalEvents > 0,
        };
    }

    /**
     * Проверить подключение и настройки
     */
    async checkConnection() {
        try {
            const users = await this.amoService.getUsers();
            const amoConnected = !!users?._embedded?.users;

            const dbConnected = await this.prisma.$queryRaw`SELECT 1`;

            const eventCount = await this.prisma.amoEvent.count();

            return {
                timestamp: new Date().toISOString(),
                status: {
                    amoCRM: amoConnected ? 'connected' : 'disconnected',
                    database: dbConnected ? 'connected' : 'disconnected',
                    eventsInDb: eventCount,
                    fieldMapping: 'configured',
                },
                fieldMappings: this.customFieldMapping,
                recommendations: eventCount === 0 ? [
                    '1. Run manual sync: POST /amo-events/sync/manual?days=30',
                    '2. Check AmoCRM API permissions',
                ] : ['System is ready'],
            };
        } catch (error) {
            return {
                error: error.message,
                timestamp: new Date().toISOString(),
            };
        }
    }

    /**
     * Получить расширенную аналитику по событиям
     */
    async getAnalytics(filters: {
        startDate?: Date;
        endDate?: Date;
        managerId?: number;
    }) {
        const where: any = {};

        if (filters.startDate || filters.endDate) {
            where.AND = [];
            if (filters.startDate) where.AND.push({ dateCreated: { gte: filters.startDate } });
            if (filters.endDate) where.AND.push({ dateCreated: { lte: filters.endDate } });
        }

        if (filters.managerId) {
            where.eventCreatedById = filters.managerId;
        }

        // 1. Распределение событий по типам
        const eventsByType = await this.prisma.amoEvent.groupBy({
            by: ['eventType'],
            where,
            _count: { id: true },
            orderBy: { _count: { id: 'desc' } },
        });

        // 2. Причины отказа (Top Decline Reasons)
        const declineReasons = await this.prisma.amoEvent.groupBy({
            by: ['leadDeclineReason'],
            where: {
                ...where,
                leadDeclineReason: { not: null },
            },
            _count: { leadId: true },
            orderBy: { _count: { leadId: 'desc' } },
            take: 10,
        });

        // 3. Конверсия / Фаннел (уникальные лиды на каждом этапе)
        const countUniqueLeads = async (condition: any) => {
            const result = await this.prisma.amoEvent.groupBy({
                by: ['leadId'],
                where: { 
                    ...where, 
                    ...condition,
                    leadId: { not: null } // исключаем события без lead_id
                },
            });
            return result.length;
        };

        // ✅ ИСПРАВЛЕНО: Считаем ВСЕ уникальные лиды, а не только с флагом lead_new_lead
        const allUniqueLeads = await this.prisma.amoEvent.groupBy({
            by: ['leadId'],
            where: { 
                ...where,
                leadId: { not: null }
            },
        });

        const funnel = {
            total_leads: allUniqueLeads.length, // ✅ Все уникальные лиды
            qualified: await countUniqueLeads({ leadQualified: { gte: 1 } }), // ✅ >= 1
            meeting: await countUniqueLeads({ leadMeetingIsScheduled: { gte: 1 } }), // ✅ >= 1
            deposit: await countUniqueLeads({ leadDeposit: { gte: 1 } }), // ✅ >= 1
        };

        // 4. Эффективность по рынкам (по уникальным лидам)
        const marketsRaw = await this.prisma.amoEvent.findMany({
            where: { 
                ...where, 
                leadMarketRequest: { not: null },
                leadId: { not: null }
            },
            select: {
                leadMarketRequest: true,
                leadId: true,
            },
            distinct: ['leadId', 'leadMarketRequest'],
        });

        // Группируем по маркетам вручную
        const marketsMap = new Map<string, number>();
        marketsRaw.forEach(item => {
            const market = item.leadMarketRequest as string;
            marketsMap.set(market, (marketsMap.get(market) || 0) + 1);
        });

        const markets = Array.from(marketsMap.entries())
            .map(([market, count]) => ({ market, count }))
            .sort((a, b) => b.count - a.count)
            .slice(0, 10);

        // 5. Property Types (по уникальным лидам)
        const propertyTypesRaw = await this.prisma.amoEvent.findMany({
            where: { 
                ...where, 
                leadPropertyType: { not: null },
                leadId: { not: null }
            },
            select: {
                leadPropertyType: true,
                leadId: true,
            },
            distinct: ['leadId', 'leadPropertyType'],
        });

        const propertyTypesMap = new Map<string, number>();
        propertyTypesRaw.forEach(item => {
            const type = item.leadPropertyType as string;
            propertyTypesMap.set(type, (propertyTypesMap.get(type) || 0) + 1);
        });

        const propertyTypes = Array.from(propertyTypesMap.entries())
            .map(([type, count]) => ({ type, count }))
            .sort((a, b) => b.count - a.count)
            .slice(0, 10);

        return {
            period: {
                start: filters.startDate,
                end: filters.endDate
            },
            eventsByType: eventsByType.map(e => ({ type: e.eventType, count: e._count?.id || 0 })),
            declineReasons: declineReasons.map(e => ({ reason: e.leadDeclineReason, count: e._count?.leadId || 0 })),
            funnel,
            markets, // ✅ Уже в правильном формате { market, count }
            propertyTypes, // ✅ Уже в правильном формате { type, count }
        };
    }

    /**
     * Тестовая синхронизация одной сделки
     */
    async testSyncSingleLead(leadId: number) {
        try {
            this.logger.log(`Test sync for lead ${leadId}`);

            const lead = await this.amoService.getLeadDetails(leadId);
            if (!lead) {
                return { error: `Lead ${leadId} not found` };
            }

            const testEvent = {
                id: leadId,
                created_at: lead.updated_at || lead.created_at,
                note_type: 'test_event',
                responsible_user_id: lead.responsible_user_id,
            };

            const eventDto = await this.transformAmoDataToEvent(lead, testEvent);

            await this.saveEvent(eventDto);

            const savedEvent = await this.prisma.amoEvent.findUnique({
                where: { eventId: eventDto.eventId },
            });

            return {
                success: true,
                leadId,
                eventId: eventDto.eventId,
                saved: !!savedEvent,
            };

        } catch (error) {
            this.logger.error(`Test sync failed for lead ${leadId}:`, error);
            return { error: error.message };
        }
    }

    /**
     * ✅ НОВЫЙ: Расширенный поиск с фильтрами по всем полям
     */
    async advancedSearch(filters: any) {
        try {
            const where: any = {};

            // Фильтры по датам
            if (filters.startDate || filters.endDate) {
                where.AND = [];
                if (filters.startDate) where.AND.push({ dateCreated: { gte: filters.startDate } });
                if (filters.endDate) where.AND.push({ dateCreated: { lte: filters.endDate } });
            }

            // Фильтры по основным полям
            if (filters.leadId) where.leadId = filters.leadId;
            if (filters.eventType) where.eventType = filters.eventType;
            if (filters.responsibleUserId) where.leadResponsibleUserId = filters.responsibleUserId;
            if (filters.pipelineId) where.leadPipelineId = filters.pipelineId;
            if (filters.statusId) where.leadStatusId = filters.statusId;
            if (filters.leadSource) where.leadLeadSource = filters.leadSource;
            if (filters.requestLocation) where.leadRequestLocation = filters.requestLocation;
            if (filters.customerCategory) where.leadCustomerCategory = filters.customerCategory;
            if (filters.language) where.leadLanguage = filters.language;
            if (filters.marketRequest) where.leadMarketRequest = filters.marketRequest;
            if (filters.propertyType) where.leadPropertyType = filters.propertyType;
            if (filters.isTest !== undefined) where.leadIsTest = filters.isTest;
            if (filters.isDuplicate !== undefined) where.leadIsDuplicate = filters.isDuplicate;
            if (filters.isQualified) where.leadQualified = { gte: 1 };
            if (filters.hasDeposit) where.leadDeposit = { gte: 1 };

            const [events, total] = await Promise.all([
                this.prisma.amoEvent.findMany({
                    where,
                    orderBy: { dateCreated: 'desc' },
                    take: filters.limit || 100,
                    skip: filters.offset || 0,
                }),
                this.prisma.amoEvent.count({ where }),
            ]);

            return {
                success: true,
                data: events,
                total,
                limit: filters.limit || 100,
                offset: filters.offset || 0,
                filters: filters,
            };
        } catch (error) {
            this.logger.error('Error in advanced search:', error);
            throw error;
        }
    }

    /**
     * ✅ НОВЫЙ: Массовая синхронизация за период (BULK SYNC)
     */
    async bulkSync(startDate: Date, endDate: Date, limit?: number) {
        this.logger.log(`🚀 Starting BULK synchronization`);
        this.logger.log(`📅 Period: ${startDate.toISOString()} → ${endDate.toISOString()}`);
        
        try {
            this.logger.log('📥 Fetching leads from AmoCRM...');
            const allLeads = await this.amoService.getDealsInDateRange(startDate, endDate) || [];
            
            // Применяем лимит если указан
            const leadsToProcess = limit ? allLeads.slice(0, limit) : allLeads;
            this.logger.log(`📊 Found ${leadsToProcess.length} leads to process`);

            let processed = 0;
            let totalEvents = 0;
            let errors = 0;
            const batchSize = 50;

            for (let i = 0; i < leadsToProcess.length; i += batchSize) {
                const batch = leadsToProcess.slice(i, i + batchSize);
                this.logger.log(`📦 Batch ${Math.floor(i / batchSize) + 1}/${Math.ceil(leadsToProcess.length / batchSize)}`);

                for (const lead of batch) {
                    try {
                        const events = await this.amoService.getDealEvents(lead.id);
                        const notesList = events?._embedded?.notes || [];

                        for (const event of notesList) {
                            try {
                                const eventDto = await this.transformAmoDataToEvent(lead, event);
                                await this.saveEvent(eventDto);
                                totalEvents++;
                            } catch (err) {
                                errors++;
                            }
                        }

                        processed++;
                        if (processed % 10 === 0) {
                            this.logger.log(`⏳ ${processed}/${leadsToProcess.length} (${totalEvents} events)`);
                        }
                        await this.sleep(100);
                    } catch (error) {
                        errors++;
                    }
                }
                await this.sleep(500);
            }

            this.logger.log(`✅ Complete: ${processed} leads, ${totalEvents} events`);
            return { success: true, processed, totalEvents, errors };
        } catch (error) {
            this.logger.error('❌ BULK sync failed:', error);
            throw error;
        }
    }

    /**
     * ✅ НОВЫЙ: Экспорт данных
     */
    async exportData(options: any) {
        try {
            const where: any = {};
            if (options.startDate || options.endDate) {
                where.AND = [];
                if (options.startDate) where.AND.push({ dateCreated: { gte: options.startDate } });
                if (options.endDate) where.AND.push({ dateCreated: { lte: options.endDate } });
            }

            const events = await this.prisma.amoEvent.findMany({
                where,
                orderBy: { dateCreated: 'desc' },
                take: 10000,
            });

            return {
                success: true,
                format: options.format || 'json',
                count: events.length,
                data: events,
                exportedAt: new Date().toISOString(),
            };
        } catch (error) {
            this.logger.error('Error exporting data:', error);
            throw error;
        }
    }

    /**
     * ✅ ПОЛНАЯ СИНХРОНИЗАЦИЯ ВСЕХ ДАННЫХ (ALL TIME)
     */
    async fullSync(limitLeads?: number) {
        this.logger.log(`🚀🚀🚀 Starting FULL SYNCHRONIZATION (ALL DATA)`);
        
        try {
            // Берём максимальный диапазон - за последние 5 лет
            const endDate = new Date();
            const startDate = new Date();
            startDate.setFullYear(startDate.getFullYear() - 5);
            
            this.logger.log(`📅 Syncing from ${startDate.toISOString()} to ${endDate.toISOString()}`);
            
            // Используем bulkSync с лимитом (если указан)
            const result = await this.bulkSync(startDate, endDate, limitLeads);
            
            // Получаем финальную статистику
            const totalInDb = await this.prisma.amoEvent.count();
            const uniqueLeads = await this.prisma.amoEvent.groupBy({
                by: ['leadId'],
                where: { leadId: { not: null } }
            });
            
            this.logger.log(`✅✅✅ FULL SYNC COMPLETE!`);
            this.logger.log(`📊 Total events in DB: ${totalInDb}`);
            this.logger.log(`🎯 Unique leads: ${uniqueLeads.length}`);
            
            return {
                success: true,
                message: 'Full synchronization completed',
                period: {
                    start: startDate.toISOString(),
                    end: endDate.toISOString(),
                },
                results: {
                    ...result,
                    totalInDb,
                    uniqueLeads: uniqueLeads.length,
                },
                timestamp: new Date().toISOString(),
            };
        } catch (error) {
            this.logger.error('❌ FULL SYNC FAILED:', error);
            throw error;
        }
    }

    /**
     * Пауза для rate limiting
     */
    private sleep(ms: number): Promise<void> {
        return new Promise(resolve => setTimeout(resolve, ms));
    }
}
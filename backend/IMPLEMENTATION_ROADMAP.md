# 🎯 Дорожная карта реализации полной синхронизации AmoCRM

## 📋 Текущий статус

### ✅ Что уже есть:
- Базовая структура БД с основными полями
- Синхронизация 284 событий
- API эндпоинты для аналитики
- Автоматическое обновление токенов

### 🔄 Что добавляется СЕЙЧАС:
- **80+ полей** из Excel-выгрузки
- Полное соответствие структуре таблицы
- Все кастомные поля AmoCRM

---

## 🎯 Этап 1: Обновление схемы БД ✅ (В ПРОЦЕССЕ)

### Добавлены все поля из требований:

```typescript
// 1. CORE EVENT FIELDS (9 полей)
dateCreated, eventId, eventCreatedAt, eventType, 
eventCreatedByName, leadId, leadUrl, leadCreatedAt, leadUpdatedAt

// 2. LEAD BASIC INFO (6 полей)
leadName, leadStatusActive, leadResponsibleUserName,
leadPipelineName, leadStatusName, leadResponsibleUserGroup

// 3. LEAD CUSTOM FIELDS (20+ полей)
leadRequestLocation, leadCustomerCategory, leadLeadSource,
leadSourceDetails, leadLanguage, leadMeeting, leadDealType,
leadDeclineReason, leadMarketRequest, leadPropertyType, ...

// 4. SPEED METRICS (3 поля)
leadFirstCallSpeed, leadFirstMessageSpeed, leadChatRespSpeed

// 5. UTM & TRACKING (11 полей)
leadUtmSource, leadUtmMedium, leadUtmCampaign, leadUtmTerm,
leadUtmContent, leadUtmReferrer, leadYmUid, leadCookies, ...

// 6. STATUS FLAGS (15 полей)
leadNewLead, leadTakenIntoWork, leadNoAnswer, leadClientResponded,
leadQualified, leadMeetingIsScheduled, leadMeetingTookPlace, ...

// 7. AGENTS & CC (6 полей)
leadInitialAgent, leadLeadExchangeIteration, leadQualifiedByCC,
leadCCResponsibleUser, leadConfirmedZoomByCC, leadQualityControl

// 8. CONTACTS (2 поля)
contactsId, contactsPhones

// 9. PROPERTY INFO (6 полей)
leadMarketRequest, leadPropertyType, leadPurposeOfPurchase,
leadNumberOfBedrooms, leadPreferredAreas, leadPrice

// 10. FORMS & TRACKING (15+ полей)
leadCheckbox, leadTranid, leadMeetingTime, leadFormname,
leadFormid, leadКудаОтправитьПрезентацию, leadOrderid, ...

ИТОГО: 80+ полей
```

---

## 🎯 Этап 2: Обновление сервиса синхронизации (СЛЕДУЮЩИЙ)

### Файл: `backend/src/modules/amo-events/amo-events.service.ts`

### Что нужно сделать:

#### 2.1. Расширить маппинг кастомных полей

```typescript
private readonly customFieldMapping = {
  // СУЩЕСТВУЮЩИЕ (уже работают)
  request_location: 730965,
  customer_category: 725587,
  lead_source: 722813,
  language: 722601,
  meeting_type: 730881,
  deal_type: 730883,
  decline_reason: 731123,
  deposit_date: 733087,
  partner_id: 715701,
  commission: 733325,
  market: 722819,
  property_type: 726475,
  
  // НОВЫЕ (нужно добавить ID из AmoCRM)
  source_details: ?, // Нужно узнать ID
  first_call_speed: ?,
  first_message_speed: ?,
  chat_resp_speed: ?,
  date_of_start: ?,
  лидоруб: ?,
  number_of_bedrooms: ?,
  preferred_areas: ?,
  comment_for_partner: ?,
  агент: ?,
  quality_control: ?,
  lead_exchange: ?,
  куда_отправить_презентацию: ?,
  куда_отправить_каталог: ?,
  объявление: ?,
  url_объявления: ?,
  kontur_meeting: ?,
  // ... и другие
};
```

#### 2.2. Обновить `transformAmoDataToEvent()`

```typescript
async transformAmoDataToEvent(lead: any, event: any): Promise<CreateAmoEventDto> {
  // НОВЫЕ ПОЛЯ:
  
  // 1. Event metadata
  event_created_by_name: event.created_by?.name || event.responsible_user?.name,
  lead_name: lead.name,
  lead_status_active: lead.is_deleted ? false : true,
  
  // 2. Responsible & Pipeline
  lead_responsible_user_id: lead.responsible_user_id,
  lead_responsible_user_group: await this.getUserGroup(lead.responsible_user_id),
  lead_pipeline_id: lead.pipeline_id,
  lead_pipeline_name: lead._embedded?.pipeline?.name,
  lead_status_id: lead.status_id,
  event_old_status_id: event.value_before?.status_id,
  
  // 3. Speed metrics
  lead_first_call_speed: this.getCustomFieldValue(lead, 'first_call_speed', 'numeric'),
  lead_first_message_speed: this.getCustomFieldValue(lead, 'first_message_speed', 'numeric'),
  lead_chat_resp_speed: this.getCustomFieldValue(lead, 'chat_resp_speed', 'numeric'),
  
  // 4. Additional custom fields
  lead_source_details: this.getCustomFieldValue(lead, 'source_details'),
  lead_date_of_start: this.getCustomFieldValue(lead, 'date_of_start', 'date'),
  lead_лидоруб: this.getCustomFieldValue(lead, 'лидоруб'),
  lead_number_of_bedrooms: this.getCustomFieldValue(lead, 'number_of_bedrooms'),
  lead_preferred_areas: this.getCustomFieldValue(lead, 'preferred_areas'),
  lead_comment_for_partner: this.getCustomFieldValue(lead, 'comment_for_partner'),
  lead_агент: this.getCustomFieldValue(lead, 'агент'),
  lead_quality_control: this.getCustomFieldValue(lead, 'quality_control'),
  
  // 5. Exchange & CC fields
  lead_lead_exchange: this.getCustomFieldValue(lead, 'lead_exchange'),
  lead_lead_exchange_iteration: this.getCustomFieldValue(lead, 'lead_exchange_iteration'),
  lead_qualified_by_cc: this.getCustomFieldValue(lead, 'qualified_by_cc'),
  lead_cc_responsible_user: this.getCustomFieldValue(lead, 'cc_responsible_user'),
  lead_confirmed_zoom_by_cc: this.getCustomFieldValue(lead, 'confirmed_zoom_by_cc'),
  
  // 6. Contacts
  contacts_id: contacts[0]?.id,
  contacts_phones: this.getAllContactPhones(contacts), // Все телефоны через запятую
  
  // 7. Property details
  lead_purpose_of_purchase: this.getCustomFieldValue(lead, 'purpose_of_purchase'),
  lead_number_of_bedrooms: this.getCustomFieldValue(lead, 'number_of_bedrooms'),
  lead_preferred_areas: this.getCustomFieldValue(lead, 'preferred_areas'),
  lead_price: this.getCustomFieldValue(lead, 'price', 'numeric'),
  
  // 8. Form & tracking fields
  lead_checkbox: this.getCustomFieldValue(lead, 'checkbox'),
  lead_tranid: this.getCustomFieldValue(lead, 'tranid'),
  lead_meeting_time: this.getCustomFieldValue(lead, 'meeting_time'),
  lead_formname: this.getCustomFieldValue(lead, 'formname'),
  lead_formid: this.getCustomFieldValue(lead, 'formid'),
  lead_куда_отправить_презентацию: this.getCustomFieldValue(lead, 'куда_отправить_презентацию'),
  lead_куда_отправить_каталог: this.getCustomFieldValue(lead, 'куда_отправить_каталог'),
  lead_orderid: this.getCustomFieldValue(lead, 'orderid'),
  lead_paymentid: this.getCustomFieldValue(lead, 'paymentid'),
  lead_products: this.getCustomFieldValue(lead, 'products'),
  lead_объявление: this.getCustomFieldValue(lead, 'объявление'),
  lead_url_объявления: this.getCustomFieldValue(lead, 'url_объявления'),
  lead_kontur_meeting: this.getCustomFieldValue(lead, 'kontur_meeting'),
  
  // 9. UTM extended
  lead_ym_uid: utmData.ym_uid || this.extractFromNotes(events, 'ym_uid'),
  lead_cookies: utmData.cookies || this.extractFromNotes(events, '_ym_uid'),
  lead_referer: utmData.referer,
  lead_gclientid: utmData.gclientid,
  lead_gclid: utmData.gclid,
  
  // 10. Status flags extended
  lead_meeting_w_developer_done: this.checkMeetingStatus(lead, 'developer_done'),
  lead_the_first_payment_has_been_made: this.checkPaymentStatus(lead),
  lead_client_goal_met: this.checkGoalStatus(lead),
  lead_after_sales_service: this.checkAfterSalesStatus(lead),
  lead_closed_reason_assigned: this.getClosedReason(lead),
  lead_initial_agent: this.getCustomFieldValue(lead, 'initial_agent'),
  
  // 11. Quality & test flags
  lead_is_test: this.getCustomFieldValue(lead, 'customer_category') === 'Test',
  lead_is_duplicate: this.checkDuplicate(lead),
  
  // 12. Source from statistics
  lead_source: await this.getSourceFromStatistics(lead.id),
  
  // 13. Raw data for future extensibility
  raw: {
    lead: lead,
    event: event,
    custom_fields: lead.custom_fields_values,
  },
}
```

#### 2.3. Добавить вспомогательные методы

```typescript
// Получить группу пользователя
private async getUserGroup(userId: number): Promise<string> {
  const user = await this.amoService.getUser(userId);
  return user?.rights?.group || null;
}

// Получить все телефоны контакта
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

// Извлечь данные из заметок
private extractFromNotes(notes: any[], fieldName: string): string | undefined {
  if (!notes) return undefined;
  
  for (const note of notes) {
    if (note.params?.text) {
      const regex = new RegExp(`${fieldName}=([^&\\s]+)`, 'i');
      const match = note.params.text.match(regex);
      if (match) return match[1];
    }
  }
  return undefined;
}

// Проверить статус встречи
private checkMeetingStatus(lead: any, type: string): number {
  const meetingField = this.getCustomFieldValue(lead, 'meeting_type');
  if (type === 'developer_done' && meetingField === 'Developer Meeting Done') {
    return 1;
  }
  return 0;
}

// Проверить статус оплаты
private checkPaymentStatus(lead: any): number {
  const paymentField = this.getCustomFieldValue(lead, 'first_payment');
  return paymentField === 'Yes' || paymentField === 'Да' ? 1 : 0;
}

// Проверить достижение цели
private checkGoalStatus(lead: any): boolean {
  const goalField = this.getCustomFieldValue(lead, 'goal_met');
  return goalField === 'Yes' || goalField === 'Да';
}

// Проверить послепродажное обслуживание
private checkAfterSalesStatus(lead: any): boolean {
  const serviceField = this.getCustomFieldValue(lead, 'after_sales');
  return serviceField === 'Active' || serviceField === 'Активно';
}

// Получить причину закрытия
private getClosedReason(lead: any): string | undefined {
  if (lead.status_id === 143) { // Lost status
    return this.getCustomFieldValue(lead, 'decline_reason');
  }
  return undefined;
}

// Проверить дубликат
private checkDuplicate(lead: any): boolean {
  const duplicateField = this.getCustomFieldValue(lead, 'is_duplicate');
  return duplicateField === 'Yes' || duplicateField === 'Да' || duplicateField === true;
}

// Получить источник из статистики
private async getSourceFromStatistics(leadId: number): Promise<string | undefined> {
  try {
    const stats = await this.amoService.getLeadStatistics(leadId);
    return stats?.source?.name || undefined;
  } catch (error) {
    return undefined;
  }
}
```

---

## 🎯 Этап 3: API эндпоинты для фильтрации

### Файл: `backend/src/modules/amo-events/amo-events.controller.ts`

```typescript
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
  @Query('isTest') isTest?: string,
  @Query('isDuplicate') isDuplicate?: string,
  @Query('limit') limit?: string,
  @Query('offset') offset?: string,
) {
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
    isTest: isTest === 'true',
    isDuplicate: isDuplicate === 'true',
    limit: limit ? parseInt(limit) : 100,
    offset: offset ? parseInt(offset) : 0,
  });
}

@Get('export')
async exportToExcel(
  @Query('startDate') startDate?: string,
  @Query('endDate') endDate?: string,
  @Res() res?: Response,
) {
  const data = await this.amoEventsService.getAllEventsForExport({
    startDate: startDate ? new Date(startDate) : undefined,
    endDate: endDate ? new Date(endDate) : undefined,
  });
  
  // Generate Excel/CSV
  // Send as download
}
```

---

## 🎯 Этап 4: Полная синхронизация (BULK IMPORT)

### Добавить метод для массовой загрузки:

```typescript
@Post('sync/bulk')
async bulkSync(@Query('months') months: string = '6') {
  const monthsNum = parseInt(months);
  const endDate = new Date();
  const startDate = new Date();
  startDate.setMonth(startDate.getMonth() - monthsNum);
  
  this.logger.log(`Starting BULK sync for ${monthsNum} months`);
  this.logger.log(`From: ${startDate.toISOString()}`);
  this.logger.log(`To: ${endDate.toISOString()}`);
  
  return this.amoEventsService.bulkSync(startDate, endDate);
}
```

### В сервисе:

```typescript
async bulkSync(startDate: Date, endDate: Date): Promise<any> {
  this.logger.log('🚀 Starting BULK synchronization');
  
  // 1. Get all leads in date range
  const allLeads = await this.amoService.getDealsInDateRange(startDate, endDate);
  this.logger.log(`📊 Found ${allLeads.length} leads to process`);
  
  // 2. Process in batches of 100
  const batchSize = 100;
  let processed = 0;
  let totalEvents = 0;
  
  for (let i = 0; i < allLeads.length; i += batchSize) {
    const batch = allLeads.slice(i, i + batchSize);
    
    for (const lead of batch) {
      try {
        // Get all events for this lead
        const events = await this.amoService.getDealEvents(lead.id);
        const notesList = events?._embedded?.notes || [];
        
        // Transform and save each event
        for (const event of notesList) {
          const eventDto = await this.transformAmoDataToEvent(lead, event);
          await this.saveEvent(eventDto);
          totalEvents++;
        }
        
        // Also save lead state as event
        const leadStateEvent = {
          id: Date.now(),
          created_at: lead.updated_at,
          note_type: 'lead_state',
          responsible_user_id: lead.responsible_user_id,
        };
        const stateDto = await this.transformAmoDataToEvent(lead, leadStateEvent);
        await this.saveEvent(stateDto);
        totalEvents++;
        
        processed++;
        
        if (processed % 10 === 0) {
          this.logger.log(`Progress: ${processed}/${allLeads.length} leads, ${totalEvents} events`);
        }
        
        // Rate limiting
        await this.sleep(100);
        
      } catch (error) {
        this.logger.error(`Error processing lead ${lead.id}:`, error.message);
      }
    }
  }
  
  return {
    success: true,
    processed,
    totalEvents,
    period: {
      start: startDate,
      end: endDate,
    },
  };
}
```

---

## 🎯 Этап 5: Получить ID всех кастомных полей

### Скрипт для получения всех ID:

```typescript
// backend/src/modules/amo-events/scripts/fetch-all-custom-fields.ts

import { AmoService } from '../analytics/amo/amo.service';

async function fetchAllCustomFields() {
  const amoService = new AmoService(...);
  
  const fields = await amoService.getCustomFields();
  
  console.log('='.repeat(80));
  console.log('ALL CUSTOM FIELDS IN AMOCRM:');
  console.log('='.repeat(80));
  
  for (const field of fields._embedded.custom_fields) {
    console.log(`${field.name.padEnd(40)} → ID: ${field.id}`);
  }
  
  console.log('='.repeat(80));
}

fetchAllCustomFields();
```

---

## 📊 Проверка соответствия Excel

### Скрипт для сверки:

```typescript
async function compareWithExcel(excelFilePath: string) {
  // 1. Load Excel
  const excelData = await readExcelFile(excelFilePath);
  
  // 2. Get same leads from DB
  const dbData = await prisma.amoEvent.findMany({
    where: {
      leadId: { in: excelData.map(row => row.lead_id) }
    }
  });
  
  // 3. Compare field by field
  const mismatches = [];
  
  for (const excelRow of excelData.slice(0, 100)) { // Check first 100
    const dbRow = dbData.find(r => r.leadId === excelRow.lead_id);
    
    if (!dbRow) {
      mismatches.push({ leadId: excelRow.lead_id, issue: 'Not found in DB' });
      continue;
    }
    
    // Compare all fields
    for (const field of FIELD_LIST) {
      if (excelRow[field] !== dbRow[field]) {
        mismatches.push({
          leadId: excelRow.lead_id,
          field,
          excel: excelRow[field],
          db: dbRow[field],
        });
      }
    }
  }
  
  console.log(`Mismatches: ${mismatches.length}`);
  console.log(JSON.stringify(mismatches, null, 2));
}
```

---

## ✅ Критерии готовности

### Шаг 1: База данных ✅
- [ ] Миграция выполнена
- [ ] Все 80+ полей созданы
- [ ] Индексы добавлены

### Шаг 2: Маппинг полей
- [ ] Получены ID всех кастомных полей
- [ ] Обновлен `customFieldMapping`
- [ ] Добавлены вспомогательные методы

### Шаг 3: Синхронизация
- [ ] Обновлен `transformAmoDataToEvent()`
- [ ] Добавлен `bulkSync()` метод
- [ ] Тестирование на 100 лидах

### Шаг 4: API
- [ ] Эндпоинт `advancedSearch`
- [ ] Эндпоинт `export`
- [ ] Эндпоинт `bulkSync`

### Шаг 5: Проверка
- [ ] Сверка с Excel (100 случайных лидов)
- [ ] Проверка всех полей
- [ ] Полная синхронизация за 6 месяцев

---

## 🚀 Запуск

```bash
# 1. Миграция БД
cd backend
npx prisma migrate dev --name add_all_excel_fields_complete
npx prisma generate

# 2. Получить ID полей
npm run fetch-custom-fields

# 3. Обновить маппинг в коде

# 4. Запустить bulk sync
curl -X POST "http://localhost:3000/amo-events/sync/bulk?months=6"

# 5. Проверить данные
curl "http://localhost:3000/amo-events/advanced-search?limit=10"
```

---

**Время выполнения:** ~2-3 дня  
**Ожидаемый результат:** Полная репликация Excel-таблицы в БД с автоматической синхронизацией


'use client';

import React, { useState, useEffect } from 'react';

const TruncatedText = React.memo(({ text, maxLength = 50 }: { text: string | null | undefined; maxLength?: number }) => {
  const [isExpanded, setIsExpanded] = useState(false);
  
  const handleToggle = React.useCallback((e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsExpanded(prev => !prev);
  }, []);
  
  // Всегда возвращаем один и тот же тип элемента для стабильности DOM
  return (
    <div className="inline-block">
      {!text ? (
        <span className="text-gray-500">-</span>
      ) : text.length <= maxLength ? (
        <span className="text-gray-900">{text}</span>
      ) : (
        <div className="flex items-center gap-1">
          <span className="text-gray-900">{isExpanded ? text : `${text.substring(0, maxLength)}...`}</span>
          <button 
            onClick={handleToggle}
            type="button"
            className="px-2 py-1 bg-blue-100 text-blue-700 rounded text-xs hover:bg-blue-200 font-bold"
          >
            {isExpanded ? '▲' : '▼'}
          </button>
        </div>
      )}
    </div>
  );
}, (prevProps, nextProps) => {
  // Кастомная функция сравнения для оптимизации
  return prevProps.text === nextProps.text && prevProps.maxLength === nextProps.maxLength;
});
TruncatedText.displayName = 'TruncatedText';

const ContactPhones = React.memo(({ phones }: { phones: string | null | undefined }) => {
  const [isExpanded, setIsExpanded] = useState(false);
  
  // Parse phones - can be comma-separated string or JSON array
  const phoneList: string[] = React.useMemo(() => {
    if (!phones) return [];
    
    try {
      if (typeof phones === 'string') {
        // Try to parse as JSON first
        try {
          const parsed = JSON.parse(phones);
          return Array.isArray(parsed) ? parsed : [phones];
        } catch {
          // If not JSON, split by comma
          return phones.split(',').map(p => p.trim()).filter(p => p);
        }
      } else if (Array.isArray(phones)) {
        return phones;
      } else {
        return [String(phones)];
      }
    } catch {
      return [String(phones)];
    }
  }, [phones]);
  
  const handleToggle = React.useCallback((e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsExpanded(prev => !prev);
  }, []);
  
  // Всегда возвращаем один и тот же тип элемента для стабильности DOM
  if (!phones || !phoneList || phoneList.length === 0) {
    return (
      <div className="inline-block">
        <span className="text-gray-500">-</span>
      </div>
    );
  }
  
  if (phoneList.length === 1) {
    return (
      <div className="inline-block">
        <span className="text-gray-900">{phoneList[0]}</span>
      </div>
    );
  }
  
  return (
    <div className="inline-block">
      <div className="flex flex-col gap-1">
        <div className="flex items-center gap-1">
          <span className="text-gray-900">{phoneList[0]}</span>
          <button 
            onClick={handleToggle}
            type="button"
            className="px-2 py-1 bg-green-100 text-green-700 rounded text-xs hover:bg-green-200 font-bold"
            title={`${phoneList.length} телефонов`}
          >
            {isExpanded ? '▲' : `+${phoneList.length - 1}`}
          </button>
        </div>
        {isExpanded && (
          <div className="flex flex-col gap-0.5 mt-1">
            {phoneList.slice(1).map((phone, idx) => (
              <span key={`phone-${phoneList[0]}-${idx}-${phone}`} className="text-gray-900 text-xs">{phone}</span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}, (prevProps, nextProps) => {
  // Кастомная функция сравнения для оптимизации
  return prevProps.phones === nextProps.phones;
});
ContactPhones.displayName = 'ContactPhones';

export default function AllDataPage() {
  const [events, setEvents] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Используем эндпоинт /amo-events/live для получения данных НАПРЯМУЮ из AmoCRM API
    // Это обеспечивает актуальные данные с правильным маппингом полей
    const timestamp = new Date().getTime();
    
    const loadData = async () => {
      // Гарантируем, что loading всегда будет установлен в false
      try {
        console.log('📥 Загрузка данных...');
        
        // Сначала пробуем быстрый запрос к базе данных (8 секунд таймаут)
        // Это обеспечит быструю загрузку, если live endpoint медленный
        let data = null;
        let source = 'database';
        
        try {
          const controller = new AbortController();
          const timeoutId = setTimeout(() => controller.abort(), 8000);
          
          const dbResponse = await fetch(`http://localhost:8000/amo-events?limit=1200&_t=${timestamp}`, {
            cache: 'no-cache',
            signal: controller.signal,
            headers: {
              'Cache-Control': 'no-cache',
              'Pragma': 'no-cache'
            }
          });
          
          clearTimeout(timeoutId);
          
          if (dbResponse.ok) {
            const dbData = await dbResponse.json();
            console.log('🔍 Database response:', {
              eventsCount: dbData.events?.length || 0,
              total: dbData.total || 0,
              hasEvents: !!dbData.events,
              eventsType: Array.isArray(dbData.events) ? 'array' : typeof dbData.events
            });
            if (dbData.events && dbData.events.length > 0) {
              data = dbData;
              source = 'database';
              console.log('✅ Data loaded from database:', dbData.events.length);
            } else if (dbData.total > 0 && (!dbData.events || dbData.events.length === 0)) {
              console.error('❌ Database returned total > 0 but events array is empty!', dbData);
            }
          }
        } catch (dbErr: any) {
          if (dbErr.name !== 'AbortError') {
            console.warn('⚠️  Database request failed:', dbErr.message);
          }
        }
        
        // Если данные из базы получены, используем их
        // Параллельно пробуем получить live данные (но не ждем их)
        if (!data || data.events.length === 0) {
          console.log('📥 Trying live endpoint...');
          try {
            const liveController = new AbortController();
            const liveTimeoutId = setTimeout(() => liveController.abort(), 12000);
            
            const liveResponse = await fetch(`http://localhost:8000/amo-events/live?_t=${timestamp}`, {
              cache: 'no-cache',
              signal: liveController.signal,
              headers: {
                'Cache-Control': 'no-cache',
                'Pragma': 'no-cache'
              }
            });
            
            clearTimeout(liveTimeoutId);
            
            if (liveResponse.ok) {
              const liveData = await liveResponse.json();
              if (liveData.events && liveData.events.length > 0 && !liveData.error) {
                data = liveData;
                source = 'live';
                console.log('✅ Data loaded from AmoCRM API (live):', liveData.events.length);
              }
            }
          } catch (liveErr: any) {
            if (liveErr.name !== 'AbortError') {
              console.warn('⚠️  Live endpoint failed:', liveErr.message);
            }
          }
        }
        
        if (data && data.events && data.events.length > 0) {
          console.log(`✅ Using data from ${source}, total: ${data.total || data.events.length}`);
          
          // ДИАГНОСТИКА: Проверяем порядок полей в первой строке данных
          if (data.events.length > 0) {
            const firstEvent = data.events[0];
            const keys = Object.keys(firstEvent);
            console.log('🔍 DIAGNOSTIC: First event keys order (first 20):', keys.slice(0, 20));
            console.log('🔍 DIAGNOSTIC: Critical fields positions:', {
              'event_old_status_id': keys.indexOf('event_old_status_id'),
              'lead_source': keys.indexOf('lead_source'),
              'lead_responsible_user_group': keys.indexOf('lead_responsible_user_group'),
              'contacts_id': keys.indexOf('contacts_id'),
              'contacts_phones': keys.indexOf('contacts_phones'),
            });
            console.log('🔍 DIAGNOSTIC: Critical fields values:', {
              'event_old_status_id': firstEvent.event_old_status_id,
              'lead_source': firstEvent.lead_source,
              'lead_responsible_user_group': firstEvent.lead_responsible_user_group,
              'contacts_id': firstEvent.contacts_id,
              'contacts_phones': firstEvent.contacts_phones,
            });
          }
          
          setEvents(prev => {
            const newEvents = data.events || [];
            // Проверяем, что данные действительно изменились
            if (prev.length === newEvents.length && 
                prev.length > 0 && 
                prev[0]?.event_id === newEvents[0]?.event_id) {
              return prev; // Не обновляем, если данные те же
            }
            return newEvents;
          });
        } else {
          console.warn('⚠️  No data received from any source');
          // Проверяем, может быть данные есть, но events пустой массив
          if (data && data.total > 0 && (!data.events || data.events.length === 0)) {
            console.error('❌ API returned total > 0 but events array is empty!', {
              total: data.total,
              eventsLength: data.events?.length || 0,
              source: source
            });
          }
          setEvents([]);
          // Показываем предупреждение только если это не первая загрузка
          if (events.length === 0) {
            console.warn('⚠️  Возможно, бэкенд не запущен. Проверьте, что сервер работает на порту 8000');
          }
        }
        
      } catch (err: any) {
        console.error('❌ Error loading data:', err);
        setEvents([]);
      } finally {
        // ВСЕГДА устанавливаем loading в false
        setLoading(false);
      }
    };
    
    loadData();
  }, []);

  const formatDate = React.useCallback((timestamp: number | null | undefined) => {
    if (!timestamp) return <span className="text-gray-500">-</span>;
    try {
      const date = new Date(timestamp * 1000);
      const formatted = date.toLocaleString('ru-RU', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      });
      return <span className="text-gray-900">{formatted}</span>;
    } catch {
      return <span className="text-gray-500">-</span>;
    }
  }, []);

  const formatBool = React.useCallback((value: any) => {
    if (value === 1 || value === true) return <span className="text-green-600 font-bold text-lg">✓</span>;
    if (value === 0 || value === false) return <span className="text-gray-400">-</span>;
    return <span className="text-gray-500">{value || '-'}</span>;
  }, []);

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-blue-100 flex items-center justify-center">
        <div className="text-center bg-white p-8 rounded-lg shadow-xl max-w-md">
          <div className="animate-spin rounded-full h-16 w-16 border-b-4 border-blue-600 mx-auto mb-4"></div>
          <h2 className="text-2xl font-bold text-gray-800 mb-2">⏳ Загрузка данных...</h2>
          <p className="text-sm text-gray-600 mt-4">
            Если загрузка не завершается, проверьте, что бэкенд запущен на порту 8000
          </p>
          <p className="text-xs text-gray-500 mt-2">
            Запустите бэкенд командой: <code className="bg-gray-100 px-2 py-1 rounded">python -m uvicorn app.main:app --port 8000</code>
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-100">
      {/* Header */}
      <div className="sticky top-0 z-50 bg-gradient-to-r from-blue-600 to-blue-800 shadow-lg p-4 border-b-4 border-blue-900">
        <div className="flex justify-between items-center">
          <div>
            <h1 className="text-3xl font-bold text-white">📊 Аналитика IBG</h1>
            <p className="text-blue-100 mt-1">
              Показано <span className="font-bold text-yellow-300">{events.length}</span> событий | 
              Всего в БД: <span className="font-bold text-yellow-300">1328</span>
            </p>
          </div>
          <div className="flex gap-2">
            <a
              href="/agents"
              className="px-6 py-3 bg-gradient-to-r from-purple-600 to-indigo-600 text-white rounded-lg hover:from-purple-700 hover:to-indigo-700 font-bold shadow-lg transition-all transform hover:scale-105"
              title="Рейтинг агентов"
            >
              ⭐ IBG Agents
            </a>
            <a
              href="/zoom-by-cc"
              className="px-6 py-3 bg-green-600 text-white rounded-lg hover:bg-green-700 font-bold shadow-lg"
            >
              📞 Zoom by CC
            </a>
            <button 
              onClick={() => window.location.reload()} 
              className="px-6 py-3 bg-white text-blue-700 rounded-lg hover:bg-blue-50 font-bold shadow-lg"
            >
              🔄 Обновить
            </button>
          </div>
        </div>
      </div>

      {/* Scrollable table container */}
      <div className="p-4">
        <div className="bg-white rounded-lg shadow-xl border-2 border-gray-300" style={{maxHeight: 'calc(100vh - 140px)'}}>
          <div className="overflow-auto" style={{maxHeight: 'calc(100vh - 140px)', width: '100%'}}>
            <table className="border-collapse" style={{tableLayout: 'auto', minWidth: '100%'}} key={`table-${events.length}`}>
              <thead className="sticky top-0 z-40">
                {/* Row 1: English field names */}
                <tr className="bg-gray-900 text-white">
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '160px'}}>date_created</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '200px'}}>event_id</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '140px'}}>event_created_at</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '120px'}}>event_type</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '150px'}}>event_created_by_name</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '120px'}}>lead_id</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '140px'}}>lead_created_at</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '140px'}}>lead_updated_at</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '150px'}}>lead_responsible_user_name</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '120px'}}>lead_pipeline_name</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '130px'}}>lead_status_name</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '130px'}}>lead_request_location</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '140px'}}>lead_customer_category</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '120px'}}>lead_lead_source</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '200px'}}>lead_source_details</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '100px'}}>lead_language</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '100px'}}>lead_meeting</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '110px'}}>lead_deal_type</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '120px'}}>lead_decline_reason</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '130px'}}>lead_first_call_speed</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '150px'}}>lead_first_message_speed</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '140px'}}>lead_date_of_deposit</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '110px'}}>lead_partner_id</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '120px'}}>lead_utm_source</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '120px'}}>lead_utm_medium</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '140px'}}>lead_utm_campaign</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '110px'}}>lead_utm_term</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '120px'}}>lead_utm_content</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '120px'}}>lead_utm_referrer</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '100px'}}>lead_new_lead</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '130px'}}>lead_taken_into_work</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '110px'}}>lead_no_answer</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '140px'}}>lead_client_responded</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '100px'}}>lead_qualified</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '160px'}}>lead_meeting_is_scheduled</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '160px'}}>lead_meeting_took_place</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '190px'}}>lead_meeting_w_developer_done</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '100px'}}>lead_deposit</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '210px'}}>lead_the_first_payment_has_been_made</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '140px'}}>lead_client_goal_met</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '150px'}}>lead_after_sales_service</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap" colSpan={2} style={{minWidth: '300px'}}>lead_closed_reason_assigned</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '130px'}}>lead_initial_agent</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '170px'}}>lead_lead_exchange_iteration</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '140px'}}>lead_qualified_by_cc</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap" colSpan={2} style={{minWidth: '300px'}}>lead_cc_responsible_user</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap" colSpan={2} style={{minWidth: '300px'}}>lead_confirmed_zoom_by_cc</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '90px'}}>lead_is_test</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '100px'}}></th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '80px'}}></th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '110px'}}></th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '100px'}}></th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '100px'}}></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '140px'}}>event_old_status_id</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '110px'}}>lead_source</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '180px'}}>lead_responsible_user_group</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '100px'}}>contacts_id</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '130px'}}>contacts_phones</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '120px'}}>lead_status_active</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '200px'}}>lead_name</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '140px'}}>lead_market_request</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '140px'}}>lead_property_type</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '130px'}}>lead_lead_exchange</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '160px'}}>lead_purpose_of_purchase</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '120px'}}>lead_check_user</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '140px'}}>lead_date_of_start</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '110px'}}>lead_лидоруб</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '150px'}}>lead_number_of_bedrooms</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '150px'}}>lead_preferred_areas</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '180px'}}>lead_comment_for_a_partner</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '100px'}}>lead_агент</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '130px'}}>lead_quality_control</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '100px'}}>lead_checkbox</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '100px'}}>lead_tranid</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '110px'}}>lead_ym_uid</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '200px'}}>lead_cookies</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '180px'}}>lead_referer</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '130px'}}>lead_meeting_time</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '120px'}}>lead_formname</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '100px'}}>lead_formid</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '200px'}}>lead_куда_отправить_презентацию</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '100px'}}>lead_orderid</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '110px'}}>lead_paymentid</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '120px'}}>lead_products</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '100px'}}>lead_price</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '180px'}}>lead_куда_отправить_каталог</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '110px'}}>lead_is_duplicate</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '110px'}}>lead_referrer</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '140px'}}>lead_chat_resp_speed</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '120px'}}>lead_gclientid</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '100px'}}>lead_gclid</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '120px'}}>lead_объявление</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '180px'}}>lead_url_объявления</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap" style={{minWidth: '140px'}}>lead_kontur_meeting</th>
                </tr>
                {/* Row 2: Russian descriptions */}
                <tr className="bg-gray-800 text-white">
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Записано в таблицу</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">ИД</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Создано</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Событие</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Отвественный</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Сделка ИД 🔗</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Создана</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Изменена</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Отвественный</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Воронка</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Статус</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Request location</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Customer category</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Lead Source</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Source Details</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Language</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Meeting</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Deal Type</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Decline reason</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">First Call Speed</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">First message speed</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Date of deposit</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Partner ID</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">utm_source</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">utm_medium</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">utm_campaign</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">utm_term</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">utm_content</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">utm_referrer</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs whitespace-nowrap">New lead</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs whitespace-nowrap">Taken into work</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs whitespace-nowrap">No Answer</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs whitespace-nowrap">Client responded</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs whitespace-nowrap">Qualified</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs whitespace-nowrap">Meeting is scheduled</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs whitespace-nowrap">Meeting took place</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs whitespace-nowrap">Meeting w/ developer done</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs whitespace-nowrap">Deposit</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs whitespace-nowrap">The first payment has been made</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs whitespace-nowrap">Client Goal Met</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs whitespace-nowrap">After-sales service</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap" style={{minWidth: '150px'}}>Closed – Reason Assigned</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap" style={{minWidth: '150px'}}>Initial Owner</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Initial Agent</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Lead Exchange Iteration</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Qualified by CC</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap" style={{minWidth: '150px'}}>CC Responsible user</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap" style={{minWidth: '150px'}}>Qualified By</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap" style={{minWidth: '150px'}}>Confirmed Zoom by CC</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap" style={{minWidth: '150px'}}>Meeting Time</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs whitespace-nowrap">Is Test</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs whitespace-nowrap">Is Duplicate</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs whitespace-nowrap">CPL</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs whitespace-nowrap">CPL Snapshot</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs whitespace-nowrap">Comission</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs whitespace-nowrap">Call Success</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Предыдущий этап</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Источник из статистики</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">AMO Group</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Контакты ИД</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap">Телефоны</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs whitespace-nowrap"></th>
                </tr>
              </thead>
              <tbody key={`tbody-${events.length}`}>
                {events.length > 0 ? events.map((e, idx) => {
                  // Создаем стабильный ключ для каждой строки - КРИТИЧЕСКИ ВАЖНО для предотвращения ошибок removeChild
                  const rowKey = e.event_id ? `event-${e.event_id}` : e.lead_id ? `lead-${e.lead_id}-${idx}` : `row-${idx}`;
                  
                  // ДИАГНОСТИКА: Логируем первую строку для проверки маппинга
                  if (idx === 0) {
                    console.log('🔍 DIAGNOSTIC: First row data mapping', {
                      'Колонка "Источник из статистики" (lead_source)': e.lead_source,
                      'Колонка "AMO Group" (lead_responsible_user_group)': e.lead_responsible_user_group,
                      'Колонка "Контакты ID" (contacts_id)': e.contacts_id,
                      'Колонка "Телефоны" (contacts_phones)': e.contacts_phones,
                      'Колонка "lead_status_active"': e.lead_status_active,
                      'Колонка "lead_name"': e.lead_name,
                      'Полный объект строки': e
                    });
                    console.log('🔍 DIAGNOSTIC: Проверка типов данных', {
                      'lead_responsible_user_group тип': typeof e.lead_responsible_user_group,
                      'lead_responsible_user_group значение': e.lead_responsible_user_group,
                      'contacts_id тип': typeof e.contacts_id,
                      'contacts_id значение': e.contacts_id,
                      'contacts_phones тип': typeof e.contacts_phones,
                      'contacts_phones значение': e.contacts_phones,
                    });
                    console.log('🔍 DIAGNOSTIC: Проверка смещения данных', {
                      'ПРОБЛЕМА_1': 'Если lead_responsible_user_group содержит ID вместо названия группы - это ошибка backend',
                      'ПРОБЛЕМА_2': 'Если contacts_id содержит телефон вместо ID - это ошибка backend',
                      'lead_responsible_user_group_выглядит_как_ID': typeof e.lead_responsible_user_group === 'string' && /^\d+$/.test(e.lead_responsible_user_group),
                      'contacts_id_выглядит_как_телефон': typeof e.contacts_id === 'string' && (e.contacts_id.includes('+') || e.contacts_id.length > 10),
                    });
                  }
                  
                  return (
                  <tr key={rowKey} className={idx % 2 === 0 ? 'bg-white hover:bg-blue-50' : 'bg-gray-50 hover:bg-blue-100'}>
                    <td className="px-3 py-2 border border-gray-200 text-xs whitespace-nowrap">
                      {e.date_created ? (
                        <span className="text-gray-900">
                          {new Date(e.date_created).toLocaleString('ru-RU', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' })}
                        </span>
                      ) : (
                        <span className="text-gray-500">-</span>
                      )}
                    </td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.event_id || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs whitespace-nowrap">{formatDate(e.event_created_at)}</td>
                    <td className="px-3 py-2 border border-gray-200 whitespace-nowrap"><span className="px-2 py-1 bg-gradient-to-r from-blue-500 to-blue-600 text-white rounded text-xs font-bold">{e.event_type || '-'}</span></td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.event_created_by_name || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 whitespace-nowrap">
                      {e.lead_id ? (
                        <a 
                          href={e.lead_url || `https://ibgpropertyhkt.amocrm.ru/leads/detail/${e.lead_id}`} 
                          target="_blank" 
                          rel="noopener noreferrer" 
                          className="text-blue-700 hover:underline font-bold"
                        >
                          {e.lead_id}
                        </a>
                      ) : (
                        <span className="text-gray-500">-</span>
                      )}
                    </td>
                    <td className="px-3 py-2 border border-gray-200 text-xs whitespace-nowrap">{formatDate(e.lead_created_at)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs whitespace-nowrap">{formatDate(e.lead_updated_at)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_responsible_user_name || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_pipeline_name || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs font-bold text-gray-900 whitespace-nowrap">{e.lead_status_name || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_request_location || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_customer_category || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_lead_source || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs"><TruncatedText text={e.lead_source_details} maxLength={40} /></td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_language || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_meeting || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_deal_type || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_decline_reason || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_first_call_speed || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_first_message_speed || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs whitespace-nowrap">{formatDate(e.lead_date_of_deposit)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_partner_id || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_utm_source || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_utm_medium || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_utm_campaign || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_utm_term || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_utm_content || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_utm_referrer || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs whitespace-nowrap">{formatBool(e.lead_new_lead)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs whitespace-nowrap">{formatBool(e.lead_taken_into_work)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs whitespace-nowrap">{formatBool(e.lead_no_answer)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs whitespace-nowrap">{formatBool(e.lead_client_responded)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs whitespace-nowrap">{formatBool(e.lead_qualified)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs whitespace-nowrap">{formatBool(e.lead_meeting_is_scheduled)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs whitespace-nowrap">{formatBool(e.lead_meeting_took_place)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs whitespace-nowrap">{formatBool(e.lead_meeting_w_developer_done)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs whitespace-nowrap">{formatBool(e.lead_deposit)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs whitespace-nowrap">{formatBool(e.lead_the_first_payment_has_been_made)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs whitespace-nowrap">{formatBool(e.lead_client_goal_met)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs whitespace-nowrap">{formatBool(e.lead_after_sales_service)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_closed_reason_assigned || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap"><span className="text-gray-500">-</span></td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_initial_agent || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_lead_exchange_iteration || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_qualified_by_cc || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_cc_responsible_user || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap"><span className="text-gray-500">-</span></td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_confirmed_zoom_by_cc || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap"><span className="text-gray-500">-</span></td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs whitespace-nowrap">{formatBool(e.lead_is_test)}</td>
                    {/* Пустая колонка 1 (после lead_is_test) */}
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap"><span className="text-gray-500">-</span></td>
                    {/* Пустая колонка 2 */}
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap"><span className="text-gray-500">-</span></td>
                    {/* Пустая колонка 3 */}
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap"><span className="text-gray-500">-</span></td>
                    {/* Пустая колонка 4 */}
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap"><span className="text-gray-500">-</span></td>
                    {/* Пустая колонка 5 */}
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap"><span className="text-gray-500">-</span></td>
                    {/* Колонка "Предыдущий этап" - event_old_status_id */}
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.event_old_status_id || <span className="text-gray-500">-</span>}</td>
                    {/* Колонка "Источник из статистики" - должна показывать row.lead_source (текст источника, например "Meta Ads") */}
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_source || <span className="text-gray-500">-</span>}</td>
                    {/* Колонка "AMO Group" - должна показывать row.lead_responsible_user_group (НАЗВАНИЕ группы, например "Admins", "Phuket-N") */}
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_responsible_user_group || <span className="text-gray-500">-</span>}</td>
                    {/* Колонка "Контакты ID" - должна показывать row.contacts_id (числовой ID контакта, например 39708843, 39731037) */}
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.contacts_id || <span className="text-gray-500">-</span>}</td>
                    {/* Колонка "Телефоны" - должна показывать row.contacts_phones (телефоны с +, например +66634077420, +393331639626) */}
                    <td className="px-3 py-2 border border-gray-200 text-xs"><ContactPhones phones={e.contacts_phones} /></td>
                    {/* Пустая колонка для соответствия русским заголовкам (после "Телефоны" в русских заголовках есть пустая колонка) */}
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs whitespace-nowrap"><span className="text-gray-500">-</span></td>
                    {/* Колонка "lead_status_active" - должна показывать row.lead_status_active (текст статуса, НЕ телефоны, НЕ галочки) */}
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_status_active || <span className="text-gray-500">-</span>}</td>
                    {/* Колонка "lead_name" - должна показывать row.lead_name (название сделки) */}
                    <td className="px-3 py-2 border border-gray-200 text-xs font-semibold"><TruncatedText text={e.lead_name} maxLength={50} /></td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_market_request || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_property_type || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_lead_exchange || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_purpose_of_purchase || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_check_user || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs whitespace-nowrap">{formatDate(e.lead_date_of_start)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_лидоруб || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_number_of_bedrooms || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_preferred_areas || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs"><TruncatedText text={e.lead_comment_for_a_partner} maxLength={40} /></td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_агент || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_quality_control || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_checkbox || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_tranid || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_ym_uid || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs"><TruncatedText text={e.lead_cookies} maxLength={50} /></td>
                    <td className="px-3 py-2 border border-gray-200 text-xs"><TruncatedText text={e.lead_referer} maxLength={40} /></td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_meeting_time || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_formname || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_formid || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_куда_отправить_презентацию || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_orderid || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_paymentid || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_products || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_price || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_куда_отправить_каталог || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs whitespace-nowrap">{formatBool(e.lead_is_duplicate)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_referrer || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_chat_resp_speed || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_gclientid || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_gclid || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_объявление || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs"><TruncatedText text={e.lead_url_объявления} maxLength={40} /></td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.lead_kontur_meeting || <span className="text-gray-500">-</span>}</td>
                  </tr>
                  );
                }) : (
                  <tr key="empty">
                    <td colSpan={92} className="px-3 py-8 text-center text-gray-500">
                      Нет данных для отображения
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Debug info */}
      <div className="p-4">
        <div className="bg-blue-50 p-4 rounded border border-blue-200">
          <p className="font-bold text-gray-900">🐛 Debug: Dates Format Check</p>
          {events.length > 0 && (
            <div className="mt-2 text-sm text-gray-800">
              <p><strong>First event:</strong></p>
              <p>dateCreated (ISO): {events[0].dateCreated}</p>
              <p>eventCreatedAt (timestamp): {events[0].eventCreatedAt} → {new Date(events[0].eventCreatedAt * 1000).toLocaleString('ru-RU')}</p>
              <p>leadCreatedAt (timestamp): {events[0].leadCreatedAt} → {new Date(events[0].leadCreatedAt * 1000).toLocaleString('ru-RU')}</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}



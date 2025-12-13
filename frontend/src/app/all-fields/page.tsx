'use client';

import React, { useState, useEffect, useMemo } from 'react';
import Link from 'next/link';

const TruncatedText = ({ text, maxLength = 50 }: { text: string; maxLength?: number }) => {
  const [isExpanded, setIsExpanded] = useState(false);
  if (!text || text.length <= maxLength) return <span>{text || '-'}</span>;
  return (
    <div className="flex items-center gap-1">
      <span className="truncate">{isExpanded ? text : `${text.substring(0, maxLength)}...`}</span>
      <button onClick={() => setIsExpanded(!isExpanded)} className="px-1.5 py-0.5 bg-blue-100 text-blue-700 rounded text-xs hover:bg-blue-200 flex-shrink-0">
        {isExpanded ? '▲' : '▼'}
      </button>
    </div>
  );
};

export default function AllFieldsPage() {
  const [events, setEvents] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [stats, setStats] = useState<any>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [filterEventType, setFilterEventType] = useState('');
  const [filterMarket, setFilterMarket] = useState('');
  const [filterSource, setFilterSource] = useState('');
  const [filterResponsible, setFilterResponsible] = useState('');

  useEffect(() => {
    fetchEvents();
    fetchStats();
    const interval = setInterval(fetchEvents, 30000);
    return () => clearInterval(interval);
  }, []);

  const fetchEvents = async () => {
    try {
      const response = await fetch('http://localhost:8000/amo-events?limit=500');
      const data = await response.json();
      console.log('✅ Data received:', data);
      setEvents(data.events || []);
    } catch (error) {
      console.error('❌ Error:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchStats = async () => {
    try {
      const response = await fetch('http://localhost:8000/amo-events/stats');
      setStats(await response.json());
    } catch (error) {
      console.error('Error fetching stats:', error);
    }
  };
  
  const syncMore = async (limit: number) => {
    setSyncing(true);
    try {
      const response = await fetch(`http://localhost:8000/amo-events/sync/bulk?months=6&limit=${limit}`, { method: 'POST' });
      const result = await response.json();
      alert(`✅ Синхронизация завершена!\n\nОбработано: ${result.processed} лидов\nВсего событий: ${result.totalEvents}`);
      fetchEvents();
      fetchStats();
    } catch (error) {
      alert('❌ Ошибка синхронизации');
    } finally {
      setSyncing(false);
    }
  };

  const formatDate = (timestamp: number) => {
    if (!timestamp) return '-';
    return new Date(timestamp * 1000).toLocaleString('ru-RU', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const formatBool = (value: any) => {
    if (value === 1 || value === true) return '✓';
    if (value === 0 || value === false) return '-';
    return value || '-';
  };
  
  const uniqueEventTypes = useMemo(() => [...new Set(events.map(e => e.eventType).filter(Boolean))].sort(), [events]);
  const uniqueMarkets = useMemo(() => [...new Set(events.map(e => e.leadMarketRequest).filter(Boolean))].sort(), [events]);
  const uniqueSources = useMemo(() => [...new Set(events.map(e => e.leadLeadSource).filter(Boolean))].sort(), [events]);
  const uniqueResponsible = useMemo(() => [...new Set(events.map(e => e.leadResponsibleUserName).filter(Boolean))].sort(), [events]);
  
  const filteredEvents = useMemo(() => {
    return events.filter(event => {
      if (searchQuery) {
        const q = searchQuery.toLowerCase();
        const searchableText = `${event.leadId} ${event.leadName} ${event.contactsPhones} ${event.leadLeadSource}`.toLowerCase();
        if (!searchableText.includes(q)) return false;
      }
      if (filterEventType && event.eventType !== filterEventType) return false;
      if (filterMarket && event.leadMarketRequest !== filterMarket) return false;
      if (filterSource && event.leadLeadSource !== filterSource) return false;
      if (filterResponsible && event.leadResponsibleUserName !== filterResponsible) return false;
      return true;
    });
  }, [events, searchQuery, filterEventType, filterMarket, filterSource, filterResponsible]);
  
  const clearFilters = () => {
    setFilterEventType('');
    setFilterMarket('');
    setFilterSource('');
    setFilterResponsible('');
    setSearchQuery('');
  };

  return (
    <div className="min-h-screen bg-gray-50 pb-6">
      <div className="sticky top-0 z-50 bg-white shadow-md border-b border-gray-200">
        <div className="px-6 py-4">
          <div className="flex justify-between items-center mb-3">
            <div>
              <h1 className="text-2xl font-bold text-gray-900">📊 Полная таблица AmoCRM (92 поля)</h1>
              <p className="text-sm text-gray-600 mt-1">
                Показано {filteredEvents.length} из {events.length} событий
                {stats && <span className="ml-2 font-bold text-blue-600">| Всего в БД: {stats.totalEvents}</span>}
              </p>
            </div>
            <div className="flex gap-2">
              <Link href="/" className="px-3 py-1.5 text-sm bg-gray-200 text-gray-700 rounded-lg hover:bg-gray-300 transition">← Назад</Link>
              <button onClick={fetchEvents} className="px-3 py-1.5 text-sm bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition">🔄 Обновить</button>
              <button onClick={() => syncMore(100)} disabled={syncing} className="px-3 py-1.5 text-sm bg-orange-600 text-white rounded-lg hover:bg-orange-700 transition disabled:opacity-50">
                {syncing ? '⏳ Синхронизация...' : '📥 Синхронизировать +100'}
              </button>
            </div>
          </div>
          
          <div className="grid grid-cols-6 gap-2">
            <input type="text" placeholder="🔍 Поиск" value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} className="px-3 py-1.5 text-sm border border-gray-300 rounded-lg" />
            <select value={filterEventType} onChange={(e) => setFilterEventType(e.target.value)} className="px-3 py-1.5 text-sm border border-gray-300 rounded-lg">
              <option value="">Все типы</option>
              {uniqueEventTypes.map(type => <option key={type} value={type}>{type}</option>)}
            </select>
            <select value={filterMarket} onChange={(e) => setFilterMarket(e.target.value)} className="px-3 py-1.5 text-sm border border-gray-300 rounded-lg">
              <option value="">Все рынки</option>
              {uniqueMarkets.map(market => <option key={market} value={market}>{market}</option>)}
            </select>
            <select value={filterSource} onChange={(e) => setFilterSource(e.target.value)} className="px-3 py-1.5 text-sm border border-gray-300 rounded-lg">
              <option value="">Все источники</option>
              {uniqueSources.map(source => <option key={source} value={source}>{source}</option>)}
            </select>
            <select value={filterResponsible} onChange={(e) => setFilterResponsible(e.target.value)} className="px-3 py-1.5 text-sm border border-gray-300 rounded-lg">
              <option value="">Все ответственные</option>
              {uniqueResponsible.map(resp => <option key={resp} value={resp}>{resp}</option>)}
            </select>
            <button onClick={clearFilters} className="px-3 py-1.5 text-sm bg-red-100 text-red-700 rounded-lg hover:bg-red-200 transition">✖ Сбросить</button>
          </div>
        </div>
      </div>

      <div className="px-6 pt-4">
        {loading ? (
          <div className="flex justify-center items-center h-64 bg-white rounded-lg shadow">
            <div className="text-center">
              <div className="animate-spin h-12 w-12 border-4 border-blue-500 border-t-transparent rounded-full mx-auto mb-4"></div>
              <p className="text-gray-600">Загрузка данных...</p>
            </div>
          </div>
        ) : (
          <div className="bg-white rounded-lg shadow-lg overflow-hidden">
            <div className="overflow-x-auto overflow-y-auto max-h-[calc(100vh-240px)]">
              <table className="w-full text-xs border-collapse">
                <thead className="bg-gray-800 text-white">
                  {/* РЯД 1 - Английские названия */}
                  <tr className="sticky top-0 z-20 bg-gray-900">
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[100px]">date_created</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[80px]">event_id</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">event_created_at</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">event_type</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">event_created_by_name</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 bg-blue-900 min-w-[80px]">lead_id</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_created_at</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_updated_at</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[150px]">lead_responsible_user_name</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_pipeline_name</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_status_name</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_request_location</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_customer_category</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_lead_source</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[150px]">lead_source_details</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[80px]">lead_language</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[80px]">lead_meeting</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[100px]">lead_deal_type</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_decline_reason</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_first_call_speed</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_first_message_speed</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_date_of_deposit</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[100px]">lead_partner_id</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_utm_source</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_utm_medium</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_utm_campaign</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[100px]">lead_utm_term</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_utm_content</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_utm_referrer</th>
                    <th className="px-2 py-1 text-center text-[10px] font-semibold border-r border-gray-600 min-w-[80px]">lead_new_lead</th>
                    <th className="px-2 py-1 text-center text-[10px] font-semibold border-r border-gray-600 min-w-[100px]">lead_taken_into_work</th>
                    <th className="px-2 py-1 text-center text-[10px] font-semibold border-r border-gray-600 min-w-[80px]">lead_no_answer</th>
                    <th className="px-2 py-1 text-center text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_client_responded</th>
                    <th className="px-2 py-1 text-center text-[10px] font-semibold border-r border-gray-600 min-w-[80px]">lead_qualified</th>
                    <th className="px-2 py-1 text-center text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_meeting_is_scheduled</th>
                    <th className="px-2 py-1 text-center text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_meeting_took_place</th>
                    <th className="px-2 py-1 text-center text-[10px] font-semibold border-r border-gray-600 min-w-[150px]">lead_meeting_w_developer_done</th>
                    <th className="px-2 py-1 text-center text-[10px] font-semibold border-r border-gray-600 min-w-[80px]">lead_deposit</th>
                    <th className="px-2 py-1 text-center text-[10px] font-semibold border-r border-gray-600 min-w-[180px]">lead_the_first_payment_has_been_made</th>
                    <th className="px-2 py-1 text-center text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_client_goal_met</th>
                    <th className="px-2 py-1 text-center text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_after_sales_service</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[150px]">lead_closed_reason_assigned</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_initial_agent</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[150px]">lead_lead_exchange_iteration</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_qualified_by_cc</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[150px]">lead_cc_responsible_user</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[150px]">lead_confirmed_zoom_by_cc</th>
                    <th className="px-2 py-1 text-center text-[10px] font-semibold border-r border-gray-600 min-w-[80px]">lead_is_test</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">event_old_status_id</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_source</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[150px]">lead_responsible_user_group</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[100px]">contacts_id</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">contacts_phones</th>
                    <th className="px-2 py-1 text-center text-[10px] font-semibold border-r border-gray-600 min-w-[100px]">lead_status_active</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[150px]">lead_name</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_market_request</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_property_type</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_lead_exchange</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[150px]">lead_purpose_of_purchase</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[100px]">lead_check_user</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_date_of_start</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[100px]">lead_лидоруб</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_number_of_bedrooms</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_preferred_areas</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[150px]">lead_comment_for_a_partner</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[100px]">lead_агент</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_quality_control</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[80px]">lead_checkbox</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[100px]">lead_tranid</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[100px]">lead_ym_uid</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[200px]">lead_cookies</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[150px]">lead_referer</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[100px]">lead_meeting_time</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[100px]">lead_formname</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[100px]">lead_formid</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[180px]">lead_куда_отправить_презентацию</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[100px]">lead_orderid</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[100px]">lead_paymentid</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_products</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[80px]">lead_price</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[180px]">lead_куда_отправить_каталог</th>
                    <th className="px-2 py-1 text-center text-[10px] font-semibold border-r border-gray-600 min-w-[100px]">lead_is_duplicate</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[150px]">lead_chat_resp_speed</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_gclientid</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[100px]">lead_gclid</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_объявление</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[150px]">lead_url_объявления</th>
                    <th className="px-2 py-1 text-left text-[10px] font-semibold border-r border-gray-600 min-w-[120px]">lead_kontur_meeting</th>
                  </tr>
                  {/* РЯД 2 - Русские описания */}
                  <tr className="sticky top-[28px] z-19 bg-gray-800">
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Записано в таблицу</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">ИД</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Создано</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Событие</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Отвественный</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600 bg-blue-900">ИД 🔗</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Создана</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Изменена</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Отвественный</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Воронка</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Статус</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Request location</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Customer category</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Lead Source</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Source Details</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Language</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Meeting</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Deal Type</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Decline reason</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">First Call Speed</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">First message speed</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Date of deposit</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Partner ID</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">utm_source</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">utm_medium</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">utm_campaign</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">utm_term</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">utm_content</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">utm_referrer</th>
                    <th className="px-2 py-2 text-center font-semibold border-r border-gray-600">New lead</th>
                    <th className="px-2 py-2 text-center font-semibold border-r border-gray-600">Taken into work</th>
                    <th className="px-2 py-2 text-center font-semibold border-r border-gray-600">No Answer</th>
                    <th className="px-2 py-2 text-center font-semibold border-r border-gray-600">Client responded</th>
                    <th className="px-2 py-2 text-center font-semibold border-r border-gray-600">Qualified</th>
                    <th className="px-2 py-2 text-center font-semibold border-r border-gray-600">Meeting is scheduled</th>
                    <th className="px-2 py-2 text-center font-semibold border-r border-gray-600">Meeting took place</th>
                    <th className="px-2 py-2 text-center font-semibold border-r border-gray-600">Meeting w/ developer done</th>
                    <th className="px-2 py-2 text-center font-semibold border-r border-gray-600">Deposit</th>
                    <th className="px-2 py-2 text-center font-semibold border-r border-gray-600">The first payment has been made</th>
                    <th className="px-2 py-2 text-center font-semibold border-r border-gray-600">Client Goal Met</th>
                    <th className="px-2 py-2 text-center font-semibold border-r border-gray-600">After-sales service</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Closed – Reason Assigned</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Initial Owner</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Initial Agent / Lead Exchange Iteration</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Qualified by CC</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">CC Responsible user / Qualified By</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Confirmed Zoom by CC / Meeting Time</th>
                    <th className="px-2 py-2 text-center font-semibold border-r border-gray-600">Is Test / Is Duplicate</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Предыдущий этап</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Источник из статистики</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">AMO Group / Пользователь</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Контакты ИД</th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600">Телефоны</th>
                    <th className="px-2 py-2 text-center font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-center font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                    <th className="px-2 py-2 text-left font-semibold border-r border-gray-600"></th>
                  </tr>
                </thead>
                <tbody>
                  {filteredEvents.length === 0 ? (
                    <tr><td colSpan={91} className="px-4 py-8 text-center text-gray-500">{events.length === 0 ? '❌ Нет данных. Синхронизируйте лиды!' : '🔍 Ничего не найдено.'}</td></tr>
                  ) : (
                    filteredEvents.map((e, idx) => (
                      <tr key={e.id || idx} className={idx % 2 === 0 ? 'bg-white hover:bg-gray-50' : 'bg-gray-50 hover:bg-gray-100'}>
                        <td className="px-2 py-2 border-r text-xs">{e.dateCreated || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.eventId || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{formatDate(e.eventCreatedAt)}</td>
                        <td className="px-2 py-2 border-r"><span className="px-2 py-0.5 bg-gray-100 rounded text-xs font-semibold text-gray-900">{e.eventType || '-'}</span></td>
                        <td className="px-2 py-2 border-r text-xs">{e.eventCreatedByName || '-'}</td>
                        <td className="px-2 py-2 border-r bg-blue-50"><a href={e.leadUrl} target="_blank" rel="noopener noreferrer" className="text-blue-600 hover:text-blue-800 hover:underline font-semibold">{e.leadId || '-'}</a></td>
                        <td className="px-2 py-2 border-r text-xs">{formatDate(e.leadCreatedAt)}</td>
                        <td className="px-2 py-2 border-r text-xs">{formatDate(e.leadUpdatedAt)}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadResponsibleUserName || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadPipelineName || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs font-semibold">{e.leadStatusName || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadRequestLocation || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadCustomerCategory || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadLeadSource || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs"><TruncatedText text={e.leadSourceDetails} maxLength={40} /></td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadLanguage || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadMeeting || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadDealType || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadDeclineReason || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadFirstCallSpeed || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadFirstMessageSpeed || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{formatDate(e.leadDateOfDeposit)}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadPartnerId || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadUtmSource || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadUtmMedium || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadUtmCampaign || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadUtmTerm || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadUtmContent || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadUtmReferrer || '-'}</td>
                        <td className="px-2 py-2 border-r text-center text-xs">{formatBool(e.leadNewLead)}</td>
                        <td className="px-2 py-2 border-r text-center text-xs">{formatBool(e.leadTakenIntoWork)}</td>
                        <td className="px-2 py-2 border-r text-center text-xs">{formatBool(e.leadNoAnswer)}</td>
                        <td className="px-2 py-2 border-r text-center text-xs">{formatBool(e.leadClientResponded)}</td>
                        <td className="px-2 py-2 border-r text-center text-xs">{formatBool(e.leadQualified)}</td>
                        <td className="px-2 py-2 border-r text-center text-xs">{formatBool(e.leadMeetingIsScheduled)}</td>
                        <td className="px-2 py-2 border-r text-center text-xs">{formatBool(e.leadMeetingTookPlace)}</td>
                        <td className="px-2 py-2 border-r text-center text-xs">{formatBool(e.leadMeetingWDeveloperDone)}</td>
                        <td className="px-2 py-2 border-r text-center text-xs">{formatBool(e.leadDeposit)}</td>
                        <td className="px-2 py-2 border-r text-center text-xs">{formatBool(e.leadTheFirstPaymentHasBeenMade)}</td>
                        <td className="px-2 py-2 border-r text-center text-xs">{formatBool(e.leadClientGoalMet)}</td>
                        <td className="px-2 py-2 border-r text-center text-xs">{formatBool(e.leadAfterSalesService)}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadClosedReasonAssigned || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadInitialAgent || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadLeadExchangeIteration || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadQualifiedByCC || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadCCResponsibleUser || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadConfirmedZoomByCC || '-'}</td>
                        <td className="px-2 py-2 border-r text-center text-xs">{formatBool(e.leadIsTest)}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.eventOldStatusId || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadSource || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadResponsibleUserGroup || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.contactsId || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.contactsPhones || '-'}</td>
                        <td className="px-2 py-2 border-r text-center text-xs">{formatBool(e.leadStatusActive)}</td>
                        <td className="px-2 py-2 border-r text-xs"><TruncatedText text={e.leadName} maxLength={30} /></td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadMarketRequest || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadPropertyType || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadLeadExchange || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadPurposeOfPurchase || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadCheckUser || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{formatDate(e.leadDateOfStart)}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadЛидоруб || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadNumberOfBedrooms || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadPreferredAreas || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs"><TruncatedText text={e.leadCommentForAPartner} maxLength={40} /></td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadАгент || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadQualityControl || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadCheckbox || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadTranid || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadYmUid || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs"><TruncatedText text={e.leadCookies} maxLength={50} /></td>
                        <td className="px-2 py-2 border-r text-xs"><TruncatedText text={e.leadReferer} maxLength={40} /></td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadMeetingTime || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadFormname || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadFormid || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadКудаОтправитьПрезентацию || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadOrderid || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadPaymentid || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadProducts || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadPrice || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadКудаОтправитьКаталог || '-'}</td>
                        <td className="px-2 py-2 border-r text-center text-xs">{formatBool(e.leadIsDuplicate)}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadChatRespSpeed || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadGclientid || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadGclid || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadОбъявление || '-'}</td>
                        <td className="px-2 py-2 border-r text-xs"><TruncatedText text={e.leadUrlОбъявления} maxLength={40} /></td>
                        <td className="px-2 py-2 border-r text-xs">{e.leadKonturMeeting || '-'}</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
      
      {!loading && (
        <div className="px-6 mt-4 text-xs text-gray-600 bg-white p-4 rounded shadow">
          <p className="font-bold mb-2">🐛 Debug Information:</p>
          <p>Events loaded: {events.length}, Filtered: {filteredEvents.length}</p>
          {events.length > 0 && (
            <>
              <p className="mt-2">First event sample:</p>
              <pre className="bg-gray-100 p-2 rounded mt-1 text-[10px] overflow-x-auto">{JSON.stringify(events[0], null, 2).substring(0, 500)}...</pre>
            </>
          )}
        </div>
      )}
    </div>
  );
}

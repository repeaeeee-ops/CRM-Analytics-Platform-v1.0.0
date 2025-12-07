'use client';

import React, { useState, useEffect } from 'react';

const TruncatedText = ({ text, maxLength = 50 }: { text: string | null | undefined; maxLength?: number }) => {
  const [isExpanded, setIsExpanded] = useState(false);
  if (!text) return <span className="text-gray-500">-</span>;
  if (text.length <= maxLength) return <span className="text-gray-900">{text}</span>;
  return (
    <div className="flex items-center gap-1">
      <span className="text-gray-900">{isExpanded ? text : `${text.substring(0, maxLength)}...`}</span>
      <button 
        onClick={() => setIsExpanded(!isExpanded)} 
        className="px-2 py-1 bg-blue-100 text-blue-700 rounded text-xs hover:bg-blue-200 font-bold"
      >
        {isExpanded ? '▲' : '▼'}
      </button>
    </div>
  );
};

export default function AllDataPage() {
  const [events, setEvents] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('http://localhost:3000/amo-events?limit=500')
      .then(res => res.json())
      .then(data => {
        console.log('✅ Data loaded:', data.events?.length);
        console.log('✅ First event dates:', {
          dateCreated: data.events?.[0]?.dateCreated,
          eventCreatedAt: data.events?.[0]?.eventCreatedAt,
          leadCreatedAt: data.events?.[0]?.leadCreatedAt
        });
        setEvents(data.events || []);
        setLoading(false);
      })
      .catch(err => {
        console.error('❌ Error:', err);
        setLoading(false);
      });
  }, []);

  const formatDate = (timestamp: number | null | undefined) => {
    if (!timestamp) return <span className="text-gray-500">-</span>;
    const date = new Date(timestamp * 1000);
    return <span className="text-gray-900">{date.toLocaleString('ru-RU', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })}</span>;
  };

  const formatBool = (value: any) => {
    if (value === 1 || value === true) return <span className="text-green-600 font-bold text-lg">✓</span>;
    if (value === 0 || value === false) return <span className="text-gray-400">-</span>;
    return <span className="text-gray-500">{value || '-'}</span>;
  };

  if (loading) {
    return <div className="p-8 text-2xl font-bold">⏳ Загрузка данных...</div>;
  }

  return (
    <div className="min-h-screen bg-gray-100">
      {/* Header */}
      <div className="sticky top-0 z-50 bg-gradient-to-r from-blue-600 to-blue-800 shadow-lg p-4 border-b-4 border-blue-900">
        <div className="flex justify-between items-center">
          <div>
            <h1 className="text-3xl font-bold text-white">📊 Полная таблица AmoCRM (92 поля)</h1>
            <p className="text-blue-100 mt-1">
              Показано <span className="font-bold text-yellow-300">{events.length}</span> событий | 
              Всего в БД: <span className="font-bold text-yellow-300">1328</span>
            </p>
          </div>
          <button 
            onClick={() => window.location.reload()} 
            className="px-6 py-3 bg-white text-blue-700 rounded-lg hover:bg-blue-50 font-bold shadow-lg"
          >
            🔄 Обновить
          </button>
        </div>
      </div>

      {/* Scrollable table container */}
      <div className="p-4">
        <div className="bg-white rounded-lg shadow-xl border-2 border-gray-300" style={{maxHeight: 'calc(100vh - 140px)'}}>
          <div className="overflow-auto" style={{maxHeight: 'calc(100vh - 140px)', width: '100%'}}>
            <table className="border-collapse" style={{tableLayout: 'auto', minWidth: '100%'}}>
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
              <tbody>
                {events.map((e, idx) => (
                  <tr key={e.id || idx} className={idx % 2 === 0 ? 'bg-white hover:bg-blue-50' : 'bg-gray-50 hover:bg-blue-100'}>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.dateCreated ? new Date(e.dateCreated).toLocaleString('ru-RU', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' }) : <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.eventId || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{formatDate(e.eventCreatedAt)}</td>
                    <td className="px-3 py-2 border border-gray-200 whitespace-nowrap"><span className="px-2 py-1 bg-gradient-to-r from-blue-500 to-blue-600 text-white rounded text-xs font-bold">{e.eventType || '-'}</span></td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.eventCreatedByName || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 whitespace-nowrap">{e.leadId ? <a href={e.leadUrl || `https://ibgpropertyhkt.amocrm.ru/leads/detail/${e.leadId}`} target="_blank" rel="noopener noreferrer" className="text-blue-700 hover:underline font-bold">{e.leadId}</a> : <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{formatDate(e.leadCreatedAt)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{formatDate(e.leadUpdatedAt)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadResponsibleUserName || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadPipelineName || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs font-bold text-gray-900 whitespace-nowrap">{e.leadStatusName || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadRequestLocation || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadCustomerCategory || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadLeadSource || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs"><TruncatedText text={e.leadSourceDetails} maxLength={40} /></td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadLanguage || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadMeeting || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadDealType || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadDeclineReason || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadFirstCallSpeed || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadFirstMessageSpeed || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{formatDate(e.leadDateOfDeposit)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadPartnerId || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadUtmSource || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadUtmMedium || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadUtmCampaign || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadUtmTerm || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadUtmContent || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadUtmReferrer || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap">{formatBool(e.leadNewLead)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap">{formatBool(e.leadTakenIntoWork)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap">{formatBool(e.leadNoAnswer)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap">{formatBool(e.leadClientResponded)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap">{formatBool(e.leadQualified)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap">{formatBool(e.leadMeetingIsScheduled)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap">{formatBool(e.leadMeetingTookPlace)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap">{formatBool(e.leadMeetingWDeveloperDone)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap">{formatBool(e.leadDeposit)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap">{formatBool(e.leadTheFirstPaymentHasBeenMade)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap">{formatBool(e.leadClientGoalMet)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap">{formatBool(e.leadAfterSalesService)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadClosedReasonAssigned || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap"><span className="text-gray-500">-</span></td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadInitialAgent || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadLeadExchangeIteration || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadQualifiedByCC || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadCCResponsibleUser || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap"><span className="text-gray-500">-</span></td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadConfirmedZoomByCC || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap"><span className="text-gray-500">-</span></td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap">{formatBool(e.leadIsTest)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap">{formatBool(e.leadIsDuplicate)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap"><span className="text-gray-500">-</span></td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap"><span className="text-gray-500">-</span></td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap"><span className="text-gray-500">-</span></td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.eventOldStatusId || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadSource || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadResponsibleUserGroup || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.contactsId || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.contactsPhones || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs whitespace-nowrap">{formatBool(e.leadStatusActive)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs font-semibold"><TruncatedText text={e.leadName} maxLength={50} /></td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadMarketRequest || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadPropertyType || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadLeadExchange || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadPurposeOfPurchase || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadCheckUser || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs whitespace-nowrap">{formatDate(e.leadDateOfStart)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadЛидоруб || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadNumberOfBedrooms || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadPreferredAreas || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs"><TruncatedText text={e.leadCommentForAPartner} maxLength={40} /></td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadАгент || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadQualityControl || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadCheckbox || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadTranid || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadYmUid || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs"><TruncatedText text={e.leadCookies} maxLength={50} /></td>
                    <td className="px-3 py-2 border border-gray-200 text-xs"><TruncatedText text={e.leadReferer} maxLength={40} /></td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadMeetingTime || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadFormname || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadFormid || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadКудаОтправитьПрезентацию || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadOrderid || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadPaymentid || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadProducts || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadPrice || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadКудаОтправитьКаталог || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs whitespace-nowrap">{formatBool(e.leadIsDuplicate)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadReferrer || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadChatRespSpeed || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadGclientid || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadGclid || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadОбъявление || <span className="text-gray-500">-</span>}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs"><TruncatedText text={e.leadUrlОбъявления} maxLength={40} /></td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{e.leadKonturMeeting || <span className="text-gray-500">-</span>}</td>
                  </tr>
                ))}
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

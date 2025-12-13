'use client';

import React, { useState, useEffect } from 'react';

interface ZoomMeeting {
  deal_id: number;
  deal_name: string;
  deal_link: string;
  cc_responsible: string;
  responsible_agent_id: number;
  responsible_agent_name: string;
  agent_group: string;
  secondary_agents: string;
  transfer_datetime: number;
  transfer_datetime_iso: string;
  meeting_took_place: boolean;
  meeting_datetime: number | null;
  meeting_datetime_iso: string | null;
  crm_status: string;
  month: number;
  week: number;
  year_week: number;
}

export default function ZoomMeetingsPage() {
  const [meetings, setMeetings] = useState<ZoomMeeting[]>([]);
  const [loading, setLoading] = useState(true);
  const [total, setTotal] = useState(0);
  const [limit, setLimit] = useState(200);
  const [offset, setOffset] = useState(0);
  const [month, setMonth] = useState<number | null>(null);

  useEffect(() => {
    loadMeetings();
  }, [limit, offset, month]);

  const loadMeetings = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        limit: limit.toString(),
        offset: offset.toString(),
      });
      if (month) {
        params.append('month', month.toString());
      }

      const response = await fetch(`http://localhost:8000/zoom-meetings?${params}`);
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      setMeetings(data.meetings || []);
      setTotal(data.total || 0);
    } catch (err: any) {
      console.error('❌ Error loading zoom meetings:', err);
      setMeetings([]);
    } finally {
      setLoading(false);
    }
  };

  const formatDate = (timestamp: number | null | undefined) => {
    if (!timestamp) return <span className="text-gray-500">-</span>;
    try {
      const date = new Date(timestamp * 1000);
      return <span className="text-gray-900">{date.toLocaleString('ru-RU', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      })}</span>;
    } catch {
      return <span className="text-gray-500">-</span>;
    }
  };

  const formatBool = (value: boolean) => {
    return value ? (
      <span className="text-green-600 font-bold text-lg">✓</span>
    ) : (
      <span className="text-gray-400">-</span>
    );
  };

  const monthNames = [
    '', 'Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь',
    'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь'
  ];

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-blue-100 flex items-center justify-center">
        <div className="text-center bg-white p-8 rounded-lg shadow-xl max-w-md">
          <div className="animate-spin rounded-full h-16 w-16 border-b-4 border-blue-600 mx-auto mb-4"></div>
          <h2 className="text-2xl font-bold text-gray-800 mb-2">⏳ Загрузка данных...</h2>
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
            <h1 className="text-3xl font-bold text-white">📹 Отчет по Zoom-встречам</h1>
            <p className="text-blue-100 mt-1">
              Показано <span className="font-bold text-yellow-300">{meetings.length}</span> встреч | 
              Всего: <span className="font-bold text-yellow-300">{total}</span>
            </p>
          </div>
          <div className="flex gap-2">
            <a
              href="/all-data"
              className="px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 font-bold shadow-lg"
            >
              📊 Все данные
            </a>
            <select
              value={month || ''}
              onChange={(e) => setMonth(e.target.value ? parseInt(e.target.value) : null)}
              className="px-4 py-2 bg-white text-blue-700 rounded-lg font-bold shadow-lg"
            >
              <option value="">Все месяцы</option>
              {monthNames.slice(1).map((name, idx) => (
                <option key={idx + 1} value={idx + 1}>{name}</option>
              ))}
            </select>
            <button 
              onClick={() => loadMeetings()} 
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
            <table className="border-collapse w-full" style={{tableLayout: 'auto', minWidth: '100%'}}>
              <thead className="sticky top-0 z-40">
                <tr className="bg-gray-900 text-white">
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap">Deal ID</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap">Deal Link</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap">Deal Name</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap">CC Responsible</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap">Responsible Agent</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap">Agent Group</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap">Secondary Agents</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap">Transfer DateTime</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap">Meeting Took Place</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap">Meeting DateTime</th>
                  <th className="px-3 py-2 text-left border border-gray-700 text-xs font-bold whitespace-nowrap">CRM Status</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap">Month</th>
                  <th className="px-3 py-2 text-center border border-gray-700 text-xs font-bold whitespace-nowrap">Week</th>
                </tr>
              </thead>
              <tbody>
                {meetings.length > 0 ? meetings.map((meeting, idx) => (
                  <tr key={meeting.deal_id} className={idx % 2 === 0 ? 'bg-white hover:bg-blue-50' : 'bg-gray-50 hover:bg-blue-100'}>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{meeting.deal_id}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs whitespace-nowrap">
                      {meeting.deal_link ? (
                        <a 
                          href={meeting.deal_link} 
                          target="_blank" 
                          rel="noopener noreferrer" 
                          className="text-blue-700 hover:underline font-bold"
                        >
                          🔗 Открыть
                        </a>
                      ) : (
                        <span className="text-gray-500">-</span>
                      )}
                    </td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{meeting.deal_name || '-'}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{meeting.cc_responsible || '-'}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{meeting.responsible_agent_name || '-'}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{meeting.agent_group || '-'}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900">{meeting.secondary_agents || '-'}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs whitespace-nowrap">{formatDate(meeting.transfer_datetime)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs whitespace-nowrap">{formatBool(meeting.meeting_took_place)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs whitespace-nowrap">{formatDate(meeting.meeting_datetime)}</td>
                    <td className="px-3 py-2 border border-gray-200 text-xs text-gray-900 whitespace-nowrap">{meeting.crm_status || '-'}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap">{meeting.month || '-'}</td>
                    <td className="px-3 py-2 border border-gray-200 text-center text-xs text-gray-900 whitespace-nowrap">{meeting.week || '-'}</td>
                  </tr>
                )) : (
                  <tr>
                    <td colSpan={12} className="px-3 py-8 text-center text-gray-500">
                      Нет данных для отображения
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Pagination */}
      {total > limit && (
        <div className="p-4 flex justify-center gap-2">
          <button
            onClick={() => setOffset(Math.max(0, offset - limit))}
            disabled={offset === 0}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg disabled:bg-gray-400 disabled:cursor-not-allowed"
          >
            ← Назад
          </button>
          <span className="px-4 py-2 text-gray-700">
            Страница {Math.floor(offset / limit) + 1} из {Math.ceil(total / limit)}
          </span>
          <button
            onClick={() => setOffset(offset + limit)}
            disabled={offset + limit >= total}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg disabled:bg-gray-400 disabled:cursor-not-allowed"
          >
            Вперед →
          </button>
        </div>
      )}
    </div>
  );
}


'use client';

import React, { useState, useEffect } from 'react';
import { useParams, useRouter } from 'next/navigation';

interface AgentMetrics {
  agent_name: string;
  agent_id: number | null;
  agent_group: string | null;
  zoom_scheduled: number;
  zoom_done: number;
  zoom_no_show: number;
  zoom_conversion: number;
  total_leads: number;
  closed_leads: number;
  in_work: number;
  zoom_score: number;
}

interface Deal {
  lead_id: number;
  lead_name: string | null;
  lead_url: string | null;
  lead_status_name: string | null;
  lead_created_at: number | null;
  lead_updated_at: number | null;
  lead_price: number | null;
  has_zoom_meeting?: boolean;
}

interface ZoomMeeting {
  deal_id: number;
  deal_name: string | null;
  deal_link: string | null;
  meeting: boolean;
  transfer_time: number | null;
}

interface AgentDetailResponse {
  agent: AgentMetrics;
  deals: Deal[];
  zoom_meetings: ZoomMeeting[];
}

export default function AgentProfilePage() {
  const params = useParams();
  const router = useRouter();
  const agentName = decodeURIComponent(params.agent_name as string);
  
  const [agent, setAgent] = useState<AgentMetrics | null>(null);
  const [deals, setDeals] = useState<Deal[]>([]);
  const [zoomMeetings, setZoomMeetings] = useState<ZoomMeeting[]>([]);
  const [loading, setLoading] = useState(true);
  const [periodType, setPeriodType] = useState('all'); // Default: all time

  useEffect(() => {
    loadAgentDetail();
  }, [agentName, periodType]);

  const loadAgentDetail = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        period_type: periodType,
      });

      const response = await fetch(`http://localhost:8000/agents/${encodeURIComponent(agentName)}?${params}`);
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data: AgentDetailResponse = await response.json();
      setAgent(data.agent);
      setDeals(data.deals || []);
      setZoomMeetings(data.zoom_meetings || []);
    } catch (err: any) {
      console.error('❌ Error loading agent detail:', err);
    } finally {
      setLoading(false);
    }
  };

  const getGroupColor = (group: string | null) => {
    const colors: { [key: string]: string } = {
      'Phuket-En': 'from-blue-500 to-cyan-500',
      'Phuket-Ru': 'from-purple-500 to-pink-500',
      'Pattaya': 'from-orange-500 to-red-500',
      'Ivan Dostoin Team': 'from-green-500 to-emerald-500',
      'Online Sales': 'from-indigo-500 to-purple-500',
      'Bali': 'from-yellow-500 to-orange-500',
    };
    return colors[group || ''] || 'from-gray-500 to-gray-600';
  };

  const formatDate = (timestamp: number | null) => {
    if (!timestamp) return '-';
    try {
      const date = new Date(timestamp * 1000);
      return date.toLocaleString('ru-RU', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      });
    } catch {
      return '-';
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 flex items-center justify-center">
        <div className="text-center bg-gray-800 p-8 rounded-lg shadow-xl max-w-md border border-gray-700">
          <div className="animate-spin rounded-full h-16 w-16 border-b-4 border-purple-500 mx-auto mb-4"></div>
          <h2 className="text-2xl font-bold text-white mb-2">⏳ Загрузка профиля...</h2>
        </div>
      </div>
    );
  }

  if (!agent) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 flex items-center justify-center">
        <div className="text-center bg-gray-800 p-8 rounded-lg shadow-xl max-w-md border border-gray-700">
          <h2 className="text-2xl font-bold text-white mb-4">❌ Агент не найден</h2>
          <button
            onClick={() => router.push('/agents')}
            className="px-6 py-3 bg-purple-600 text-white rounded-lg hover:bg-purple-700 font-bold shadow-lg transition-all"
          >
            ← Вернуться к рейтингу
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900">
      {/* Header */}
      <div className="sticky top-0 z-50 bg-gradient-to-r from-gray-800 to-gray-900 shadow-2xl p-4 border-b border-purple-500/30">
        <div className="flex justify-between items-center">
          <div>
            <button
              onClick={() => router.push('/agents')}
              className="text-purple-400 hover:text-purple-300 mb-2 text-sm font-semibold"
            >
              ← Вернуться к рейтингу
            </button>
            <h1 className="text-3xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-purple-400 to-pink-400">
              👤 {agent.agent_name}
            </h1>
            <div className={`mt-2 px-3 py-1 rounded-full text-sm font-bold bg-gradient-to-r ${getGroupColor(agent.agent_group)} text-white inline-block`}>
              {agent.agent_group || 'N/A'}
            </div>
          </div>
          <div className="flex gap-2">
            <a
              href="/all-data"
              className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 font-bold shadow-lg transition-all"
            >
              📊 Аналитика IBG
            </a>
            <button 
              onClick={() => loadAgentDetail()} 
              className="px-6 py-3 bg-purple-600 text-white rounded-lg hover:bg-purple-700 font-bold shadow-lg transition-all"
            >
              🔄 Обновить
            </button>
          </div>
        </div>
      </div>

      {/* Period Filter */}
      <div className="p-4 bg-gray-800/50 border-b border-gray-700">
        <div className="flex items-center gap-4">
          <label className="text-gray-300 font-semibold">Период:</label>
            <select
              value={periodType}
              onChange={(e) => setPeriodType(e.target.value)}
              className="px-4 py-2 bg-gray-700 text-white rounded-lg border border-gray-600 focus:border-purple-500 focus:outline-none"
            >
              <option value="all">Всё время</option>
              <option value="this_week">Эта неделя</option>
              <option value="this_month">Этот месяц</option>
              <option value="last_month">Прошлый месяц</option>
              <option value="last_3_months">Последние 3 месяца</option>
              <option value="last_6_months">Последние 6 месяцев</option>
              <option value="last_year">Последний год</option>
            </select>
        </div>
      </div>

      {/* Metrics Grid */}
      <div className="p-4">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          <div className="bg-gradient-to-br from-gray-800 to-gray-900 rounded-lg p-4 border border-gray-700">
            <div className="text-gray-400 text-sm mb-1">Zoom запланировано</div>
            <div className="text-2xl font-bold text-white">{agent.zoom_scheduled}</div>
          </div>
          <div className="bg-gradient-to-br from-gray-800 to-gray-900 rounded-lg p-4 border border-gray-700">
            <div className="text-gray-400 text-sm mb-1">Zoom состоялось</div>
            <div className="text-2xl font-bold text-green-400">{agent.zoom_done}</div>
          </div>
          <div className="bg-gradient-to-br from-gray-800 to-gray-900 rounded-lg p-4 border border-gray-700">
            <div className="text-gray-400 text-sm mb-1">Не пришли</div>
            <div className="text-2xl font-bold text-red-400">{agent.zoom_no_show}</div>
          </div>
          <div className="bg-gradient-to-br from-gray-800 to-gray-900 rounded-lg p-4 border border-gray-700">
            <div className="text-gray-400 text-sm mb-1">Конверсия Zoom</div>
            <div className="text-2xl font-bold text-purple-400">{agent.zoom_conversion.toFixed(1)}%</div>
          </div>
          <div className="bg-gradient-to-br from-gray-800 to-gray-900 rounded-lg p-4 border border-gray-700">
            <div className="text-gray-400 text-sm mb-1">Всего сделок</div>
            <div className="text-2xl font-bold text-white">{agent.total_leads}</div>
          </div>
          <div className="bg-gradient-to-br from-gray-800 to-gray-900 rounded-lg p-4 border border-gray-700">
            <div className="text-gray-400 text-sm mb-1">Закрыто</div>
            <div className="text-2xl font-bold text-blue-400">{agent.closed_leads}</div>
          </div>
          <div className="bg-gradient-to-br from-gray-800 to-gray-900 rounded-lg p-4 border border-gray-700">
            <div className="text-gray-400 text-sm mb-1">В работе</div>
            <div className="text-2xl font-bold text-yellow-400">{agent.in_work}</div>
          </div>
          <div className="bg-gradient-to-br from-gray-800 to-gray-900 rounded-lg p-4 border border-gray-700">
            <div className="text-gray-400 text-sm mb-1">Zoom Score</div>
            <div className="text-2xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-green-400 to-emerald-400">
              {agent.zoom_score}
            </div>
          </div>
        </div>

        {/* Deals Table */}
        <div className="bg-gradient-to-br from-gray-800 to-gray-900 rounded-xl p-6 shadow-2xl border border-gray-700 mb-6">
          <h2 className="text-2xl font-bold text-white mb-4">📋 Сделки агента ({deals.length})</h2>
          {deals.length === 0 ? (
            <div className="text-center py-8 text-gray-400">Нет сделок за выбранный период</div>
          ) : (
            <div className="overflow-x-auto" style={{maxHeight: '600px', overflowY: 'auto'}}>
              <table className="w-full border-collapse">
                <thead className="sticky top-0 bg-gray-700">
                  <tr className="bg-gray-700 text-white">
                    <th className="px-4 py-2 text-left border border-gray-600">ID</th>
                    <th className="px-4 py-2 text-left border border-gray-600">Название</th>
                    <th className="px-4 py-2 text-left border border-gray-600">Статус</th>
                    <th className="px-4 py-2 text-left border border-gray-600">Zoom</th>
                    <th className="px-4 py-2 text-left border border-gray-600">Создана</th>
                    <th className="px-4 py-2 text-left border border-gray-600">Изменена</th>
                    <th className="px-4 py-2 text-left border border-gray-600">Цена</th>
                  </tr>
                </thead>
                <tbody>
                  {deals.map((deal) => (
                    <tr key={deal.lead_id} className="hover:bg-gray-700/50">
                      <td className="px-4 py-2 border border-gray-600 text-white">
                        {deal.lead_id}
                      </td>
                      <td className="px-4 py-2 border border-gray-600">
                        {deal.lead_url ? (
                          <a
                            href={deal.lead_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-blue-400 hover:text-blue-300"
                          >
                            {deal.lead_name || `Deal #${deal.lead_id}`}
                          </a>
                        ) : (
                          <span className="text-white">{deal.lead_name || `Deal #${deal.lead_id}`}</span>
                        )}
                      </td>
                      <td className="px-4 py-2 border border-gray-600 text-white">
                        {deal.lead_status_name || '-'}
                      </td>
                      <td className="px-4 py-2 border border-gray-600 text-center">
                        {deal.has_zoom_meeting ? (
                          <span className="text-green-400 font-bold text-lg" title="Zoom встреча состоялась">✓</span>
                        ) : (
                          <span className="text-gray-500">-</span>
                        )}
                      </td>
                      <td className="px-4 py-2 border border-gray-600 text-gray-300 text-sm">
                        {formatDate(deal.lead_created_at)}
                      </td>
                      <td className="px-4 py-2 border border-gray-600 text-gray-300 text-sm">
                        {formatDate(deal.lead_updated_at)}
                      </td>
                      <td className="px-4 py-2 border border-gray-600 text-white">
                        {deal.lead_price ? `$${deal.lead_price.toLocaleString()}` : '-'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Zoom Meetings Table */}
        <div className="bg-gradient-to-br from-gray-800 to-gray-900 rounded-xl p-6 shadow-2xl border border-gray-700">
          <h2 className="text-2xl font-bold text-white mb-4">📞 Zoom встречи ({zoomMeetings.length})</h2>
          {zoomMeetings.length === 0 ? (
            <div className="text-center py-8 text-gray-400">Нет Zoom встреч за выбранный период</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full border-collapse">
                <thead>
                  <tr className="bg-gray-700 text-white">
                    <th className="px-4 py-2 text-left border border-gray-600">ID</th>
                    <th className="px-4 py-2 text-left border border-gray-600">Название</th>
                    <th className="px-4 py-2 text-left border border-gray-600">Состоялось</th>
                    <th className="px-4 py-2 text-left border border-gray-600">Дата передачи</th>
                  </tr>
                </thead>
                <tbody>
                  {zoomMeetings.map((meeting) => (
                    <tr key={meeting.deal_id} className="hover:bg-gray-700/50">
                      <td className="px-4 py-2 border border-gray-600 text-white">
                        {meeting.deal_id}
                      </td>
                      <td className="px-4 py-2 border border-gray-600">
                        {meeting.deal_link ? (
                          <a
                            href={meeting.deal_link}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-blue-400 hover:text-blue-300"
                          >
                            {meeting.deal_name || `Deal #${meeting.deal_id}`}
                          </a>
                        ) : (
                          <span className="text-white">{meeting.deal_name || `Deal #${meeting.deal_id}`}</span>
                        )}
                      </td>
                      <td className="px-4 py-2 border border-gray-600">
                        {meeting.meeting ? (
                          <span className="text-green-400 font-bold">✓</span>
                        ) : (
                          <span className="text-gray-400">-</span>
                        )}
                      </td>
                      <td className="px-4 py-2 border border-gray-600 text-gray-300">
                        {formatDate(meeting.transfer_time)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

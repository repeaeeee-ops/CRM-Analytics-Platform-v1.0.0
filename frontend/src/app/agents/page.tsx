'use client';

import React, { useState, useEffect } from 'react';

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

interface AgentsResponse {
  agents: AgentMetrics[];
  total_agents: number;
  period: {
    start: string;
    end: string;
  };
  filters: {
    group: string | null;
    period_type: string;
  };
}

export default function AgentsPage() {
  const [agents, setAgents] = useState<AgentMetrics[]>([]);
  const [loading, setLoading] = useState(true);
  const [groupFilter, setGroupFilter] = useState<string>('');

  useEffect(() => {
    loadAgents();
  }, [groupFilter]);

  const loadAgents = async () => {
    setLoading(true);
    try {
      // Always use "all" period for main page - show all agents from all data
      const params = new URLSearchParams({
        period_type: 'all',
      });
      if (groupFilter) {
        params.append('group', groupFilter);
      }

      const response = await fetch(`http://localhost:8000/agents?${params}`);
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data: AgentsResponse = await response.json();
      setAgents(data.agents || []);
    } catch (err: any) {
      console.error('❌ Error loading agents:', err);
      setAgents([]);
    } finally {
      setLoading(false);
    }
  };

  const agentGroups = [
    'Phuket-En',
    'Phuket-Ru',
    'Pattaya',
    'Ivan Dostoin Team',
    'Online Sales',
    'Bali'
  ];

  const getRankBadge = (index: number) => {
    if (index === 0) return '🥇';
    if (index === 1) return '🥈';
    if (index === 2) return '🥉';
    return `#${index + 1}`;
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

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 flex items-center justify-center">
        <div className="text-center bg-gray-800 p-8 rounded-lg shadow-xl max-w-md border border-gray-700">
          <div className="animate-spin rounded-full h-16 w-16 border-b-4 border-purple-500 mx-auto mb-4"></div>
          <h2 className="text-2xl font-bold text-white mb-2">⏳ Загрузка рейтинга...</h2>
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
            <h1 className="text-3xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-purple-400 to-pink-400">
              ⭐ IBG Agents — Рейтинг
            </h1>
            <p className="text-gray-400 mt-1">
              Показано <span className="font-bold text-yellow-400">{agents.length}</span> агентов
            </p>
          </div>
          <div className="flex gap-2">
            <a
              href="/all-data"
              className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 font-bold shadow-lg transition-all"
            >
              📊 Аналитика IBG
            </a>
            <button 
              onClick={() => loadAgents()} 
              className="px-6 py-3 bg-purple-600 text-white rounded-lg hover:bg-purple-700 font-bold shadow-lg transition-all"
            >
              🔄 Обновить
            </button>
          </div>
        </div>
      </div>

      {/* Filters */}
      <div className="p-4 bg-gray-800/50 border-b border-gray-700">
        <div className="flex gap-4 items-center flex-wrap">
          <div className="flex items-center gap-2">
            <label className="text-gray-300 font-semibold">Группа:</label>
            <select
              value={groupFilter}
              onChange={(e) => setGroupFilter(e.target.value)}
              className="px-4 py-2 bg-gray-700 text-white rounded-lg border border-gray-600 focus:border-purple-500 focus:outline-none"
            >
              <option value="">Все группы</option>
              {agentGroups.map((group) => (
                <option key={group} value={group}>{group}</option>
              ))}
            </select>
          </div>
          <div className="text-gray-400 text-sm">
            💡 Показаны все агенты за всю историю. Фильтр по периоду доступен в профиле агента.
          </div>
        </div>
      </div>

      {/* Agents Grid */}
      <div className="p-4">
        {agents.length === 0 ? (
          <div className="text-center py-16">
            <div className="text-gray-500 text-xl">Нет данных для отображения</div>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {agents.map((agent, index) => (
              <div
                key={agent.agent_name}
                onClick={() => window.location.href = `/agents/${encodeURIComponent(agent.agent_name)}`}
                className="bg-gradient-to-br from-gray-800 to-gray-900 rounded-xl p-6 shadow-2xl border border-gray-700 hover:border-purple-500/50 transition-all cursor-pointer transform hover:scale-105 hover:shadow-purple-500/20"
              >
                {/* Rank Badge */}
                <div className="flex items-center justify-between mb-4">
                  <div className="text-3xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-yellow-400 to-orange-400">
                    {getRankBadge(index)}
                  </div>
                  <div className={`px-3 py-1 rounded-full text-xs font-bold bg-gradient-to-r ${getGroupColor(agent.agent_group)} text-white`}>
                    {agent.agent_group || 'N/A'}
                  </div>
                </div>

                {/* Agent Name */}
                <h3 className="text-xl font-bold text-white mb-2">{agent.agent_name}</h3>

                {/* Main Metric */}
                <div className="mb-4 p-4 bg-gradient-to-r from-purple-600/20 to-pink-600/20 rounded-lg border border-purple-500/30">
                  <div className="text-sm text-gray-400 mb-1">Состоявшихся Zoom</div>
                  <div className="text-4xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-green-400 to-emerald-400">
                    {agent.zoom_done}
                  </div>
                </div>

                {/* Metrics Grid */}
                <div className="grid grid-cols-2 gap-3 text-sm">
                  <div className="bg-gray-700/50 rounded-lg p-2">
                    <div className="text-gray-400 text-xs">Запланировано</div>
                    <div className="text-white font-bold">{agent.zoom_scheduled}</div>
                  </div>
                  <div className="bg-gray-700/50 rounded-lg p-2">
                    <div className="text-gray-400 text-xs">Конверсия</div>
                    <div className="text-green-400 font-bold">{agent.zoom_conversion.toFixed(1)}%</div>
                  </div>
                  <div className="bg-gray-700/50 rounded-lg p-2">
                    <div className="text-gray-400 text-xs">Закрыто</div>
                    <div className="text-blue-400 font-bold">{agent.closed_leads}</div>
                  </div>
                  <div className="bg-gray-700/50 rounded-lg p-2">
                    <div className="text-gray-400 text-xs">В работе</div>
                    <div className="text-yellow-400 font-bold">{agent.in_work}</div>
                  </div>
                </div>

                {/* Click hint */}
                <div className="mt-4 text-xs text-gray-500 text-center">
                  Кликните для открытия профиля →
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

    </div>
  );
}

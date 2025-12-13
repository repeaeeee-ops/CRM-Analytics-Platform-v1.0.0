'use client';

import React, { useState, useEffect } from 'react';
import Link from 'next/link';

interface Event {
  id: number;
  eventId: string;
  eventType: string;
  eventCreatedAt: string;
  leadId: number;
  leadName: string;
  leadUrl: string;
  leadStatusName: string;
  leadResponsibleUserName: string;
  leadResponsibleUserGroup: string;
  leadPipelineName: string;
  leadMarketRequest: string;
  leadPropertyType: string;
  leadLeadSource: string;
  leadUtmSource: string;
  leadUtmMedium: string;
  leadUtmCampaign: string;
  leadCustomerCategory: string;
  leadRequestLocation: string;
  leadLanguage: string;
  leadPrice: number;
  contactsId: number;
  contactsPhones: string;
  leadQualified: number;
  leadDeposit: number;
  leadNewLead: number;
  leadTakenIntoWork: number;
  leadClientResponded: number;
  leadFirstCallSpeed: number;
  leadFirstMessageSpeed: number;
  leadDateOfDeposit: string;
  leadPartnerId: string;
}

export default function AllEventsPage() {
  const [events, setEvents] = useState<Event[]>([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [limit] = useState(50);
  const [filters, setFilters] = useState({
    eventType: '',
    leadSource: '',
    market: '',
    propertyType: '',
    status: '',
    qualified: '',
  });

  useEffect(() => {
    fetchEvents();
  }, [page, filters]);

  const fetchEvents = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        limit: limit.toString(),
        offset: ((page - 1) * limit).toString(),
      });

      if (filters.eventType) params.append('eventType', filters.eventType);
      if (filters.leadSource) params.append('leadSource', filters.leadSource);
      if (filters.market) params.append('marketRequest', filters.market);
      if (filters.propertyType) params.append('propertyType', filters.propertyType);
      if (filters.qualified) params.append('isQualified', filters.qualified);

      const response = await fetch(`http://localhost:8000/amo-events/advanced-search?${params}`);
      const responseData = await response.json();
      
      if (responseData && Array.isArray(responseData.data)) {
        setEvents(responseData.data);
      } else {
        console.error('Invalid response format:', responseData);
        setEvents([]);
      }
    } catch (error) {
      console.error('Error fetching events:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleFilterChange = (key: string, value: string) => {
    setFilters(prev => ({ ...prev, [key]: value }));
    setPage(1);
  };

  const exportToCSV = () => {
    window.open(`http://localhost:8000/amo-events/export?limit=1000`, '_blank');
  };

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      {/* Header */}
      <div className="mb-6">
        <div className="flex justify-between items-center mb-4">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">📊 Все События AmoCRM</h1>
            <p className="text-gray-600 mt-1">Полная таблица со всеми полями и ссылками</p>
          </div>
          <div className="flex gap-3">
            <Link 
              href="/"
              className="px-4 py-2 bg-gray-200 text-gray-700 rounded-lg hover:bg-gray-300 transition"
            >
              ← Назад
            </Link>
            <button
              onClick={exportToCSV}
              className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition"
            >
              📥 Экспорт
            </button>
            <button
              onClick={fetchEvents}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
            >
              🔄 Обновить
            </button>
          </div>
        </div>

        {/* Filters */}
        <div className="bg-white p-4 rounded-lg shadow-sm grid grid-cols-6 gap-3">
          <select
            value={filters.eventType}
            onChange={(e) => handleFilterChange('eventType', e.target.value)}
            className="border border-gray-300 rounded px-3 py-2 text-sm"
          >
            <option value="">Все события</option>
            <option value="lead_added">Lead Added</option>
            <option value="lead_updated">Lead Updated</option>
            <option value="lead_status_changed">Status Changed</option>
            <option value="note_added">Note Added</option>
          </select>

          <input
            type="text"
            placeholder="Источник..."
            value={filters.leadSource}
            onChange={(e) => handleFilterChange('leadSource', e.target.value)}
            className="border border-gray-300 rounded px-3 py-2 text-sm"
          />

          <input
            type="text"
            placeholder="Рынок..."
            value={filters.market}
            onChange={(e) => handleFilterChange('market', e.target.value)}
            className="border border-gray-300 rounded px-3 py-2 text-sm"
          />

          <input
            type="text"
            placeholder="Тип недвижимости..."
            value={filters.propertyType}
            onChange={(e) => handleFilterChange('propertyType', e.target.value)}
            className="border border-gray-300 rounded px-3 py-2 text-sm"
          />

          <select
            value={filters.qualified}
            onChange={(e) => handleFilterChange('qualified', e.target.value)}
            className="border border-gray-300 rounded px-3 py-2 text-sm"
          >
            <option value="">Все</option>
            <option value="true">Квалифицированные</option>
            <option value="false">Не квалифицированные</option>
          </select>

          <button
            onClick={() => {
              setFilters({
                eventType: '',
                leadSource: '',
                market: '',
                propertyType: '',
                status: '',
                qualified: '',
              });
              setPage(1);
            }}
            className="px-3 py-2 bg-gray-100 text-gray-700 rounded text-sm hover:bg-gray-200"
          >
            Сбросить
          </button>
        </div>
      </div>

      {/* Table */}
      {loading ? (
        <div className="flex justify-center items-center h-64">
          <div className="animate-spin h-12 w-12 border-4 border-blue-500 border-t-transparent rounded-full"></div>
        </div>
      ) : (
        <>
          <div className="bg-white rounded-lg shadow-sm overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-100 border-b border-gray-200 sticky top-0">
                <tr>
                  <th className="px-3 py-3 text-left font-semibold text-gray-700 bg-gray-200">Дата создания</th>
                  <th className="px-3 py-3 text-left font-semibold text-gray-700 bg-gray-200">Событие</th>
                  <th className="px-3 py-3 text-left font-semibold text-gray-700 bg-blue-100">Lead ID</th>
                  <th className="px-3 py-3 text-left font-semibold text-gray-700">Название сделки</th>
                  <th className="px-3 py-3 text-left font-semibold text-gray-700">Ответственный</th>
                  <th className="px-3 py-3 text-left font-semibold text-gray-700 bg-indigo-50">AMO Group</th>
                  <th className="px-3 py-3 text-left font-semibold text-gray-700">Воронка</th>
                  <th className="px-3 py-3 text-left font-semibold text-gray-700 bg-yellow-50">Статус</th>
                  <th className="px-3 py-3 text-left font-semibold text-gray-700 bg-green-50">Локация</th>
                  <th className="px-3 py-3 text-left font-semibold text-gray-700">Категория клиента</th>
                  <th className="px-3 py-3 text-left font-semibold text-gray-700 bg-purple-50">Источник лида</th>
                  <th className="px-3 py-3 text-left font-semibold text-gray-700">Язык</th>
                  <th className="px-3 py-3 text-left font-semibold text-gray-700 bg-blue-50">Рынок</th>
                  <th className="px-3 py-3 text-left font-semibold text-gray-700">Тип недвиж.</th>
                  <th className="px-3 py-3 text-left font-semibold text-gray-700 bg-orange-50">UTM Source</th>
                  <th className="px-3 py-3 text-left font-semibold text-gray-700">UTM Medium</th>
                  <th className="px-3 py-3 text-left font-semibold text-gray-700 bg-gray-100">Контакты ID</th>
                  <th className="px-3 py-3 text-left font-semibold text-gray-700">Телефоны</th>
                  <th className="px-3 py-3 text-left font-semibold text-gray-700">Цена</th>
                  <th className="px-3 py-3 text-center font-semibold text-gray-700 bg-green-100">Квал.</th>
                  <th className="px-3 py-3 text-center font-semibold text-gray-700 bg-blue-100">Депозит</th>
                  <th className="px-3 py-3 text-center font-semibold text-gray-700">New</th>
                  <th className="px-3 py-3 text-center font-semibold text-gray-700">Взят</th>
                  <th className="px-3 py-3 text-left font-semibold text-gray-700 bg-blue-50">🔗 AmoCRM</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {events.map((event, index) => (
                  <tr 
                    key={event.id} 
                    className={`hover:bg-blue-50 transition ${index % 2 === 0 ? 'bg-white' : 'bg-gray-50'}`}
                  >
                    <td className="px-3 py-3 text-gray-600 whitespace-nowrap text-xs bg-gray-50">
                      {new Date((typeof event.eventCreatedAt === 'number' ? event.eventCreatedAt : Number(event.eventCreatedAt) || 0) * 1000).toLocaleString('ru-RU', {
                        day: '2-digit',
                        month: '2-digit',
                        year: 'numeric',
                        hour: '2-digit',
                        minute: '2-digit'
                      })}
                    </td>
                    <td className="px-3 py-3">
                      <span className={`px-2 py-1 rounded text-xs font-medium whitespace-nowrap ${
                        event.eventType === 'lead_added' ? 'bg-green-100 text-green-800' :
                        event.eventType === 'lead_updated' ? 'bg-blue-100 text-blue-800' :
                        event.eventType === 'lead_status_changed' ? 'bg-purple-100 text-purple-800' :
                        event.eventType === 'note_added' ? 'bg-gray-100 text-gray-800' :
                        'bg-orange-100 text-orange-800'
                      }`}>
                        {event.eventType?.replace(/_/g, ' ') || 'N/A'}
                      </span>
                    </td>
                    <td className="px-3 py-3 bg-blue-50">
                      {event.leadUrl ? (
                        <a
                          href={event.leadUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="font-mono text-blue-600 font-bold hover:text-blue-800 hover:underline"
                        >
                          {event.leadId}
                        </a>
                      ) : (
                        <span className="font-mono text-gray-600">{event.leadId}</span>
                      )}
                    </td>
                    <td className="px-3 py-3 font-medium text-gray-900 max-w-xs truncate" title={event.leadName}>
                      {event.leadName || 'Без названия'}
                    </td>
                    <td className="px-3 py-3 text-gray-700 text-sm">{event.leadResponsibleUserName || 'N/A'}</td>
                    <td className="px-3 py-3 bg-indigo-50 text-sm font-medium text-indigo-900">{event.leadResponsibleUserGroup || '-'}</td>
                    <td className="px-3 py-3 text-gray-600 text-sm">{event.leadPipelineName || 'N/A'}</td>
                    <td className="px-3 py-3 bg-yellow-50">
                      <span className="text-xs font-medium text-gray-800">
                        {event.leadStatusName || 'N/A'}
                      </span>
                    </td>
                    <td className="px-3 py-3 bg-green-50 text-sm font-medium text-gray-800">{event.leadRequestLocation || '-'}</td>
                    <td className="px-3 py-3 text-gray-600 text-sm">{event.leadCustomerCategory || '-'}</td>
                    <td className="px-3 py-3 bg-purple-50 text-sm font-medium text-gray-800">{event.leadLeadSource || '-'}</td>
                    <td className="px-3 py-3 text-gray-600 text-sm">{event.leadLanguage || '-'}</td>
                    <td className="px-3 py-3 bg-blue-50 text-sm font-bold text-gray-900">{event.leadMarketRequest || '-'}</td>
                    <td className="px-3 py-3 text-gray-700 text-sm">{event.leadPropertyType || '-'}</td>
                    <td className="px-3 py-3 bg-orange-50 text-xs font-mono text-gray-700">{event.leadUtmSource || '-'}</td>
                    <td className="px-3 py-3 text-xs font-mono text-gray-600">{event.leadUtmMedium || '-'}</td>
                    <td className="px-3 py-3 bg-gray-100 text-xs font-mono text-gray-700">{event.contactsId || '-'}</td>
                    <td className="px-3 py-3 text-gray-600 text-xs font-mono">{event.contactsPhones || '-'}</td>
                    <td className="px-3 py-3 text-gray-900 font-bold text-sm">
                      {event.leadPrice ? `$${event.leadPrice.toLocaleString()}` : '-'}
                    </td>
                    <td className="px-3 py-3 text-center bg-green-50">
                      {event.leadQualified === 1 ? 
                        <span className="text-green-600 font-bold text-xl">✓</span> : 
                        <span className="text-gray-300 text-sm">-</span>
                      }
                    </td>
                    <td className="px-3 py-3 text-center bg-blue-50">
                      {event.leadDeposit === 1 ? 
                        <span className="text-blue-600 font-bold text-xl">💰</span> : 
                        <span className="text-gray-300 text-sm">-</span>
                      }
                    </td>
                    <td className="px-3 py-3 text-center">
                      {event.leadNewLead === 1 || event.leadNewLead === true ? 
                        <span className="text-purple-600 font-bold">1</span> : 
                        <span className="text-gray-300">-</span>
                      }
                    </td>
                    <td className="px-3 py-3 text-center">
                      {event.leadTakenIntoWork === 1 || event.leadTakenIntoWork === true ? 
                        <span className="text-blue-600 font-bold">1</span> : 
                        <span className="text-gray-300">-</span>
                      }
                    </td>
                    <td className="px-3 py-3 bg-blue-50">
                      {event.leadUrl ? (
                        <a
                          href={event.leadUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center px-3 py-1.5 bg-blue-600 text-white rounded hover:bg-blue-700 transition text-xs font-medium shadow-sm"
                        >
                          🔗 Открыть
                        </a>
                      ) : (
                        <span className="text-gray-400 text-xs">Нет ссылки</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          <div className="mt-6 flex justify-between items-center">
            <div className="text-sm text-gray-600">
              Показано: {events.length} событий | Страница {page}
            </div>
            <div className="flex gap-2">
              <button
                onClick={() => setPage(p => Math.max(1, p - 1))}
                disabled={page === 1}
                className="px-4 py-2 bg-white border border-gray-300 rounded text-sm hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                ← Назад
              </button>
              <button
                onClick={() => setPage(p => p + 1)}
                disabled={events.length < limit}
                className="px-4 py-2 bg-white border border-gray-300 rounded text-sm hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Вперёд →
              </button>
            </div>
          </div>

          {/* Stats */}
          <div className="mt-6 grid grid-cols-5 gap-4">
            <div className="bg-white p-4 rounded-lg shadow-sm">
              <div className="text-sm text-gray-600">Всего событий</div>
              <div className="text-2xl font-bold text-gray-900">{events.length}</div>
            </div>
            <div className="bg-white p-4 rounded-lg shadow-sm">
              <div className="text-sm text-gray-600">Квалифицированных</div>
              <div className="text-2xl font-bold text-green-600">
                {events.filter(e => e.leadQualified === 1).length}
              </div>
            </div>
            <div className="bg-white p-4 rounded-lg shadow-sm">
              <div className="text-sm text-gray-600">С депозитом</div>
              <div className="text-2xl font-bold text-blue-600">
                {events.filter(e => e.leadDeposit === 1).length}
              </div>
            </div>
            <div className="bg-white p-4 rounded-lg shadow-sm">
              <div className="text-sm text-gray-600">Новых лидов</div>
              <div className="text-2xl font-bold text-purple-600">
                {events.filter(e => e.leadNewLead === 1).length}
              </div>
            </div>
            <div className="bg-white p-4 rounded-lg shadow-sm">
              <div className="text-sm text-gray-600">С ценой</div>
              <div className="text-2xl font-bold text-orange-600">
                {events.filter(e => e.leadPrice > 0).length}
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}


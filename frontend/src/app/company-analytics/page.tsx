'use client';

import React, { useState, useEffect } from 'react';
import {
    LineChart,
    Line,
    BarChart,
    Bar,
    PieChart,
    Pie,
    Cell,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    Legend,
    ResponsiveContainer
} from 'recharts';
import api, { fetchEventsAnalytics } from '../../lib/api';
import { EventsDashboard } from '../../components/EventsDashboard';

// Temporary placeholders for antd components until installed
const Card = ({ children, title, ...props }: any) => <div className="bg-white rounded-lg shadow p-4 mb-4" {...props}>{title && <h3 className="text-lg font-bold mb-4">{title}</h3>}{children}</div>;
const Row = ({ children, ...props }: any) => <div className="flex flex-wrap -mx-2" {...props}>{children}</div>;
const Col = ({ children, span, ...props }: any) => <div className={`px-2 w-full md:w-${Math.round(span/24*12)}/12`} {...props}>{children}</div>;
const Statistic = ({ title, value, prefix, suffix }: any) => <div><div className="text-gray-500 text-sm">{title}</div><div className="text-2xl font-bold">{prefix}{value}{suffix}</div></div>;
const Table = ({ dataSource, columns, ...props }: any) => <table className="w-full"><thead><tr>{columns.map((col: any) => <th key={col.key} className="text-left p-2">{col.title}</th>)}</tr></thead><tbody>{dataSource?.map((row: any, i: number) => <tr key={i}>{columns.map((col: any) => <td key={col.key} className="p-2">{col.render ? col.render(row[col.dataIndex], row) : row[col.dataIndex]}</td>)}</tr>)}</tbody></table>;
const Button = ({ children, type, icon, ...props }: any) => <button className={`px-4 py-2 rounded ${type === 'primary' ? 'bg-blue-500 text-white' : 'bg-gray-200'}`} {...props}>{icon}{children}</button>;
const Select = ({ children, ...props }: any) => <select className="border rounded px-2 py-1" {...props}>{children}</select>;
const Space = ({ children }: any) => <div className="flex gap-2">{children}</div>;
const Progress = ({ percent }: any) => <div className="w-full bg-gray-200 rounded h-2"><div className="bg-blue-500 h-2 rounded" style={{width: `${percent}%`}}></div></div>;
const Tabs = ({ children, items, ...props }: any) => <div>{items?.map((item: any) => <div key={item.key}>{item.label}: {item.children}</div>)}</div>;
const Spin = () => <div className="flex justify-center p-8"><div className="animate-spin h-8 w-8 border-4 border-blue-500 border-t-transparent rounded-full"></div></div>;
const Alert = ({ message }: any) => <div className="bg-yellow-100 border border-yellow-400 text-yellow-700 px-4 py-3 rounded">{message}</div>;
const Tag = ({ children }: any) => <span className="bg-gray-200 px-2 py-1 rounded text-sm">{children}</span>;
const RangePicker = (props: any) => <input type="date" className="border rounded px-2 py-1" {...props} />;
const Typography = { 
    Title: ({ children, level }: any) => <h2 className="text-2xl font-bold">{children}</h2>,
    Text: ({ children, type }: any) => <span className={type === 'secondary' ? 'text-gray-500' : ''}>{children}</span>
};
const TabPaneComponent = ({ children, tab, key: tabKey, ...props }: any) => <div key={tabKey} {...props}>{children}</div>;

// Icon placeholders
const DollarOutlined = () => <span>$</span>;
const UserOutlined = () => <span>👤</span>;
const CheckCircleOutlined = () => <span>✓</span>;
const ClockCircleOutlined = () => <span>🕐</span>;
const ArrowUpOutlined = () => <span>↑</span>;
const ArrowDownOutlined = () => <span>↓</span>;
const DownloadOutlined = () => <span>⬇</span>;
const BarChartOutlined = () => <span>📊</span>;
const PieChartOutlined = () => <span>📈</span>;
const { Title, Text } = Typography;
const TabPane = TabPaneComponent;

const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042', '#8884D8', '#82CA9D'];

const CompanyAnalyticsPage = () => {
    const [dateRange, setDateRange] = useState<[Date, Date]>([
        new Date(Date.now() - 30 * 24 * 60 * 60 * 1000), // 30 дней назад
        new Date(),
    ]);
    const [loading, setLoading] = useState(false);
    const [dashboardData, setDashboardData] = useState<any>(null);
    const [eventsAnalytics, setEventsAnalytics] = useState<any>(null);
    
    // New State for Dashboard Mode
    const [viewMode, setViewMode] = useState<'sales' | 'events'>('sales');
    const [activeTab, setActiveTab] = useState('overview');

    const loadDashboardData = async () => {
        if (!dateRange[0] || !dateRange[1]) return;

        setLoading(true);
        try {
            const [dashboardResponse, eventsResponse] = await Promise.all([
                api.get('/company-analytics/dashboard', {
                    params: {
                        startDate: dateRange[0].toISOString().split('T')[0],
                        endDate: dateRange[1].toISOString().split('T')[0],
                    },
                }),
                fetchEventsAnalytics({
                    startDate: dateRange[0].toISOString().split('T')[0],
                    endDate: dateRange[1].toISOString().split('T')[0],
                })
            ]);
            
            setDashboardData(dashboardResponse.data);
            setEventsAnalytics(eventsResponse);
        } catch (error) {
            console.error('Error loading dashboard data:', error);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        loadDashboardData();
    }, [dateRange]);

    const handleDateChange = (dates: any) => {
        if (dates && dates.length === 2) {
            setDateRange([dates[0].toDate(), dates[1].toDate()]);
        }
    };

    const formatCurrency = (value: number) => {
        return new Intl.NumberFormat('en-US', {
            style: 'currency',
            currency: 'USD',
            minimumFractionDigits: 0,
            maximumFractionDigits: 0,
        }).format(value);
    };

    const formatNumber = (value: number) => {
        return new Intl.NumberFormat('en-US').format(value);
    };

    const renderOverview = () => {
        if (!dashboardData?.overview) return null;

        const { totals, averages, conversions } = dashboardData.overview;

        return (
            <div>
                {/* KPI Cards */}
                <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
                    <Col xs={24} sm={12} md={6}>
                        <Card>
                            <Statistic
                                title="Total Leads"
                                value={totals.leads}
                                prefix={<UserOutlined />}
                            />
                        </Card>
                    </Col>
                    <Col xs={24} sm={12} md={6}>
                        <Card>
                            <Statistic
                                title="Qualified Leads"
                                value={totals.qualifiedLeads}
                                prefix={<CheckCircleOutlined />}
                                suffix={`(${conversions.leadToQualified.toFixed(1)}%)`}
                            />
                        </Card>
                    </Col>
                    <Col xs={24} sm={12} md={6}>
                        <Card>
                            <Statistic
                                title="Deposits"
                                value={totals.deposits}
                                suffix={`(${conversions.leadToDeposit.toFixed(1)}%)`}
                            />
                        </Card>
                    </Col>
                    <Col xs={24} sm={12} md={6}>
                        <Card>
                            <Statistic
                                title="Total Revenue"
                                value={totals.revenue}
                                prefix={<DollarOutlined />}
                                formatter={(value: any) => formatCurrency(value as number)}
                            />
                        </Card>
                    </Col>
                </Row>

                {/* Conversion Funnel */}
                <Card title="Conversion Funnel" style={{ marginBottom: 24 }}>
                    <Row gutter={[16, 16]}>
                        {[
                            { label: 'Lead → Qualified', value: conversions.leadToQualified },
                            { label: 'Qualified → Meeting', value: conversions.qualifiedToMeeting },
                            { label: 'Meeting → Deposit', value: conversions.meetingToDeposit },
                            { label: 'Deposit → Payment', value: conversions.depositToPayment },
                        ].map((item, index) => (
                            <Col key={index} xs={24} sm={12} md={6}>
                                <Progress
                                    type="dashboard"
                                    percent={parseFloat(item.value.toFixed(1))}
                                    format={() => (
                                        <div style={{ textAlign: 'center' }}>
                                            <div style={{ fontSize: 12 }}>{item.label}</div>
                                            <div style={{ fontSize: 18, fontWeight: 'bold' }}>
                                                {item.value.toFixed(1)}%
                                            </div>
                                        </div>
                                    )}
                                />
                            </Col>
                        ))}
                    </Row>
                </Card>

                {/* Response Speed */}
                <Card title="Response Speed" style={{ marginBottom: 24 }}>
                    <Row gutter={[16, 16]}>
                        <Col span={12}>
                            <Statistic
                                title="Avg First Call Speed"
                                value={averages.firstCallSpeed || 'N/A'}
                                prefix={<ClockCircleOutlined />}
                            />
                        </Col>
                        <Col span={12}>
                            <Statistic
                                title="Avg First Message Speed"
                                value={averages.firstMessageSpeed || 'N/A'}
                                prefix={<ClockCircleOutlined />}
                            />
                        </Col>
                    </Row>
                </Card>

                {/* Revenue Metrics */}
                <Card title="Revenue Metrics">
                    <Row gutter={[16, 16]}>
                        <Col span={8}>
                            <Statistic
                                title="Revenue per Lead"
                                value={averages.revenuePerLead}
                                formatter={(value: any) => formatCurrency(value as number)}
                            />
                        </Col>
                        <Col span={8}>
                            <Statistic
                                title="Revenue per Qualified"
                                value={averages.revenuePerQualified}
                                formatter={(value: any) => formatCurrency(value as number)}
                            />
                        </Col>
                        <Col span={8}>
                            <Statistic
                                title="Revenue per Deposit"
                                value={averages.revenuePerDeposit}
                                formatter={(value: any) => formatCurrency(value as number)}
                            />
                        </Col>
                    </Row>
                </Card>
            </div>
        );
    };

    const renderSources = () => {
        if (!dashboardData?.sources?.sources) return null;

        const topSources = dashboardData.sources.sources.slice(0, 10);

        const sourcesChartData = topSources.map((source: any) => ({
            name: source.source,
            leads: source.leadCount,
            conversion: source.conversionRate,
            revenue: source.commission,
        }));

        return (
            <div>
                <Row gutter={[16, 16]}>
                    <Col span={16}>
                        <Card title="Top Sources by Leads">
                            <ResponsiveContainer width="100%" height={300}>
                                <BarChart data={sourcesChartData}>
                                    <CartesianGrid strokeDasharray="3 3" />
                                    <XAxis dataKey="name" angle={-45} textAnchor="end" height={60} />
                                    <YAxis />
                                    <Tooltip formatter={(value: any) => formatNumber(value as number)} />
                                    <Legend />
                                    <Bar dataKey="leads" fill="#8884d8" name="Leads" />
                                    <Bar dataKey="revenue" fill="#82ca9d" name="Revenue" />
                                </BarChart>
                            </ResponsiveContainer>
                        </Card>
                    </Col>
                    <Col span={8}>
                        <Card title="Top Sources by Conversion">
                            <Table
                                size="small"
                                dataSource={topSources.sort((a: any, b: any) => b.conversionRate - a.conversionRate).slice(0, 5)}
                                columns={[
                                    { title: 'Source', dataIndex: 'source', key: 'source' },
                                    {
                                        title: 'Conversion',
                                        dataIndex: 'conversionRate',
                                        key: 'conversionRate',
                                        render: (value: any) => (
                                            <Progress percent={parseFloat(value.toFixed(1))} size="small" />
                                        ),
                                    },
                                ]}
                                pagination={false}
                            />
                        </Card>
                    </Col>
                </Row>

                <Card title="UTM Analytics" style={{ marginTop: 16 }}>
                    <Tabs>
                        {dashboardData.sources.utmAnalytics &&
                            Object.entries(dashboardData.sources.utmAnalytics).map(([key, values]: [string, any]) => (
                                <TabPane tab={key.replace('utm_', '').toUpperCase()} key={key}>
                                    <Table
                                        size="small"
                                        dataSource={values}
                                        columns={[
                                            { title: 'Value', dataIndex: 'value', key: 'value' },
                                            { title: 'Leads', dataIndex: 'leadCount', key: 'leadCount' },
                                            {
                                                title: 'Conversion',
                                                dataIndex: 'conversionRate',
                                                key: 'conversionRate',
                                                render: (value: any) => `${value.toFixed(1)}%`,
                                            },
                                            {
                                                title: 'Revenue',
                                                dataIndex: 'commission',
                                                key: 'commission',
                                                render: (value: any) => formatCurrency(value),
                                            },
                                        ]}
                                        pagination={{ pageSize: 5 }}
                                    />
                                </TabPane>
                            ))}
                    </Tabs>
                </Card>
            </div>
        );
    };

    const renderManagers = () => {
        if (!dashboardData?.managers?.managers) return null;

        const topManagers = dashboardData.managers.managers.slice(0, 10);

        const managersChartData = topManagers.map((manager: any) => ({
            name: manager.manager,
            leads: manager.metrics.totalLeads,
            revenue: manager.metrics.totalCommission,
            conversion: manager.conversions.toQualified,
        }));

        return (
            <div>
                <Row gutter={[16, 16]}>
                    <Col span={12}>
                        <Card title="Top Managers by Revenue">
                            <ResponsiveContainer width="100%" height={300}>
                                <BarChart data={managersChartData}>
                                    <CartesianGrid strokeDasharray="3 3" />
                                    <XAxis dataKey="name" angle={-45} textAnchor="end" height={60} />
                                    <YAxis />
                                    <Tooltip formatter={(value: any) => formatNumber(value as number)} />
                                    <Legend />
                                    <Bar dataKey="revenue" fill="#8884d8" name="Revenue" />
                                    <Bar dataKey="leads" fill="#82ca9d" name="Leads" />
                                </BarChart>
                            </ResponsiveContainer>
                        </Card>
                    </Col>
                    <Col span={12}>
                        <Card title="Manager Performance">
                            <Table
                                size="small"
                                dataSource={topManagers}
                                columns={[
                                    { title: 'Manager', dataIndex: 'manager', key: 'manager' },
                                    { title: 'Leads', dataIndex: ['metrics', 'totalLeads'], key: 'leads' },
                                    {
                                        title: 'Qualified',
                                        dataIndex: ['metrics', 'qualifiedLeads'],
                                        key: 'qualified'
                                    },
                                    {
                                        title: 'Conversion',
                                        dataIndex: ['conversions', 'toQualified'],
                                        key: 'conversion',
                                        render: (value: any) => `${value.toFixed(1)}%`,
                                    },
                                    {
                                        title: 'Revenue',
                                        dataIndex: ['metrics', 'totalCommission'],
                                        key: 'revenue',
                                        render: (value: any) => formatCurrency(value),
                                    },
                                ]}
                                pagination={false}
                            />
                        </Card>
                    </Col>
                </Row>

                {dashboardData.managers.ccManagers && dashboardData.managers.ccManagers.length > 0 && (
                    <Card title="CC Managers Performance" style={{ marginTop: 16 }}>
                        <Table
                            dataSource={dashboardData.managers.ccManagers}
                            columns={[
                                { title: 'CC Manager', dataIndex: 'manager', key: 'manager' },
                                { title: 'Leads', dataIndex: 'leadCount', key: 'leads' },
                                { title: 'Qualified by CC', dataIndex: 'qualifiedByCC', key: 'qualified' },
                                {
                                    title: 'Qualification Rate',
                                    dataIndex: 'qualificationRate',
                                    key: 'qualificationRate',
                                    render: (value: any) => `${value.toFixed(1)}%`,
                                },
                                {
                                    title: 'Zoom Confirmation',
                                    dataIndex: 'zoomConfirmationRate',
                                    key: 'zoomConfirmation',
                                    render: (value: any) => `${value.toFixed(1)}%`,
                                },
                            ]}
                            pagination={{ pageSize: 5 }}
                        />
                    </Card>
                )}
            </div>
        );
    };

    const renderFunnel = () => {
        if (!dashboardData?.funnel) return null;

        // This is the SALES funnel (from deal stages), different from EVENT funnel
        // We keep it in Sales Analytics for historical comparison if needed
        // Or we can remove it if Events Analytics fully replaces it.
        // For now, let's keep it but rename context if needed.
        return (
             <div style={{ textAlign: 'center', padding: 20, color: '#999' }}>
                Please switch to "Events Analytics" for detailed Funnel & Reasons analysis.
             </div>
        );
    };

    const renderMarkets = () => {
        if (!dashboardData?.markets?.markets) return null;

        const marketsChartData = dashboardData.markets.markets.map((market: any) => ({
            name: market.market,
            leads: market.leadCount,
            conversion: market.conversionRate,
            revenue: market.commission,
        }));

        return (
            <div>
                <Row gutter={[16, 16]}>
                    <Col span={16}>
                        <Card title="Markets Performance">
                            <ResponsiveContainer width="100%" height={400}>
                                <BarChart data={marketsChartData}>
                                    <CartesianGrid strokeDasharray="3 3" />
                                    <XAxis dataKey="name" angle={-45} textAnchor="end" height={60} />
                                    <YAxis yAxisId="left" />
                                    <YAxis yAxisId="right" orientation="right" />
                                    <Tooltip formatter={(value: any) => formatNumber(value as number)} />
                                    <Legend />
                                    <Bar yAxisId="left" dataKey="leads" fill="#8884d8" name="Leads" />
                                    <Bar yAxisId="right" dataKey="conversion" fill="#82ca9d" name="Conversion %" />
                                </BarChart>
                            </ResponsiveContainer>
                        </Card>
                    </Col>
                    <Col span={8}>
                        <Card title="Top Markets by Revenue">
                            <Table
                                size="small"
                                dataSource={dashboardData.markets.markets
                                    .sort((a: any, b: any) => b.commission - a.commission)
                                    .slice(0, 5)}
                                columns={[
                                    { title: 'Market', dataIndex: 'market', key: 'market' },
                                    { title: 'Leads', dataIndex: 'leadCount', key: 'leads' },
                                    {
                                        title: 'Conversion',
                                        dataIndex: 'conversionRate',
                                        key: 'conversion',
                                        render: (value: any) => `${value.toFixed(1)}%`,
                                    },
                                    {
                                        title: 'Revenue',
                                        dataIndex: 'commission',
                                        key: 'revenue',
                                        render: (value: any) => formatCurrency(value),
                                    },
                                ]}
                                pagination={false}
                            />
                        </Card>
                    </Col>
                </Row>

                {dashboardData.markets.propertyTypes && dashboardData.markets.propertyTypes.length > 0 && (
                    <Card title="Property Types" style={{ marginTop: 16 }}>
                        <Row gutter={[16, 16]}>
                            <Col span={12}>
                                <ResponsiveContainer width="100%" height={300}>
                                    <PieChart>
                                        <Pie
                                            data={dashboardData.markets.propertyTypes}
                                            cx="50%"
                                            cy="50%"
                                            labelLine={false}
                                            label={({ propertyType, percent }: any) =>
                                                `${propertyType}: ${(percent * 100).toFixed(0)}%`
                                            }
                                            outerRadius={80}
                                            fill="#8884d8"
                                            dataKey="leadCount"
                                            nameKey="propertyType"
                                        >
                                            {dashboardData.markets.propertyTypes.map((entry: any, index: any) => (
                                                <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                                            ))}
                                        </Pie>
                                        <Tooltip formatter={(value: any) => formatNumber(value as number)} />
                                    </PieChart>
                                </ResponsiveContainer>
                            </Col>
                            <Col span={12}>
                                <Table
                                    size="small"
                                    dataSource={dashboardData.markets.propertyTypes}
                                    columns={[
                                        { title: 'Property Type', dataIndex: 'propertyType', key: 'propertyType' },
                                        { title: 'Leads', dataIndex: 'leadCount', key: 'leads' },
                                        {
                                            title: 'Revenue',
                                            dataIndex: 'commission',
                                            key: 'revenue',
                                            render: (value: any) => formatCurrency(value),
                                        },
                                    ]}
                                    pagination={false}
                                />
                            </Col>
                        </Row>
                    </Card>
                )}
            </div>
        );
    };

    return (
        <div style={{ padding: 24 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
                <Space>
                    <Title level={2} style={{ margin: 0 }}>Company Analytics</Title>
                    
                    {/* Toggle Button Group */}
                    <div style={{ background: '#f0f0f0', padding: '4px', borderRadius: '6px', display: 'flex', gap: '4px' }}>
                        <Button 
                            type={viewMode === 'sales' ? 'primary' : 'text'} 
                            icon={<DollarOutlined />}
                            onClick={() => setViewMode('sales')}
                        >
                            Sales Analytics
                        </Button>
                        <Button 
                            type={viewMode === 'events' ? 'primary' : 'text'} 
                            icon={<BarChartOutlined />}
                            onClick={() => setViewMode('events')}
                        >
                            Events Analytics
                        </Button>
                    </div>
                </Space>

                <Space>
                    <RangePicker
                        value={dateRange}
                        onChange={handleDateChange}
                        format="YYYY-MM-DD"
                        disabled={loading}
                    />
                    <Button
                        type="primary"
                        onClick={loadDashboardData}
                        loading={loading}
                        icon={<ClockCircleOutlined />}
                    >
                        Refresh
                    </Button>
                </Space>
            </div>

            {dashboardData?.lastUpdated && (
                <Alert
                    message={`Data last updated: ${new Date(dashboardData.lastUpdated).toLocaleString()}`}
                    type="info"
                    showIcon
                    style={{ marginBottom: 16 }}
                />
            )}

            {viewMode === 'sales' ? (
                <Card>
                    <Tabs activeKey={activeTab} onChange={setActiveTab}>
                        <TabPane tab="Overview" key="overview">
                            {renderOverview()}
                        </TabPane>
                        <TabPane tab="Sources" key="sources">
                            {renderSources()}
                        </TabPane>
                        <TabPane tab="Managers" key="managers">
                            {renderManagers()}
                        </TabPane>
                        <TabPane tab="Markets" key="markets">
                            {renderMarkets()}
                        </TabPane>
                        <TabPane tab="Funnel & Reasons" key="funnel">
                            {renderFunnel()}
                        </TabPane>
                    </Tabs>
                </Card>
            ) : (
                <EventsDashboard data={eventsAnalytics} loading={loading} />
            )}

            {loading && (
                <div style={{ textAlign: 'center', padding: 50 }}>
                    <Spin />
                    <div style={{ marginTop: 16 }}>Loading analytics data...</div>
                </div>
            )}
        </div>
    );
};

export default CompanyAnalyticsPage;
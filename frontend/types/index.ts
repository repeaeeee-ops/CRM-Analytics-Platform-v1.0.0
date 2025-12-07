export interface SummaryResponse {
  period: {
    start: string; // можно Date, но для фронта удобнее строка
    end: string;
  };
  revenue: number;
  expectedProfit: number;
  dealsCount: number;
  conversionRate: number;
  branches: Array<{
    id: number;
    name: string;
    revenue: number;
    dealsCount: number;
  }>;
}

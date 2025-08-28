import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useAuthStore } from '@/store/auth';
import { useDefaultCurrency } from '@/hooks/use-currency';
import type {
  DashboardSummary,
  ChartData,
  PieChartData,
  PaymentMetrics,
  NetworkBreakdown,
  HourlyMetrics,
} from '@/types/analytics';

interface UseAnalyticsOptions {
  currency?: string;
  period?: 'hourly' | 'daily' | 'weekly' | 'monthly';
  days?: number;
  metric?: string;
  months?: number;
  date?: string;
}

export function useDashboardSummary(options?: UseAnalyticsOptions) {
  const { workspace } = useAuthStore();
  const { data: defaultCurrency } = useDefaultCurrency();
  const workspaceId = workspace?.id;
  const currency = options?.currency || defaultCurrency?.code;

  return useQuery<DashboardSummary>({
    queryKey: ['dashboard-summary', workspaceId, currency],
    queryFn: async () => {
      if (!workspaceId) throw new Error('No workspace ID');
      
      const params = new URLSearchParams();
      if (currency) params.append('currency', currency);
      
      const response = await fetch(`/api/analytics/dashboard?${params}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (!response.ok) {
        throw new Error('Failed to fetch dashboard analytics');
      }
      
      return response.json() as Promise<DashboardSummary>;
    },
    enabled: !!workspaceId,
    refetchInterval: (query) => {
      // More relaxed polling intervals
      const data = query.state.data;
      if (data?.is_calculating || data?.is_stale) {
        return 10000; // Poll every 10 seconds
      }
      return 60000; // Otherwise poll every minute
    },
    retry: (failureCount, error: any) => {
      // Don't retry 404s
      if (error?.status === 404 || error?.response?.status === 404) {
        return false;
      }
      return failureCount < 3;
    },
  });
}

export function useRevenueChart(options?: UseAnalyticsOptions) {
  const { workspace } = useAuthStore();
  const { data: defaultCurrency } = useDefaultCurrency();
  const workspaceId = workspace?.id;
  const currency = options?.currency || defaultCurrency?.code;
  const period = options?.period || 'daily';
  const days = options?.days || 30;

  return useQuery<ChartData>({
    queryKey: ['revenue-chart', workspaceId, currency, period, days],
    queryFn: async () => {
      if (!workspaceId) throw new Error('No workspace ID');
      
      // TODO: Create /api/analytics/revenue-chart route
      const params = new URLSearchParams();
      if (currency) params.append('currency', currency);
      params.append('period', period);
      params.append('days', days.toString());
      
      const response = await fetch(`/api/analytics/revenue-chart?${params}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (!response.ok) {
        // Return empty chart data on 404
        if (response.status === 404) {
          return {
            chart_type: 'line',
            labels: [],
            datasets: [{
              label: 'Revenue',
              data: [],
              borderColor: 'rgb(75, 192, 192)',
              backgroundColor: 'rgba(75, 192, 192, 0.2)',
            }],
          };
        }
        throw new Error('Failed to fetch revenue chart');
      }
      
      return response.json();
    },
    enabled: !!workspaceId,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

export function useCustomerChart(options?: UseAnalyticsOptions) {
  const { workspace } = useAuthStore();
  const { data: defaultCurrency } = useDefaultCurrency();
  const workspaceId = workspace?.id;
  const currency = options?.currency || defaultCurrency?.code;
  const metric = options?.metric || 'total';
  const period = options?.period || 'daily';
  const days = options?.days || 30;

  return useQuery<ChartData>({
    queryKey: ['customer-chart', workspaceId, currency, metric, period, days],
    queryFn: async () => {
      if (!workspaceId) throw new Error('No workspace ID');
      
      // TODO: Create /api/analytics/customer-chart route
      const params = new URLSearchParams();
      if (currency) params.append('currency', currency);
      params.append('metric', metric);
      params.append('period', period);
      params.append('days', days.toString());
      
      const response = await fetch(`/api/analytics/customer-chart?${params}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (!response.ok) {
        // Return empty chart data on 404
        if (response.status === 404) {
          return {
            chart_type: 'line',
            labels: [],
            datasets: [{
              label: 'Customers',
              data: [],
              borderColor: 'rgb(75, 192, 192)',
              backgroundColor: 'rgba(75, 192, 192, 0.2)',
            }],
          };
        }
        throw new Error('Failed to fetch customer chart');
      }
      
      return response.json();
    },
    enabled: !!workspaceId,
    staleTime: 5 * 60 * 1000,
  });
}

export function useSubscriptionChart(options?: UseAnalyticsOptions) {
  const { workspace } = useAuthStore();
  const { data: defaultCurrency } = useDefaultCurrency();
  const workspaceId = workspace?.id;
  const currency = options?.currency || defaultCurrency?.code;
  const metric = options?.metric || 'active';
  const period = options?.period || 'daily';
  const days = options?.days || 30;

  return useQuery<ChartData>({
    queryKey: ['subscription-chart', workspaceId, currency, metric, period, days],
    queryFn: async () => {
      if (!workspaceId) throw new Error('No workspace ID');
      
      // TODO: Create /api/analytics/subscription-chart route
      const params = new URLSearchParams();
      if (currency) params.append('currency', currency);
      params.append('metric', metric);
      params.append('period', period);
      params.append('days', days.toString());
      
      const response = await fetch(`/api/analytics/subscription-chart?${params}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (!response.ok) {
        // Return empty chart data on 404
        if (response.status === 404) {
          return {
            chart_type: 'line',
            labels: [],
            datasets: [{
              label: 'Subscriptions',
              data: [],
              borderColor: 'rgb(75, 192, 192)',
              backgroundColor: 'rgba(75, 192, 192, 0.2)',
            }],
          };
        }
        throw new Error('Failed to fetch subscription chart');
      }
      
      return response.json();
    },
    enabled: !!workspaceId,
    staleTime: 5 * 60 * 1000,
  });
}

export function useMRRChart(options?: UseAnalyticsOptions) {
  const { workspace } = useAuthStore();
  const { data: defaultCurrency } = useDefaultCurrency();
  const workspaceId = workspace?.id;
  const currency = options?.currency || defaultCurrency?.code;
  const metric = options?.metric || 'mrr';
  const period = options?.period || 'monthly';
  const months = options?.months || 12;

  return useQuery<ChartData>({
    queryKey: ['mrr-chart', workspaceId, currency, metric, period, months],
    queryFn: async () => {
      if (!workspaceId) throw new Error('No workspace ID');
      
      // TODO: Create /api/analytics/mrr-chart route
      const params = new URLSearchParams();
      if (currency) params.append('currency', currency);
      params.append('metric', metric);
      params.append('period', period);
      params.append('months', months.toString());
      
      const response = await fetch(`/api/analytics/mrr-chart?${params}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (!response.ok) {
        // Return empty chart data on 404
        if (response.status === 404) {
          return {
            chart_type: 'line',
            labels: [],
            datasets: [{
              label: 'MRR',
              data: [],
              borderColor: 'rgb(75, 192, 192)',
              backgroundColor: 'rgba(75, 192, 192, 0.2)',
            }],
          };
        }
        throw new Error('Failed to fetch MRR chart');
      }
      
      return response.json();
    },
    enabled: !!workspaceId,
    staleTime: 5 * 60 * 1000,
  });
}

export function usePaymentMetrics(options?: UseAnalyticsOptions) {
  const { workspace } = useAuthStore();
  const { data: defaultCurrency } = useDefaultCurrency();
  const workspaceId = workspace?.id;
  const currency = options?.currency || defaultCurrency?.code;
  const days = options?.days || 30;

  return useQuery<PaymentMetrics>({
    queryKey: ['payment-metrics', workspaceId, currency, days],
    queryFn: async () => {
      if (!workspaceId) throw new Error('No workspace ID');
      
      // TODO: Create /api/analytics/payment-metrics route
      const params = new URLSearchParams();
      if (currency) params.append('currency', currency);
      params.append('days', days.toString());
      
      const response = await fetch(`/api/analytics/payment-metrics?${params}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (!response.ok) {
        throw new Error('Failed to fetch payment metrics');
      }
      
      return response.json();
    },
    enabled: !!workspaceId,
    staleTime: 5 * 60 * 1000,
  });
}

export function useGasFeePieChart(options?: UseAnalyticsOptions) {
  const { workspace } = useAuthStore();
  const { data: defaultCurrency } = useDefaultCurrency();
  const workspaceId = workspace?.id;
  const currency = options?.currency || defaultCurrency?.code;
  const days = options?.days || 30;

  return useQuery<PieChartData>({
    queryKey: ['gas-fee-pie', workspaceId, currency, days],
    queryFn: async () => {
      if (!workspaceId) throw new Error('No workspace ID');
      
      // TODO: Create /api/analytics/gas-fee-pie route
      const params = new URLSearchParams();
      if (currency) params.append('currency', currency);
      params.append('days', days.toString());
      
      const response = await fetch(`/api/analytics/gas-fee-pie?${params}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (!response.ok) {
        // Return empty pie chart data on 404
        if (response.status === 404) {
          return {
            labels: ['No Data'],
            datasets: [{
              data: [1],
              backgroundColor: ['rgba(200, 200, 200, 0.5)'],
              borderColor: ['rgba(200, 200, 200, 1)'],
              borderWidth: 1,
            }],
          };
        }
        throw new Error('Failed to fetch gas fee chart');
      }
      
      return response.json();
    },
    enabled: !!workspaceId,
    staleTime: 5 * 60 * 1000,
  });
}

export function useNetworkBreakdown(options?: UseAnalyticsOptions) {
  const { workspace } = useAuthStore();
  const { data: defaultCurrency } = useDefaultCurrency();
  const workspaceId = workspace?.id;
  const currency = options?.currency || defaultCurrency?.code;
  const date = options?.date;

  return useQuery<NetworkBreakdown>({
    queryKey: ['network-breakdown', workspaceId, currency, date],
    queryFn: async () => {
      if (!workspaceId) throw new Error('No workspace ID');
      
      // TODO: Create /api/analytics/network-breakdown route
      const params = new URLSearchParams();
      if (currency) params.append('currency', currency);
      if (date) params.append('date', date);
      
      const response = await fetch(`/api/analytics/network-breakdown?${params}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (!response.ok) {
        throw new Error('Failed to fetch network breakdown');
      }
      
      return response.json();
    },
    enabled: !!workspaceId,
    staleTime: 5 * 60 * 1000,
  });
}

export function useHourlyMetrics(options?: UseAnalyticsOptions) {
  const { workspace } = useAuthStore();
  const { data: defaultCurrency } = useDefaultCurrency();
  const workspaceId = workspace?.id;
  const currency = options?.currency || defaultCurrency?.code;

  return useQuery<HourlyMetrics>({
    queryKey: ['hourly-metrics', workspaceId, currency],
    queryFn: async () => {
      if (!workspaceId) throw new Error('No workspace ID');
      
      // TODO: Create /api/analytics/hourly route
      const params = new URLSearchParams();
      if (currency) params.append('currency', currency);
      
      const response = await fetch(`/api/analytics/hourly?${params}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (!response.ok) {
        throw new Error('Failed to fetch hourly metrics');
      }
      
      return response.json();
    },
    enabled: !!workspaceId,
    staleTime: 5 * 60 * 1000,
  });
}

export function useTriggerMetricsRefresh() {
  const { workspace } = useAuthStore();
  const queryClient = useQueryClient();
  const workspaceId = workspace?.id;

  return useMutation({
    mutationFn: async (date?: string) => {
      if (!workspaceId) throw new Error('No workspace ID');
      
      // TODO: Create /api/analytics/refresh route
      const response = await fetch('/api/analytics/refresh', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          date: date || new Date().toISOString(),
        }),
      });
      
      if (!response.ok) {
        throw new Error('Failed to trigger metrics refresh');
      }
      
      return response.json();
    },
    onSuccess: () => {
      // Invalidate all analytics queries to force refetch
      queryClient.invalidateQueries({ queryKey: ['dashboard-summary', workspaceId] });
      queryClient.invalidateQueries({ queryKey: ['revenue-chart', workspaceId] });
      queryClient.invalidateQueries({ queryKey: ['customer-chart', workspaceId] });
      queryClient.invalidateQueries({ queryKey: ['subscription-chart', workspaceId] });
      queryClient.invalidateQueries({ queryKey: ['mrr-chart', workspaceId] });
      queryClient.invalidateQueries({ queryKey: ['payment-metrics', workspaceId] });
      queryClient.invalidateQueries({ queryKey: ['gas-fee-pie', workspaceId] });
      queryClient.invalidateQueries({ queryKey: ['network-breakdown', workspaceId] });
      queryClient.invalidateQueries({ queryKey: ['hourly-metrics', workspaceId] });
    },
  });
}
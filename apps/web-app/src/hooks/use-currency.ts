import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useAuthStore } from '@/store/auth';
import type { Currency } from '@/types/analytics';

export function useCurrencies() {
  const { workspace } = useAuthStore();
  const workspaceId = workspace?.id;

  return useQuery<Currency[]>({
    queryKey: ['currencies', workspaceId],
    queryFn: async () => {
      if (!workspaceId) throw new Error('No workspace ID');
      
      const response = await fetch('/api/currencies', {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (!response.ok) {
        throw new Error('Failed to fetch currencies');
      }
      
      const data = await response.json();
      return data.currencies || [];
    },
    enabled: !!workspaceId,
    staleTime: 1000 * 60 * 60, // 1 hour
  });
}

export function useDefaultCurrency() {
  const { workspace } = useAuthStore();
  const workspaceId = workspace?.id;

  return useQuery<Currency | null>({
    queryKey: ['default-currency', workspaceId],
    queryFn: async () => {
      if (!workspaceId) throw new Error('No workspace ID');
      
      const response = await fetch('/api/currencies', {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (!response.ok) {
        throw new Error('Failed to fetch currencies');
      }
      
      const data = await response.json();
      const currencies = data.currencies || [];
      return currencies.find((c: Currency) => c.is_default) || null;
    },
    enabled: !!workspaceId,
    staleTime: 1000 * 60 * 60, // 1 hour
  });
}

export function useSetDefaultCurrency() {
  const { workspace } = useAuthStore();
  const queryClient = useQueryClient();
  const workspaceId = workspace?.id;

  return useMutation({
    mutationFn: async (currencyCode: string) => {
      if (!workspaceId) throw new Error('No workspace ID');
      
      const response = await fetch('/api/workspaces/current/currency-settings', {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          currency_code: currencyCode,
        }),
      });
      
      if (!response.ok) {
        throw new Error('Failed to set default currency');
      }
      
      return response.json();
    },
    onSuccess: () => {
      // Invalidate currency queries to refetch
      queryClient.invalidateQueries({ queryKey: ['currencies', workspaceId] });
      queryClient.invalidateQueries({ queryKey: ['default-currency', workspaceId] });
      // Also invalidate analytics data that depends on currency
      queryClient.invalidateQueries({ queryKey: ['dashboard-summary', workspaceId] });
      queryClient.invalidateQueries({ queryKey: ['analytics'] });
    },
  });
}

export function useCurrency() {
  const { data: currencies = [], isLoading: currenciesLoading } = useCurrencies();
  const { data: defaultCurrency, isLoading: defaultLoading } = useDefaultCurrency();
  const setDefaultCurrency = useSetDefaultCurrency();

  return {
    currencies,
    defaultCurrency,
    isLoading: currenciesLoading || defaultLoading,
    setDefaultCurrency: setDefaultCurrency.mutate,
    isSettingDefault: setDefaultCurrency.isPending,
  };
}
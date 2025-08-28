import { useState, useCallback } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useAuth } from '@/hooks/auth/use-auth-user';
import type { Invoice, InvoiceListParams, InvoiceStatus } from '@/types/invoice';
import { logger } from '@/lib/core/logger/logger-utils';

interface UseInvoicesDataParams {
  limit?: number;
  initialStatus?: InvoiceStatus;
  initialCustomerId?: string;
}

export function useInvoicesData({
  limit = 20,
  initialStatus,
  initialCustomerId,
}: UseInvoicesDataParams = {}) {
  const { user, workspace } = useAuth();
  const queryClient = useQueryClient();

  // Pagination state
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);

  // Filter state
  const [statusFilter, setStatusFilter] = useState<InvoiceStatus | undefined>(initialStatus);
  const [customerIdFilter, setCustomerIdFilter] = useState<string | undefined>(initialCustomerId);

  const offset = (currentPage - 1) * limit;

  // Build query params
  const queryParams: InvoiceListParams = {
    limit,
    offset,
    ...(statusFilter && { status: statusFilter }),
    ...(customerIdFilter && { customer_id: customerIdFilter }),
  };

  // Query key that includes all params
  const queryKey = ['invoices', queryParams];

  // Fetch invoices query
  const {
    data,
    isLoading,
    error,
    refetch,
  } = useQuery({
    queryKey,
    queryFn: async () => {
      if (!user?.access_token || !workspace?.id) {
        throw new Error('No authentication session');
      }

      const params = new URLSearchParams();
      params.append('limit', (queryParams.limit || 20).toString());
      params.append('offset', (queryParams.offset || 0).toString());
      if (queryParams.status) params.append('status', queryParams.status);
      if (queryParams.customer_id) params.append('customer_id', queryParams.customer_id);

      logger.log('Fetching invoices with params:', queryParams);
      
      const response = await fetch(`/api/invoices?${params}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (!response.ok) {
        throw new Error('Failed to fetch invoices');
      }
      
      const responseData = await response.json();
      
      // Update total pages based on response
      const totalPagesCount = Math.ceil(responseData.total / limit);
      setTotalPages(totalPagesCount);
      
      return responseData;
    },
    enabled: !!user?.access_token && !!workspace?.id,
    staleTime: 30000, // 30 seconds
    gcTime: 5 * 60 * 1000, // 5 minutes
  });

  // Navigation functions
  const goToPage = useCallback((page: number) => {
    if (page >= 1 && page <= totalPages) {
      setCurrentPage(page);
    }
  }, [totalPages]);

  const goToNextPage = useCallback(() => {
    goToPage(currentPage + 1);
  }, [currentPage, goToPage]);

  const goToPreviousPage = useCallback(() => {
    goToPage(currentPage - 1);
  }, [currentPage, goToPage]);

  // Filter functions
  const updateStatusFilter = useCallback((status: InvoiceStatus | undefined) => {
    setStatusFilter(status);
    setCurrentPage(1); // Reset to first page when filter changes
  }, []);

  const updateCustomerIdFilter = useCallback((customerId: string | undefined) => {
    setCustomerIdFilter(customerId);
    setCurrentPage(1); // Reset to first page when filter changes
  }, []);

  const clearFilters = useCallback(() => {
    setStatusFilter(undefined);
    setCustomerIdFilter(undefined);
    setCurrentPage(1);
  }, []);

  // Invalidate and refetch
  const invalidateInvoices = useCallback(() => {
    queryClient.invalidateQueries({ queryKey: ['invoices'] });
  }, [queryClient]);

  // Get invoice by ID from cache if available
  const getInvoiceFromCache = useCallback((invoiceId: string): Invoice | undefined => {
    const cachedData = queryClient.getQueryData<{ invoices: Invoice[] }>(queryKey);
    return cachedData?.invoices.find(inv => inv.id === invoiceId);
  }, [queryClient, queryKey]);

  return {
    // Data
    invoices: data?.invoices || [],
    total: data?.total || 0,
    
    // Loading states
    isLoading,
    error,
    
    // Pagination
    currentPage,
    totalPages,
    hasNextPage: currentPage < totalPages,
    hasPreviousPage: currentPage > 1,
    goToPage,
    goToNextPage,
    goToPreviousPage,
    
    // Filters
    statusFilter,
    customerIdFilter,
    updateStatusFilter,
    updateCustomerIdFilter,
    clearFilters,
    hasActiveFilters: !!statusFilter || !!customerIdFilter,
    
    // Actions
    refetch,
    invalidateInvoices,
    getInvoiceFromCache,
    
    // Computed
    isEmpty: !isLoading && (!data?.invoices || data.invoices.length === 0),
    pageInfo: {
      from: offset + 1,
      to: Math.min(offset + limit, data?.total || 0),
      total: data?.total || 0,
    },
  };
}

// Hook for fetching a single invoice
export function useInvoiceById(invoiceId: string | undefined) {
  const { user, workspace } = useAuth();

  return useQuery({
    queryKey: ['invoice', invoiceId],
    queryFn: async () => {
      if (!user?.access_token || !workspace?.id || !invoiceId) {
        throw new Error('Missing required parameters');
      }

      // TODO: Replace with API route call to /api/invoices/[id]
      const response = await fetch(`/api/invoices/${invoiceId}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (!response.ok) {
        throw new Error('Failed to fetch invoice');
      }
      
      return response.json();
    },
    enabled: !!user?.access_token && !!workspace?.id && !!invoiceId,
    staleTime: 30000, // 30 seconds
  });
}

// Hook for invoice actions
export function useInvoiceActions() {
  const queryClient = useQueryClient();

  const voidInvoice = useCallback(async (invoiceId: string) => {
    // TODO: Replace with API route call to /api/invoices/[id]/void
    const response = await fetch(`/api/invoices/${invoiceId}/void`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
    });
    
    if (!response.ok) {
      throw new Error('Failed to void invoice');
    }
    
    // Invalidate queries
    queryClient.invalidateQueries({ queryKey: ['invoices'] });
    queryClient.invalidateQueries({ queryKey: ['invoice', invoiceId] });
    
    return response.json();
  }, [queryClient]);

  const markInvoicePaid = useCallback(async (invoiceId: string) => {
    // TODO: Replace with API route call to /api/invoices/[id]/mark-paid
    const response = await fetch(`/api/invoices/${invoiceId}/mark-paid`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
    });
    
    if (!response.ok) {
      throw new Error('Failed to mark invoice as paid');
    }
    
    // Invalidate queries
    queryClient.invalidateQueries({ queryKey: ['invoices'] });
    queryClient.invalidateQueries({ queryKey: ['invoice', invoiceId] });
    
    return response.json();
  }, [queryClient]);

  const markInvoiceUncollectible = useCallback(async (invoiceId: string) => {
    // TODO: Replace with API route call to /api/invoices/[id]/mark-uncollectible
    const response = await fetch(`/api/invoices/${invoiceId}/mark-uncollectible`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
    });
    
    if (!response.ok) {
      throw new Error('Failed to mark invoice as uncollectible');
    }
    
    // Invalidate queries
    queryClient.invalidateQueries({ queryKey: ['invoices'] });
    queryClient.invalidateQueries({ queryKey: ['invoice', invoiceId] });
    
    return response.json();
  }, [queryClient]);

  const duplicateInvoice = useCallback(async (invoiceId: string) => {
    // TODO: Replace with API route call to /api/invoices/[id]/duplicate
    const response = await fetch(`/api/invoices/${invoiceId}/duplicate`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
    });
    
    if (!response.ok) {
      throw new Error('Failed to duplicate invoice');
    }
    
    // Invalidate invoices list
    queryClient.invalidateQueries({ queryKey: ['invoices'] });
    
    return response.json();
  }, [queryClient]);

  return {
    voidInvoice,
    markInvoicePaid,
    markInvoiceUncollectible,
    duplicateInvoice,
  };
}
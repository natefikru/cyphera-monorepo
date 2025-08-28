'use client';

import { useInvoicesData, useInvoiceActions } from '@/hooks/invoices/use-invoices-data';
import { 
  InvoiceList, 
  InvoicePagination
} from '@/components/invoices';
import { PageHeader } from '@/components/ui/page-header';

export default function InvoicesPage() {
  const {
    invoices,
    isLoading,
    error,
    currentPage,
    totalPages,
    hasNextPage,
    hasPreviousPage,
    pageInfo,
    goToPage,
    goToNextPage,
    goToPreviousPage,
    invalidateInvoices,
  } = useInvoicesData({ limit: 20 });

  const { voidInvoice, markInvoicePaid, duplicateInvoice } = useInvoiceActions();

  const handleVoidInvoice = async (invoiceId: string) => {
    await voidInvoice(invoiceId);
    invalidateInvoices();
  };

  const handleMarkPaid = async (invoiceId: string) => {
    await markInvoicePaid(invoiceId);
    invalidateInvoices();
  };

  const handleDuplicate = async (invoiceId: string) => {
    await duplicateInvoice(invoiceId);
    invalidateInvoices();
  };

  return (
    <div className="container mx-auto py-6 space-y-6">
      <PageHeader
        title="Invoices"
        description="Manage your invoices and track payment status"
      />

      {error ? (
        <div className="rounded-lg border border-destructive/50 p-4">
          <p className="text-sm text-destructive">
            Failed to load invoices. Please try again later.
          </p>
        </div>
      ) : (
        <>
          <InvoiceList
            invoices={invoices}
            isLoading={isLoading}
            onVoidInvoice={handleVoidInvoice}
            onMarkPaid={handleMarkPaid}
            onDuplicate={handleDuplicate}
          />

          <InvoicePagination
            currentPage={currentPage}
            totalPages={totalPages}
            hasNextPage={hasNextPage}
            hasPreviousPage={hasPreviousPage}
            pageInfo={pageInfo}
            onPageChange={goToPage}
            onNextPage={goToNextPage}
            onPreviousPage={goToPreviousPage}
          />
        </>
      )}
    </div>
  );
}
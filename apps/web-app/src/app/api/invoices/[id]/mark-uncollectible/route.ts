import { NextRequest, NextResponse } from 'next/server';
import { getAPIContextFromSession } from '@/lib/api/server/server-api';
import { requireAuth } from '@/lib/auth/guards/require-auth';
import logger from '@/lib/core/logger/logger';

/**
 * POST /api/invoices/[id]/mark-uncollectible
 * Marks an invoice as uncollectible
 */
export async function POST(
  request: NextRequest,
  { params }: { params: Promise<{ id: string }> }
) {
  const { id: invoiceId } = await params;
  
  try {
    await requireAuth();

    const { api, userContext } = await getAPIContextFromSession(request);

    if (!userContext.workspace_id) {
      return NextResponse.json({ error: 'No workspace selected' }, { status: 400 });
    }

    if (!invoiceId) {
      return NextResponse.json({ error: 'Invoice ID is required' }, { status: 400 });
    }

    // Mark invoice as uncollectible
    const result = await api.invoices.markInvoiceUncollectible(userContext, invoiceId);

    // Return response
    return NextResponse.json(result);
  } catch (error) {
    if (error instanceof Error && error.message === 'Unauthorized') {
      return NextResponse.json({ error: 'Not authenticated' }, { status: 401 });
    }
    logger.error('Error marking invoice as uncollectible', { error, invoiceId });
    const message = error instanceof Error ? error.message : 'Failed to mark invoice as uncollectible';
    return NextResponse.json({ error: message }, { status: 500 });
  }
}
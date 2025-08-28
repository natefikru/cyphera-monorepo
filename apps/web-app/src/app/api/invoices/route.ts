import { NextRequest, NextResponse } from 'next/server';
import { getAPIContextFromSession } from '@/lib/api/server/server-api';
import { requireAuth } from '@/lib/auth/guards/require-auth';
import logger from '@/lib/core/logger/logger';
import { withValidation } from '@/lib/validation/validate';
import { z } from 'zod';

// Schema for invoice query parameters
const invoiceQuerySchema = z.object({
  limit: z.coerce.number().min(1).max(100).default(20).optional(),
  offset: z.coerce.number().min(0).default(0).optional(),
  status: z.enum(['draft', 'open', 'paid', 'void', 'uncollectible']).optional(),
  customer_id: z.string().uuid().optional(),
});

/**
 * GET /api/invoices
 * Gets invoices for the current workspace with pagination and filtering
 */
export const GET = withValidation(
  { querySchema: invoiceQuerySchema },
  async (request, { query }) => {
    try {
      await requireAuth();

      const { api, userContext } = await getAPIContextFromSession(request);

      if (!userContext.workspace_id) {
        return NextResponse.json({ error: 'No workspace selected' }, { status: 400 });
      }

      // Build params from validated query
      const params = {
        limit: query?.limit || 20,
        offset: query?.offset || 0,
        ...(query?.status && { status: query.status }),
        ...(query?.customer_id && { customer_id: query.customer_id }),
      };

      // Fetch invoices
      const result = await api.invoices.getInvoices(userContext, params);

      // Return response with no-cache headers
      const response = NextResponse.json(result);
      response.headers.set('Cache-Control', 'no-store, no-cache, must-revalidate');
      response.headers.set('Pragma', 'no-cache');
      response.headers.set('Expires', '0');
      return response;
    } catch (error) {
      if (error instanceof Error && error.message === 'Unauthorized') {
        return NextResponse.json({ error: 'Not authenticated' }, { status: 401 });
      }
      logger.error('Error getting invoices', { error });
      const message = error instanceof Error ? error.message : 'Failed to get invoices';
      return NextResponse.json({ error: message }, { status: 500 });
    }
  }
);
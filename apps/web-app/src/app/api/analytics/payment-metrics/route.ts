import { NextRequest, NextResponse } from 'next/server';
import { getAPIContextFromSession } from '@/lib/api/server/server-api';
import { requireAuth } from '@/lib/auth/guards/require-auth';
import logger from '@/lib/core/logger/logger';
import { withValidation } from '@/lib/validation/validate';
import { z } from 'zod';

// Schema for payment metrics query parameters
const paymentMetricsQuerySchema = z.object({
  currency: z.string().optional(),
  days: z.coerce.number().min(1).max(365).default(30).optional(),
});

/**
 * GET /api/analytics/payment-metrics
 * Gets payment metrics for the current workspace
 */
export const GET = withValidation(
  { querySchema: paymentMetricsQuerySchema },
  async (request, { query }) => {
    try {
      await requireAuth();

      const { api, userContext } = await getAPIContextFromSession(request);

      if (!userContext.workspace_id) {
        return NextResponse.json({ error: 'No workspace selected' }, { status: 400 });
      }

      // Import and use analytics service
      const { analyticsService } = await import('@/services/cyphera-api/analytics');
      analyticsService.setUserContext(userContext);
      
      const result = await analyticsService.getPaymentMetrics({
        workspaceId: userContext.workspace_id,
        currency: query?.currency,
        days: query?.days || 30,
      });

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
      logger.error('Error getting payment metrics', { error });
      const message = error instanceof Error ? error.message : 'Failed to get payment metrics';
      return NextResponse.json({ error: message }, { status: 500 });
    }
  }
);
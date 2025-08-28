import { NextRequest, NextResponse } from 'next/server';
import { getAPIContextFromSession } from '@/lib/api/server/server-api';
import { requireAuth } from '@/lib/auth/guards/require-auth';
import logger from '@/lib/core/logger/logger';
import { withValidation } from '@/lib/validation/validate';
import { z } from 'zod';

// Schema for subscription chart query parameters
const subscriptionChartQuerySchema = z.object({
  currency: z.string().optional(),
  metric: z.enum(['active', 'new', 'cancelled', 'churn_rate']).default('active').optional(),
  period: z.enum(['hourly', 'daily', 'weekly', 'monthly']).default('daily').optional(),
  days: z.coerce.number().min(1).max(365).default(30).optional(),
});

/**
 * GET /api/analytics/subscription-chart
 * Gets subscription metrics chart data for the current workspace
 */
export const GET = withValidation(
  { querySchema: subscriptionChartQuerySchema },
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
      
      const result = await analyticsService.getSubscriptionChart({
        workspaceId: userContext.workspace_id,
        currency: query?.currency,
        metric: query?.metric || 'active',
        period: query?.period || 'daily',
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
      logger.error('Error getting subscription chart', { error });
      const message = error instanceof Error ? error.message : 'Failed to get subscription chart';
      return NextResponse.json({ error: message }, { status: 500 });
    }
  }
);
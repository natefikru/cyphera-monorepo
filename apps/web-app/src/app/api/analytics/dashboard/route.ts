import { NextRequest, NextResponse } from 'next/server';
import { getAPIContextFromSession } from '@/lib/api/server/server-api';
import { requireAuth } from '@/lib/auth/guards/require-auth';
import logger from '@/lib/core/logger/logger';
import { withValidation } from '@/lib/validation/validate';
import { z } from 'zod';

// Schema for analytics query parameters
const analyticsQuerySchema = z.object({
  currency: z.string().optional(),
});

/**
 * GET /api/analytics/dashboard
 * Gets dashboard summary metrics for the current workspace
 */
export const GET = withValidation(
  { querySchema: analyticsQuerySchema },
  async (request, { query }) => {
    try {
      await requireAuth();

      const { api, userContext } = await getAPIContextFromSession(request);

      if (!userContext.workspace_id) {
        return NextResponse.json({ error: 'No workspace selected' }, { status: 400 });
      }

      // Build query params
      const queryParams = new URLSearchParams();
      if (query?.currency) {
        queryParams.append('currency', query.currency);
      }

      // Create analytics service instance and set context
      const { analyticsService } = await import('@/services/cyphera-api/analytics');
      analyticsService.setUserContext(userContext);

      // Call the analytics service
      const result = await analyticsService.getDashboardSummary({
        workspaceId: userContext.workspace_id,
        currency: query?.currency,
      });

      // Return response with appropriate cache headers
      const response = NextResponse.json(result);
      // Allow some caching for analytics data (5 minutes)
      response.headers.set('Cache-Control', 'private, max-age=300');
      return response;
    } catch (error) {
      if (error instanceof Error && error.message === 'Unauthorized') {
        return NextResponse.json({ error: 'Not authenticated' }, { status: 401 });
      }
      logger.error('Error getting dashboard analytics', { error });
      const message = error instanceof Error ? error.message : 'Failed to get analytics';
      return NextResponse.json({ error: message }, { status: 500 });
    }
  }
);
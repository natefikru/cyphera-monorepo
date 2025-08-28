import { NextRequest, NextResponse } from 'next/server';
import { getAPIContextFromSession } from '@/lib/api/server/server-api';
import { requireAuth } from '@/lib/auth/guards/require-auth';
import logger from '@/lib/core/logger/logger';
import { withValidation } from '@/lib/validation/validate';
import { z } from 'zod';

// Schema for refresh request body
const refreshBodySchema = z.object({
  date: z.string().optional(),
});

/**
 * POST /api/analytics/refresh
 * Triggers metrics refresh for the current workspace
 */
export const POST = withValidation(
  { bodySchema: refreshBodySchema },
  async (request, { body }) => {
    try {
      await requireAuth();

      const { api, userContext } = await getAPIContextFromSession(request);

      if (!userContext.workspace_id) {
        return NextResponse.json({ error: 'No workspace selected' }, { status: 400 });
      }

      // Import and use analytics service
      const { analyticsService } = await import('@/services/cyphera-api/analytics');
      analyticsService.setUserContext(userContext);
      
      await analyticsService.triggerMetricsRefresh({
        workspaceId: userContext.workspace_id,
        date: body?.date,
      });

      // Return success response
      return NextResponse.json({ success: true, message: 'Metrics refresh triggered' });
    } catch (error) {
      if (error instanceof Error && error.message === 'Unauthorized') {
        return NextResponse.json({ error: 'Not authenticated' }, { status: 401 });
      }
      logger.error('Error triggering metrics refresh', { error });
      const message = error instanceof Error ? error.message : 'Failed to trigger metrics refresh';
      return NextResponse.json({ error: message }, { status: 500 });
    }
  }
);
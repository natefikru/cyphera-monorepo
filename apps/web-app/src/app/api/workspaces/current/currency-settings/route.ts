import { NextRequest, NextResponse } from 'next/server';
import { getAPIContextFromSession } from '@/lib/api/server/server-api';
import { requireAuth } from '@/lib/auth/guards/require-auth';
import logger from '@/lib/core/logger/logger';
import { withValidation } from '@/lib/validation/validate';
import { z } from 'zod';

// Schema for currency settings update
const currencySettingsBodySchema = z.object({
  currency_code: z.string().min(3).max(3),
});

/**
 * PUT /api/workspaces/current/currency-settings
 * Updates the default currency for the current workspace
 */
export const PUT = withValidation(
  { bodySchema: currencySettingsBodySchema },
  async (request, { body }) => {
    try {
      await requireAuth();

      const { api, userContext } = await getAPIContextFromSession(request);

      if (!userContext.workspace_id) {
        return NextResponse.json({ error: 'No workspace selected' }, { status: 400 });
      }

      if (!body || !body.currency_code) {
        return NextResponse.json({ error: 'Currency code is required' }, { status: 400 });
      }

      // Import and use currency service
      const { currencyService } = await import('@/services/cyphera-api/currency');
      currencyService.setUserContext(userContext);
      
      await currencyService.setDefaultCurrency(
        userContext.workspace_id,
        body.currency_code
      );

      // Return success response
      return NextResponse.json({ success: true, message: 'Default currency updated' });
    } catch (error) {
      if (error instanceof Error && error.message === 'Unauthorized') {
        return NextResponse.json({ error: 'Not authenticated' }, { status: 401 });
      }
      logger.error('Error updating currency settings', { error });
      const message = error instanceof Error ? error.message : 'Failed to update currency settings';
      return NextResponse.json({ error: message }, { status: 500 });
    }
  }
);
import { NextRequest, NextResponse } from 'next/server';
import { getAPIContextFromSession } from '@/lib/api/server/server-api';
import { requireAuth } from '@/lib/auth/guards/require-auth';
import logger from '@/lib/core/logger/logger';

/**
 * GET /api/currencies
 * Gets list of supported currencies
 */
export async function GET(request: NextRequest) {
  try {
    await requireAuth();

    const { api, userContext } = await getAPIContextFromSession(request);

    if (!userContext.workspace_id) {
      return NextResponse.json({ error: 'No workspace selected' }, { status: 400 });
    }

    // Import and use currency service
    const { currencyService } = await import('@/services/cyphera-api/currency');
    currencyService.setUserContext(userContext);
    const result = await currencyService.getCurrencies(userContext.workspace_id);

    const response = NextResponse.json({ currencies: result });
    response.headers.set('Cache-Control', 'private, max-age=3600'); // Cache for 1 hour
    return response;
  } catch (error) {
    if (error instanceof Error && error.message === 'Unauthorized') {
      return NextResponse.json({ error: 'Not authenticated' }, { status: 401 });
    }
    logger.error('Error getting currencies', { error });
    const message = error instanceof Error ? error.message : 'Failed to get currencies';
    return NextResponse.json({ error: message }, { status: 500 });
  }
}
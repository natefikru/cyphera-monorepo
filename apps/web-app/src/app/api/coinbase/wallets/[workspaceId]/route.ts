import { NextRequest, NextResponse } from 'next/server';
import { UnifiedSessionService } from '@/lib/auth/session/unified-session';

const CYPHERA_API_URL = process.env.CYPHERA_API_BASE_URL || 'http://localhost:8000';
const CYPHERA_API_KEY = process.env.CYPHERA_API_KEY;

export async function POST(
  req: NextRequest,
  { params }: { params: Promise<{ workspaceId: string }> }
) {
  try {
    // Get merchant session using unified service
    const session = await UnifiedSessionService.getByType('merchant');
    if (!session) {
      return NextResponse.json({ error: 'Unauthorized' }, { status: 401 });
    }

    const { workspaceId } = await params;
    if (!workspaceId) {
      return NextResponse.json({ error: 'Workspace ID is required' }, { status: 400 });
    }

    // Get request body
    const body = await req.json();

    // Make request to Go backend
    const response = await fetch(
      `${CYPHERA_API_URL}/api/v1/admin/coinbase/wallets/${workspaceId}`,
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-API-Key': CYPHERA_API_KEY || '',
        },
        body: JSON.stringify(body),
      }
    );

    const data = await response.json();

    if (!response.ok) {
      return NextResponse.json(
        { error: data.error || 'Failed to create Coinbase wallet' },
        { status: response.status }
      );
    }

    return NextResponse.json(data);
  } catch (error) {
    console.error('[Coinbase API] Error creating wallet:', error);
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}

export async function GET(
  req: NextRequest,
  { params }: { params: Promise<{ workspaceId: string }> }
) {
  try {
    // Get merchant session using unified service
    const session = await UnifiedSessionService.getByType('merchant');
    if (!session) {
      return NextResponse.json({ error: 'Unauthorized' }, { status: 401 });
    }

    const { workspaceId } = await params;
    if (!workspaceId) {
      return NextResponse.json({ error: 'Workspace ID is required' }, { status: 400 });
    }

    // Make request to Go backend
    const response = await fetch(
      `${CYPHERA_API_URL}/api/v1/admin/coinbase/wallets/${workspaceId}`,
      {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          'X-API-Key': CYPHERA_API_KEY || '',
        },
      }
    );

    const data = await response.json();

    if (!response.ok) {
      return NextResponse.json(
        { error: data.error || 'Failed to list Coinbase wallets' },
        { status: response.status }
      );
    }

    return NextResponse.json(data);
  } catch (error) {
    console.error('[Coinbase API] Error listing wallets:', error);
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}
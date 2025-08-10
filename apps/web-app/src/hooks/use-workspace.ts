'use client';

import { useParams } from 'next/navigation';

export interface Workspace {
  id: string;
  name?: string;
}

export function useWorkspace(): { workspace: Workspace | null } {
  const params = useParams();
  
  // Extract workspace ID from URL params
  // Assuming URL pattern like /dashboard/[workspaceId]/...
  const workspaceId = params?.workspaceId as string || params?.workspace_id as string;
  
  if (!workspaceId) {
    return { workspace: null };
  }
  
  return {
    workspace: {
      id: workspaceId,
    },
  };
}
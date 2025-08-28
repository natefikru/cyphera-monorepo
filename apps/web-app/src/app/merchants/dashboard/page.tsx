'use client';

import { 
  DashboardMetrics, 
} from '@/components/dashboard';
import { RefreshCw } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useTriggerMetricsRefresh, useDashboardSummary } from '@/hooks/use-analytics';
import { OnboardingBanner } from '@/components/dashboard/empty-states';
import { useState, useEffect } from 'react';

export default function DashboardPage() {
  const refreshMetrics = useTriggerMetricsRefresh();
  const { data: summary, isError } = useDashboardSummary();
  const [showOnboarding, setShowOnboarding] = useState(true);
  
  // Check dashboard state
  const hasRealData = summary && (
    (summary.mrr?.amount_cents ?? 0) > 0 || 
    (summary.total_customers ?? 0) > 0 || 
    (summary.active_subscriptions ?? 0) > 0
  );
  
  // Determine onboarding progress
  const onboardingSteps = 4;
  const currentStep = hasRealData ? 4 : 1; // Simplified - you'd calculate this based on actual progress
  
  useEffect(() => {
    // Hide onboarding if user has real data
    if (hasRealData) {
      const timer = setTimeout(() => setShowOnboarding(false), 5000);
      return () => clearTimeout(timer);
    }
  }, [hasRealData]);

  return (
    <div className="space-y-6">
      {/* Header with actions */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Dashboard</h1>
          <p className="text-muted-foreground">
            Monitor your subscription business performance
          </p>
        </div>
        <Button
          variant="ghost"
          size="icon"
          onClick={() => refreshMetrics.mutate(undefined)}
          className="h-8 w-8"
        >
          <RefreshCw className="h-4 w-4" />
        </Button>
      </div>

      {/* Onboarding Banner for new users */}
      {!hasRealData && showOnboarding && !isError && (
        <OnboardingBanner 
          currentStep={currentStep}
          totalSteps={onboardingSteps}
          onDismiss={() => setShowOnboarding(false)}
        />
      )}

      {/* Always show metrics - either with real data, stale data, or default zeros */}
      <DashboardMetrics />
    </div>
  );
}

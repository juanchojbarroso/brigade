import { Suspense } from "react";

import { ApiHealth, ApiHealthSkeleton } from "@/components/api-health";
import { AppHeader } from "@/components/app-header";
import { CurrentUser, CurrentUserSkeleton } from "@/components/current-user";
import { DemandHeatmap, DemandHeatmapSkeleton } from "@/components/demand-heatmap";
import { StaffingNeed, StaffingNeedSkeleton } from "@/components/staffing-need";

// Seconds Vercel lets this render run: above API_TIMEOUT_MS so a cold API ends in our message, not a 504.
// Must be a literal for static analysis. Hobby with Fluid compute (the default) allows up to 300.
export const maxDuration = 120;

export default function HomePage() {
  return (
    <>
      <AppHeader current="home" />
      <main className="max-w-content mx-auto w-full px-4 py-6 md:px-6">
        <h1 className="text-4xl leading-tight font-bold uppercase">Brigade</h1>
        <section aria-labelledby="current-user-title" className="border-border mt-6 border-2 p-4">
          <h2 id="current-user-title" className="mb-2 text-lg font-bold uppercase">
            Who you are
          </h2>
          <Suspense fallback={<CurrentUserSkeleton />}>
            <CurrentUser />
          </Suspense>
        </section>
        <section aria-labelledby="demand-title" className="border-border mt-6 border-2 p-4">
          <h2 id="demand-title" className="mb-2 text-lg font-bold uppercase">
            Demand
          </h2>
          <Suspense fallback={<DemandHeatmapSkeleton />}>
            <DemandHeatmap />
          </Suspense>
        </section>
        <section aria-labelledby="staffing-need-title" className="border-border mt-6 border-2 p-4">
          <h2 id="staffing-need-title" className="mb-2 text-lg font-bold uppercase">
            Staffing need
          </h2>
          <Suspense fallback={<StaffingNeedSkeleton />}>
            <StaffingNeed />
          </Suspense>
        </section>
        <section aria-labelledby="api-health-title" className="border-border mt-6 border-2 p-4">
          <h2 id="api-health-title" className="mb-2 text-lg font-bold uppercase">
            API health
          </h2>
          <Suspense fallback={<ApiHealthSkeleton />}>
            <ApiHealth />
          </Suspense>
        </section>
      </main>
    </>
  );
}

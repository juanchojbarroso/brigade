import { Suspense } from "react";

import { ApiHealth, ApiHealthSkeleton } from "@/components/api-health";
import { AppHeader } from "@/components/app-header";

// Same reason as the home page: above API_TIMEOUT_MS so a cold API ends in our message. Must be a literal.
export const maxDuration = 120;

export default function StatusPage() {
  return (
    <>
      <AppHeader current="status" />
      <main className="max-w-content mx-auto w-full px-4 py-6 md:px-6">
        <h1 className="text-4xl leading-tight font-bold uppercase">Status</h1>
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

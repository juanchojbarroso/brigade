import { Suspense } from "react";

import { ApiHealth, ApiHealthSkeleton } from "@/components/api-health";

export default function HomePage() {
  return (
    <main className="max-w-content mx-auto w-full px-4 py-6 md:px-6">
      <h1 className="text-4xl leading-tight font-bold uppercase">Brigade</h1>
      <section aria-labelledby="api-health-title" className="border-border mt-6 border-2 p-4">
        <h2 id="api-health-title" className="mb-2 text-lg font-bold uppercase">
          API health
        </h2>
        {/* Request-time data: streamed inside Suspense under cacheComponents. */}
        <Suspense fallback={<ApiHealthSkeleton />}>
          <ApiHealth />
        </Suspense>
      </section>
    </main>
  );
}

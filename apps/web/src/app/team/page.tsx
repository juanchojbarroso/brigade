import { Suspense } from "react";

import { AppHeader } from "@/components/app-header";
import { ShiftListSkeleton, TeamShifts } from "@/components/team-shifts";
import { TeamStaff, TeamStaffSkeleton } from "@/components/team-staff";

// Same reason as the home page: above API_TIMEOUT_MS so a cold API ends in our message. Must be a literal.
export const maxDuration = 120;

export default function TeamPage() {
  return (
    <>
      <AppHeader current="team" />
      <main className="max-w-content mx-auto w-full px-4 py-6 md:px-6">
        <h1 className="text-4xl leading-tight font-bold uppercase">Team</h1>
        <section aria-labelledby="staff-members-title" className="border-border mt-6 border-2 p-4">
          <h2 id="staff-members-title" className="mb-2 text-lg font-bold uppercase">
            Staff members
          </h2>
          <Suspense fallback={<TeamStaffSkeleton />}>
            <TeamStaff />
          </Suspense>
        </section>
        <section aria-labelledby="shifts-title" className="border-border mt-6 border-2 p-4">
          <h2 id="shifts-title" className="mb-2 text-lg font-bold uppercase">
            Shifts
          </h2>
          <Suspense fallback={<ShiftListSkeleton />}>
            <TeamShifts />
          </Suspense>
        </section>
      </main>
    </>
  );
}

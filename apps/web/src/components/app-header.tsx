import Link from "next/link";
import { type JSX, Suspense } from "react";

import { DemoUserSwitcher, DemoUserSwitcherSkeleton } from "@/components/demo-user-switcher";

const NAV_ITEMS = [
  { page: "home", href: "/", label: "Home" },
  { page: "team", href: "/team", label: "Team" },
  { page: "schedule", href: "/schedule", label: "Schedule" },
  { page: "status", href: "/status", label: "Status" },
] as const;

export type AppPage = (typeof NAV_ITEMS)[number]["page"];

export function AppHeader({ current }: { current: AppPage }): JSX.Element {
  return (
    <header className="bg-primary text-primary-foreground">
      <div className="max-w-content mx-auto flex w-full flex-wrap items-end justify-between gap-4 px-4 py-2 md:px-6">
        <nav aria-label="Main" className="flex items-end gap-4">
          <span className="label h-9 content-center font-bold">Brigade</span>
          <ul className="flex">
            {NAV_ITEMS.map((item) => {
              const isCurrent = item.page === current;
              return (
                <li key={item.page}>
                  <Link
                    href={item.href}
                    aria-current={isCurrent ? "page" : undefined}
                    className={`label block h-9 content-center px-3 ${isCurrent ? "bg-background text-foreground" : "hover:underline"}`}
                  >
                    {item.label}
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>
        {/* Request-time data (cookies, API): streamed inside Suspense under cacheComponents. */}
        <Suspense fallback={<DemoUserSwitcherSkeleton />}>
          <DemoUserSwitcher />
        </Suspense>
      </div>
    </header>
  );
}

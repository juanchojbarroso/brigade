import { currentWeekStart as weekStartIn } from "@brigade/api-client";

import { RESTAURANT_TIME_ZONE } from "@/lib/config";

/** The Monday of the week `now` falls in, on the restaurant's clock, as `YYYY-MM-DD`. */
export function currentWeekStart(now: Date): string {
  return weekStartIn(now, RESTAURANT_TIME_ZONE);
}

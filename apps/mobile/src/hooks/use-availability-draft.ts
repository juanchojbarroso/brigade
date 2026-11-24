import type { Availability, AvailabilitySlotPublic, MyAvailabilityPublic } from "@brigade/api-client";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { availabilityQueries, saveMyAvailability } from "@/lib/api/availability";

/** My availability as loaded, plus the changes I made and have not saved yet. */
export function useAvailabilityDraft() {
  const queryClient = useQueryClient();
  const query = useQuery(availabilityQueries.mine());
  // My unsaved answers, by slot. A slot's answer is the draft's if I changed it, the loaded one otherwise.
  const [changes, setChanges] = useState<Map<string, Availability>>(new Map());
  const save = useMutation({
    mutationFn: saveMyAvailability,
    onSuccess: (saved) => {
      queryClient.setQueryData(availabilityQueries.mine().queryKey, saved);
      setChanges(new Map());
    },
  });

  function statusOf(slot: AvailabilitySlotPublic): Availability {
    return changes.get(slotKey(slot.weekday, slot.shift_id)) ?? slot.status;
  }

  function change(slot: AvailabilitySlotPublic, status: Availability): void {
    setChanges((current) => new Map(current).set(slotKey(slot.weekday, slot.shift_id), status));
    save.reset();
  }

  function saveAll(availability: MyAvailabilityPublic): void {
    save.mutate(availability.slots.map((slot) => ({ ...slot, status: statusOf(slot) })));
  }

  return { query, save, statusOf, change, saveAll };
}

function slotKey(weekday: string, shiftId: number): string {
  return `${weekday}/${shiftId}`;
}

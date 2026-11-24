"use client";

import { CalendarCog } from "lucide-react";
import { type JSX, useActionState } from "react";

import { ErrorAlert } from "@/components/error-alert";
import { type GenerateScheduleState, generateSchedule } from "@/lib/actions";
import { scheduleHref } from "@/lib/week";

type GenerateScheduleFormProps = { weekStart: string; hasSchedule: boolean };

export function GenerateScheduleForm({ weekStart, hasSchedule }: GenerateScheduleFormProps): JSX.Element {
  const [state, formAction, isPending] = useActionState<GenerateScheduleState, FormData>(
    generateSchedule,
    {},
  );

  return (
    <form action={formAction} className="flex flex-col items-start gap-2">
      <input type="hidden" name="week_start" value={weekStart} />
      <button
        type="submit"
        disabled={isPending}
        className="border-border bg-primary text-primary-foreground hover:bg-background hover:text-foreground flex h-9 items-center gap-2 border-2 px-3 font-semibold uppercase active:translate-x-px active:translate-y-px disabled:opacity-60 motion-reduce:active:translate-none"
      >
        <CalendarCog aria-hidden className="size-4 shrink-0" />
        {hasSchedule ? "Generate again" : "Generate"}
      </button>
      {isPending && (
        <p role="status" aria-busy="true">
          Solving the week…
        </p>
      )}
      {/* The alert has its own retry link; the button above already retries, so the link only reloads the page. */}
      {state.errorCode && <ErrorAlert code={state.errorCode} retryHref={scheduleHref(weekStart)} />}
    </form>
  );
}

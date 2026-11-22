import type { Role } from "@brigade/api-client";

// UI copy comes from the client, not the API (X-DATE-03).
export const ROLE_LABELS: Record<Role, string> = {
  manager: "manager",
  worker: "worker",
};

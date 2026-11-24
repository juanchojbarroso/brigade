import { createApiClient } from "@brigade/api-client";

import { API_URL } from "@/lib/config";
import { readToken } from "@/lib/session";

// Every request carries the picked demo user's token. The mobile app talks to the API only through this client.
export const apiClient = createApiClient(API_URL, readToken);

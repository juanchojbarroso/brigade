import { createApiClient } from "@brigade/api-client";

import { API_URL } from "@/lib/config";
import { readDemoToken } from "@/lib/demo-token";

// Server-side client: every request carries the selected demo user's token, read from the request's cookie.
export const apiClient = createApiClient(API_URL, readDemoToken);

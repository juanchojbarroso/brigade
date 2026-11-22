import { createApiClient } from "@brigade/api-client";

import { API_URL } from "@/lib/config";

export const apiClient = createApiClient(API_URL);

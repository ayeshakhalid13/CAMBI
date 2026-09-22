// Webhook hooks — CRUD.

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { getApiClient } from "../lib/api-client";
import { queryKeys } from "../lib/query-keys";
import type { Webhook, CreateWebhookRequest, PaginatedResponse } from "../types/api";

export function useWebhooks() {
  const client = getApiClient();

  return useQuery<PaginatedResponse<Webhook>, Error>({
    queryKey: queryKeys.webhooks.lists(),
    queryFn: () => client.listWebhooks(),
  });
}

export function useCreateWebhook() {
  const client = getApiClient();
  const qc = useQueryClient();

  return useMutation<Webhook, Error, CreateWebhookRequest>({
    mutationFn: (data) => client.createWebhook(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.webhooks.all });
    },
  });
}

export function useDeleteWebhook() {
  const client = getApiClient();
  const qc = useQueryClient();

  return useMutation<void, Error, string>({
    mutationFn: (id) => client.deleteWebhook(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.webhooks.all });
    },
  });
}

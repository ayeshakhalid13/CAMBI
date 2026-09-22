// Auth hooks — login, logout, token state.

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { getApiClient } from "../lib/api-client";
import { queryKeys } from "../lib/query-keys";
import type { LoginRequest, AuthTokens } from "../types/api";

export function useLogin() {
  const client = getApiClient();
  const qc = useQueryClient();

  return useMutation<AuthTokens, Error, LoginRequest>({
    mutationFn: (data) => client.login(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.auth.all });
    },
  });
}

export function useLogout() {
  const client = getApiClient();
  const qc = useQueryClient();

  return useMutation<void, Error, void>({
    mutationFn: () => client.logout(),
    onSuccess: () => {
      qc.clear();
    },
  });
}

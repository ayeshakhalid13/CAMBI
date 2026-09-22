// Account hooks — details + usage.

import { useQuery } from "@tanstack/react-query";
import { getApiClient } from "../lib/api-client";
import { queryKeys } from "../lib/query-keys";
import type { Account, AccountUsage } from "../types/api";

export function useAccount() {
  const client = getApiClient();

  return useQuery<Account, Error>({
    queryKey: queryKeys.account.detail(),
    queryFn: () => client.getAccount(),
    staleTime: 5 * 60 * 1000,
  });
}

export function useAccountUsage() {
  const client = getApiClient();

  return useQuery<AccountUsage, Error>({
    queryKey: queryKeys.account.usage(),
    queryFn: () => client.getUsage(),
    staleTime: 2 * 60 * 1000,
  });
}

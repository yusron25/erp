import { useQuery } from "@tanstack/react-query";
import { api } from "./api";

export interface Account {
  id: number;
  code: string;
  name: string;
  account_type: string;
  parent: number | null;
  parent_name?: string;
  is_group: boolean;
  is_active: boolean;
}

export function useAccounts(params?: Record<string, unknown>) {
  return useQuery({
    queryKey: ["accounts", params ?? {}],
    queryFn: async () =>
      (
        await api.get("/accounting/accounts/", {
          params: { page_size: 1000, ordering: "code", ...params },
        })
      ).data.results as Account[],
    staleTime: 30_000,
  });
}

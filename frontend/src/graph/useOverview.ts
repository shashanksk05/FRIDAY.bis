// The overview graph is fetched once per page and reused: it changes only when the data is reloaded.
import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/api/client";
import { knownFamilies } from "./build";
import { standardIdOf, type Family } from "./model";

export function useOverview() {
  return useQuery({ queryKey: ["overview"], queryFn: api.overview, staleTime: Infinity, gcTime: Infinity, retry: 2 });
}

export function useKnownFamilies(): Map<string, Family> {
  const { data } = useOverview();
  return useMemo(() => knownFamilies(data), [data]);
}

/** Family of any record id, even one that is not in the overview (requirement lines). */
export function familyOfId(id: string, known: Map<string, Family>): Family {
  if (/^(law|reg|item|prov):/.test(id)) return "law";
  const k = known.get(id);
  if (k) return k;
  const sid = standardIdOf(id);
  return (sid && known.get(sid)) || "other";
}

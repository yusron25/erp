import { useQuery } from "@tanstack/react-query";
import { api } from "./api";

export function useVehicleOptions() {
  const { data = [] } = useQuery({
    queryKey: ["vehicles-opt"],
    queryFn: async () =>
      (await api.get("/fleet/vehicles/", { params: { page_size: 1000, ordering: "plate_number" } })).data.results,
  });
  return data.map((v: any) => ({ value: String(v.id), label: `${v.plate_number} — ${v.brand} ${v.model}`.trim() }));
}

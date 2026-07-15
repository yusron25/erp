import { useQuery } from "@tanstack/react-query";
import { api } from "./api";

function useOpts(key: string, url: string, label: (item: any) => { value: string; label: string }) {
  const { data = [] } = useQuery({
    queryKey: [key],
    queryFn: async () => (await api.get(url, { params: { page_size: 1000 } })).data.results,
  });
  return data.map(label);
}

export const useDepartmentOptions = () =>
  useOpts("dept-opt", "/employee/departments/", (d) => ({ value: String(d.id), label: d.name }));

export const usePositionOptions = () =>
  useOpts("pos-opt", "/employee/positions/", (p) => ({ value: String(p.id), label: p.title }));

export const useEmployeeOptions = () =>
  useOpts("emp-opt", "/employee/employees/", (e) => ({
    value: String(e.id),
    label: e.employee_number ? `${e.employee_number} — ${e.name}` : e.name,
  }));

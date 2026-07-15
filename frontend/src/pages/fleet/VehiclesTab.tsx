import { Badge } from "@mantine/core";
import { CrudTable, type Column, type FormField } from "../../components/CrudTable";
import { useEmployeeOptions } from "../../lib/useHr";
import { formatIDR } from "../../lib/format";

const STATUS: Record<string, { label: string; color: string }> = {
  active: { label: "Aktif", color: "teal" },
  maintenance: { label: "Servis", color: "orange" },
  inactive: { label: "Nonaktif", color: "gray" },
};

const columns: Column[] = [
  { key: "plate_number", label: "Plat Nomor" },
  { key: "name", label: "Kendaraan", render: (r) => `${r.brand ?? ""} ${r.model ?? ""}`.trim() || "—" },
  { key: "assigned_driver_name", label: "Driver", render: (r) => r.assigned_driver_name || "—" },
  { key: "status", label: "Status", render: (r) => <Badge variant="dot" color={STATUS[r.status]?.color}>{STATUS[r.status]?.label ?? r.status}</Badge> },
  { key: "acquisition_cost", label: "Nilai Perolehan", align: "right", render: (r) => formatIDR(r.acquisition_cost) },
];

export default function VehiclesTab() {
  const drivers = useEmployeeOptions();
  const fields: FormField[] = [
    { name: "plate_number", label: "Plat Nomor", type: "text", required: true, placeholder: "B 1234 XX" },
    { name: "code", label: "Kode", type: "text" },
    { name: "brand", label: "Merek", type: "text" },
    { name: "model", label: "Model", type: "text" },
    { name: "year", label: "Tahun", type: "number" },
    { name: "vehicle_type", label: "Jenis", type: "text", placeholder: "Mobil / Motor / Truk" },
    { name: "status", label: "Status", type: "select", options: Object.entries(STATUS).map(([value, v]) => ({ value, label: v.label })) },
    { name: "assigned_driver", label: "Driver", type: "select", options: drivers },
    { name: "acquisition_cost", label: "Nilai Perolehan", type: "number", thousand: true, span: 12 },
  ];

  return (
    <CrudTable
      title="Kendaraan"
      endpoint="/fleet/vehicles/"
      columns={columns}
      fields={fields}
      defaultValues={{ plate_number: "", code: "", brand: "", model: "", year: "", vehicle_type: "", status: "active", assigned_driver: "", acquisition_cost: 0 }}
      searchPlaceholder="Cari plat / merek…"
    />
  );
}
